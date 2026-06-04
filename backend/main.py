"""
天枢地轴 - 多智能体决策引擎 API
FastAPI 入口
"""
import asyncio
import json
import uuid
import threading
from datetime import datetime
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from schemas import (
    DecisionStartRequest,
    DecisionStartResponse,
    DecisionResult,
    DecisionHistoryItem,
    AgentPlan
)
from database import (
    get_decision,
    get_decision_history,
    delete_decision
)
from engine import DecisionEngine
from law_database import (
    init_database,
    search_regulations,
    search_sops,
    get_regulation_by_id,
    get_sop_by_id,
    get_regulation_categories,
    get_sop_categories,
    get_departments,
    count_regulations,
    count_sops
)
from rag_knowledge import (
    reindex_all,
    ingest_documents_from_data_dir,
    ingest_pdfs_from_data_dir,
    search_similar,
    get_connection as get_rag_conn
)
from config import USE_EMBEDDING
from law_schemas import (
    RegulationItem,
    RegulationDetail,
    SopItem,
    SopDetail,
    SearchResponse
)

# 导入无人机模拟器
try:
    import uav_simulator
    UAV_SIMULATOR_AVAILABLE = True
except ImportError:
    UAV_SIMULATOR_AVAILABLE = False
    print("[Config] UAV 模拟器未找到，跳过自动启动")

# SSE 事件订阅者存储
sse_subscribers = {}

# UAV 模拟器控制
uav_simulator_thread = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    print("[API] 天枢决策引擎启动")

    # 初始化法规数据库（建表 + RAG 表）
    init_database()

    # 后台执行 PDF 摄入 + 重新索引，不阻塞 API 启动
    def _background_ingest_and_index():
        try:
            result = ingest_documents_from_data_dir('data')
            print(f"[API] 文档摄入完成: ingested={result['ingested']}, skipped={result['skipped']}")
        except Exception as e:
            print(f"[API] 文档摄入失败（非阻塞）: {e}")
        try:
            counts = reindex_all()
            print(f"[API] RAG 索引完成: regulations={counts['regulations']}, sops={counts['sops']}, cases={counts.get('cases', 0)}")
        except Exception as e:
            print(f"[API] RAG 索引初始化失败（非阻塞）: {e}")

    threading.Thread(target=_background_ingest_and_index, daemon=True).start()

    # 自动启动无人机模拟器
    if UAV_SIMULATOR_AVAILABLE:
        def run_uav_simulator():
            import sys
            sys.argv = ['uav_simulator', '--interval', '2.0']  # 每2秒更新一次
            try:
                uav_simulator.main()
            except KeyboardInterrupt:
                pass

        uav_simulator_thread = threading.Thread(target=run_uav_simulator, daemon=True)
        uav_simulator_thread.start()
        print("[API] 🚁 无人机模拟器已自动启动")

    yield

    print("[API] 天枢决策引擎关闭")

# 创建 FastAPI 应用
app = FastAPI(
    title="天枢决策引擎 API",
    description="多智能体协作决策系统，支持流式输出",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局引擎实例
engine = DecisionEngine()

# SSE 事件存储（每个决策 ID 对应一个队列）
decision_events = {}


async def event_generator(decision_id: str):
    """SSE 事件生成器"""
    print(f"[SSE] 🎯 为决策 {decision_id} 创建事件生成器")
    queue = asyncio.Queue()
    decision_events[decision_id] = queue
    
    try:
        # 发送初始连接成功事件
        print(f"[SSE] 📡 发送 connected 事件")
        yield {
            "event": "connected",
            "data": json.dumps({"decision_id": decision_id, "status": "connected"})
        }
        
        # 持续等待并发送事件
        while True:
            try:
                # 设置超时，等待新事件
                print(f"[SSE] ⏳ 等待队列事件... (timeout=30s)")
                event = await asyncio.wait_for(queue.get(), timeout=30.0)
                
                event_type = event.get('event', 'message')
                print(f"[SSE] 📬 收到事件: {event_type}")
                
                # 构建 SSE 格式数据
                event_data = json.dumps(event.get('data', {}), ensure_ascii=False)
                print(f"[SSE] 📤 发送事件: {event_type}, 数据长度: {len(event_data)}")
                
                yield {
                    "event": event_type,
                    "data": event_data
                }
                
                # 如果收到完成或错误事件，退出
                if event_type in ['completed', 'error']:
                    print(f"[SSE] 🏁 收到结束事件 {event_type}，关闭连接")
                    break
                    
            except asyncio.TimeoutError:
                # 发送心跳
                heartbeat_data = json.dumps({"timestamp": datetime.now().isoformat()})
                print(f"[SSE] 💓 发送心跳")
                yield {
                    "event": "heartbeat",
                    "data": heartbeat_data
                }
    finally:
        # 清理
        print(f"[SSE] 🧹 清理决策 {decision_id} 的队列")
        if decision_id in decision_events:
            del decision_events[decision_id]


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "天枢决策引擎",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/api/decision/start", response_model=DecisionStartResponse)
async def start_decision(request: DecisionStartRequest):
    """
    启动新的决策流程
    
    - **scenario**: 决策场景描述（必填）
    - **context_data**: 上下文数据（可选），包含 uav_data、accident_data、no_fly_zones 等
    """
    decision_id = f"dec_{uuid.uuid4().hex[:12]}"
    
    # 创建任务
    async def run_decision_task():
        async def progress_callback(event):
            if decision_id in decision_events:
                await decision_events[decision_id].put(event)
        
        await engine.run(
            decision_id=decision_id,
            scenario=request.scenario,
            context_data=request.context_data,
            progress_callback=progress_callback
        )
    
    # 异步执行决策（不等待完成）
    asyncio.create_task(run_decision_task())
    
    return DecisionStartResponse(
        decision_id=decision_id,
        status="running",
        message=f"决策已启动，ID: {decision_id}，使用 SSE 流式订阅获取进度"
    )


@app.get("/api/decision/history", response_model=List[DecisionHistoryItem])
async def list_decision_history(limit: int = 20, offset: int = 0):
    """
    获取决策历史列表
    
    - **limit**: 每页数量，默认 20
    - **offset**: 偏移量，默认 0
    """
    print(f"[API] 获取决策历史 limit={limit} offset={offset}")
    try:
        history = get_decision_history(limit=limit, offset=offset)
        print(f"[API] 返回 {len(history)} 条历史记录")
        return [DecisionHistoryItem(
            id=h['id'],
            scenario=h['scenario'][:100] + '...' if len(h.get('scenario', '')) > 100 else h.get('scenario', ''),
            status=h['status'],
            created_at=h['created_at']
        ) for h in history]
    except Exception as e:
        print(f"[API] 获取历史记录错误: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/decision/{decision_id}/stream")
async def stream_decision(decision_id: str):
    """
    SSE 流式订阅决策进度
    
    实时接收以下事件：
    - connected: 连接成功
    - phase: 阶段切换（initial/debate/evaluation）
    - agent_initial: 某个智能体生成初始方案
    - debate_start: 开始辩论
    - agent_revised: 某个智能体修订方案
    - completed: 决策完成
    - error: 发生错误
    - heartbeat: 心跳保活
    """
    print(f"[API] SSE 流请求 decision_id={decision_id}")
    # 注意：这里不再检查决策是否存在，因为决策可能还没创建
    return EventSourceResponse(event_generator(decision_id))


@app.get("/api/decision/{decision_id}", response_model=DecisionResult)
async def get_decision_result(decision_id: str):
    """
    获取决策结果
    
    返回完整的决策结果，包括：
    - 初始方案
    - 修订方案
    - 排名结果
    """
    print(f"[API] 获取决策结果 decision_id={decision_id}")
    decision = get_decision(decision_id)
    if not decision:
        print(f"[API] 决策不存在: {decision_id}")
        raise HTTPException(status_code=404, detail="决策不存在")
    
    # 解析 JSON 字段
    initial_plans = {}
    revised_plans = {}
    top_plans = []
    full_ranking = []
    vote_tally: Dict[str, int] = {}

    if decision.get('initial_plans'):
        try:
            initial_plans = json.loads(decision['initial_plans'])
        except:
            pass

    if decision.get('revised_plans'):
        try:
            revised_plans = json.loads(decision['revised_plans'])
        except:
            pass

    if decision.get('top_plans'):
        try:
            top_plans = json.loads(decision['top_plans'])
        except:
            pass

    if decision.get('full_ranking'):
        try:
            full_ranking = json.loads(decision['full_ranking'])
            # 从 full_ranking 反推票数（持久化字段）
            for item in full_ranking:
                agent = item.get('agent')
                if agent:
                    vote_tally[agent] = item.get('vote_count', 0)
        except:
            pass

    return DecisionResult(
        decision_id=decision_id,
        scenario=decision.get('scenario', ''),
        status=decision.get('status', 'unknown'),
        initial_plans=initial_plans,
        revised_plans=revised_plans,
        top_plans=top_plans,
        full_ranking=full_ranking,
        vote_tally=vote_tally,
        error_message=decision.get('error_message')
    )


@app.delete("/api/decision/{decision_id}")
async def remove_decision(decision_id: str):
    """
    删除决策记录
    """
    if not get_decision(decision_id):
        raise HTTPException(status_code=404, detail="决策不存在")
    
    delete_decision(decision_id)
    return {"message": "删除成功"}


@app.post("/api/decision/{decision_id}/rerun")
async def rerun_decision(decision_id: str):
    """
    重新运行一个决策（使用相同的数据）
    """
    decision = get_decision(decision_id)
    if not decision:
        raise HTTPException(status_code=404, detail="决策不存在")
    
    # 解析上下文数据
    context_data = {}
    if decision.get('context_data'):
        try:
            context_data = json.loads(decision['context_data'])
        except:
            pass
    
    new_decision_id = f"dec_{uuid.uuid4().hex[:12]}"
    
    async def run_decision_task():
        async def progress_callback(event):
            if new_decision_id in decision_events:
                await decision_events[new_decision_id].put(event)
        
        await engine.run(
            decision_id=new_decision_id,
            scenario=decision['scenario'],
            context_data=context_data,
            progress_callback=progress_callback
        )
    
    asyncio.create_task(run_decision_task())
    
    return DecisionStartResponse(
        decision_id=new_decision_id,
        status="running",
        message=f"决策已重新启动，ID: {new_decision_id}"
    )


# 开发服务器入口
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


# ============== 法律法规数据库 API ==============

@app.get("/api/laws/regulations", response_model=SearchResponse)
async def list_regulations(
    keyword: Optional[str] = None,
    category: Optional[str] = None,
    fuzzy: bool = False,
    limit: int = 20,
    offset: int = 0
):
    """
    搜索法规列表

    - **keyword**: 搜索关键词
    - **category**: 法规分类
    - **fuzzy**: 是否模糊搜索（启用后搜索标题、关键词、内容）
    - **limit**: 每页数量
    - **offset**: 偏移量
    """
    items = search_regulations(
        keyword=keyword,
        category=category,
        fuzzy=fuzzy,
        limit=limit,
        offset=offset
    )
    total = count_regulations(keyword=keyword, category=category, fuzzy=fuzzy)
    return SearchResponse(
        items=[RegulationItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset
    )


@app.get("/api/laws/regulations/{reg_id}", response_model=RegulationDetail)
async def get_regulation(reg_id: int):
    """
    获取法规详情

    - **reg_id**: 法规ID
    """
    regulation = get_regulation_by_id(reg_id)
    if not regulation:
        raise HTTPException(status_code=404, detail="法规不存在")
    return RegulationDetail(**regulation)


@app.get("/api/laws/sops", response_model=SearchResponse)
async def list_sops(
    keyword: Optional[str] = None,
    category: Optional[str] = None,
    department: Optional[str] = None,
    fuzzy: bool = False,
    limit: int = 20,
    offset: int = 0
):
    """
    搜索SOP列表

    - **keyword**: 搜索关键词
    - **category**: SOP分类
    - **department**: 所属部门
    - **fuzzy**: 是否模糊搜索
    - **limit**: 每页数量
    - **offset**: 偏移量
    """
    items = search_sops(
        keyword=keyword,
        category=category,
        department=department,
        fuzzy=fuzzy,
        limit=limit,
        offset=offset
    )
    total = count_sops(keyword=keyword, category=category, department=department, fuzzy=fuzzy)
    return SearchResponse(
        items=[SopItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset
    )


@app.get("/api/laws/sops/{sop_id}", response_model=SopDetail)
async def get_sop(sop_id: int):
    """
    获取SOP详情

    - **sop_id**: SOP ID
    """
    sop = get_sop_by_id(sop_id)
    if not sop:
        raise HTTPException(status_code=404, detail="SOP不存在")
    return SopDetail(**sop)


@app.get("/api/laws/categories")
async def get_law_categories():
    """
    获取所有分类

    返回法规分类和SOP分类列表
    """
    return {
        "regulation_categories": get_regulation_categories(),
        "sop_categories": get_sop_categories(),
        "departments": get_departments()
    }


# ============== RAG 检索 API ==============

@app.get("/api/rag/search")
async def rag_search(
    query: str,
    top_k: int = 5,
    source_type: Optional[str] = None
):
    """
    RAG 语义检索

    - **query**: 检索查询
    - **top_k**: 返回条数，默认 5
    - **source_type**: 限定来源（regulation / sop / case），留空查全部
    """
    if not query or not query.strip():
        raise HTTPException(status_code=400, detail="query 不能为空")

    try:
        items = search_similar(
            query=query,
            top_k=top_k,
            source_filter=source_type,
            include_cases=True
        )
    except Exception as e:
        print(f"[API] RAG 检索错误: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "query": query,
        "top_k": top_k,
        "source_type": source_type,
        "total": len(items),
        "items": items
    }


@app.post("/api/rag/reindex")
async def rag_reindex():
    """
    手动触发 RAG 全量重新索引（同步执行，5-15s）
    """
    try:
        counts = reindex_all()
        return {"ok": True, "counts": counts}
    except Exception as e:
        print(f"[API] RAG reindex 错误: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/rag/ingest")
async def rag_ingest(force: bool = False):
    """
    手动触发文档摄入（PDF + MD）

    - **force**: True 时清空 regulations 表后重新摄入
    """
    try:
        result = ingest_documents_from_data_dir('data', force=force)
        return {
            "ok": True,
            "force": force,
            "ingested": result["ingested"],
            "skipped": result["skipped"]
        }
    except Exception as e:
        print(f"[API] RAG ingest 错误: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/rag/status")
async def rag_status():
    """
    RAG 知识库状态：向量、案例、文档计数
    """
    conn = get_rag_conn()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM chunks')
    chunks_count = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM chunks WHERE source_type = "regulation"')
    reg_chunks = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM chunks WHERE source_type = "sop"')
    sop_chunks = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM cases')
    cases_count = cursor.fetchone()[0]
    conn.close()

    from law_database import get_connection as get_law_conn
    conn2 = get_law_conn()
    cursor2 = conn2.cursor()
    cursor2.execute('SELECT COUNT(*) FROM regulations')
    regulations_count = cursor2.fetchone()[0]
    cursor2.execute('SELECT COUNT(*) FROM sops')
    sops_count = cursor2.fetchone()[0]
    conn2.close()

    return {
        "embedding_enabled": USE_EMBEDDING,
        "chunks": chunks_count,
        "regulation_chunks": reg_chunks,
        "sop_chunks": sop_chunks,
        "cases": cases_count,
        "regulations": regulations_count,
        "sops": sops_count
    }
