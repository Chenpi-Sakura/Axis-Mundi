# 天枢地轴 - 多智能体决策引擎修复报告

## 修复日期
2026-04-13

## 问题描述
前端 AI 决策功能无法正常显示数据，后端 API 返回 200 但 SSE 流式事件未到达前端。

## 根本原因分析
1. **API 配置缺失**：`VITE_AI_API_URL` 和 `VITE_AI_API_KEY` 未配置，导致使用 mock 模式
2. **缺少 VITE_DECISION_API_URL 配置**：前端无法正确连接后端
3. **调试信息不足**：难以追踪 SSE 事件流程

## 修改文件清单

### 1. `backend/config.py`
**修改内容**：增强配置加载日志输出
```python
# 新增详细日志输出
print("=" * 60)
print("[Config] 天枢决策引擎配置加载")
print("=" * 60)
print(f"[Config] USE_REAL_AI: {USE_REAL_AI}")
print(f"[Config] AI_URL: {REAL_AI_URL}")
print(f"[Config] API_KEY: {'已配置 (' + REAL_AI_KEY[:10] + '...)' if REAL_AI_KEY else '未配置'}")
print(f"[Config] MODEL: {MODEL_NAME}")
print(f"[Config] DB_PATH: {DB_PATH}")
```

### 2. `backend/agents/base.py`
**修改内容**：添加 API 调用日志
- 识别智能体类型（Efficiency/Safety/Cost/Compliance）
- 记录 API 请求发送
- 记录响应状态和长度
- 记录异常信息

### 3. `backend/engine.py`
**修改内容**：添加完整决策流程日志
- 决策启动/完成日志
- 各阶段（initial/debate/evaluation）进度日志
- 智能体任务创建/完成日志
- SSE 事件发送确认日志
- 排名结果详细输出

### 4. `backend/main.py`
**修改内容**：添加 SSE 事件流日志
- 事件生成器创建/销毁日志
- 队列等待状态日志
- 事件接收/发送日志
- 心跳发送日志

### 5. `.env`
**修改内容**：添加决策引擎配置
```env
# 决策引擎配置
VITE_DECISION_API_URL=http://localhost:8000
```

## API 配置（MiniMax）
```env
VITE_AI_MODE=real
VITE_AI_API_URL=https://api.minimaxi.com/anthropic/v1/messages
VITE_AI_API_KEY=sk-cp-jnU2-...  # 已配置
VITE_AI_MODEL=MiniMax-M2.5
```

## 日志格式说明

### 后端日志前缀
- `[Config]` - 配置加载信息
- `[Agent:{类型}]` - 智能体操作信息
- `[Engine]` - 决策引擎信息
- `[SSE]` - SSE 事件流信息

### 日志示例
```
[Config] 天枢决策引擎配置加载
[Config] USE_REAL_AI: True
[Config] AI_URL: https://api.minimaxi.com/anthropic/v1/messages
...
[SSE] 🎯 为决策 dec_abc123 创建事件生成器
[SSE] 📡 发送 connected 事件
[Engine] 🚀 决策 dec_abc123 启动
[Agent:Efficiency] 调用 LLM...
[Agent:Efficiency] 发送 API 请求到 https://api.minimaxi.com/...
[Agent:Efficiency] API 响应状态: 200
[Agent:Efficiency] 响应成功，长度: 256 字符
[Engine] ✅ Efficiency 完成，方案长度: 256 字符
[Engine] 📤 已发送 agent_initial 事件: Efficiency
...
[Engine] ✅ 决策 dec_abc123 完成!
```

## 测试步骤

### 1. 重启后端服务
```bash
cd backend
conda activate sky
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. 观察日志输出
- 启动时应看到配置加载日志
- 启动决策时应看到完整的决策流程日志

### 3. 访问前端
- 打开 http://localhost:5174/decision
- 点击"启动决策"
- 观察页面是否有实时数据更新

### 4. 故障排查
- 如果后端日志显示 `USE_REAL_AI: False`，检查 `.env` 文件
- 如果 API 调用失败，检查 API Key 是否正确
- 如果 SSE 事件未发送，检查 `[Engine] 📤` 日志

## SSE 事件类型
- `connected` - 连接成功
- `phase` - 阶段切换（initial/debate/evaluation）
- `agent_initial` - 智能体生成初始方案
- `debate_start` - 开始辩论
- `agent_revised` - 智能体修订方案
- `completed` - 决策完成
- `error` - 发生错误
- `heartbeat` - 心跳保活（每30秒）

## 决策流程
1. **并行生成** - 4个智能体同时生成初始方案
2. **交叉质询** - 顺序让每个智能体审阅其他方案并修订
3. **评估排序** - 基于权重计算总分并排名

## 权重配置
- 效率 (Efficiency): 30%
- 安全 (Safety): 35%
- 成本 (Cost): 20%
- 合规 (Compliance): 15%
