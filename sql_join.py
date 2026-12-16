import sqlite3

conn = sqlite3.connect("join_playground.db")
cur = conn.cursor()

cur.execute("DROP TABLE IF EXISTS tickets")
cur.execute("DROP TABLE IF EXISTS users")

cur.execute("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
)
""")

cur.execute("""
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    priority TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id)
)
""")

cur.executemany(
    "INSERT INTO users (name) VALUES (?)",
    [("Sara",), ("Omar",), ("Mona",)],
)
cur.executemany(
    "INSERT INTO tickets (title, priority, user_id) VALUES (?, ?, ?)",
    [
        ("Charged twice", "high", 1),
        ("App crashes on login", "high", 2),
        ("How do I change my plan?", "medium", 1),
        ("Invoice missing", "medium", 2),
    ],
)
conn.commit()

for row in cur.execute("""
    SELECT users.name
    FROM users
    LEFT JOIN tickets ON tickets.user_id = users.id
    WHERE tickets.id IS NULL
"""):
    print(row)

conn.close()
