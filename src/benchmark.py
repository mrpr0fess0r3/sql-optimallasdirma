"""Eyni cədvəldə müqayisə olunan iki indeks konfiqurasiyasını ölç."""
import csv
import json
import platform
import random
from datetime import date, timedelta
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
import psycopg
from psycopg import sql
from .prepare import ROOT

SQL = ROOT / "sql"
SCHEDULE = "ABBABAAB"
WARMUP = 2
REPEATS = 5
DAYS = [1, 7, 31, 90, 181, 273, 365]
PREFIX = "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, SUMMARY ON, FORMAT JSON) "


def read(name):
    return (SQL / name).read_text(encoding="utf-8").strip()


def queries():
    items = {p.stem[:2].upper(): read(p.name) for p in sorted(SQL.glob("q*.sql"))}
    for days in DAYS:
        if days != 7:  # 7 gün üçün Q2-nin ölçmələrini götürürük.
            end = date(2013, 1, 1) + timedelta(days=days)
            items[f"R{days:03}"] = items["Q2"].replace("2013-01-08", end.isoformat())
    return items


def dump_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def load(c, folder: Path, schema: str, n: int):
    # Mövcud sxemə toxunmuruq. CREATE SCHEMA ad təkrarlanarsa dayanır.
    with c.transaction():
        ident = sql.Identifier(schema)
        c.execute(sql.SQL("CREATE SCHEMA {}").format(ident))
        c.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(ident))
        c.execute(read("01_table.sql"))
        with c.cursor() as cur, (folder / "flights_clean.csv").open("rb") as f:
            with cur.copy("COPY flights FROM STDIN WITH (FORMAT csv, HEADER true)") as cp:
                while chunk := f.read(1024 * 1024):
                    cp.write(chunk)
        count = c.execute("SELECT count(*),count(DISTINCT source_row) FROM flights").fetchone()
        if count != (n, n):
            raise ValueError("COPY mərhələsində sətirlər uyğun gəlmir.")
    c.execute("VACUUM (ANALYZE, FREEZE) flights")


def set_state(c, wanted, block, builds):
    count = c.execute("SELECT count(*) FROM pg_index WHERE indrelid='flights'::regclass").fetchone()[0]
    if count not in (0, 3):
        raise RuntimeError("İndekslərin sayı gözləniləndən fərqlidir.")
    if wanted == "A" and count:
        c.execute(read("03_drop_indexes.sql"))
    if wanted == "B" and not count:
        for command in read("02_indexes.sql").split(";"):
            if not command.strip():
                continue
            name = command.split()[2]
            start = perf_counter()
            c.execute(command)
            ms = (perf_counter() - start) * 1000
            size = c.execute("SELECT pg_relation_size(%s::regclass)", (name,)).fetchone()[0]
            builds.append(dict(block=block, index_name=name, build_ms=ms, size_bytes=size))
    idx = c.execute("""SELECT indexname FROM pg_indexes
             WHERE schemaname=current_schema() AND tablename='flights' ORDER BY 1""").fetchall()
    if [t[0] for t in idx] != ([] if wanted == "A" else ["ix_day","ix_long_delay","ix_route_date"]):
        raise RuntimeError("İndeks konfiqurasiyası yoxlamadan keçmədi.")


def nodes(plan):
    yield plan
    for child in plan.get("Plans", []):
        yield from nodes(child)


def metrics(plan):
    root = plan["Plan"]
    scan = next(t for t in nodes(root) if t.get("Relation Name") == "flights")
    index = next((t["Index Name"] for t in nodes(root) if "Index Name" in t), "")
    return dict(execution_ms=plan["Execution Time"], planning_ms=plan["Planning Time"],
                scan=scan["Node Type"], index_name=index,
                estimated_rows=scan["Plan Rows"], actual_rows=scan["Actual Rows"],
                discarded=scan.get("Rows Removed by Filter", 0),
                heap_fetches=scan.get("Heap Fetches"), groups=root["Actual Rows"],
                hits=root["Shared Hit Blocks"], reads=root["Shared Read Blocks"],
                blocks=root["Shared Hit Blocks"] + root["Shared Read Blocks"])


def environment(c, n, schema):
    settings = ["server_version", "block_size", "shared_buffers", "work_mem",
                "random_page_cost", "seq_page_cost", "effective_cache_size",
                "max_parallel_workers_per_gather", "jit", "default_statistics_target"]
    return dict(database=c.execute("SELECT current_database()").fetchone()[0],
                schema=schema, n=n, schedule=SCHEDULE, warmup=WARMUP, repetitions=REPEATS,
                seed=666, python=platform.python_version(), pandas=pd.__version__,
                numpy=np.__version__, psycopg=psycopg.__version__,
                platform=platform.system() + " " + platform.machine(),
                settings={k:c.execute("SHOW " + k).fetchone()[0] for k in settings},
                heap_bytes=c.execute("SELECT pg_relation_size('flights')").fetchone()[0],
                date_correlation=c.execute("""SELECT correlation FROM pg_stats WHERE
                   schemaname=current_schema() AND tablename='flights' AND attname='flight_date'""").fetchone()[0])


def run(c, folder, schema, n):
    c.prepare_threshold = None
    c.execute("SET max_parallel_workers_per_gather = 0")
    c.execute("SET jit = off")
    c.execute("SET work_mem = '16MB'")
    c.execute("SET default_statistics_target = 1200")
    load(c, folder, schema, n)
    env = environment(c, n, schema)
    dump_json(folder / "environment.json", env)
    items = queries()
    rng = random.Random(env["seed"])
    plans = folder / "plans"
    results = folder / "results"
    plans.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    records, builds, checks, baseline = [], [], [], {}
    for block, state in enumerate(SCHEDULE, 1):
        print(f"{block}/{len(SCHEDULE)}  {state}", flush=True)
        set_state(c, state, block, builds)
        # Hər blokda eyni SQL-in yalnız nəticələrini də ayrıca müqayisə et.
        for q, query in items.items():
            cursor = c.execute(query)
            rows = cursor.fetchall()
            if q not in baseline:
                baseline[q] = rows
                with (results / (q + ".csv")).open("w", encoding="utf-8", newline="") as f:
                    w = csv.writer(f)
                    w.writerow([col.name for col in cursor.description])
                    w.writerows(rows)
            if baseline[q] != rows:
                raise ValueError(f"Nəticə dəyişdi {block}, {q}")
            checks.append(dict(block=block, state=state, query=q, groups=len(rows),
                               matched_rows=sum(row[1] for row in rows), equal=True))
        for i in range(1 - WARMUP, REPEATS + 1):
            order = list(items)
            rng.shuffle(order)
            for pos, q in enumerate(order, 1):
                plan = c.execute(PREFIX + items[q]).fetchone()[0][0]
                if i <= 0:
                    continue
                file = f"{q}_{state}_{block}_{i}.json"
                dump_json(plans / file, plan)
                records.append(dict(query=q, state=state, block=block, trial=i,
                                    position=pos, plan=file, **metrics(plan)))
    for name, rows in [("timings", records), ("index_builds", builds), ("checks", checks)]:
        pd.DataFrame(rows).to_csv(folder / f"{name}.csv", index=False)
    plan_calendar(c, folder)
    estimate_experiment(c, folder)
    return pd.DataFrame(records)


def estimate_experiment(c, folder):
    """Əlavə Q1 sınağı. Dəyişikliklər əsas seriyadan sonra geri qaytarılır."""
    rows = []
    with c.transaction(force_rollback=True):
        for state in ("simple", "mcv"):
            if state == "mcv":
                c.execute(read("05_statistics.sql"))
            plan = c.execute(PREFIX + read("q1_route.sql")).fetchone()[0][0]
            dump_json(folder / f"estimate_{state}.json", plan)
            m = metrics(plan)
            est, actual = m["estimated_rows"], m["actual_rows"]
            rows.append(dict(stats=state, estimate=est, actual=actual, scan=m["scan"],
                             relative_error_pct=100*abs(est-actual)/actual))
    pd.DataFrame(rows).to_csv(folder / "estimates.csv", index=False)


def plan_calendar(c, folder):
    """İndeksli Q2 üçün gündəlik plan seçimini ayrıca yoxla, vaxt ölçmə."""
    choice = []
    template = read("q2_week.sql")
    for days in range(1, 366):
        end = date(2013, 1, 1) + timedelta(days=days)
        q = template.replace("2013-01-08", end.isoformat())
        tree = c.execute("EXPLAIN (FORMAT JSON) " + q).fetchone()[0][0]["Plan"]
        scan = next(t for t in nodes(tree) if t.get("Relation Name") == "flights")
        choice.append(dict(days=days, end_exclusive=end.isoformat(),
                           scan=scan["Node Type"], estimated_rows=scan["Plan Rows"],
                           cost=tree["Total Cost"]))
    frame = pd.DataFrame(choice)
    frame.to_csv(folder / "calendar_plans.csv", index=False)
