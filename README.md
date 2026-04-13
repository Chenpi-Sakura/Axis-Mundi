# 天枢地轴

低空无人机交通协同平台，基于 Vue 3 + Vite 构建。

## 功能概览

### 空域查询

- 高德地图，支持学校、地标、道路等 POI 搜索并地图标点
- 搜索后展示天气假数据、禁飞评估和附近限制区域
- 实时显示无人机位置，支持点选聚焦

### 禁飞管理

- 统一查看禁飞 / 限飞 / 观察区
- 支持表单编辑和地图多边形顶点拖拽
- 新增区域、删除区域、恢复默认，数据持久化到 localStorage

### 飞行规划

- 实时无人机机群状态面板（电量、链路、高度、速度等）
- 按编号、型号、标签筛选，按状态过滤
- 单机/整机群一键交给 AI 分析，或跳转到地图定位

### 事故告警

- 事故卡片含等级、类型、涉及车辆、最近无人机距离
- 一键定位到地图或发送到全局 AI

### 数据中心

- 近 30 日车流量与事故数量柱状图
- 事故类型分布横向条形图
- 实时机群总览卡片，任意上下文交给 AI 分析

### 多智能体决策引擎

- 融合四种专家视角（效率、安全、成本、合规）协同推演最优方案
- 三阶段决策流程：并行生成初始方案 → 交叉质询与修订 → 加权评估与排序
- 实时显示决策流程和辩论过程
- 历史决策记录持久化存储
- 支持重新运行历史决策

### 全局 AI 助手

- 右侧悬浮面板，跨所有页面随时对话
- 支持 mock 模拟模式和真实接口模式
- 事故、空域、无人机、平台均可一键发送上下文

## 快速启动

```bash
# 安装前端依赖
npm install

# 启动前端开发服务器
npm run dev

# 启动后端决策引擎（包含自动启动无人机模拟器）
// conda activate sky
cd backend
pip install -r requirements.txt
python main.py
```

后端服务默认运行在 `http://localhost:8000`，前端会自动代理 API 请求。

> **注意**：后端启动时会自动运行无人机模拟器，每2秒更新一次 `public/data/uav-feed.json`，无需手动运行 `scripts/uav_simulator.py`。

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
```

- `mock` 模式适合本地演示，不依赖真实模型
- `real` 模式会向 `VITE_AI_API_URL` 发送 POST 请求，若未配置或请求失败会自动回退到模拟回复

## 项目结构

```
src/
├── components/
│   ├── DecisionPanel.vue       # 多智能体决策引擎页面
│   ├── AirspaceQuery.vue        # 空域查询主页
│   ├── NoFlyZoneManager.vue     # 禁飞区管理页
│   ├── FlightPlan.vue           # 飞行规划
│   ├── AccidentWarning.vue       # 事故告警
│   ├── DataCenter.vue           # 数据中心
│   ├── Layout.vue               # 侧边栏布局
│   └── ai/
│       └── GlobalAiPanel.vue    # 全局 AI 悬浮面板
├── stores/
│   ├── decisionStore.js         # 决策状态管理（历史记录持久化）
│   ├── airspaceStore.js         # 搜索、天气、禁飞判断状态
│   ├── noFlyZoneStore.js       # 禁飞区状态（localStorage 持久化）
│   ├── aiStore.js              # 全局 AI 会话
│   └── uavStore.js             # 无人机轮询与状态
├── services/
│   ├── decision.js             # 决策引擎 API 调用封装
│   ├── amap.js                 # 高德地图统一加载封装
│   └── ai.js                  # AI 请求封装（mock / real 双模式）
├── mock/
│   ├── weather.js              # 天气假数据
│   ├── noFlyZones.js           # 禁飞区默认数据
│   └── accidents.js            # 事故静态数据
└── utils/
    └── geo.js                  # 距离/包含判断/多边形工具

backend/                         # 多智能体决策引擎后端
├── main.py                     # FastAPI 入口（含自动启动无人机模拟器）
├── engine.py                   # 决策引擎核心
├── database.py                 # SQLite 数据库操作
├── schemas.py                  # Pydantic 数据模型
├── config.py                   # 配置管理
├── uav_simulator.py            # 无人机轨迹模拟器
├── agents/                     # 智能体实现
│   ├── base.py                 # 智能体基类
│   ├── efficiency.py           # 效率型智能体
│   ├── safety.py               # 安全型智能体
│   ├── cost.py                 # 成本型智能体
│   └── compliance.py           # 合规型智能体
├── test/                       # 测试脚本
│   ├── check_db.py             # 数据库检查
│   ├── test_routes.py          # 路由验证
│   └── test_history_api.py     # API 测试
└── decisions.db                # SQLite 数据库文件

scripts/
└── uav_simulator.py            # 无人机轨迹模拟器

public/data/
└── uav-feed.json              # 前端轮询读取的无人机数据
```

## 接口数据结构

参考 `docs/数据结构.md`，前端无人机数据模型与文档中的 `Uav`、`Flight Route`、`Base Station` 结构对齐。

## 技术栈

- Vue 3 + Composition API + `<script setup>`
- Vue Router 4
- Vite 7
- 高德地图 JS API 2.0
- 无 UI 框架、无状态管理库、无图表库（轻量演示项目）
