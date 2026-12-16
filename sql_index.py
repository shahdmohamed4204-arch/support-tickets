import random
import sqlite3
import time

conn = sqlite3.connect("index_playground.db")
cur = conn.cursor()

cur.execute("DROP TABLE IF EXISTS tickets")
cur.execute("""
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    priority TEXT NOT NULL,
    user_id INTEGER NOT NULL
)
""")

statuses = ["open", "in_progress", "closed"]
priorities = ["low", "medium", "high"]
rows = [
    (f"Ticket {i}", random.choice(statuses), random.choice(priorities),
     random.randint(1, 10000))
    for i in range(100_000)
]
cur.executemany(
    "INSERT INTO tickets (title, status, priority, user_id) VALUES (?, ?, ?, ?)",
    rows,
)
conn.commit()

cur.execute("CREATE INDEX idx_tickets_user_id ON tickets (user_id)")

print("Query plan:")
for row in cur.execute("EXPLAIN QUERY PLAN SELECT * FROM tickets WHERE user_id = ?", (4242,)):
    print(row)

start = time.perf_counter()
for _ in range(100):
    cur.execute("SELECT * FROM tickets WHERE user_id = ?", (random.randint(1, 10000),)).fetchall()
print(f"100 queries took {time.perf_counter() - start:.3f}s")

def time_status_queries(label):
    start = time.perf_counter()
    for _ in range(10):
        cur.execute("SELECT * FROM tickets WHERE status = ?", ("open",)).fetchall()
    print(f"{label}: 10 queries took {time.perf_counter() - start:.3f}s")

print()
time_status_queries("Without index on status")

cur.execute("CREATE INDEX idx_tickets_status ON tickets (status)")

for row in cur.execute("EXPLAIN QUERY PLAN SELECT * FROM tickets WHERE status = ?", ("open",)):
    print(row)
time_status_queries("With index on status")

conn.close()