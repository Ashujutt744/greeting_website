import sqlite3

conn = sqlite3.connect("database.db")

try:
    conn.execute("ALTER TABLE messages ADD COLUMN seen INTEGER DEFAULT 0")
    print("COLUMN ADDED SUCCESSFULLY")

except Exception as e:
    print("ERROR:", e)

conn.commit()
conn.close()