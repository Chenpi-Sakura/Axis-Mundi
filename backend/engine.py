"""
多智能体协作引擎
"""
import asyncio
import json
import re
from typing import Dict, List, Any, Optional, Callable
from config import DEFAULT_WEIGHTS
from database import create_decision, update_decision, get_decision
from agents import EfficiencyAgent, SafetyAgent, CostAgent, ComplianceAgent
from rag_knowledge import build_rag_context, save_case

CN_NAME_MAP = {
    'Efficiency': '效率',
    'Safety': '安全',
    'Cost': '成本',
    'Compliance': '合规'
}

class DecisionEngine:
    """多智能体决策引擎"""
    
    def __init__(self):
        self.agents = {
            'Efficiency': EfficiencyAgent(),
            'Safety': SafetyAgent(),
            'Cost': CostAgent(),
            'Compliance': ComplianceAgent()
        }
        self.weights = DEFAULT_WEIGHTS
    
    def build_context(self, scenario: str, context_data: Dict[str, Any]) -> str:
        """构建智能体上下文"""
        parts = [f"【场景描述】\n{scenario}"]
        
        # 添加无人机数据
        if 'uav_data' in context_data:
            parts.append(f"\n【实时无人机数据】\n{context_data['uav_data']}")
        
        # 添加事故数据
        if 'accident_data' in context_data:
            parts.append(f"\n【事故与事件数据】\n{context_data['accident_data']}")
        
        # 添加禁飞区数据
        if 'no_fly_zones' in context_data:
            parts.append(f"\n【禁飞区数据】\n{context_data['no_fly_zones']}")
        
        # 添加天气数据
        if 'weather_data' in context_data:
            parts.append(f"\n【天气数据】\n{context_data['weather_data']}")
        
        # 添加其他推断
        if 'other_inference' in context_data:
            parts.append(f"\n【其他智能体推断】\n{context_data['other_inference']}")

        rag_knowledge = build_rag_context(scenario, top_k=3)
        if rag_knowledge:
            parts.append(f"\n【参考法规与历史案例】\n{rag_knowledge}")

        return "\n".join(parts)
    
    def extract_scores(self, plan_text: str) -> Dict[str, float]:
        """从方案文本提取评分"""
        scores = {}
        
        patterns = {
            'efficiency': r'效率评分[（:）]\s*(\d+)',
            'safety': r'安全评分[（:）]\s*(\d+)',
            'cost': r'经济评分[（:）]\s*(\d+)',
            'compliance': r'合规评分[（:）]\s*(\d+)'
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, plan_text)
            scores[key] = float(match.group(1)) if match else 50.0
        
        return scores
    
    def calculate_total_score(self, scores: Dict[str, float]) -> float:
        """计算加权总分"""
        total = sum(self.weights[k] * scores.get(k, 0) for k in self.weights)
        return round(total, 2)
    
    def rank_plans(self, revised_plans: Dict[str, str]) -> List[Dict[str, Any]]:
        """评估与排序方案（保留旧逻辑，供回退/平票 tiebreaker 使用）"""
        ranked = []

        for agent_name, plan in revised_plans.items():
            scores = self.extract_scores(plan)
            total = self.calculate_total_score(scores)

            ranked.append({
                'agent': agent_name,
                'plan': plan,
                'scores': scores,
                'total_score': total
            })

        # 按总分降序排列
        ranked.sort(key=lambda x: x['total_score'], reverse=True)
        return ranked

    def _parse_vote(
        self,
        response: str,
        own_agent: str,
        valid_choices: List[str]
    ) -> str:
        """
        从 LLM 投票响应中解析出所选方案名
        优先级：VOTE: 行 > 中文别名 > 字符串包含 > fallback
        """
        if not valid_choices:
            return own_agent  # 极端情况兜底

        # 1. 解析 "VOTE: XXX" 行（允许任意标点收尾）
        m = re.search(r'VOTE\s*[:：]\s*([^\s\n\r]+)', response, re.IGNORECASE)
        if m:
            raw = m.group(1).strip().rstrip('。，,.、;；:：')
            # 精确匹配
            for v in valid_choices:
                if raw.lower() == v.lower():
                    return v
            # 包含匹配
            for v in valid_choices:
                if raw in v or v in raw:
                    return v

        # 2. 中文别名匹配（"效率"/"安全"/"成本"/"合规"）
        for v in valid_choices:
            if CN_NAME_MAP.get(v, '') in response:
                return v

        # 3. 英文名包含
        for v in valid_choices:
            if v in response:
                return v

        # 4. fallback：第一个合法选项
        return valid_choices[0]

    def _rank_by_votes(
        self,
        revised_plans: Dict[str, str],
        votes: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """
        投票排名：先按票数降序，票数相同时按加权分数降序做 tiebreaker
        返回的每项包含 agent/plan/scores/total_score/vote_count/voted_by
        """
        # 收集每人收到的票
        received: Dict[str, List[str]] = {name: [] for name in revised_plans.keys()}
        for voter, choice in votes.items():
            if choice in received:
                received[choice].append(voter)

        ranked: List[Dict[str, Any]] = []
        for agent_name, plan in revised_plans.items():
            scores = self.extract_scores(plan)
            total_score = self.calculate_total_score(scores)
            ranked.append({
                'agent': agent_name,
                'plan': plan,
                'scores': scores,
                'total_score': total_score,
                'vote_count': len(received[agent_name]),
                'voted_by': received[agent_name]
            })

        # 主键：票数 desc；副键：加权分 desc（平票 tiebreaker）
        ranked.sort(key=lambda x: (x['vote_count'], x['total_score']), reverse=True)
        return ranked
    
    async def run(
        self,
        decision_id: str,
        scenario: str,
        context_data: Dict[str, Any],
        progress_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        执行完整的多智能体决策流程
        
        Args:
            decision_id: 决策 ID
            scenario: 场景描述
            context_data: 上下文数据
            progress_callback: 进度回调函数
        """
        print(f"\n{'='*60}")
        print(f"[Engine] 🚀 决策 {decision_id} 启动")
        print(f"[Engine] 场景: {scenario[:80]}...")
        print(f"[Engine] 上下文数据键: {list(context_data.keys())}")
        print(f"{'='*60}")
        
        try:
            # 1. 创建决策记录
            print(f"[Engine] 📝 创建决策记录...")
            create_decision(decision_id, scenario, json.dumps(context_data, ensure_ascii=False))
            print(f"[Engine] ✅ 决策记录已创建")
            
            # 2. 构建上下文
            print(f"[Engine] 🔧 构建上下文...")
            context = self.build_context(scenario, context_data)
            print(f"[Engine] 上下文长度: {len(context)} 字符")
            
            # 3. 并行生成初始方案
            print(f"[Engine] 📋 阶段1: 并行生成初始方案")
            if progress_callback:
                await progress_callback({
                    'event': 'phase',
                    'data': {'phase': 'initial', 'message': '4 个智能体正在并行生成初始方案...'}
                })
            
            initial_plans = {}
            tasks = {}
            
            for agent_name, agent in self.agents.items():
                print(f"[Engine] 创建任务: {agent_name}")
                tasks[agent_name] = asyncio.create_task(agent.generate(context))
            
            # 等待所有任务完成
            for agent_name, task in tasks.items():
                print(f"[Engine] 等待 {agent_name} 完成...")
                try:
                    result = await task
                    initial_plans[agent_name] = result
                    print(f"[Engine] ✅ {agent_name} 完成，方案长度: {len(result)} 字符")
                    
                    if progress_callback:
                        await progress_callback({
                            'event': 'agent_initial',
                            'data': {'agent': agent_name, 'plan': result}
                        })
                        print(f"[Engine] 📤 已发送 agent_initial 事件: {agent_name}")
                except Exception as e:
                    initial_plans[agent_name] = f"[Error] {str(e)}"
                    print(f"[Engine] ❌ Agent {agent_name} error: {e}")
            
            # 保存初始方案
            print(f"[Engine] 💾 保存初始方案到数据库...")
            update_decision(decision_id, initial_plans=json.dumps(initial_plans, ensure_ascii=False))
            print(f"[Engine] ✅ 初始方案已保存")
            
            # 4. 顺序交叉质询与修订
            print(f"[Engine] 📋 阶段2: 交叉质询与修订")
            if progress_callback:
                await progress_callback({
                    'event': 'phase',
                    'data': {'phase': 'debate', 'message': '开始智能体交叉质询与修订...'}
                })
            
            revised_plans = {}
            for agent_name in self.agents.keys():
                # 获取其他方案的摘要（避免上下文过长）
                other_plans = {k: v for k, v in initial_plans.items() if k != agent_name}
                
                if progress_callback:
                    await progress_callback({
                        'event': 'debate_start',
                        'data': {'agent': agent_name, 'message': f'{agent_name} 专家正在审阅其他方案...'}
                    })
                
                print(f"[Engine] {agent_name} 开始辩论修订...")
                try:
                    revised = await self.agents[agent_name].debate(context, other_plans)
                    revised_plans[agent_name] = revised
                    print(f"[Engine] ✅ {agent_name} 修订完成")
                    
                    if progress_callback:
                        await progress_callback({
                            'event': 'agent_revised',
                            'data': {'agent': agent_name, 'plan': revised}
                        })
                        print(f"[Engine] 📤 已发送 agent_revised 事件: {agent_name}")
                except Exception as e:
                    revised_plans[agent_name] = initial_plans[agent_name]  # 回退到初始方案
                    print(f"[Engine] ❌ Debate error for {agent_name}: {e}")
            
            # 保存修订方案
            print(f"[Engine] 💾 保存修订方案到数据库...")
            update_decision(decision_id, revised_plans=json.dumps(revised_plans, ensure_ascii=False))
            print(f"[Engine] ✅ 修订方案已保存")

            # 5. 投票阶段：每个 agent 选自己以外的最佳方案
            print(f"[Engine] 🗳️ 阶段3: 投票")
            if progress_callback:
                await progress_callback({
                    'event': 'phase',
                    'data': {'phase': 'voting', 'message': '4 位专家正在匿名投票...'}
                })

            votes: Dict[str, str] = {}  # voter -> chosen agent
            vote_responses: Dict[str, str] = {}  # voter -> full LLM response
            for voter_name in self.agents.keys():
                valid_choices = [n for n in revised_plans.keys() if n != voter_name]
                try:
                    print(f"[Engine] {voter_name} 投票中...")
                    response = await self.agents[voter_name].vote(
                        context=context,
                        revised_plans=revised_plans,
                        own_agent=voter_name,
                        valid_choices=valid_choices
                    )
                    choice = self._parse_vote(response, voter_name, valid_choices)
                    votes[voter_name] = choice
                    vote_responses[voter_name] = response
                    print(f"[Engine] ✅ {voter_name} → {choice}")
                    if progress_callback:
                        await progress_callback({
                            'event': 'vote',
                            'data': {
                                'voter': voter_name,
                                'choice': choice,
                                'response': response
                            }
                        })
                except Exception as e:
                    # fallback：随机选第一个合法选项
                    fallback = valid_choices[0] if valid_choices else voter_name
                    votes[voter_name] = fallback
                    vote_responses[voter_name] = f'[Error] {e}'
                    print(f"[Engine] ❌ {voter_name} 投票失败，回退为 {fallback}: {e}")

            # 票数统计
            vote_tally: Dict[str, int] = {n: 0 for n in revised_plans.keys()}
            for choice in votes.values():
                if choice in vote_tally:
                    vote_tally[choice] += 1
            print(f"[Engine] 📊 票数: {vote_tally}")

            # 6. 评估与排序（投票为主，加权分数为 tiebreaker）
            print(f"[Engine] 📋 阶段4: 按票数排序")
            if progress_callback:
                await progress_callback({
                    'event': 'phase',
                    'data': {'phase': 'evaluation', 'message': '正在按票数排序（平票时按加权分决胜）...'}
                })

            ranked = self._rank_by_votes(revised_plans, votes)
            top_plans = ranked[:3]  # 取前 3 名

            print(f"[Engine] 🏆 最终排名:")
            for i, plan in enumerate(ranked):
                tiebreaker = f" (tiebreaker: {plan['total_score']})" if plan['vote_count'] == ranked[max(0, i-1)]['vote_count'] else ""
                print(f"  {i+1}. {plan['agent']}: {plan['vote_count']} 票{tiebreaker}")

            # 保存结果
            print(f"[Engine] 💾 保存最终结果...")
            update_decision(
                decision_id,
                status='completed',
                top_plans=json.dumps(top_plans, ensure_ascii=False),
                full_ranking=json.dumps(ranked, ensure_ascii=False)
            )

            if progress_callback:
                await progress_callback({
                    'event': 'completed',
                    'data': {
                        'top_plans': top_plans,
                        'full_ranking': ranked,
                        'votes': votes,
                        'vote_tally': vote_tally
                    }
                })
                print(f"[Engine] 📤 已发送 completed 事件")

            try:
                save_case(
                    title=scenario[:80],
                    scenario=scenario,
                    final_decision=json.dumps(top_plans, ensure_ascii=False),
                    debate_process=json.dumps({
                        'initial': initial_plans,
                        'revised': revised_plans,
                        'votes': votes,
                        'vote_tally': vote_tally,
                        'ranking': [{'agent': r['agent'], 'vote_count': r['vote_count'], 'total_score': r['total_score'], 'scores': r['scores']} for r in ranked]
                    }, ensure_ascii=False)
                )
            except Exception as e:
                print(f"[Engine] 案例保存失败（非阻塞）: {e}")

            print(f"{'='*60}")
            print(f"[Engine] ✅ 决策 {decision_id} 完成!")
            print(f"{'='*60}\n")

            return {
                'decision_id': decision_id,
                'status': 'completed',
                'initial_plans': initial_plans,
                'revised_plans': revised_plans,
                'top_plans': top_plans,
                'full_ranking': ranked,
                'votes': votes,
                'vote_tally': vote_tally
            }
            
        except Exception as e:
            error_msg = str(e)
            print(f"[Engine] ❌ 决策错误: {error_msg}")
            import traceback
            traceback.print_exc()
            update_decision(decision_id, status='failed', error_message=error_msg)
            
            if progress_callback:
                await progress_callback({
                    'event': 'error',
                    'data': {'message': error_msg}
                })
                print(f"[Engine] 📤 已发送 error 事件")
            
            return {
                'decision_id': decision_id,
                'status': 'failed',
                'error': error_msg
            }
