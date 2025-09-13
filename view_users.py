import sqlite3

# Connect to users.db
conn = sqlite3.connect("users.db")
c = conn.cursor()

# Fetch all records
c.execute("SELECT * FROM users")
rows = c.fetchall()

# Print them nicely
print("📋 Users in database:\n")
for row in rows:
    print(f"ID: {row[0]}, Username: {row[1]}, Vehicle: {row[2]}, Phone: {row[3]}")

conn.close()
