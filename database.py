import os
import sqlite3


DATABASE = "database/restaurant.db"


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db_connection():

    os.makedirs(
        "database",
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE
    )

    connection.row_factory = sqlite3.Row

    return connection


# =========================================================
# CREATE TABLES
# =========================================================

def create_tables():

    connection = get_db_connection()

    cursor = connection.cursor()


    # =====================================================
    # RESTAURANTS
    # =====================================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS restaurants (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            address TEXT NOT NULL,

            latitude REAL,

            longitude REAL,

            total_tables INTEGER NOT NULL,

            average_stay_minutes INTEGER DEFAULT 30

        )
    """)


    # =====================================================
    # OWNERS
    # =====================================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS owners (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            password TEXT NOT NULL,

            restaurant_id INTEGER

        )
    """)


    # =====================================================
    # CROWD UPDATES
    # =====================================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS crowd_updates (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            restaurant_id INTEGER NOT NULL,

            people_inside INTEGER NOT NULL,

            people_entered INTEGER DEFAULT 0,

            people_left INTEGER DEFAULT 0,

            occupied_tables INTEGER NOT NULL,

            available_tables INTEGER NOT NULL,

            average_stay_minutes INTEGER DEFAULT 30,

            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (restaurant_id)
            REFERENCES restaurants(id)

        )
    """)


    # =====================================================
    # DATABASE MIGRATION
    # Add missing columns to existing database
    # =====================================================

    cursor.execute("""
        PRAGMA table_info(crowd_updates)
    """)

    columns = [
        row["name"]
        for row in cursor.fetchall()
    ]


    # Add average_stay_minutes if missing

    if "average_stay_minutes" not in columns:

        cursor.execute("""
            ALTER TABLE crowd_updates
            ADD COLUMN average_stay_minutes
            INTEGER DEFAULT 30
        """)


    # Add available_tables if missing

    if "available_tables" not in columns:

        cursor.execute("""
            ALTER TABLE crowd_updates
            ADD COLUMN available_tables
            INTEGER DEFAULT 0
        """)


    connection.commit()

    connection.close()


# =========================================================
# RUN DIRECTLY
# =========================================================

if __name__ == "__main__":

    create_tables()

    print(
        "Database and tables created successfully!"
    )