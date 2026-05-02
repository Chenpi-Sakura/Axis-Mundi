# 天枢地轴

低空无人机交通协同平台，基于 Vue 3 + Vite 构建。

## 功能概览

### 空域查询

- 高德地图，支持学校、地标、道路等 POI 搜索并地图标点
- 搜索后展示天气假数据、禁飞评估和附近限制区域
- 实时显示无人机位置，支持点选聚焦

### 飞行规划

- 实时无人机机群状态面板（电量、链路、高度、速度等）
- 按编号、型号、标签筛选，按状态过滤
- 单机/整机群一键交给 AI 分析，或跳转到地图定位

### 运营中心

- 近 30 日车流量与事故数量柱状图
- 实时机群概览卡片（在线无人机、任务执行、低电量统计）
- 事故告警卡片，含等级、类型、涉及车辆、最近无人机距离
- 任意上下文交给 AI 分析，支持一键定位到地图

### 禁飞管理

- 统一查看禁飞 / 限飞 / 观察区
- 支持表单编辑和地图多边形顶点拖拽
- 新增区域、删除区域、恢复默认，数据持久化到 localStorage

### 多智能体决策引擎

- 融合四种专家视角（效率、安全、成本、合规）协同推演最优方案
- 三阶段决策流程：并行生成初始方案 → 交叉质询与修订 → 加权评估与排序
- 实时显示决策流程和辩论过程（SSE 流式输出）
- 历史决策记录持久化存储，支持重新运行历史决策
- 快捷模板：急救任务、事故处理、大型活动保障

### 法规数据库

- 支持关键词搜索和 RAG 模糊查询
- 法规文件：按分类筛选，查看发布机关、生效日期、文号等
- SOP 文档：按部门、版本筛选，支持分页浏览
- 详情弹窗展示摘要、正文、关键词

### 全局 AI 助手

- 右侧悬浮面板，跨所有页面随时对话
- 支持 mock 模拟模式和真实接口模式
- 事故、空域、无人机、平台均可一键发送上下文
- 流式输出，打字机效果

## 快速启动

```bash
# 安装前端依赖
npm install

# 启动前端开发服务器
npm run dev

# 启动后端决策引擎（包含自动启动无人机模拟器）
cd backend
pip install -r requirements.txt
python main.py
```

后端服务默认运行在 `http://localhost:8000`，前端会自动代理 API 请求。

> **注意**：后端启动时会自动运行无人机模拟器，每 2 秒更新一次 `public/data/uav-feed.json`，无需手动运行 `scripts/uav_simulator.py`。

## 无人机实时数据

前端默认轮询 `public/data/uav-feed.json`，仓库已自带一份可直接演示的样例数据。

如需持续刷新的模拟数据，运行 Python 脚本：

```bash
# 持续更新（每 2 秒）
python scripts/uav_simulator.py

# 仅生成一次快照
python scripts/uav_simulator.py --once
```

脚本依赖 Python 3.8+，无第三方库依赖。

## 真实 AI 配置

复制 `.env.example` 为 `.env` 后按需填写：

```env
VITE_AMAP_KEY=            # 高德地图 Web API Key
VITE_AI_MODE=mock        # mock=模拟模式，real=真实接口
VITE_AI_API_URL=         # 真实 AI 接口地址（POST，接收 messages 数组）
VITE_AI_API_KEY=         # AI 接口密钥
VITE_UAV_FEED_URL=/data/uav-feed.json
VITE_UAV_POLL_INTERVAL=2000
VITE_DECISION_API_URL=http://localhost:8000
```

- `mock` 模式适合本地演示，不依赖真实模型
- `real` 模式会向 `VITE_AI_API_URL` 发送 POST 请求，若未配置或请求失败会自动回退到模拟回复

## 项目结构

```
src/
├── components/
│   ├── AirspaceQuery.vue       # 空域查询主页
│   ├── FlightPlan.vue          # 飞行规划
│   ├── OperationCenter.vue     # 运营中心（数据中心+事故告警）
│   ├── NoFlyZoneManager.vue    # 禁飞区管理
│   ├── DecisionPanel.vue        # 多智能体决策引擎
│   ├── LawDatabase.vue          # 法规数据库
│   ├── Layout.vue               # 侧边栏布局
│   └── ai/
│       └── GlobalAiPanel.vue   # 全局 AI 悬浮面板
├── stores/
│   ├── decisionStore.js         # 决策状态管理（SSE 订阅、历史记录）
│   ├── airspaceStore.js         # 搜索、天气、禁飞判断状态
│   ├── noFlyZoneStore.js        # 禁飞区状态（localStorage 持久化）
│   ├── aiStore.js               # 全局 AI 会话（流式输出）
│   ├── uavStore.js              # 无人机轮询与状态
│   └── layoutStore.js           # 侧边栏折叠状态
├── services/
│   ├── decision.js              # 决策引擎 API 调用封装（SSE 流式）
│   ├── amap.js                   # 高德地图统一加载封装
│   ├── ai.js                     # AI 请求封装（mock / real 双模式 + 流式）
│   └── law.js                    # 法规数据库 API 调用
├── mock/
│   ├── weather.js               # 天气假数据
│   ├── noFlyZones.js            # 禁飞区默认数据
│   └── accidents.js             # 事故静态数据
├── utils/
│   └── geo.js                   # 距离/包含判断/多边形工具
└── router/
    └── index.js                 # Vue Router 配置

backend/                          # 多智能体决策引擎后端
├── main.py                       # FastAPI 入口
├── engine.py                     # 决策引擎核心（三阶段流程）
├── database.py                   # SQLite 数据库操作
├── schemas.py                    # Pydantic 数据模型
├── config.py                     # 配置管理（权重参数）
├── uav_simulator.py             # 无人机轨迹模拟器
├── law_database.py              # 法规数据库（SQLite FTS 模糊搜索）
├── law_schemas.py               # 法规数据模型
├── agents/                       # 智能体实现
│   ├── base.py                  # 智能体基类
│   ├── efficiency.py             # 效率型智能体
│   ├── safety.py                 # 安全型智能体
│   ├── cost.py                   # 成本型智能体
│   └── compliance.py            # 合规型智能体
└── decisions.db                  # SQLite 数据库文件

scripts/
└── uav_simulator.py             # 无人机轨迹模拟器

public/data/
└── uav-feed.json                # 前端轮询读取的无人机数据
```

## 技术栈

- Vue 3 + Composition API + `<script setup>`
- Vue Router 4
- Vite 7
- 高德地图 JS API 2.0
- FastAPI（后端 API）
- SSE（Server-Sent Events）流式输出
- SQLite（决策历史 + 法规数据库）
- 无 UI 框架、无状态管理库、无图表库（轻量演示项目）

## 接口数据结构

参考 `docs/数据结构.md`，前端无人机数据模型与文档中的 `Uav`、`Flight Route`、`Base Station` 结构对齐。
