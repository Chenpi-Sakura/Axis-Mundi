# Python 后端基础知识速成

> 专为理解本项目后端代码而整理的 Python 基础知识

---

## Python 基础语法速览

### 变量与数据类型

```python
# 字符串
name = "天枢地轴"

# 整数
port = 8000

# 浮点数
score = 95.5

# 布尔值
is_running = True

# 列表（类似 JS 数组）
agents = ["Efficiency", "Safety", "Cost", "Compliance"]

# 字典（类似 JS 对象）
config = {
    "host": "0.0.0.0",
    "port": 8000,
    "debug": True
}

# None 相当于 JS 的 null
result = None
```

###  函数定义

```python
# 基本函数
def greet(name):
    return f"Hello, {name}"

# 带默认参数的函数
def greet(name, greeting="Hello"):
    return f"{greeting}, {name}"

# 多返回值
def get_config():
    return "0.0.0.0", 8000

host, port = get_config()

# 装饰器（理解项目中的 @app.get 等）
# @app.get("/path") 是一种装饰器语法
# 等价于先定义函数，然后把这个函数传给某个处理器
```

### 类与对象

```python
class Agent:
    # 构造函数
    def __init__(self, name, role):
        self.name = name           # 实例属性
        self.role = role
        self.status = "idle"       # 默认值

    # 实例方法
    def generate(self, context):
        return f"{self.name} 处理了: {context}"

    # 类方法
    @classmethod
    def create_default(cls):
        return cls("Default", "General")

# 创建实例
efficiency_agent = Agent("Efficiency", "效率优化")
result = efficiency_agent.generate("无人机需要尽快送达物资")
```

---

## 本项目核心语法

### 类型注解（类似 TS 类型）

```python
from typing import List, Dict, Optional, Callable

# 基本类型注解
name: str = "test"
count: int = 10
scores: float = 95.5

# 复杂类型
def process(data: Dict[str, any]) -> List[str]:
    return list(data.keys())

# 可选类型（可以是 str 或 None）
def get_name(user_id: int) -> Optional[str]:
    if user_id > 0:
        return "User"
    return None

# Callable 表示函数类型
Callback = Callable[[str], None]  # 接收一个 str 参数，返回 None
```

###  字典操作（项目中最常用的数据结构）

```python
# 创建字典
decision = {
    "decision_id": "dec_123",
    "scenario": "无人机救援任务",
    "status": "running"
}

# 获取值（推荐用法）
decision_id = decision.get("decision_id", "default")  # 有默认值

# 获取不存在的键会报错
# decision["not_exist"]  # KeyError

# 修改字典
decision["status"] = "completed"
decision["result"] = {"score": 95}

# 遍历字典
for key, value in decision.items():
    print(f"{key}: {value}")

# 字典推导式
scores = {"efficiency": 80, "safety": 90}
weighted = {k: v * 0.25 for k, v in scores.items()}
```

### 异步编程（async/await）

```python
# 异步函数定义
async def fetch_data():
    await asyncio.sleep(1)  # 模拟等待
    return "data"

# 调用异步函数
async def main():
    result = await fetch_data()
    print(result)

# asyncio.create_task 创建并行任务
async def run_parallel():
    task1 = asyncio.create_task(fetch_data())
    task2 = asyncio.create_task(fetch_data())
    results = await asyncio.gather(task1, task2)

# 回调函数模式（理解 progress_callback）
def run(callback):
    # 执行一些操作...
    result = "处理完成"
    callback(result)  # 调用回调函数

def my_callback(data):
    print(f"收到结果: {data}")

run(my_callback)  # 输出: 收到结果: 处理完成
```

---

## 项目核心文件解析

### main.py - API 入口文件

```python
# ========== 导入模块 ==========
from fastapi import FastAPI, HTTPException  # FastAPI 框架
from pydantic import BaseModel              # 数据验证
from typing import List, Optional          # 类型注解
import asyncio                              # 异步编程
import uuid                                 # 生成唯一ID

# ========== 创建应用 ==========
app = FastAPI(title="天枢决策引擎", version="1.0.0")

# ========== 定义数据模型 ==========
class DecisionStartRequest(BaseModel):
    """请求体模型"""
    scenario: str                            # 必填字段
    context_data: dict = {}                 # 有默认值的可选字段

# ========== 定义 API 路由 ==========
@app.get("/health")
async def health_check():
    """GET /health 接口"""
    return {"status": "healthy"}

@app.post("/api/decision/start")
async def start_decision(request: DecisionStartRequest):
    """
    POST /api/decision/start 接口
    接收 JSON 请求体，自动验证类型
    """
    decision_id = f"dec_{uuid.uuid4().hex[:12]}"  # 生成唯一ID
    return {"decision_id": decision_id, "status": "running"}

# ========== 启动服务器 ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000)
```

**理解要点：**
- `FastAPI` 自动处理 HTTP 请求/响应
- `@app.get()` / `@app.post()` 装饰器定义路由
- `async def` 定义异步函数（FastAPI 自动识别）
- Pydantic 的 `BaseModel` 自动验证请求体数据

### engine.py - 决策引擎

```python
class DecisionEngine:
    def __init__(self):
        """构造函数，初始化智能体"""
        self.agents = {
            'Efficiency': EfficiencyAgent(),
            'Safety': SafetyAgent(),
            'Cost': CostAgent(),
            'Compliance': ComplianceAgent()
        }

    def build_context(self, scenario: str, context_data: Dict) -> str:
        """
        构建发送给智能体的上下文
        相当于拼接字符串，把场景和各类数据组合在一起
        """
        parts = [f"【场景描述】\n{scenario}"]

        if 'uav_data' in context_data:       # 相当于 JS 的 context_data.uav_data
            parts.append(f"\n【实时无人机数据】\n{context_data['uav_data']}")

        return "\n".join(parts)              # 用换行符连接所有部分

    async def run(self, decision_id, scenario, context_data, progress_callback):
        """
        核心方法：执行完整决策流程
        - decision_id: 决策唯一标识
        - scenario: 场景描述文本
        - context_data: 包含无人机、事故等数据的字典
        - progress_callback: 进度回调函数（用于 SSE 推送）
        """
        # 1. 创建决策记录
        create_decision(decision_id, scenario, json.dumps(context_data))

        # 2. 构建上下文字符串
        context = self.build_context(scenario, context_data)

        # 3. 并行执行所有智能体的 generate 方法
        tasks = {}
        for agent_name, agent in self.agents.items():
            # 创建异步任务（不等待，立即返回）
            tasks[agent_name] = asyncio.create_task(agent.generate(context))

        # 4. 收集所有任务结果
        initial_plans = {}
        for agent_name, task in tasks.items():
            result = await task  # 等待单个任务完成
            initial_plans[agent_name] = result

            # 5. 推送进度到前端
            if progress_callback:
                await progress_callback({
                    'event': 'agent_initial',
                    'data': {'agent': agent_name, 'plan': result}
                })

        # 6. 评估排序
        ranked = self.rank_plans(initial_plans)
        return {'top_plans': ranked[:3]}  # 返回前三名
```

**理解要点：**
- `self.agents` 是一个字典，键是智能体名称，值是智能体实例
- `asyncio.create_task()` 创建并行任务，不阻塞等待
- `await task` 等待单个任务完成
- `progress_callback` 是回调函数，调用它来推送进度

###  database.py - 数据库操作

```python
import sqlite3  # Python 内置的 SQLite 数据库模块

def create_decision(decision_id: str, scenario: str, context_data: str):
    """插入一条新的决策记录"""
    conn = sqlite3.connect('decisions.db')    # 连接到数据库文件
    cursor = conn.cursor()                    # 创建游标（用于执行 SQL）

    cursor.execute("""
        INSERT INTO decisions (id, scenario, context_data, status, created_at)
        VALUES (?, ?, ?, 'running', datetime('now'))
    """, [decision_id, scenario, context_data])

    conn.commit()                             # 提交事务
    conn.close()                               # 关闭连接

def get_decision(decision_id: str):
    """查询单条决策记录"""
    conn = sqlite3.connect('decisions.db')
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM decisions WHERE id = ?", [decision_id])
    row = cursor.fetchone()                   # 获取一行数据

    conn.close()

    if row is None:
        return None

    # 将元组转换为字典（便于后续处理）
    return {
        'id': row[0],
        'scenario': row[1],
        'context_data': row[2],
        'status': row[3],
        'created_at': row[4]
    }

def update_decision(decision_id: str, **kwargs):
    """更新决策记录"""
    conn = sqlite3.connect('decisions.db')
    cursor = conn.cursor()

    # 动态构建更新语句
    set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
    values = list(kwargs.values()) + [decision_id]

    cursor.execute(f"""
        UPDATE decisions SET {set_clause} WHERE id = ?
    """, values)

    conn.commit()
    conn.close()
```

**理解要点：**
- SQLite 是轻量级数据库，数据存储在单个文件中
- `?` 是参数占位符，防止 SQL 注入
- `conn.commit()` 确认事务（类似 Git 的 commit）
- 返回的是元组列表，需要手动转换为字典

---

## 前后端交互

### 4.1 后端如何接收前端数据

```python
@app.post("/api/decision/start")
async def start_decision(request: DecisionStartRequest):
    """
    FastAPI 自动解析 JSON 请求体
    相当于前端的: const { scenario, context_data } = await response.json()
    """
    print(request.scenario)        # 直接访问属性
    print(request.context_data)    # 自动验证类型

    return {"decision_id": "dec_xxx"}
```

### 4.2 后端如何返回数据

```python
from fastapi.responses import JSONResponse

@app.get("/api/decision/{decision_id}")
async def get_decision(decision_id: str):
    # 返回字典，FastAPI 自动序列化为 JSON
    return {
        "decision_id": decision_id,
        "status": "completed",
        "result": {"score": 95}
    }

@app.get("/api/decision/{decision_id}/stream")
async def stream_decision(decision_id: str):
    """
    SSE 流式响应
    用于实时推送决策进度到前端
    """
    return EventSourceResponse(event_generator(decision_id))
```

### 4.3 SSE 推送机制

```python
async def event_generator(decision_id: str):
    """
    生成 SSE 事件
    前端通过 EventSource 接收
    """
    queue = asyncio.Queue()
    decision_events[decision_id] = queue

    # 1. 发送连接成功事件
    yield {
        "event": "connected",
        "data": json.dumps({"decision_id": decision_id})
    }

    # 2. 持续等待并发送事件
    while True:
        try:
            event = await asyncio.wait_for(queue.get(), timeout=30.0)

            # 发送事件给前端
            yield {
                "event": event.get('event', 'message'),
                "data": json.dumps(event.get('data', {}))
            }

            # 完成时退出循环
            if event.get('event') in ['completed', 'error']:
                break

        except asyncio.TimeoutError:
            # 发送心跳保活
            yield {"event": "heartbeat", "data": "{}"}
```

---

## 五、常见模式速查

### 5.1 判断与循环

```python
# 条件判断
if status == "completed":
    print("完成")
elif status == "failed":
    print("失败")
else:
    print("进行中")

# 字典成员检查
if 'uav_data' in context_data:  # 相当于 JS 的 'uav_data' in context_data
    print(context_data['uav_data'])

# 列表推导式
scores = [90, 85, 78, 92]
high_scores = [s for s in scores if s >= 85]  # [90, 85, 92]

# 字典推导式
weights = {'efficiency': 0.25, 'safety': 0.35}
scaled = {k: v * 100 for k, v in weights.items()}  # {'efficiency': 25, 'safety': 35}
```

### 5.2 JSON 处理

```python
import json

# Python 对象转 JSON 字符串
data = {"name": "test", "score": 95}
json_str = json.dumps(data, ensure_ascii=False)  # ensure_ascii=False 支持中文

# JSON 字符串转 Python 对象
parsed = json.loads(json_str)  # {'name': 'test', 'score': 95}

# 格式化输出
pretty_json = json.dumps(data, indent=2, ensure_ascii=False)
```

### 5.3 异常处理

```python
try:
    result = risky_operation()
except ValueError as e:
    print(f"值错误: {e}")
except Exception as e:
    print(f"其他错误: {e}")
    raise  # 重新抛出异常
finally:
    cleanup()  # 无论是否异常都会执行
```

### 5.4 字符串格式化

```python
name = "天枢"
version = 1.0

# f-string（推荐）
msg = f"{name} v{version} 运行中"  # "天枢 v1.0 运行中"

# format 方法
msg = "{} v{} 运行中".format(name, version)

# 拼接
msg = name + " v" + str(version)  # 不推荐
```

---

## 六、与 JavaScript 对照表

| Python | JavaScript | 说明 |
|--------|------------|------|
| `def func(x):` | `function func(x) {}` | 函数定义 |
| `self` | `this` | 实例引用 |
| `Dict[str, Any]` | `object` | 字典/对象 |
| `List[str]` | `string[]` | 列表/数组 |
| `Optional[str]` | `string \| undefined` | 可选类型 |
| `None` | `null` | 空值 |
| `True` / `False` | `true` / `false` | 布尔值 |
| `elif` | `else if` | 条件分支 |
| `for k, v in d.items()` | `for (const [k, v] of Object.entries(d))` | 遍历字典 |
| `with open() as f:` | `fs.readFile()` | 文件操作 |
| `@decorator` | 无直接对应 | 装饰器 |
| `async def` | `async function` | 异步函数 |
| `await` | `await` | 等待异步操作 |
| `dict.get(key, default)` | `dict.key ?? default` | 安全获取 |

---

## 七、项目代码阅读路线

### 快速定位技巧

1. **找 API 入口**：搜索 `@app.get` 或 `@app.post`
2. **找数据模型**：搜索 `class.*Request` 或 `class.*Response`
3. **找业务逻辑**：搜索 `def run(` 或 `async def run(`
4. **找数据库操作**：搜索 `cursor.execute` 或 `INSERT INTO`

### 推荐阅读顺序

1. `schemas.py` - 了解数据结构
2. `main.py` - 了解 API 路由
3. `database.py` - 了解数据存储
4. `config.py` - 了解配置项
5. `engine.py` - 理解核心业务逻辑
6. `agents/base.py` - 理解智能体基类
7. `agents/*.py` - 理解各智能体实现

### 调试技巧

```python
# 打印变量值（类似 JS 的 console.log）
print(f"决策ID: {decision_id}, 状态: {status}")

# 打印字典全部内容
import json
print(json.dumps(data, indent=2, ensure_ascii=False))
```

---

## 八、总结

本项目后端的核心是 **FastAPI** 框架，它的主要特点是：

1. **自动文档**：访问 `/docs` 可查看交互式 API 文档
2. **类型验证**：Pydantic 自动验证请求数据
3. **异步支持**：原生支持 async/await
4. **SSE 推送**：通过 `EventSourceResponse` 实现实时推送

理解后端代码的关键：
- 字典操作（`dict.get()`, `dict.items()`）
- 异步编程（`async def`, `await`, `asyncio.create_task`）
- 类型注解（便于理解数据流）
- 回调模式（`progress_callback`）
