# 本机测试环境部署文档

## 环境要求

| 组件    | 版本要求 |
| ------- | -------- |
| Python  | 3.11+    |
| Node.js | 18+      |
| npm     | 9+       |

## 项目结构

```
sky/
├── backend/              # FastAPI 后端 (端口 8000)
│   ├── main.py
│   ├── requirements.txt
│   ├── config.py
│   ├── engine.py
│   ├── database.py
│   └── agents/           # 多智能体模块
├── src/                  # Vue 前端源码
├── dist/                 # 前端构建产物
├── public/               # 静态资源
├── package.json
├── vite.config.js
└── .env                  # 环境变量配置
```

## 部署步骤

### 1. 克隆项目

```bash
cd D:\Projects\Axis_Mundi\demo\sky
```

### 2. 安装后端依赖

```bash
cd backend
conda create -n sky python=3.11
conda activate sky
pip install -r requirements.txt
```

### 3. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
VITE_AMAP_KEY=
VITE_AI_MODE=mock
VITE_AI_API_URL=
VITE_AI_API_KEY=
VITE_UAV_FEED_URL=/data/uav-feed.json
VITE_UAV_POLL_INTERVAL=2000
VITE_DECISION_API_URL=http://localhost:8000
```

### 4. 启动后端服务

```bash
cd backend
python main.py
```

后端启动成功输出：

```
[API] 天枢决策引擎启动
[API] 🚁 无人机模拟器已自动启动
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 5. 启动前端服务

新开一个终端窗口：

```bash
cd D:\Projects\Axis_Mundi\demo\sky
npm run dev
```

前端启动成功输出：

```
VITE v7.3.1  ready in xxx ms
➜  Local:   http://localhost:5173/
```

### 6. 访问应用

打开浏览器访问：**http://localhost:5173**

## 服务地址汇总

| 服务           | 地址                         |
| -------------- | ---------------------------- |
| 前端 (Vue)     | http://localhost:5173        |
| 后端 (FastAPI) | http://localhost:8000        |
| API 文档       | http://localhost:8000/docs   |
| 健康检查       | http://localhost:8000/health |

## 常见问题

**Q: 后端启动报 `ModuleNotFoundError`**

```bash
pip install fastapi uvicorn httpx python-dotenv pydantic sse-starlette
```

**Q: 前端无法连接后端 API**

检查 `.env` 中 `VITE_DECISION_API_URL=http://localhost:8000` 是否配置正确

**Q: 无人机数据不更新**

后端会自动启动 UAV 模拟器，每 2 秒更新一次数据

## 关闭服务

- 后端：`Ctrl+C`
- 前端：`Ctrl+C`
