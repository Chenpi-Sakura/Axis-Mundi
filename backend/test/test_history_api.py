import requests
import json

# 测试历史记录API
response = requests.get('http://localhost:8000/api/decision/history')
print(f'状态码: {response.status_code}')
print(f'响应: {response.text}')

# 检查所有路由
response2 = requests.get('http://localhost:8000/docs')
print(f'\n/docs 状态码: {response2.status_code}')
