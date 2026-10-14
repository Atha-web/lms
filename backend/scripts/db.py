"""Database management for the LMS (SQLite by default, PostgreSQL via LMS_DATABASE_URL).

Run from `backend/`:
  python -m scripts.db init                create any missing tables (never deletes data)
  python -m scripts.db seed [--no-demo]    load curriculum, questions, forecasts and (unless --no-demo) demo logins
  python -m scripts.db reset --yes         DROP EVERYTHING, recreate the tables and seed (development only)
  python -m scripts.db stats               row count per table
  python -m scripts.db check               connection test and a list of missing tables
  python -m scripts.db backup [--out DIR]  copy a SQLite database, or run pg_dump for PostgreSQL
  python -m scripts.db schema [--dialect sqlite|postgresql] [--out FILE]   print the CREATE TABLE script

There are no Alembic migrations yet: `init` only adds tables that do not exist, it does not alter existing ones.
After a schema change in a development database, run `reset --yes`; in production, write a migration first."""
import argparse
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.engine.url import make_url
from sqlalchemy.schema import CreateIndex, CreateTable

from app import models  # noqa: F401  (registers every table on Base.metadata)
from app.config import settings
from app.db import Base, SessionLocal, engine


def describe_url() -> str:
    return make_url(settings.database_url).render_as_string(hide_password=True)


def cmd_init(_: argparse.Namespace) -> None:
    Base.metadata.create_all(engine)
    print(f"Tables are in place in {describe_url()} ({len(Base.metadata.tables)} tables).")


def cmd_seed(a: argparse.Namespace) -> None:
    from app.seed import seed, seed_demo_users
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
        if not a.no_demo:
            seed_demo_users(db)
    print("Seeded" + ("" if a.no_demo else " (with demo logins)") + ".")


def cmd_reset(a: argparse.Namespace) -> None:
    if not a.yes:
        sys.exit(f"Refusing to wipe {describe_url()} without --yes.")
    if "localhost" not in describe_url() and not describe_url().startswith("sqlite") and not a.i_know_this_is_not_local:
        sys.exit("This is not a local database. Add --i-know-this-is-not-local if you really mean it.")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    print(f"Dropped and recreated all tables in {describe_url()}.")
    cmd_seed(argparse.Namespace(no_demo=a.no_demo))


def cmd_stats(_: argparse.Namespace) -> None:
    insp = inspect(engine)
    names = sorted(insp.get_table_names())
    width = max((len(n) for n in names), default=10)
    total = 0
    with engine.connect() as c:
        for n in names:
            count = c.execute(text(f'SELECT COUNT(*) FROM "{n}"')).scalar_one()
            total += count
            print(f"{n:<{width}}  {count:>8}")
    print(f"{'total':<{width}}  {total:>8}   ({describe_url()})")


def cmd_check(_: argparse.Namespace) -> None:
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Cannot connect to {describe_url()}: {e}")
    have = set(inspect(engine).get_table_names())
    missing = sorted(set(Base.metadata.tables) - have)
    print(f"Connected to {describe_url()}.")
    if missing:
        print("Missing tables (run `init`):", ", ".join(missing))
        sys.exit(1)
    print(f"All {len(Base.metadata.tables)} tables exist.")


def cmd_backup(a: argparse.Namespace) -> None:
    url = make_url(settings.database_url)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if url.get_backend_name() == "sqlite":
        src = Path(url.database or "")
        if not src.exists():
            sys.exit(f"SQLite file {src} not found.")
        dest = out / f"{src.stem}-{stamp}.db"
        with sqlite3.connect(src) as s, sqlite3.connect(dest) as d:  # online backup API: safe while the app runs
            s.backup(d)
        print(f"Backed up to {dest}")
    else:
        if not shutil.which("pg_dump"):
            sys.exit("pg_dump is not installed or not on PATH.")
        dest = out / f"{url.database}-{stamp}.sql"
        env = {"PGPASSWORD": url.password or "", **__import__("os").environ}
        cmd = ["pg_dump", "-h", url.host or "localhost", "-p", str(url.port or 5432), "-U", url.username or "postgres",
               "-d", url.database or "", "-f", str(dest)]
        subprocess.run(cmd, check=True, env=env)
        print(f"Backed up to {dest}")
    print("Keep backups off this machine and never commit them: they hold learners' personal data.")


def cmd_schema(a: argparse.Namespace) -> None:
    dialect = {"sqlite": sqlite.dialect(), "postgresql": postgresql.dialect()}[a.dialect]
    lines = [f"-- Commerce LMS schema for {a.dialect}. Generated by `python -m scripts.db schema`; do not edit by hand.\n"]
    for table in Base.metadata.sorted_tables:
        lines.append(str(CreateTable(table).compile(dialect=dialect)).strip() + ";\n")
        for index in sorted(table.indexes, key=lambda i: i.name or ""):
            lines.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";\n")
    sql = "\n".join(lines)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(sql, encoding="utf-8")
        print(f"Wrote {a.out} ({len(Base.metadata.sorted_tables)} tables).")
    else:
        print(sql)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(fn=cmd_init)
    s = sub.add_parser("seed"); s.add_argument("--no-demo", action="store_true"); s.set_defaults(fn=cmd_seed)
    r = sub.add_parser("reset"); r.add_argument("--yes", action="store_true"); r.add_argument("--no-demo", action="store_true")
    r.add_argument("--i-know-this-is-not-local", action="store_true"); r.set_defaults(fn=cmd_reset)
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    b = sub.add_parser("backup"); b.add_argument("--out", default="backups"); b.set_defaults(fn=cmd_backup)
    sc = sub.add_parser("schema"); sc.add_argument("--dialect", choices=["sqlite", "postgresql"], default="postgresql")
    sc.add_argument("--out"); sc.set_defaults(fn=cmd_schema)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
