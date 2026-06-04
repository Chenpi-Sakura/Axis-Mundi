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

# LLM 单次输出最大 token 数（Anthropic 兼容 API 必填参数）
# 默认 8192，适合长方案/详细推理；可通过 MAX_OUTPUT_TOKENS 环境变量覆盖
MAX_OUTPUT_TOKENS = int(os.getenv('MAX_OUTPUT_TOKENS', '8192'))

# 是否使用真实 AI（当 URL 配置时启用）
USE_REAL_AI = bool(REAL_AI_URL and REAL_AI_KEY)

# 数据库路径
DB_PATH = Path(__file__).parent / 'db' / 'decisions.db'

# 阿里百炼 Embedding 配置 (text-embedding-v4, 1024维)
EMBEDDING_API_KEY = os.getenv('DASHSCOPE_API_KEY', os.getenv('EMBEDDING_API_KEY', ''))
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'text-embedding-v4')
EMBEDDING_DIMENSIONS = int(os.getenv('EMBEDDING_DIMENSIONS', '1024'))
EMBEDDING_API_URL = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
USE_EMBEDDING = bool(EMBEDDING_API_KEY)

# 默认权重配置
DEFAULT_WEIGHTS = {
    'efficiency': 0.30,
    'safety': 0.35,
    'cost': 0.20,
    'compliance': 0.15
}

# 详细日志输出
print("=" * 60)
print("[Config] 天枢决策引擎配置加载")
print("=" * 60)
print(f"[Config] USE_REAL_AI: {USE_REAL_AI}")
print(f"[Config] AI_URL: {REAL_AI_URL[:50] + '...' if REAL_AI_URL and len(REAL_AI_URL) > 50 else REAL_AI_URL if REAL_AI_URL else 'Not configured'}")
print(f"[Config] API_KEY: {'已配置 (' + REAL_AI_KEY[:10] + '...)' if REAL_AI_KEY else '未配置'}")
print(f"[Config] MODEL: {MODEL_NAME}")
print(f"[Config] MAX_OUTPUT_TOKENS: {MAX_OUTPUT_TOKENS}")
print(f"[Config] DB_PATH: {DB_PATH}")
print(f"[Config] EMBEDDING: model={EMBEDDING_MODEL}, dims={EMBEDDING_DIMENSIONS}, API={'已配置' if USE_EMBEDDING else '未配置'}")
print("=" * 60)
