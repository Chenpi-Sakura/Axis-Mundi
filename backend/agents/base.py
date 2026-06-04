"""
智能体基类
"""
import re
import httpx
from typing import Dict, List, Optional, Any
from config import REAL_AI_URL, REAL_AI_KEY, MODEL_NAME, MAX_OUTPUT_TOKENS, USE_REAL_AI

# Anthropic/MiniMax 格式的系统提示词
SYSTEM_PROMPTS = {
    'efficiency': """你是【激进效率型】决策专家，代号 Efficiency。
核心目标：最小化任务完成时间，优先采用高吞吐量方案，可接受中等风险。
专业领域：无人机快速响应、紧急任务调度、路径优化。

请基于提供的场景数据，按照以下格式输出你的决策方案：
- 方案描述：[具体行动步骤]
- 预期耗时（秒）：[数值]
- 风险等级：[低/中/高]
- 效率评分（0-100）：[0-100的整数]

注意：方案应兼顾效率与可行性，避免过于激进的建议。""",

    'safety': """你是【稳健安全型】决策专家，代号 Safety。
核心目标：最大化安全冗余，避免可预见的次生风险。
专业领域：风险评估、应急预案、安全保障措施。

请基于提供的场景数据，按照以下格式输出你的决策方案：
- 方案描述：[安全措施和应急预案]
- 安全措施清单：[列表]
- 风险概率（%）：[0-100的数值]
- 安全评分（0-100）：[0-100的整数]

注意：方案应包含具体的风险缓解措施和应急响应机制。""",

    'cost': """你是【成本权衡型】决策专家，代号 Cost。
核心目标：最小化资源消耗（算力、人力、设备），追求投入产出比最优。
专业领域：资源优化、成本控制、效益分析。

请基于提供的场景数据，按照以下格式输出你的决策方案：
- 方案描述：[资源分配方案]
- 成本估算：[资源/时间/资金]
- 成本效益比：[描述]
- 经济评分（0-100）：[0-100的整数]

注意：方案应量化成本开销，给出明确的投入产出分析。""",

    'compliance': """你是【法规审计型】决策专家，代号 Compliance。
核心任务：检查方案是否合法合规（低空管制、交通法规、数据隐私）。
专业领域：航空法规、无人机飞行条例、空域管理规定。

请基于提供的场景数据，按照以下格式输出你的决策方案：
- 合规性声明：[是否符合法规]
- 违规风险点（如有）：[列表]
- 修正建议：[调整方案]
- 合规评分（0-100）：[0-100的整数]

【重要】引用法规时请使用以下格式：
「根据《法规名称》(第X条)，……」
并在方案末尾列出所引用的全部法规来源清单。

注意：方案应明确引用相关法规条款，指出潜在违规风险。"""
}

async def call_llm(messages: List[Dict], temperature: float = 0.7) -> str:
    """
    通用 LLM 调用，支持流式返回
    """
    # 提取系统提示词用于日志
    system_type = "unknown"
    for msg in messages:
        if msg['role'] == 'system':
            if 'Efficiency' in msg['content']:
                system_type = 'Efficiency'
            elif 'Safety' in msg['content']:
                system_type = 'Safety'
            elif 'Cost' in msg['content']:
                system_type = 'Cost'
            elif 'Compliance' in msg['content']:
                system_type = 'Compliance'
            break
    
    print(f"[Agent:{system_type}] 调用 LLM...")
    
    if not USE_REAL_AI:
        print(f"[Agent:{system_type}] 使用 Mock 模式")
        result = get_mock_response(messages)
        print(f"[Agent:{system_type}] Mock 响应长度: {len(result)} 字符")
        return result

    # 构建 Anthropic 格式
    system_prompt = ""
    user_content = ""
    
    for msg in messages:
        if msg['role'] == 'system':
            system_prompt = msg['content']
        elif msg['role'] == 'user':
            user_content = msg['content']

    print(f"[Agent:{system_type}] 发送 API 请求到 {REAL_AI_URL}")
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                REAL_AI_URL,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {REAL_AI_KEY}'
                },
                json={
                    'model': MODEL_NAME,
                    'max_tokens': MAX_OUTPUT_TOKENS,
                    'system': system_prompt,
                    'messages': [{'role': 'user', 'content': user_content}]
                }
            )
            
            print(f"[Agent:{system_type}] API 响应状态: {response.status_code}")
            
            if response.status_code != 200:
                print(f"[Agent:{system_type}] API 错误: {response.text[:200]}")
                return f"[API Error] Status {response.status_code}: {response.text[:200]}"
            
            data = response.json()
            
            # 解析 Anthropic 格式响应
            result = ""
            if data.get('content') and isinstance(data['content'], list):
                result = ''.join(
                    block.get('text', '') 
                    for block in data['content'] 
                    if block.get('type') == 'text'
                )
            elif data.get('choices'):
                result = data['choices'][0].get('message', {}).get('content', '')
            else:
                result = str(data)
            
            print(f"[Agent:{system_type}] 响应成功，长度: {len(result)} 字符")
            return result
            
    except Exception as e:
        print(f"[Agent:{system_type}] API 调用异常: {str(e)}")
        return f"[Error] {str(e)}"

def get_mock_response(messages: List[Dict]) -> str:
    """模拟 LLM 响应（当未配置 API 时）"""
    for msg in messages:
        if msg['role'] == 'system':
            if 'Efficiency' in msg['content']:
                return """【效率型方案】

- **方案描述**：优先调度距目标最近的无人机 U002，执行快速侦察并建立视频链路，同时安排 U001 从侧翼包抄监控。
- **预期耗时（秒）**：180
- **风险等级**：中
- **效率评分（0-100）**：82

建议采用双机协同策略：U002 负责近距离快速响应，U001 负责广域监控覆盖。"""
            
            elif 'Safety' in msg['content']:
                return """【安全型方案】

- **方案描述**：启动三级安全响应：1) 地面指挥中心实时监控 2) 备用无人机待命 3) 应急返航通道开启。
- **安全措施清单**：
  - 实时链路质量监测
  - 电量低于 30% 自动返航
  - 禁飞区电子围栏触发
  - 双机冗余备份
- **风险概率（%）**：8%
- **安全评分（0-100）**：91

本方案优先保障人员和设备安全，风险控制在可接受范围内。"""
            
            elif 'Cost' in msg['content']:
                return """【成本型方案】

- **方案描述**：利用现有无人机执行任务，无需额外调度。采用单无人机侦察模式，降低设备损耗。
- **成本估算**：
  - 设备成本：低（复用现有资源）
  - 时间成本：中（单无人机响应）
  - 能耗成本：低
- **成本效益比**：优
- **经济评分（0-100）**：78

推荐使用巡检无人机执行本次任务，兼顾成本与效率。"""
            
            elif 'Compliance' in msg['content']:
                return """【合规型方案】

- **合规性声明**：本方案符合《民用无人机飞行管理办法》及临时空域使用规定。
- **违规风险点**：无
- **修正建议**：
  - 任务前需向空管部门报备
  - 飞行高度控制在 120m 以下
  - 避开 NFZ-01 禁飞区
- **合规评分（0-100）**：95

所有操作均符合现行低空飞行法规要求。"""
    
    return "无法识别的请求类型"

class BaseAgent:
    """智能体基类"""
    
    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.system_prompt = SYSTEM_PROMPTS.get(agent_type, "")
    
    async def generate(self, context: str) -> str:
        """生成初始方案"""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"【任务场景】\n{context}\n\n请基于以上信息，输出你的决策方案。"}
        ]
        return await call_llm(messages)
    
    async def debate(self, context: str, other_plans: Dict[str, str]) -> str:
        """交叉质询与修订"""
        other_text = "\n\n".join([f"【{k}方案】\n{v}" for k, v in other_plans.items()])

        debate_prompt = f"""【任务场景】
{context}

【其他专家的方案】
{other_text}

作为【{self.agent_type}】专家，请你：
1. 指出其他方案中你认为不合理或可改进的地方
2. 基于他们的质疑和自己的原始方案，输出一个【修订后的最终方案】
   保持原有的评分格式。
"""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": debate_prompt}
        ]
        return await call_llm(messages)

    async def vote(
        self,
        context: str,
        revised_plans: Dict[str, str],
        own_agent: str,
        valid_choices: List[str]
    ) -> str:
        """
        投票：必须从 valid_choices 中选择一个（即自己以外的其他专家方案）
        返回投票响应文本，engine 会从中解析 VOTE: 行
        """
        options_text = "\n\n".join([
            f"=== {name} 方案 ===\n{plan}"
            for name, plan in revised_plans.items()
            if name in valid_choices
        ])

        choices_str = " | ".join(valid_choices)
        cn_map = {'Efficiency': '效率', 'Safety': '安全', 'Cost': '成本', 'Compliance': '合规'}
        choices_cn = " | ".join(f"{c}({cn_map.get(c, '')})" for c in valid_choices)

        vote_prompt = f"""【任务场景】
{context}

【可投票的方案】（你必须从以下 {len(valid_choices)} 个方案中选出最值得采纳的 1 个）
{options_text}

作为【{self.agent_type}】专家，请你：
1. 用 2-3 句话简要说明你的选择理由（基于方案质量、合规性、可行性等）
2. 在最后一行**严格**按格式输出投票对象：

VOTE: <方案名>

可选方案名（精确匹配，区分大小写）：{choices_str}
中文别名：{choices_cn}

注意：不能投给自己（你的身份是【{self.agent_type}】/【{cn_map.get(own_agent, '')}】）。
"""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": vote_prompt}
        ]
        return await call_llm(messages)
    
    def extract_scores(self, plan_text: str) -> Dict[str, float]:
        """提取评分"""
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
