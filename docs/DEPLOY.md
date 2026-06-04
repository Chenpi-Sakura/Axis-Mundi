# 部署文档

## 环境要求

| 组件    | 版本要求 |
| ------- | -------- |
| Python  | 3.11+    |
| Node.js | 18+      |
| npm     | 9+       |
| Conda   | 4.x+     |

## 快速部署（Windows）

拉取项目前需配置[个人令牌](https://gitcode.com/setting/token-classic)

```
git clone https://gitcode.com/yangbuzai/sky.git
```

### 只需执行一次：创建 Conda 环境

```bash
conda create -n sky python=3.11
```

### 之后每次启动：运行 start.bat

```bash
D:\Projects\Axis_Mundi\demo\sky\start.bat
```

`start.bat` 会自动完成以下步骤：

1. 激活 Conda 环境 `Sky`
2. 安装前端与后端依赖
3. 启动 FastAPI 后端（端口 8000）
4. 启动前端开发服务器（端口 5173）
5. 打开浏览器访问 http://localhost:5173

## 服务地址

| 服务     | 地址                         |
| -------- | ---------------------------- |
| 前端     | http://localhost:5173        |
| 后端 API | http://localhost:8000        |
| API 文档 | http://localhost:8000/docs   |
| 健康检查 | http://localhost:8000/health |

## 关闭服务

关闭 `start.bat` 打开的两个命令行窗口即可：

- `Sky Backend` — 后端服务
- `Sky Frontend` — 前端服务

## 环境变量配置（可选）

如需配置高德地图或真实 AI 接口，在项目根目录创建 `.env` 文件：

```env
VITE_AMAP_KEY=           # 高德地图 Web API Key
VITE_AI_MODE=mock        # mock=模拟模式，real=真实接口
VITE_AI_API_URL=         # 真实 AI 接口地址
VITE_AI_API_KEY=         # AI 接口密钥
VITE_DECISION_API_URL=http://localhost:8000
```

不配置也可正常运行（使用 mock 模式和本地模拟数据）。

## 常见问题

**Q: start.bat 报错 "Failed to activate Sky environment"**

Conda 环境 `Sky` 不存在，先创建：

```bash
conda create -n Sky python=3.11
conda activate Sky
```

**Q: 后端启动报错 `ModuleNotFoundError`**

在 backend 目录手动安装依赖：

```bash
cd backend
pip install -r requirements.txt
```

然后重新运行 `start.bat`。

**Q: 无人机数据不更新**

后端已内置 UAV 模拟器，开机自动运行，每 2 秒更新一次数据，无需手动操作。
