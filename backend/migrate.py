"""Run repeatable schema v2 as the database owner."""

import os
from pathlib import Path

import psycopg
from psycopg import sql

if __name__ == "__main__":
    with psycopg.connect(os.environ["ADMIN_DATABASE_URL"]) as conn:
        exists = conn.execute(
            "select 1 from pg_roles where rolname='securegen_app'"
        ).fetchone()
        command = "alter role" if exists else "create role"
        conn.execute(
            sql.SQL(command + " securegen_app login password {}").format(
                sql.Literal(os.environ["APP_PASSWORD"])
            )
        )
        conn.execute(Path(__file__).with_name("schema.sql").read_text())
        conn.execute(
            "create table if not exists schema_versions(version integer primary key, applied timestamptz default now())"
        )
        conn.execute(
            "insert into schema_versions(version) values(2) on conflict do nothing"
        )
    print("Schema v2 ready")
