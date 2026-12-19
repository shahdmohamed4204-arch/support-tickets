import sqlite3

conn = sqlite3.connect("tx_playground.db")

conn.execute("DROP TABLE IF EXISTS ticket_history")
conn.execute("DROP TABLE IF EXISTS tickets")
conn.execute("""
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open'
)
""")
conn.execute("""
CREATE TABLE ticket_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL,
    action TEXT NOT NULL
)
""")
conn.execute("INSERT INTO tickets (title) VALUES (?)", ("Charged twice",))
conn.commit()


def close_ticket(ticket_id, fail=False):
    try:
        with conn:
            conn.execute(
                "UPDATE tickets SET status = 'closed' WHERE id = ?", (ticket_id,)
            )
            if fail:
                raise RuntimeError("something went wrong")
            conn.execute(
                "INSERT INTO ticket_history (ticket_id, action) VALUES (?, ?)",
                (ticket_id, "closed"),
            )
    except RuntimeError as e:
        print("Failed:", e)


def show(label):
    tickets = conn.execute("SELECT id, status FROM tickets").fetchall()
    history = conn.execute("SELECT ticket_id, action FROM ticket_history").fetchall()
    print(label, tickets, history)


show("Before:")
close_ticket(1, fail=True)
show("After failed attempt:")
close_ticket(1)
show("After successful attempt:")

conn.close()