# 天枢地轴

一个基于 Vue 3 + Vite 的低空无人机交通协同平台演示项目，当前包含：

- 空域查询：地点搜索、天气假数据、禁飞区查看与编辑
- 飞行规划：实时无人机机群状态、地图联动、AI 分析入口
- 事故告警：事故卡片、最近无人机判断、全局 AI 上下文注入
- 数据中心：历史统计图 + 实时机群总览
- 全局 AI：右侧悬浮对话框，支持模拟模式和真实接口模式

## 启动方式

```bash
npm install
npm run dev
```

## 无人机模拟数据

前端默认轮询 `public/data/uav-feed.json`。仓库里已经带了一份示例数据，直接启动即可看到地图上的实时无人机点位。

如果你想持续刷新这份数据，可以运行 Python 脚本：

```bash
python scripts/uav_simulator.py
```

只生成一次快照：

```bash
python scripts/uav_simulator.py --once
```

## 真实 AI 配置

复制 `.env.example` 到本地环境文件后按需填写：

```env
VITE_AMAP_KEY=
VITE_AI_MODE=mock
VITE_AI_API_URL=
VITE_AI_API_KEY=
VITE_UAV_FEED_URL=/data/uav-feed.json
VITE_UAV_POLL_INTERVAL=2000
```

说明：

- `mock` 模式适合本地演示，不依赖真实大模型
- `real` 模式会向 `VITE_AI_API_URL` 发送 `POST` 请求
- 若切到真实模式但未配置接口，前端会自动回退到模拟回复

## 目录说明

- `src/components`：页面和全局 UI
- `src/stores`：共享状态，包含空域、禁飞区、AI 和无人机轮询
- `src/services`：高德地图与 AI 请求封装
- `src/mock`：天气、事故、禁飞区等假数据
- `public/data`：前端轮询读取的无人机数据文件
- `scripts/uav_simulator.py`：无人机实时数据模拟器
