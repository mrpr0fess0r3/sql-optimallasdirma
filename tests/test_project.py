"""Hesabatın təkrar yoxlanması. Serverə ehtiyac yoxdur."""
import json
import os
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from src.analysis import summarise
from src.benchmark import queries, metrics, SCHEDULE, REPEATS
from src.prepare import ROOT, clean, ARCHIVE, describe

RESULT = Path(os.getenv("RESULT_DIR", str(ROOT / "reference")))


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f, cls.trace = clean(pd.read_csv(ARCHIVE, low_memory=False))
        cls.t = pd.read_csv(RESULT / "timings.csv")

    def test_cleaning(self):
        self.assertEqual(self.trace, json.loads((RESULT/"quality.json").read_text()))
        self.assertEqual(len(self.f), 336776)
        self.assertEqual(self.f.arr_delay.isna().sum(), 9430)
        self.assertEqual(self.f.arr_delay.min(), -86)
        self.assertEqual(self.f.source_row.nunique(), len(self.f))
        supplied = pd.read_csv(ROOT/"data"/"flights_clean.csv.gz", parse_dates=["flight_date"])
        pd.testing.assert_frame_equal(supplied, self.f, check_dtype=False)

    def test_corrupt_example(self):
        fixture = pd.read_csv(ARCHIVE, nrows=3)
        fixture.loc[1, "origin"] = "XX"
        fixture.loc[2, "dest"] = " mia "
        _, meta = clean(pd.concat([fixture, fixture.iloc[:1]], ignore_index=True))
        self.assertEqual((meta["invalid"], meta["duplicates"], meta["clean_rows"]), (1, 1, 2))

    def test_moments(self):
        pd.testing.assert_frame_equal(describe(self.f), pd.read_csv(RESULT/"statistics.csv"),
                                      check_dtype=False, atol=1e-7)

    def test_plans(self):
        self.assertEqual(len(self.t), len(queries())*len(SCHEDULE)*REPEATS)
        self.assertEqual(self.t.plan.nunique(), len(self.t))
        for row in self.t.itertuples(index=False):
            saved = metrics(json.loads((RESULT/"plans"/row.plan).read_text()))
            self.assertEqual(row.state, SCHEDULE[row.block-1])
            for k, v in saved.items():
                if v in (None, ""):
                    self.assertTrue(pd.isna(getattr(row,k)))
                else:
                    self.assertEqual(getattr(row,k),v)
        self.assertTrue(self.t.groupby(["query","state"]).size().eq(20).all())
        checks = pd.read_csv(RESULT/"checks.csv")
        self.assertTrue(checks.equal.all())
        self.assertEqual(len(checks),len(queries())*len(SCHEDULE))
        self.assertTrue(checks.groupby("query").matched_rows.nunique().eq(1).all())

    def test_summary(self):
        s = summarise(self.t,len(self.f))
        for name in ("summary", "ranges"):
            observed = pd.read_csv(RESULT/f"{name}.csv", index_col="query")
            if name == "ranges":
                observed = observed.drop(columns="days")
            pd.testing.assert_frame_equal(observed, s.loc[observed.index], check_dtype=False, atol=1e-7)

    def test_sql_against_pandas(self):
        f = self.f
        for q in queries():
            if q == "Q1":
                subset = f[(f.origin == "JFK") & (f.dest == "LAX") & (f.flight_date.dt.month == 7)]
                g = subset.groupby("carrier").arr_delay.agg(["size","count","mean"])
            elif q == "Q3":
                g = f[f.dep_delay >= 180].groupby("origin").dep_delay.agg(["size","mean","max"])
            elif q == "Q4":
                groups = f.groupby(f.flight_date.dt.month)
                g = groups.arr_delay.agg(["size","count","mean"])
                g["distance"] = groups.distance_mi.mean()
            else:
                d = 7 if q == "Q2" else int(q[1:])
                subset = f[f.flight_date.dt.dayofyear <= d]
                g = subset.groupby("origin").air_min.agg(["size","count","mean"])
            sql = pd.read_csv(RESULT/"results"/f"{q}.csv", index_col=0)
            self.assertEqual(list(g.index), list(sql.index))
            self.assertEqual(sum(sql.flights), self.t.loc[self.t["query"]==q,"actual_rows"].iloc[0])
            # PostgreSQL orta qiymətləri iki onluq rəqəmə yuvarlaqlaşdırır.
            np.testing.assert_allclose(g.to_numpy(dtype=float), sql.to_numpy(dtype=float),
                                       rtol=0, atol=.005000001)

    def test_mcv(self):
        for r in pd.read_csv(RESULT / "estimates.csv").itertuples():
            m = metrics(json.loads((RESULT/f"estimate_{r.stats}.json").read_text()))
            self.assertEqual((r.estimate, r.actual), (m["estimated_rows"], m["actual_rows"]))
            self.assertAlmostEqual(r.relative_error_pct, abs(1-r.estimate/r.actual)*100)


if __name__ == "__main__":
    unittest.main()
