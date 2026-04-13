import sqlite3
conn = sqlite3.connect('decisions.db')
cursor = conn.execute('SELECT id, scenario, status, created_at FROM decisions ORDER BY created_at DESC LIMIT 5')
rows = cursor.fetchall()
print('决策记录:')
for row in rows:
    print(f'ID: {row[0][:15]}... Status: {row[2]} Time: {row[3]}')
count = conn.execute('SELECT COUNT(*) FROM decisions').fetchone()[0]
print(f'总记录数: {count}')
conn.close()
