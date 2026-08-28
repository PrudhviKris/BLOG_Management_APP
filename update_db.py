import sqlite3

connection = sqlite3.connect("blog.db")
cursor = connection.cursor()

columns = cursor.execute(
    "PRAGMA table_info(posts)"
).fetchall()

column_names = [column[1] for column in columns]

if "image" not in column_names:
    cursor.execute(
        "ALTER TABLE posts ADD COLUMN image VARCHAR(500)"
    )
    print("image column added successfully")
else:
    print("image column already exists")

connection.commit()
connection.close()