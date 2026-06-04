"""
RAG 知识库 API 冒烟测试

测试流程：
1. 触发 PDF 摄入
2. 触发 RAG 重新索引
3. 查询 RAG 状态
4. 语义检索
"""
import requests
import time
import sys

BASE = 'http://localhost:8000'

def check(name, ok, detail=''):
    status = '[OK]' if ok else '[FAIL]'
    print(f'{status} {name}: {detail}')
    if not ok:
        sys.exit(1)


def main():
    print('=' * 60)
    print('RAG 知识库 API 冒烟测试')
    print('=' * 60)

    # 1. 触发 PDF 摄入（force=true 清空后重摄入）
    print('\n[1] 触发 PDF 摄入（force=true 清空重摄入）...')
    r = requests.post(f'{BASE}/api/rag/ingest?force=true', timeout=120)
    check('ingest 状态码 200', r.status_code == 200, f'status={r.status_code}')
    data = r.json()
    print(f'   摄入: {data["ingested"]}')
    print(f'   跳过: {data["skipped"]}')
    check('至少摄入 1 份可解析 PDF（图像型 PDF 合法跳过）',
          len(data['ingested']) >= 1,
          f'ingested={len(data["ingested"])}, skipped={len(data["skipped"])}')

    # 2. 触发 RAG 重新索引
    print('\n[2] 触发 RAG 重新索引...')
    r = requests.post(f'{BASE}/api/rag/reindex', timeout=120)
    check('reindex 状态码 200', r.status_code == 200, f'status={r.status_code}')
    counts = r.json()['counts']
    print(f'   索引结果: {counts}')
    check('regulations > 0', counts['regulations'] > 0, f'count={counts["regulations"]}')

    # 3. 查询 RAG 状态
    print('\n[3] 查询 RAG 状态...')
    r = requests.get(f'{BASE}/api/rag/status', timeout=10)
    check('status 状态码 200', r.status_code == 200, f'status={r.status_code}')
    status = r.json()
    print(f'   状态: {status}')
    check('embedding 已启用', status['embedding_enabled'], f'embedding_enabled={status["embedding_enabled"]}')
    check('chunks > 0', status['chunks'] > 0, f'chunks={status["chunks"]}')
    check('regulations >= 1', status['regulations'] >= 1, f'regulations={status["regulations"]}')

    # 4. 语义检索 - 通用查询
    print('\n[4] 语义检索: "无人机飞行高度"...')
    r = requests.get(f'{BASE}/api/rag/search', params={
        'query': '无人机飞行高度',
        'top_k': 3
    }, timeout=30)
    check('search 状态码 200', r.status_code == 200, f'status={r.status_code}')
    data = r.json()
    print(f'   返回 {data["total"]} 条结果')
    check('至少 1 条结果', data['total'] >= 1, f'total={data["total"]}')
    for i, item in enumerate(data['items'][:3]):
        source = item.get('source', {})
        print(f'   {i+1}. [{item["source_type"]}] 《{source.get("title", "?")}》 sim={item["similarity"]}')

    # 5. 语义检索 - 限定来源
    print('\n[5] 语义检索: "禁飞区" + 仅法规...')
    r = requests.get(f'{BASE}/api/rag/search', params={
        'query': '禁飞区',
        'top_k': 3,
        'source_type': 'regulation'
    }, timeout=30)
    check('source_filter 检索 200', r.status_code == 200)
    data = r.json()
    print(f'   返回 {data["total"]} 条结果')
    if data['items']:
        first = data['items'][0]
        check('来源类型为 regulation',
              first['source_type'] == 'regulation',
              f'source_type={first["source_type"]}')

    # 6. 语义检索 - 空查询应 400
    print('\n[6] 空查询应返回 400...')
    r = requests.get(f'{BASE}/api/rag/search', params={'query': ''}, timeout=10)
    check('空查询返回 400', r.status_code == 400, f'status={r.status_code}')

    print('\n' + '=' * 60)
    print('[OK] 全部测试通过')
    print('=' * 60)


if __name__ == '__main__':
    main()
