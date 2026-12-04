"""Run initial PostgreSQL setup with a temporary operator credential on the app host."""

import os

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

target = make_url(os.environ["DATABASE_URL"])
owner = os.environ.pop("IQ_BOOTSTRAP_PASSWORD")


def connect(database):
    return psycopg.connect(
        host=target.host,
        dbname=database,
        user="iqowner",
        password=owner,
        sslmode="verify-full",
        sslrootcert=target.query["sslrootcert"],
        connect_timeout=15,
        autocommit=True,
    )


with connect("postgres") as connection:
    if not connection.execute(
        "SELECT 1 FROM pg_roles WHERE rolname=%s", (target.username,)
    ).fetchone():
        connection.execute(
            sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(target.username), sql.Literal(target.password)
            )
        )
    if not connection.execute(
        "SELECT 1 FROM pg_database WHERE datname=%s", (target.database,)
    ).fetchone():
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(target.database)))

with connect(target.database) as connection:
    connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
    connection.execute(
        sql.SQL("GRANT USAGE, CREATE ON SCHEMA public TO {}").format(
            sql.Identifier(target.username)
        )
    )
