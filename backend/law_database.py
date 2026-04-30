"""
法律法规数据库操作模块
支持 SQLite 数据库存储和查询
"""
import sqlite3
import os
from typing import List, Optional, Dict, Any
from datetime import datetime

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

def init_sample_data():
    """初始化示例数据"""
    sample_regulations = [
        {
            'title': '中华人民共和国反电信网络诈骗法',
            'category': '国家法律',
            'issuing_authority': '全国人大常委会',
            'issue_date': '2022-09-02',
            'effective_date': '2022-12-01',
            'summary': '为了预防、遏制和打击电信网络诈骗活动，加强反电信网络诈骗工作，保护公民合法权益，制定本法。',
            'keywords': '电信诈骗,网络诈骗,反诈,诈骗防治',
            'content': '全文共50条，涵盖电信治理、金融治理、互联网治理等方面。'
        },
        {
            'title': '网络安全法',
            'category': '国家法律',
            'issuing_authority': '全国人大常委会',
            'issue_date': '2016-11-07',
            'effective_date': '2017-06-01',
            'summary': '为了保障网络安全，维护网络空间主权、国家安全和社会公共利益，制定本法。',
            'keywords': '网络安全,网络空间,信息安全',
            'content': '全文共70条，涵盖网络运行安全、网络信息安全等方面。'
        },
        {
            'title': '数据安全法',
            'category': '国家法律',
            'issuing_authority': '全国人大常委会',
            'issue_date': '2021-06-10',
            'effective_date': '2021-09-01',
            'summary': '为了规范数据处理活动，保障数据安全，促进数据开发利用，制定本法。',
            'keywords': '数据安全,数据保护,数据治理',
            'content': '全文共55条，涵盖数据安全与发展、数据安全保护等方面。'
        },
        {
            'title': '民用无人机管理条例',
            'category': '行政法规',
            'issuing_authority': '国务院',
            'issue_date': '2023-05-31',
            'effective_date': '2024-01-01',
            'summary': '为了规范民用无人机飞行活动，保障航空安全和社会安全，制定本条例。',
            'keywords': '无人机,UAV,航空管理,飞行安全',
            'content': '全文共60条，涵盖无人机实名登记、飞行空域管理、运营许可等方面。'
        },
        {
            'title': '个人信息保护法',
            'category': '国家法律',
            'issuing_authority': '全国人大常委会',
            'issue_date': '2021-08-20',
            'effective_date': '2021-11-01',
            'summary': '为了保护个人信息权益，规范个人信息处理活动，促进个人信息合理利用，制定本法。',
            'keywords': '个人信息,隐私保护,数据保护',
            'content': '全文共74条，涵盖个人信息处理规则、个人信息跨境提供等方面。'
        }
    ]

    sample_sops = [
        {
            'title': '无人机飞行前检查流程',
            'category': '飞行安全',
            'department': '飞行运营部',
            'version': 'V2.1',
            'summary': '标准化的无人机飞行前检查流程，确保飞行安全。',
            'keywords': '无人机,飞行前,检查,安全',
            'content': '1. 外观检查 2. 电池检查 3. 螺旋桨检查 4. 遥控器检查 5. GPS信号检查 6. 返航设置检查'
        },
        {
            'title': '应急处置操作规程',
            'category': '应急响应',
            'department': '安全监察部',
            'version': 'V1.5',
            'summary': '无人机运行中发生紧急情况的标准处置流程。',
            'keywords': '应急,紧急情况,处置,预案',
            'content': '1. 紧急情况识别 2. 立即返航 3. 紧急降落 4. 地面协调 5. 事故报告'
        },
        {
            'title': '低空禁飞区申请流程',
            'category': '空域管理',
            'department': '空域协调部',
            'version': 'V1.0',
            'summary': '申请临时低空禁飞区的标准流程。',
            'keywords': '禁飞区,空域,申请,审批',
            'content': '1. 空域需求分析 2. 申请材料准备 3. 主管部门申报 4. 审批流程跟踪 5. 航行通告发布'
        }
    ]

    for reg in sample_regulations:
        add_regulation(reg)

    for sop in sample_sops:
        add_sop(sop)

    print(f"[Database] 已添加 {len(sample_regulations)} 条法规和 {len(sample_sops)} 条SOP")

if __name__ == "__main__":
    init_database()
    init_sample_data()
