import sqlite3

conn = sqlite3.connect("blog.db")
cursor = conn.cursor()

columns = [
    ("status", "VARCHAR(20) NOT NULL DEFAULT 'published'"),
    ("scheduled_at", "DATETIME"),
    ("published_at", "DATETIME")
]

for column_name, column_definition in columns:
    try:
        cursor.execute(
            f"""
            ALTER TABLE posts
            ADD COLUMN {column_name} {column_definition}
            """
        )
        print(f"Added column: {column_name}")

    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print(f"Column already exists: {column_name}")
        else:
            raise

conn.commit()

cursor.execute("PRAGMA table_info(posts)")
print("\nPosts table columns:")

for row in cursor.fetchall():
    print(row)

conn.close()

print("\nMigration completed successfully.")