"""İlkin CSV arxivini yoxla, təmizlə və NumPy ilə təsvir et."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data" / "flights.csv.zip"
DIGEST = "b6b5560eeae070d89916f5d6b7019179c07d97cef3a61db0887ca9cf78a7ad5d"
NUMERIC = ["dep_delay", "arr_delay", "air_min", "distance_mi"]
COLUMNS = ["source_row", "flight_date", "origin", "dest", "carrier",
           "flight_no", "dep_delay", "arr_delay", "air_min", "distance_mi"]


def clean(raw: pd.DataFrame):
    # Dublikatı sütunları ixtisar etməzdən əvvəl yoxla.
    dup = raw.duplicated(keep="first")
    f = raw.loc[~dup].copy()
    f["source_row"] = f.index + 1
    f["flight_date"] = pd.to_datetime(f[["year", "month", "day"]], errors="coerce")
    f = f.rename(columns={"flight": "flight_no", "distance": "distance_mi",
                          "air_time": "air_min"})
    for name in ("origin", "dest", "carrier"):
        f[name] = f[name].astype("string").str.strip().str.upper()
    for name in ["flight_no"] + NUMERIC:
        f[name] = pd.to_numeric(f[name], errors="raise").astype("Int32")
    valid = (f.flight_date.dt.year.eq(2013) &
             f.origin.isin(["JFK", "LGA", "EWR"]) &
             f.dest.str.fullmatch(r"[A-Z]{3}") &
             f.carrier.str.fullmatch(r"[0-9A-Z]{2}") &
             f.flight_no.gt(0) & f.distance_mi.gt(0) &
             (f.air_min.isna() | f.air_min.gt(0))).fillna(False)
    # Naməlum gecikmələr saxlanır. Sıfırın ayrıca mənası var.
    out = f.loc[valid, COLUMNS].copy()
    audit = {
        "raw_rows": len(raw), "raw_columns": len(raw.columns),
        "duplicates": int(dup.sum()), "invalid": int((~valid).sum()),
        "clean_rows": len(out), "clean_columns": len(out.columns),
        "missing_raw": {k: int(v) for k, v in raw.isna().sum().items()},
        "missing_clean": {k: int(v) for k, v in out.isna().sum().items()},
        "negative_delays": {k: int(out[k].lt(0).sum()) for k in NUMERIC[:2]},
        "nunique": {k: int(out[k].nunique()) for k in ("origin", "dest", "carrier")},
    }
    return out, audit


def describe(f):
    records = []
    for name in NUMERIC:
        a = f[name].dropna().to_numpy(dtype=float)
        records.append(dict(variable=name, n=a.size, mean=np.mean(a),
                            median=np.median(a), sd=np.std(a, ddof=0),
                            variance=np.var(a, ddof=0), minimum=np.min(a),
                            p95=np.percentile(a, 95), maximum=np.max(a)))
    return pd.DataFrame(records)


def prepare(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("İlkin arxiv dəyişib. data/SOURCE.md faylına baxın.")
    raw = pd.read_csv(ARCHIVE, compression="zip", low_memory=False)
    f, audit = clean(raw)
    if len(f) < 100_000 or not f.source_row.is_unique:
        raise ValueError("Sətir sayı və ya identifikator şərti pozulub.")
    f.to_csv(folder / "flights_clean.csv", index=False, date_format="%Y-%m-%d",
             na_rep="", lineterminator="\n")
    (folder / "quality.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    describe(f).to_csv(folder / "statistics.csv", index=False, float_format="%.8f")
    return f


if __name__ == "__main__":
    print("Sətirlərin sayı", len(prepare(ROOT / "output")))
