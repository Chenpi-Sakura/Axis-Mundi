"""
数据库模块 - SQLite 轻量化持久化
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from config import DB_PATH

def get_connection():
    """获取数据库连接"""
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_database():
    """初始化数据库，创建表"""
    with get_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS decisions (
                id TEXT PRIMARY KEY,
                scenario TEXT NOT NULL,
                context_data TEXT,
                status TEXT DEFAULT 'pending',
                initial_plans TEXT,
                revised_plans TEXT,
                top_plans TEXT,
                full_ranking TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
    print(f"[Database] Initialized at {DB_PATH}")

def create_decision(decision_id: str, scenario: str, context_data: str) -> bool:
    """创建新决策记录"""
    try:
        with get_connection() as conn:
            conn.execute(
                '''INSERT INTO decisions (id, scenario, context_data, status) 
                   VALUES (?, ?, ?, ?)''',
                (decision_id, scenario, context_data, 'running')
            )
            conn.commit()
        return True
    except Exception as e:
        print(f"[Database] Error creating decision: {e}")
        return False

def update_decision(decision_id: str, **kwargs) -> bool:
    """更新决策记录"""
    allowed_fields = ['status', 'initial_plans', 'revised_plans', 'top_plans', 
                      'full_ranking', 'error_message']
    
    updates = []
    values = []
    for key, value in kwargs.items():
        if key in allowed_fields and value is not None:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            updates.append(f"{key} = ?")
            values.append(value)
    
    if not updates:
        return False
    
    values.append(decision_id)
    
    with get_connection() as conn:
        conn.execute(
            f'''UPDATE decisions 
                SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?''',
            values
        )
        conn.commit()
    return True

def get_decision(decision_id: str) -> Optional[Dict[str, Any]]:
    """获取决策记录"""
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            'SELECT * FROM decisions WHERE id = ?', (decision_id,)
        )
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None

def get_decision_history(limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
    """获取决策历史"""
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            '''SELECT id, scenario, status, created_at 
               FROM decisions 
               ORDER BY created_at DESC 
               LIMIT ? OFFSET ?''',
            (limit, offset)
        )
        return [dict(row) for row in cursor.fetchall()]

def delete_decision(decision_id: str) -> bool:
    """删除决策记录"""
    with get_connection() as conn:
        conn.execute('DELETE FROM decisions WHERE id = ?', (decision_id,))
        conn.commit()
    return True

# 初始化数据库
init_database()
