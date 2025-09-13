import sqlite3

# Connect / Create users.db
conn = sqlite3.connect("users.db")
c = conn.cursor()

# Drop old table (⚠️ this will delete old data)
c.execute("DROP TABLE IF EXISTS users")

# Create table with role column
c.execute("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    vehicle_number TEXT NOT NULL,
    phone TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user'
)
""")

# Insert 20 demo users
users = [
    ("Taha", "KA01AB1234", "9876543210", "user"),
    ("Rajen", "TN22XY5678", "9123456789", "user"),
    ("Ajay", "DL01AB4321", "9985274561", "user"),
    ("Vicky", "MH12CD7890", "9765123489", "user"),
    ("Sneha", "KL07EF3456", "9812763450", "user"),
    ("Ravi", "AP09GH6789", "9845098765", "user"),
    ("Meera", "GJ18IJ2345", "9821345678", "user"),
    ("Zyan", "PY27KL9053", "9120356210", "user"),
    ("Sen", "UP32LM4321", "9831122334", "user"),
    ("Rio", "WB24NO8765", "9900345621", "user"),
    ("Arjun", "HR26PQ1234", "9712233445", "user"),
    ("Kiran", "RJ14RS6789", "9955123487", "user"),
    ("Neha", "CH01TU2345", "9820045612", "user"),
    ("Sameer", "PB10VW9876", "9876087654", "user"),
    ("Anjali", "OD05XY6543", "9745678901", "user"),
    ("Karthik", "BR06ZA1234", "9854321098", "user"),
    ("Priya", "JK02BC4567", "9623487590", "user"),
    ("Ramesh", "AS01DE7654", "9988776655", "user"),
    ("Pooja", "TS08FG4321", "9001234567", "user"),
    ("Manoj", "UK07HI8765", "9786543210", "user"),
]

c.executemany("INSERT INTO users (username, vehicle_number, phone, role) VALUES (?, ?, ?, ?)", users)

# Add admin account
admin = ("admin", "ADMIN1234", "0000000000", "admin")
c.execute("INSERT INTO users (username, vehicle_number, phone, role) VALUES (?, ?, ?, ?)", admin)

conn.commit()
conn.close()
print("✅ Database recreated with 20 users + 1 admin")
