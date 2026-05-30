import os
import pymysql
import pymysql.cursors
from dotenv import load_dotenv

# Load the environment variables from your backend/.env file
load_dotenv()

def get_db_connection():
    """
    Establishes and returns a direct connection to the local MySQL server inside WSL.
    """
    db_url = os.getenv("DATABASE_URL")
    
    try:
        # Parsing components cleanly from the DATABASE_URL
        auth_part = db_url.split("//")[1].split("@")[0]
        user = auth_part.split(":")[0]
        password = auth_part.split(":")[1]
        
        host_db = db_url.split("//")[1].split("@")[1]
        host = host_db.split("/")[0]
        database = host_db.split("/")[1]
        
        return pymysql.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            cursorclass=pymysql.cursors.DictCursor
        )
    except Exception as e:
        # Absolute fallback mapping to your verified WSL config
        return pymysql.connect(
            host="localhost",
            user="root",
            password="25flow",
            database="outfit_store",
            cursorclass=pymysql.cursors.DictCursor
        )

def execute_query(query, params=()):
    """Executes INSERT, UPDATE, DELETE queries. Returns lastrowid."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            connection.commit()
            return cursor.lastrowid
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        connection.close()

def fetch_all(query, params=()):
    """Executes a SELECT query and returns all matching records."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
    finally:
        connection.close()

def fetch_one(query, params=()):
    """Executes a SELECT query and returns exactly one record."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchone()
    finally:
        connection.close()