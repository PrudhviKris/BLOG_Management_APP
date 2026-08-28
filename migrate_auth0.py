import sqlite3


DATABASE_NAME = "blog.db"


def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")

    columns = cursor.fetchall()

    return any(
        column[1] == column_name
        for column in columns
    )


def migrate_database():

    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    print("Checking database...")

    if not column_exists(
        cursor,
        "users",
        "auth_provider"
    ):

        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN auth_provider
            VARCHAR(50)
            NOT NULL
            DEFAULT 'local'
        """)

        print("Added auth_provider column.")

    else:

        print(
            "auth_provider column already exists."
        )

    if not column_exists(
        cursor,
        "users",
        "auth_provider_id"
    ):

        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN auth_provider_id
            VARCHAR(255)
        """)

        print("Added auth_provider_id column.")

    else:

        print(
            "auth_provider_id column already exists."
        )

    cursor.execute("""
        UPDATE users
        SET auth_provider = 'local'
        WHERE auth_provider IS NULL
    """)

    conn.commit()

    print(
        "\nAuth0 database migration completed successfully."
    )

    conn.close()


if __name__ == "__main__":

    migrate_database()