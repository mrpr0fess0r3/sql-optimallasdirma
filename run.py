"""Layihənin əsas giriş nöqtəsi. Seçimləri görmək üçün python run.py --help."""
import argparse
import os
import re
from getpass import getpass
from pathlib import Path
import psycopg
from src.prepare import ROOT, prepare
from src.benchmark import run


def main():
    parser = argparse.ArgumentParser(description="PostgreSQL-də uçuş sorğularının sınağı")
    parser.add_argument("--schema", default="flight_lab", help="yeni, boş sxemin adı")
    parser.add_argument("--database", default=os.getenv("PGDATABASE", "lab_flights"))
    parser.add_argument("--user", default=os.getenv("PGUSER"))
    parser.add_argument("--host", default=os.getenv("PGHOST", "127.0.0.1"))
    parser.add_argument("--password", action="store_true", help="şifrəni ekranda göstərmədən soruş")
    parser.add_argument("--prepare-only", action="store_true", help="yalnız CSV və statistika")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,49}", args.schema):
        parser.error("Sxem adı kiçik latın hərfi ilə başlamalıdır.")
    folder = args.output.resolve()
    if folder == ROOT or any(folder.is_relative_to(ROOT / t) for t in ("reference", "data", "sql", "src", ".git", "tests")):
        parser.error("Yeni nəticələr üçün ayrıca qovluq seçin.")
    if (folder / "environment.json").exists() and not args.prepare_only:
        parser.error("Bu nəticə qovluğu doludur. --output və --schema ilə yeni adlar seçin.")
    flights = prepare(folder)
    print(f"Təmiz cədvəl {len(flights):,} sətir", flush=True)
    if args.prepare_only:
        return
    opts = dict(dbname=args.database, host=args.host, user=args.user, connect_timeout=10)
    if args.password:
        opts["password"] = getpass("PostgreSQL şifrəsi: ")
    try:
        with psycopg.connect(autocommit=True, **opts) as c:
            run(c, folder, args.schema, len(flights))
    except psycopg.errors.DuplicateSchema:
        parser.error("Sxem artıq var. --schema ilə başqa ad seçin.")
    except psycopg.OperationalError as exc:
        parser.error("PostgreSQL bağlantısını, baza adını və giriş məlumatlarını yoxlayın. " + str(exc))
    from src.analysis import analyse
    analyse(folder)
    print("Nəticələr", folder)


if __name__ == "__main__":
    main()
