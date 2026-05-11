import sqlite3

conn = sqlite3.connect("database.db")

cursor = conn.cursor()

# github column
try:
    cursor.execute(
        """
        ALTER TABLE projects
        ADD COLUMN github TEXT
        """
    )
    print("github column added")
except:
    print("github already exists")

# live column
try:
    cursor.execute(
        """
        ALTER TABLE projects
        ADD COLUMN live TEXT
        """
    )
    print("live column added")
except:
    print("live already exists")

# image column
try:
    cursor.execute(
        """
        ALTER TABLE projects
        ADD COLUMN image TEXT
        """
    )
    print("image column added")
except:
    print("image already exists")

conn.commit()

conn.close()

print("Database updated successfully 🚀")