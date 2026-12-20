"""Ölçmələrdən xülasə cədvəllərini və hesabatdakı qrafikləri yarat."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import NullLocator
from .benchmark import DAYS
from .prepare import ROOT

A, B, INK, GRID = "#334F72", "#00796D", "#172F43", "#D6E0E7"
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":11,
                     "axes.labelcolor":INK, "text.color":INK,
                     "xtick.color":INK, "ytick.color":INK,
                     "axes.spines.top":False, "axes.spines.right":False,
                     "axes.spines.left":False, "axes.spines.bottom":False})


def az(value, places=2):
    return f"{value:,.{places}f}".replace(",", " ").replace(".", ",")


def summarise(t, n):
    rows = []
    for q, group in t.groupby("query"):
        row = {"query": q}
        for state, x in group.groupby("state"):
            ms = x.execution_ms.to_numpy()
            if x.actual_rows.nunique() != 1:
                raise ValueError(f"Sabit olmayan seçim {q}")
            row["rows"] = int(x.actual_rows.iloc[0])
            row["pct"] = row["rows"] * 100 / n
            vals = dict(n=len(ms), median=np.median(ms), mean=np.mean(ms),
                        p25=np.percentile(ms, 25), p75=np.percentile(ms, 75),
                        minimum=np.min(ms), maximum=np.max(ms),
                        planning=np.median(x.planning_ms), blocks=np.median(x.blocks),
                        scan=x.scan.mode().iloc[0], estimated=int(x.estimated_rows.iloc[0]))
            row.update({state+"_"+k:v for k,v in vals.items()})
        row["speedup"] = row["A_median"] / row["B_median"]
        row["reduction_pct"] = 100 * (1 - 1 / row["speedup"])
        rows.append(row)
    return pd.DataFrame(rows).set_index("query")


def plot_base(h=3.55, axis="y"):
    fig, ax = plt.subplots(figsize=(8.0, h), layout="constrained")
    ax.tick_params(length=0, pad=6)
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, linewidth=.8)
    return fig, ax


def save(fig, path):
    fig.savefig(path, dpi=240, facecolor="white", bbox_inches="tight", pad_inches=.08)
    plt.close(fig)


def legend(ax):
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=2,
              frameon=False, borderaxespad=0)


def draw(path, flights, main, windows, monthly):
    path.mkdir(exist_ok=True)
    delays = flights.arr_delay.dropna().to_numpy()
    counts = np.histogram(delays, bins=[-np.inf, 0, 15, 30, 60, 120, np.inf])[0]
    labels = ["< 0", "0–14", "15–29", "30–59", "60–119", "≥ 120"]
    pd.DataFrame({"range":labels, "count":counts, "pct":100*counts/len(delays)}).to_csv(
        path.parent / "delay_bins.csv", index=False)
    fig, ax = plot_base(3.1)
    pct = 100*counts/len(delays)
    bars = ax.bar(labels, pct, width=.66, color=[B]+[A]*5)
    ax.set_ylim(0, max(pct)*1.17)
    ax.bar_label(bars, [az(a, 1)+"%" for a in pct], padding=4, fontsize=11)
    ax.set(xlabel="Eniş vaxtının cədvəldən fərqi (dəqiqə)", ylabel="Müşahidələrin payı (%)")
    save(fig, path / "1_delays.png")

    fig, ax = plot_base(3.5, "x")
    y = np.arange(3)
    limit = main.loc[["Q1","Q2","Q3"], ["A_median","B_median"]].max().max()
    for state, dy, color, label in [("A",-.17,A,"İndekssiz"),("B",.17,B,"İndeksli")]:
        v = main.loc[["Q1","Q2","Q3"], state+"_median"].to_numpy()
        bar = ax.barh(y+dy, v, height=.28, color=color, label=label)
        ax.bar_label(bar, labels=[az(i, 3) for i in v], padding=5, fontsize=11)
    ax.set_yticks(y, ["Q1  Marşrut","Q2  Həftə","Q3  Gecikmə"])
    ax.set_xlim(0,limit*1.22)
    ax.set_xlabel("Median icra müddəti (ms)")
    ax.invert_yaxis()
    legend(ax)
    save(fig, path / "2_time.png")

    fig, ax = plot_base(3.55)
    for state, color, label, marker in [("A", A, "İndekssiz", "o"), ("B", B, "İndeksli", "s")]:
        ax.plot(windows.pct, windows[state+"_median"], color=color,
                marker=marker, markersize=6, linewidth=2.1, label=label)
    ax.set(xlim=(-3,103), ylim=(0,None), xticks=[0,10,25,50,75,100],
           xlabel="Filtrə uyğun sətirlərin payı (%)", ylabel="Median müddət (ms)")
    legend(ax)
    save(fig, path / "3_range.png")

    fig, ax = plot_base(3.4)
    months = ["Yan","Fev","Mar","Apr","May","İyn","İyl","Avq","Sen","Okt","Noy","Dek"]
    v = monthly.avg_arr_min.to_numpy()
    bars = ax.bar(months, v, color=[B if a < 0 else A for a in v], width=.7)
    ax.axhline(0, color=INK, linewidth=.8)
    ax.set_ylim(min(v)-3, max(v)+3.5)
    ax.bar_label(bars, [az(a,1) for a in v], padding=3, fontsize=9.5)
    ax.set_ylabel("Orta fərq (dəqiqə)")
    save(fig, path / "4_months.png")

    fig, ax = plot_base(3.65, "x")
    y = np.arange(4)
    ax.set_xscale("log")
    for state, dy, color, label, m in [("A",-.14,A,"İndekssiz","o"),("B",.14,B,"İndeksli","s")]:
        v = main[state+"_blocks"].to_numpy()
        ax.scatter(v, y+dy, color=color, s=48, label=label, marker=m)
        for j, value in enumerate(v):
            ax.annotate(az(value,0), (value,y[j]+dy), xytext=(8,0),
                        textcoords="offset points", va="center", fontsize=10)
    ax.set_yticks(y, main.index)
    ax.set_xticks([1,10,100,1000,10000], ["1","10","100","1 000","10 000"])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlim(1,12000)
    ax.set_ylim(3.5,-.5)
    ax.set_xlabel("Bufer bloklarına müraciət sayı (loqarifmik şkala)")
    legend(ax)
    save(fig, path / "5_blocks.png")


def analyse(folder: Path):
    env = json.loads((folder/"environment.json").read_text(encoding="utf-8"))
    t = pd.read_csv(folder / "timings.csv")
    summary = summarise(t, env["n"])
    main = summary.loc[["Q1","Q2","Q3","Q4"]]
    windows = summary.loc[["Q2" if d==7 else f"R{d:03}" for d in DAYS]].copy()
    windows.insert(0, "days", DAYS)
    for name, frame in (("summary",main),("ranges",windows)):
        frame.to_csv(folder / (name+".csv"), float_format="%.8f")
    t.groupby(["query", "state", "block"]).execution_ms.median().to_csv(folder / "block_medians.csv")
    builds = pd.read_csv(folder/"index_builds.csv")
    costs = builds.groupby("index_name").agg(
        bytes=("size_bytes", "median"), build_ms=("build_ms", "median"))
    costs["query"] = costs.index.map({"ix_route_date":"Q1", "ix_day":"Q2", "ix_long_delay":"Q3"})
    saved_time = main.A_median - main.B_median
    costs["saving_ms"] = costs["query"].map(saved_time)
    costs["illustrative_runs"] = np.ceil(costs.build_ms / costs.saving_ms.where(costs.saving_ms>0))
    costs.to_csv(folder / "costs.csv", float_format="%.5f")
    source = folder / "flights_clean.csv"
    data = pd.read_csv(source if source.exists() else ROOT/"data"/"flights_clean.csv.gz")
    by_airport = data.groupby("origin").dep_delay.agg(
        observed="count", long_delays=lambda x: x.ge(180).sum())
    by_airport["pct"] = 100*by_airport.long_delays/by_airport.observed
    by_airport.to_csv(folder / "airport_delays.csv", float_format="%.6f")
    draw(folder/"charts", data, main, windows, pd.read_csv(folder/"results"/"Q4.csv"))
    print(main[["A_median","B_median","speedup","reduction_pct"]].round(4).to_string())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", nargs="?", type=Path, default=ROOT / "output")
    analyse(parser.parse_args().folder)
