import sqlite3

conn = sqlite3.connect("blog.db")
cursor = conn.cursor()

try:
    cursor.execute("PRAGMA foreign_keys=OFF")

    cursor.execute("""
        CREATE TABLE users_new (
            id INTEGER PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            email VARCHAR(100) NOT NULL UNIQUE,
            password VARCHAR(255),
            auth_provider VARCHAR(50) NOT NULL DEFAULT 'local',
            auth_provider_id VARCHAR(255) UNIQUE
        )
    """)

    cursor.execute("""
        INSERT INTO users_new (
            id,
            username,
            email,
            password,
            auth_provider,
            auth_provider_id
        )
        SELECT
            id,
            username,
            email,
            password,
            auth_provider,
            auth_provider_id
        FROM users
    """)

    cursor.execute("DROP TABLE users")

    cursor.execute("""
        ALTER TABLE users_new RENAME TO users
    """)

    conn.commit()

    print("Users table migration completed successfully.")

except Exception as e:
    conn.rollback()
    print("Migration failed:", e)

finally:
    cursor.execute("PRAGMA foreign_keys=ON")
    conn.close()