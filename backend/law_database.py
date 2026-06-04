"""
法律法规数据库操作模块
支持 SQLite 数据库存储和查询
"""
import sqlite3
import os
from typing import List, Optional, Dict, Any
from datetime import datetime

from rag_knowledge import init_rag_tables

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'db', 'regulations.db')

def get_connection():
    """获取数据库连接"""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """初始化数据库表"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS regulations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            issuing_authority TEXT,
            issue_date TEXT,
            effective_date TEXT,
            content TEXT,
            summary TEXT,
            keywords TEXT,
            doc_number TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            department TEXT,
            version TEXT,
            content TEXT,
            summary TEXT,
            keywords TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_regulations_title ON regulations(title)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_regulations_keywords ON regulations(keywords)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_sops_title ON sops(title)
    ''')

    conn.commit()
    conn.close()
    print("[Database] 法律法规数据库初始化完成")

    init_rag_tables()

def add_regulation(data: Dict[str, Any]) -> int:
    """添加法规"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO regulations (title, category, issuing_authority, issue_date, effective_date, content, summary, keywords, doc_number)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data.get('title'),
        data.get('category'),
        data.get('issuing_authority'),
        data.get('issue_date'),
        data.get('effective_date'),
        data.get('content'),
        data.get('summary'),
        data.get('keywords'),
        data.get('doc_number')
    ))
    conn.commit()
    regulation_id = cursor.lastrowid
    conn.close()
    return regulation_id

def add_sop(data: Dict[str, Any]) -> int:
    """添加SOP"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO sops (title, category, department, version, content, summary, keywords)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        data.get('title'),
        data.get('category'),
        data.get('department'),
        data.get('version'),
        data.get('content'),
        data.get('summary'),
        data.get('keywords')
    ))
    conn.commit()
    sop_id = cursor.lastrowid
    conn.close()
    return sop_id

def search_regulations(
    keyword: Optional[str] = None,
    category: Optional[str] = None,
    fuzzy: bool = False,
    limit: int = 20,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """搜索法规"""
    conn = get_connection()
    cursor = conn.cursor()

    conditions = []
    params = []

    if keyword:
        if fuzzy:
            conditions.append("(title LIKE ? OR keywords LIKE ? OR content LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
        else:
            conditions.append("(title LIKE ? OR keywords LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])

    if category:
        conditions.append("category = ?")
        params.append(category)

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    cursor.execute(f'''
        SELECT id, title, category, issuing_authority, issue_date, effective_date, summary, keywords, doc_number, created_at
        FROM regulations
        WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [limit, offset])

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]

def search_sops(
    keyword: Optional[str] = None,
    category: Optional[str] = None,
    department: Optional[str] = None,
    fuzzy: bool = False,
    limit: int = 20,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """搜索SOP"""
    conn = get_connection()
    cursor = conn.cursor()

    conditions = []
    params = []

    if keyword:
        if fuzzy:
            conditions.append("(title LIKE ? OR keywords LIKE ? OR content LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
        else:
            conditions.append("(title LIKE ? OR keywords LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])

    if category:
        conditions.append("category = ?")
        params.append(category)

    if department:
        conditions.append("department = ?")
        params.append(department)

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    cursor.execute(f'''
        SELECT id, title, category, department, version, summary, keywords, created_at, updated_at
        FROM sops
        WHERE {where_clause}
        ORDER BY updated_at DESC
        LIMIT ? OFFSET ?
    ''', params + [limit, offset])

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]

def get_regulation_by_id(reg_id: int) -> Optional[Dict[str, Any]]:
    """根据ID获取法规详情"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM regulations WHERE id = ?", (reg_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_sop_by_id(sop_id: int) -> Optional[Dict[str, Any]]:
    """根据ID获取SOP详情"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sops WHERE id = ?", (sop_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_regulation_categories() -> List[str]:
    """获取所有法规分类"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM regulations WHERE category IS NOT NULL")
    rows = cursor.fetchall()
    conn.close()
    return [row['category'] for row in rows]

def get_sop_categories() -> List[str]:
    """获取所有SOP分类"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM sops WHERE category IS NOT NULL")
    rows = cursor.fetchall()
    conn.close()
    return [row['category'] for row in rows]

def get_departments() -> List[str]:
    """获取所有部门"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT department FROM sops WHERE department IS NOT NULL")
    rows = cursor.fetchall()
    conn.close()
    return [row['department'] for row in rows]

def count_regulations(keyword: Optional[str] = None, category: Optional[str] = None, fuzzy: bool = False) -> int:
    """统计法规数量"""
    conn = get_connection()
    cursor = conn.cursor()

    conditions = []
    params = []

    if keyword:
        if fuzzy:
            conditions.append("(title LIKE ? OR keywords LIKE ? OR content LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
        else:
            conditions.append("(title LIKE ? OR keywords LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])

    if category:
        conditions.append("category = ?")
        params.append(category)

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    cursor.execute(f"SELECT COUNT(*) FROM regulations WHERE {where_clause}", params)
    count = cursor.fetchone()[0]
    conn.close()
    return count

def count_sops(keyword: Optional[str] = None, category: Optional[str] = None, department: Optional[str] = None, fuzzy: bool = False) -> int:
    """统计SOP数量"""
    conn = get_connection()
    cursor = conn.cursor()

    conditions = []
    params = []

    if keyword:
        if fuzzy:
            conditions.append("(title LIKE ? OR keywords LIKE ? OR content LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
        else:
            conditions.append("(title LIKE ? OR keywords LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])

    if category:
        conditions.append("category = ?")
        params.append(category)

    if department:
        conditions.append("department = ?")
        params.append(department)

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    cursor.execute(f"SELECT COUNT(*) FROM sops WHERE {where_clause}", params)
    count = cursor.fetchone()[0]
    conn.close()
    return count

if __name__ == "__main__":
    init_database()
