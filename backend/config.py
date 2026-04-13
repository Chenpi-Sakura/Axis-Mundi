"""
配置管理模块
从项目根目录的 .env 文件读取配置
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载项目根目录的 .env 文件
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path)
else:
    # 尝试当前目录
    load_dotenv()

# MiniMax API 配置（复用前端环境变量）
REAL_AI_URL = os.getenv('VITE_AI_API_URL', '')
REAL_AI_KEY = os.getenv('VITE_AI_API_KEY', '')
MODEL_NAME = os.getenv('VITE_AI_MODEL', 'MiniMax-M2.5')

# 是否使用真实 AI（当 URL 配置时启用）
USE_REAL_AI = bool(REAL_AI_URL and REAL_AI_KEY)

# 数据库路径
DB_PATH = Path(__file__).parent / 'decisions.db'

# 默认权重配置
DEFAULT_WEIGHTS = {
    'efficiency': 0.30,
    'safety': 0.35,
    'cost': 0.20,
    'compliance': 0.15
}

print(f"[Config] USE_REAL_AI: {USE_REAL_AI}")
print(f"[Config] AI_URL: {REAL_AI_URL[:20] if REAL_AI_URL else 'Not configured'}...")
