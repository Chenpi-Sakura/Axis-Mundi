"""
RAG 知识库模块
文档分块、Embedding 生成、相似度检索、PDF 摄入
"""
import json
import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

import numpy as np
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

from config import (
    EMBEDDING_API_KEY,
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSIONS,
    EMBEDDING_API_URL,
    USE_EMBEDDING
)

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'db', 'regulations.db')


def get_embedding_client():
    """获取 OpenAI 兼容的 embedding 客户端"""
    if not HAS_OPENAI:
        raise RuntimeError("openai 包未安装，请运行: pip install openai")
    return OpenAI(
        api_key=EMBEDDING_API_KEY,
        base_url=EMBEDDING_API_URL
    )


def get_connection():
    """获取 SQLite 连接"""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = __import__('sqlite3').connect(DATABASE_PATH)
    conn.row_factory = __import__('sqlite3').Row
    return conn


def init_rag_tables():
    """初始化 RAG 相关表（chunks 和 cases）"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_type TEXT NOT NULL,
            source_id INTEGER NOT NULL,
            chunk_index INTEGER,
            chunk_text TEXT NOT NULL,
            embedding TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            scenario TEXT,
            final_decision TEXT,
            debate_process TEXT,
            top_scores TEXT,
            embedding TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chunks_source ON chunks(source_type, source_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chunks_embedding ON chunks(embedding)')

    conn.commit()
    conn.close()
    print("[RAG] chunks 和 cases 表初始化完成")


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """计算两个向量的余弦相似度"""
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def get_embedding(text: str, text_type: str = "document") -> Optional[np.ndarray]:
    """
    调用阿里百炼 text-embedding-v4 生成向量

    Args:
        text: 要向量化的文本
        text_type: 'document' | 'query'（检索场景区分效果更好）
    """
    if not USE_EMBEDDING:
        print("[RAG] Embedding 未配置，跳过向量化")
        return None

    try:
        client = get_embedding_client()
        resp = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=text,
            dimensions=EMBEDDING_DIMENSIONS
        )
        embedding = resp.data[0].embedding
        return np.array(embedding, dtype=np.float32)
    except Exception as e:
        print(f"[RAG] Embedding 调用失败: {e}")
        return None


def get_embeddings_batch(texts: List[str], text_type: str = "document") -> List[Optional[np.ndarray]]:
    """批量获取 embedding"""
    if not USE_EMBEDDING or not texts:
        return [None] * len(texts)

    try:
        client = get_embedding_client()
        resp = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=texts,
            dimensions=EMBEDDING_DIMENSIONS
        )
        embeddings = []
        for item in resp.data:
            embeddings.append(np.array(item.embedding, dtype=np.float32))
        return embeddings
    except Exception as e:
        print(f"[RAG] 批量Embedding失败: {e}")
        return [None] * len(texts)


def _embed_all(texts: List[str], batch: int = 10) -> List[Optional[np.ndarray]]:
    """对所有文本生成 embedding，按 batch 分批调用 API"""
    if not USE_EMBEDDING or not texts:
        return [None] * len(texts)

    all_embeddings: List[Optional[np.ndarray]] = []
    for i in range(0, len(texts), batch):
        chunk = texts[i:i + batch]
        all_embeddings.extend(get_embeddings_batch(chunk))
    return all_embeddings


def chunk_text(text: str, chunk_size: int = 512, overlap: int = 50) -> List[str]:
    """
    将长文本分块

    策略:
    1. 按双换行符拆分为段落
    2. 小段落合并到接近 chunk_size
    3. 长段落按句子分割
    4. 块之间保留 overlap 字符重叠
    """
    if not text or len(text.strip()) == 0:
        return []

    paragraphs = re.split(r'\n\s*\n', text)
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(para) <= chunk_size:
            if len(current_chunk) + len(para) + 1 <= chunk_size:
                current_chunk = (current_chunk + "\n" + para).strip()
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = para
        else:
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""

            sentences = re.split(r'(?<=[。！？；.!?;])\s+', para)
            temp_chunk = ""
            for sent in sentences:
                if len(temp_chunk) + len(sent) + 1 <= chunk_size:
                    temp_chunk = (temp_chunk + " " + sent).strip()
                else:
                    if temp_chunk:
                        chunks.append(temp_chunk)
                    temp_chunk = sent
            if temp_chunk:
                current_chunk = temp_chunk

    if current_chunk:
        chunks.append(current_chunk)

    return [c.strip() for c in chunks if c.strip()]


def store_chunks(
    source_type: str,
    source_id: int,
    chunks: List[str],
    embeddings: List[Optional[np.ndarray]]
):
    """将分块及向量存储到数据库"""
    conn = get_connection()
    cursor = conn.cursor()

    embedding_json = None
    for i, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
        if embedding is not None:
            embedding_json = json.dumps(embedding.tolist())
        else:
            embedding_json = None
        cursor.execute('''
            INSERT INTO chunks (source_type, source_id, chunk_index, chunk_text, embedding)
            VALUES (?, ?, ?, ?, ?)
        ''', (source_type, source_id, i, chunk_text, embedding_json))

    conn.commit()
    conn.close()


def clear_chunks_by_source(source_type: str, source_id: int):
    """清除指定文档的所有chunk（用于重新索引）"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'DELETE FROM chunks WHERE source_type = ? AND source_id = ?',
        (source_type, source_id)
    )
    conn.commit()
    conn.close()


def search_similar(
    query: str,
    top_k: int = 3,
    source_filter: Optional[str] = None,
    include_cases: bool = True
) -> List[Dict[str, Any]]:
    """
    语义检索：query 向量化后与所有 chunk（含可选案例）计算相似度，返回 top_k

    Args:
        query: 用户查询
        top_k: 返回结果数
        source_filter: 限定来源 ('regulation' | 'sop' | 'case')，None 查全部
        include_cases: 是否检索 cases 表（默认 True）

    Returns:
        [
            {
                "chunk_id": 1,
                "chunk_text": "...",
                "similarity": 0.92,
                "source_type": "regulation" | "sop" | "case",
                "source_id": 4,
                "chunk_index": 0,
                "source": { ... 原始文档信息 ... }
            },
            ...
        ]
    """
    query_embedding = get_embedding(query, text_type="query")
    if query_embedding is None:
        print("[RAG] query 向量化失败，返回空")
        return []

    results: List[Dict[str, Any]] = []

    conn = get_connection()
    cursor = conn.cursor()

    # 检索 chunks 表
    if source_filter != 'case':
        where_clause = "WHERE embedding IS NOT NULL"
        params: List[Any] = []
        if source_filter:
            where_clause += " AND source_type = ?"
            params.append(source_filter)
        cursor.execute(f'SELECT * FROM chunks {where_clause}', params)
        rows = cursor.fetchall()
        for row in rows:
            embedding = np.array(json.loads(row['embedding']), dtype=np.float32)
            similarity = cosine_similarity(query_embedding, embedding)
            results.append({
                'chunk_id': row['id'],
                'chunk_text': row['chunk_text'],
                'similarity': round(float(similarity), 4),
                'source_type': row['source_type'],
                'source_id': row['source_id'],
                'chunk_index': row['chunk_index']
            })

    # 检索 cases 表
    if include_cases and source_filter != 'regulation' and source_filter != 'sop':
        cursor.execute('SELECT id, title, scenario, embedding FROM cases WHERE embedding IS NOT NULL')
        case_rows = cursor.fetchall()
        for row in case_rows:
            embedding = np.array(json.loads(row['embedding']), dtype=np.float32)
            similarity = cosine_similarity(query_embedding, embedding)
            results.append({
                'chunk_id': row['id'],
                'chunk_text': row['scenario'],
                'similarity': round(float(similarity), 4),
                'source_type': 'case',
                'source_id': row['id'],
                'chunk_index': 0
            })

    conn.close()

    if not results:
        print("[RAG] 无可检索的内容")
        return []

    results.sort(key=lambda x: x['similarity'], reverse=True)
    top_results = results[:top_k]

    for r in top_results:
        r['source'] = get_source_info(r['source_type'], r['source_id'])

    return top_results


def get_source_info(source_type: str, source_id: int) -> Optional[Dict[str, Any]]:
    """根据 source_type 和 source_id 获取原始文档信息"""
    conn = get_connection()
    cursor = conn.cursor()

    if source_type == 'regulation':
        cursor.execute('SELECT * FROM regulations WHERE id = ?', (source_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                'type': 'regulation',
                'id': row['id'],
                'title': row['title'],
                'category': row['category'],
                'issuing_authority': row['issuing_authority'],
                'issue_date': row['issue_date'],
                'effective_date': row['effective_date'],
                'doc_number': row['doc_number']
            }
    elif source_type == 'sop':
        cursor.execute('SELECT * FROM sops WHERE id = ?', (source_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                'type': 'sop',
                'id': row['id'],
                'title': row['title'],
                'category': row['category'],
                'department': row['department'],
                'version': row['version']
            }
    elif source_type == 'case':
        cursor.execute('SELECT * FROM cases WHERE id = ?', (source_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                'type': 'case',
                'id': row['id'],
                'title': row['title'],
                'scenario': row['scenario'],
                'created_at': row['created_at']
            }

    conn.close()
    return None


def build_rag_context(query: str, top_k: int = 3) -> str:
    """
    为智能体构建 RAG 上下文字符串
    格式：[type]《title》(category)
      原文: chunk_text
    """
    results = search_similar(query, top_k=top_k)
    if not results:
        return ""

    parts = []
    for r in results:
        s = r['source']
        type_label = {'regulation': '法规', 'sop': 'SOP', 'case': '历史案例'}.get(s['type'], s['type'])
        parts.append(
            f"[{type_label}]《{s.get('title', '未知')}》"
            f"({s.get('category', s.get('department', ''))})\n"
            f"  原文: {r['chunk_text']}"
        )

    return "\n\n".join(parts)


def save_case(
    title: str,
    scenario: str,
    final_decision: str,
    debate_process: str = None,
    top_scores: str = None
) -> int:
    """决策完成后保存到案例库"""
    conn = get_connection()
    cursor = conn.cursor()

    case_embedding = get_embedding(scenario, text_type="document")
    embedding_json = json.dumps(case_embedding.tolist()) if case_embedding is not None else None

    cursor.execute('''
        INSERT INTO cases (title, scenario, final_decision, debate_process, top_scores, embedding)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (title, scenario, final_decision, debate_process, top_scores, embedding_json))

    case_id = cursor.lastrowid
    conn.commit()
    conn.close()

    print(f"[RAG] 案例已保存 ID={case_id}: {title}")
    return case_id


def reindex_all() -> Dict[str, int]:
    """
    重新索引所有法规和 SOP
    清除旧 chunk，重新分块 + 全量向量化 + 存储
    不删除 cases 表（案例由 save_case 维护，单独重建）
    """
    print("[RAG] 开始重新索引...")
    init_rag_tables()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM chunks')
    conn.commit()

    counts = {'regulations': 0, 'sops': 0}

    cursor.execute('SELECT * FROM regulations')
    regs = cursor.fetchall()

    cursor.execute('SELECT * FROM sops')
    sops = cursor.fetchall()
    conn.close()

    for reg in regs:
        text = reg['content'] or reg['summary'] or ""
        if text:
            chunks = chunk_text(text)
            if chunks:
                embeddings = _embed_all(chunks)
                store_chunks('regulation', reg['id'], chunks, embeddings)
                counts['regulations'] += 1
                print(f"[RAG] 索引法规: {reg['title']} ({len(chunks)} chunks)")

    for sop in sops:
        text = sop['content'] or sop['summary'] or ""
        if text:
            chunks = chunk_text(text)
            if chunks:
                embeddings = _embed_all(chunks)
                store_chunks('sop', sop['id'], chunks, embeddings)
                counts['sops'] += 1
                print(f"[RAG] 索引SOP: {sop['title']} ({len(chunks)} chunks)")

    counts['cases'] = reindex_cases()
    print(f"[RAG] 索引完成: {counts}")
    return counts


def reindex_cases() -> int:
    """
    重新索引所有案例（用 scenario 文本重新生成 embedding）
    用于模型升级或 API key 变更后刷新案例向量
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, scenario FROM cases')
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return 0

    scenarios = [row['scenario'] for row in rows]
    embeddings = _embed_all(scenarios)

    conn = get_connection()
    cursor = conn.cursor()
    updated = 0
    for row, emb in zip(rows, embeddings):
        if emb is not None:
            embedding_json = json.dumps(emb.tolist())
            cursor.execute(
                'UPDATE cases SET embedding = ? WHERE id = ?',
                (embedding_json, row['id'])
            )
            updated += 1
    conn.commit()
    conn.close()
    print(f"[RAG] 重新索引案例: {updated}/{len(rows)}")
    return updated


# ============== PDF 摄入 ==============

def _infer_category_from_filename(filename: str) -> str:
    """从文件名启发式推断法规分类"""
    if '条例' in filename:
        return '行政法规'
    if '规则' in filename or '规定' in filename:
        return '部门规章'
    if '办法' in filename:
        return '规范性文件'
    if '法' in filename and '条例' not in filename and '规则' not in filename:
        return '国家法律'
    return '行政法规'


def _extract_pdf_text(pdf_path: str) -> str:
    """
    提取 PDF 全文。优先级：pymupdf > pypdf。
    对图像型 PDF（两库都返回空），会输出明确警告。
    """
    parts: List[str] = []

    if HAS_PYMUPDF:
        try:
            doc = pymupdf.open(pdf_path)
            for i, page in enumerate(doc):
                try:
                    text = page.get_text() or ""
                except Exception as e:
                    print(f"[RAG] pymupdf 第 {i+1} 页解析失败: {e}")
                    text = ""
                if text.strip():
                    parts.append(text.strip())
            doc.close()
        except Exception as e:
            print(f"[RAG] pymupdf 打开失败: {e}")

    if not parts and HAS_PYPDF:
        try:
            reader = pypdf.PdfReader(pdf_path)
            for i, page in enumerate(reader.pages):
                try:
                    text = page.extract_text() or ""
                except Exception as e:
                    print(f"[RAG] pypdf 第 {i+1} 页解析失败: {e}")
                    text = ""
                if text.strip():
                    parts.append(text.strip())
        except Exception as e:
            print(f"[RAG] pypdf 打开失败: {e}")

    if not parts:
        print(f"[RAG] ⚠️ PDF 文本提取为空（可能为扫描图像 PDF，需 OCR）: {pdf_path}")

    return "\n\n".join(parts)


def ingest_pdf(pdf_path: str) -> Optional[int]:
    """
    把单个 PDF 摄入为一条 regulation 记录

    Returns:
        regulation_id (int) 成功；None 失败
    """
    from law_database import add_regulation

    pdf_file = Path(pdf_path)
    if not pdf_file.exists():
        print(f"[RAG] PDF 不存在: {pdf_path}")
        return None

    title = pdf_file.stem
    print(f"[RAG] 开始摄入 PDF: {title}")

    try:
        content = _extract_pdf_text(str(pdf_file))
    except Exception as e:
        print(f"[RAG] PDF 解析失败: {e}")
        return None

    if not content.strip():
        print(f"[RAG] PDF 文本为空: {title}")
        return None

    category = _infer_category_from_filename(title)
    summary = content[:200].replace('\n', ' ').strip()
    keywords = ','.join([w for w in [title, category, '无人机', 'UAV', '飞行管理'] if w])

    reg_id = add_regulation({
        'title': title,
        'category': category,
        'issuing_authority': None,
        'issue_date': None,
        'effective_date': None,
        'content': content,
        'summary': summary,
        'keywords': keywords,
        'doc_number': None
    })
    print(f"[RAG] PDF 摄入完成: {title} (id={reg_id}, {len(content)} 字符)")
    return reg_id


def ingest_pdfs_from_data_dir(data_dir: str = 'data', force: bool = False) -> Dict[str, List[str]]:
    """
    扫描 data_dir 下所有 PDF 和 MD 文档，按 title 去重摄入

    Args:
        data_dir: 数据目录（相对项目根或绝对路径）
        force: True 时清空 regulations 表后重新摄入

    Returns:
        {
            "ingested": ["title1", "title2", ...],
            "skipped": ["title3", ...]
        }
    """
    return _ingest_documents_impl(data_dir, force)


def _ingest_documents_impl(data_dir: str, force: bool) -> Dict[str, List[str]]:
    from law_database import get_connection as get_law_conn

    base = Path(__file__).parent.parent
    data_path = Path(data_dir)
    if not data_path.is_absolute():
        data_path = base / data_path

    if not data_path.exists():
        print(f"[RAG] 数据目录不存在: {data_path}")
        return {"ingested": [], "skipped": []}

    files = sorted(list(data_path.glob('*.pdf')) + list(data_path.glob('*.md')))
    if not files:
        print(f"[RAG] {data_path} 下未发现 PDF/MD 文件")
        return {"ingested": [], "skipped": []}

    pdf_count = sum(1 for f in files if f.suffix.lower() == '.pdf')
    md_count = sum(1 for f in files if f.suffix.lower() == '.md')
    print(f"[RAG] 扫描到 {len(files)} 份文件 (PDF: {pdf_count}, MD: {md_count})")

    if force:
        from law_database import get_connection as _gc
        conn = _gc()
        conn.execute('DELETE FROM regulations')
        conn.commit()
        conn.close()
        print("[RAG] force=True，已清空 regulations 表")

    conn = get_law_conn()
    cursor = conn.cursor()
    cursor.execute('SELECT title FROM regulations')
    existing_titles = {row['title'] for row in cursor.fetchall()}
    conn.close()

    ingested: List[str] = []
    skipped: List[str] = []

    for file_path in files:
        title = file_path.stem
        if not force and title in existing_titles:
            print(f"[RAG] 跳过（已存在）: {title}")
            skipped.append(title)
            continue
        reg_id = _ingest_one_file(str(file_path))
        if reg_id is not None:
            ingested.append(title)
            existing_titles.add(title)

    print(f"[RAG] 文档摄入完成: ingested={ingested}, skipped={skipped}")
    return {"ingested": ingested, "skipped": skipped}


def ingest_documents_from_data_dir(data_dir: str = 'data', force: bool = False) -> Dict[str, List[str]]:
    """ingest_pdfs_from_data_dir 的别名（现在同时支持 PDF 和 MD）"""
    return ingest_pdfs_from_data_dir(data_dir, force)


# ============== MD 摄入 ==============

def _extract_md_text(md_path: str) -> str:
    """读取 Markdown 文件全文（UTF-8）"""
    md_file = Path(md_path)
    try:
        text = md_file.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        text = md_file.read_text(encoding='gbk', errors='ignore')
    return text.strip()


def ingest_md(md_path: str) -> Optional[int]:
    """
    把单个 Markdown 文件摄入为一条 regulation 记录
    """
    return _ingest_one_file(md_path)


def _ingest_one_file(file_path: str) -> Optional[int]:
    """
    按扩展名分发到对应摄入器
    """
    suffix = Path(file_path).suffix.lower()
    if suffix == '.pdf':
        return ingest_pdf(file_path)
    if suffix == '.md':
        return _do_ingest_md(file_path)
    print(f"[RAG] 不支持的文件类型: {file_path}")
    return None


def _do_ingest_md(md_path: str) -> Optional[int]:
    from law_database import add_regulation

    md_file = Path(md_path)
    if not md_file.exists():
        print(f"[RAG] MD 不存在: {md_path}")
        return None

    title = md_file.stem
    print(f"[RAG] 开始摄入 MD: {title}")

    content = _extract_md_text(str(md_file))
    if not content:
        print(f"[RAG] MD 文本为空: {title}")
        return None

    # MD 默认归类为内部文档，关键词简单用标题和"内部文档"
    category = '内部文档'
    summary = content[:200].replace('\n', ' ').strip()
    keywords = ','.join([w for w in [title, category] if w])

    reg_id = add_regulation({
        'title': title,
        'category': category,
        'issuing_authority': None,
        'issue_date': None,
        'effective_date': None,
        'content': content,
        'summary': summary,
        'keywords': keywords,
        'doc_number': None
    })
    print(f"[RAG] MD 摄入完成: {title} (id={reg_id}, {len(content)} 字符)")
    return reg_id


if __name__ == "__main__":
    init_rag_tables()
    result = reindex_all()
    print(f"索引结果: {result}")