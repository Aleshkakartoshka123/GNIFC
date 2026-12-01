
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    connection = psycopg.connect(
        host="localhost",
        port=55555,
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD")
    )

    return connection
