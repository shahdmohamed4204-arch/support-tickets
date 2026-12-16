import sqlite3

conn = sqlite3.connect("playground.db")
cur = conn.cursor()
cur.execute("DROP TABLE IF EXISTS tickets")

cur.execute("""
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    priority TEXT NOT NULL,
    category TEXT NOT NULL
)
""")

tickets = [
    ("Charged twice", "high", "billing"),
    ("App crashes on login", "high", "technical"),
    ("How do I change my plan?", "medium", "general"),
    ("Invoice missing", "medium", "billing"),
]
cur.executemany(
    "INSERT INTO tickets (title, priority, category) VALUES (?, ?, ?)",
    tickets,
)
conn.commit()

for row in cur.execute("SELECT * FROM tickets WHERE priority = ? ORDER BY id DESC",("high",)):
    print(row)

cur.execute("UPDATE tickets SET status = ? WHERE id = ?", ("closed", 2))
conn.commit()

for row in cur.execute("SELECT * FROM tickets WHERE id = ?", (2,)):
    print(row)
    
for row in cur.execute(
    "SELECT category, COUNT(*) FROM tickets GROUP BY category ORDER BY category"
):
    print(row)

conn.close()