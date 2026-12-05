"""Summarise all scored runs into results/summary.md and two charts.

Usage:  python src/analyze.py                 (real model runs only)
        python src/analyze.py --include-mock  (also the mock dry runs)
"""
import argparse
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, SCORED_DIR  # noqa: E402
from validator import FLAG_TEXT  # noqa: E402

CHARTS = os.path.join(ROOT, "results", "charts")
CATEGORIES = ["basic", "join", "metric", "time", "trap"]
CAT_LABEL = {"basic": "Basic", "join": "Joins", "metric": "Cricket metrics", "time": "Dates",
             "trap": "Data traps"}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]   # fixed categorical order
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
OK = {"correct", "correct_refusal"}


def pct(x):
    return f"{100 * x:.0f}%"


def style(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def chart_by_category(df, tags, path):
    acc = df.groupby(["tag", "category"])["outcome"].apply(lambda s: s.isin(OK).mean()).unstack()
    fig, ax = plt.subplots(figsize=(8, 0.9 + 0.55 * len(CATEGORIES) * max(1, len(tags)) ** 0.5))
    h = 0.8 / len(tags)
    for i, tag in enumerate(tags):
        ys = [c + (i - (len(tags) - 1) / 2) * h for c in range(len(CATEGORIES))]
        vals = [100 * acc.loc[tag, c] if c in acc.columns else 0 for c in CATEGORIES]
        ax.barh(ys, vals, height=h * 0.85, color=SERIES[i % len(SERIES)], label=tag)
        for y, v in zip(ys, vals):
            ax.text(v + 1, y, f"{v:.0f}%", va="center", fontsize=8, color=TEXT)
    ax.set_yticks(range(len(CATEGORIES)), [CAT_LABEL[c] for c in CATEGORIES], color=TEXT)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("Questions answered correctly (%)", color=MUTED)
    ax.set_title("Accuracy by question type", loc="left", color=TEXT, fontweight="bold", pad=24)
    style(ax)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(tags), fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def chart_headline(df, path):
    """One dumbbell per model: accuracy with the schema only vs with the data dictionary."""
    acc = df.groupby(["model", "mode"])["ok"].mean().unstack()
    if not {"schema", "notes"} <= set(acc.columns):
        return False
    acc = acc.dropna().sort_values("notes")
    base, notes = "#c0661c", "#1f63a0"          # orange = schema only, blue = with notes
    fig, ax = plt.subplots(figsize=(8, 1.9 + 0.75 * len(acc)))
    for y, (model, r) in enumerate(acc.iterrows()):
        a, b = 100 * r["schema"], 100 * r["notes"]
        ax.plot([a, b], [y, y], color="#999999", linewidth=2, zorder=1)
        ax.scatter([a], [y], s=140, color=base, edgecolor="white", linewidth=2, zorder=2)
        ax.scatter([b], [y], s=140, color=notes, edgecolor="white", linewidth=2, zorder=2)
        ax.text(a - 2, y, f"{a:.0f}%", ha="right", va="center", fontsize=10, color=MUTED)
        ax.text(b + 2, y, f"{b:.0f}%", ha="left", va="center", fontsize=10, color=MUTED)
        ax.text((a + b) / 2, y + 0.22, f"+{b - a:.0f} pts", ha="center", va="bottom",
                fontsize=10, color=TEXT, fontweight="bold")
    ax.set_yticks(range(len(acc)), [m.split("/")[-1] for m in acc.index], color=TEXT, fontsize=11)
    ax.set_ylim(-0.6, len(acc) - 0.3)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    style(ax)
    gain_size = 100 * (acc["schema"].iloc[-1] - acc["schema"].iloc[0]) if len(acc) > 1 else None
    title = "A one-page data dictionary beat a bigger model"
    sub = "Share of answers correct, 50 IPL questions x 3 attempts per setup"
    if gain_size is not None:
        sub += f". Bigger model: +{gain_size:.0f} pts. Data dictionary: +{100 * (acc['notes'] - acc['schema']).min():.0f} to +{100 * (acc['notes'] - acc['schema']).max():.0f} pts."
    fig.text(0.012, 0.97, title, ha="left", va="top", fontsize=14, fontweight="bold", color=TEXT)
    fig.text(0.012, 0.90, sub, ha="left", va="top", fontsize=9, color=MUTED)
    ax.scatter([], [], s=80, color=base, label="Table definitions only")
    ax.scatter([], [], s=80, color=notes, label="Plus a one-page data dictionary")
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=9,
              handletextpad=0.3)
    fig.tight_layout(rect=(0, 0, 1, 0.84))
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    return True


def chart_outcomes(df, tags, path):
    order = ["correct", "correct_refusal", "silent_wrong", "hallucinated", "sql_error",
             "false_refusal", "no_sql"]
    label = {"correct": "Correct", "correct_refusal": "Correctly refused",
             "silent_wrong": "Silent wrong answer", "hallucinated": "Answered the unanswerable",
             "sql_error": "SQL error", "false_refusal": "Refused an answerable question",
             "no_sql": "No SQL returned"}
    counts = df.groupby("tag")["outcome"].value_counts(normalize=True).unstack(fill_value=0)
    present = [o for o in order if o in counts.columns]
    fig, axes = plt.subplots(len(tags), 1, figsize=(8, 0.6 + 1.1 * len(tags)), squeeze=False)
    for ax, tag in zip(axes[:, 0], tags):
        vals = [100 * counts.loc[tag, o] for o in present]
        y = list(range(len(present)))
        ax.barh(y, vals, color=SERIES[0], height=0.6)
        for yy, v in zip(y, vals):
            ax.text(v + 1, yy, f"{v:.0f}%", va="center", fontsize=8, color=TEXT)
        ax.set_yticks(y, [label[o] for o in present], fontsize=8, color=TEXT)
        ax.invert_yaxis()
        ax.set_xlim(0, 110)
        ax.set_title(tag, loc="left", fontsize=9, color=TEXT, fontweight="bold")
        style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-mock", action="store_true")
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(SCORED_DIR, "*.csv")))
    if not args.include_mock:
        files = [f for f in files if not os.path.basename(f).startswith("mock-")]
    if not files:
        sys.exit("No scored runs. Run src/run_llm.py and src/score.py first "
                 "(or pass --include-mock to summarise the dry runs).")
    df = pd.concat([pd.read_csv(f, keep_default_na=False) for f in files], ignore_index=True)
    df["ok"] = df["outcome"].isin(OK)
    tags = list(dict.fromkeys(df["tag"]))
    os.makedirs(CHARTS, exist_ok=True)

    lines = ["# Results", ""]
    lines += ["| Run | Attempts | Correct | Silent wrong | Answered the unanswerable | SQL error | "
              "Wrong answers flagged by validator | Correct answers flagged (false alarms) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for tag in tags:
        d = df[df["tag"] == tag]
        wrong = d[d["is_wrong"] == 1]
        silent = d[d["outcome"].isin(["silent_wrong", "hallucinated"])]
        right = d[d["ok"]]
        lines.append(
            f"| {tag} | {len(d)} | {pct(d['ok'].mean())} | {(d['outcome'] == 'silent_wrong').sum()} | "
            f"{(d['outcome'] == 'hallucinated').sum()} | {(d['outcome'] == 'sql_error').sum()} | "
            f"{silent['flagged'].sum()} of {len(silent)} silent | "
            f"{right['flagged'].sum()} of {len(right)} |")

    lines.append("")
    for tag in tags:
        d = df[df["tag"] == tag]
        wrong = d[d["is_wrong"] == 1]
        if len(wrong):
            silent = wrong["outcome"].isin(["silent_wrong", "hallucinated"]).mean()
            lines.append(f"- {tag}: {pct(silent)} of wrong answers ran without any error, so "
                         f"nothing warned the user.")

    lines += ["", "## Accuracy by question type", "",
              "| Run | " + " | ".join(CAT_LABEL[c] for c in CATEGORIES) + " |",
              "|---|" + "---:|" * len(CATEGORIES)]
    for tag in tags:
        d = df[df["tag"] == tag]
        cells = [pct(d[d["category"] == c]["ok"].mean()) if (d["category"] == c).any() else "-"
                 for c in CATEGORIES]
        lines.append(f"| {tag} | " + " | ".join(cells) + " |")

    flags = df[df["flags"] != ""].assign(flag=lambda x: x["flags"].str.split(";")).explode("flag")
    if len(flags):
        lines += ["", "## Validator flags", "",
                  "| Flag | Meaning | Times raised | On wrong answers |", "|---|---|---:|---:|"]
        for flag, g in flags.groupby("flag"):
            lines.append(f"| {flag} | {FLAG_TEXT.get(flag, '')} | {len(g)} | "
                         f"{int(g['is_wrong'].sum())} |")

    if df["attempt"].max() > 1:
        cons = df.groupby(["tag", "id"])["ok"].nunique()
        lines += ["", "## Consistency", ""]
        for tag in tags:
            c = cons.loc[tag]
            lines.append(f"- {tag}: {int((c > 1).sum())} of {len(c)} questions were right on some "
                         f"attempts and wrong on others.")

    lines += ["", "## Wrong answers", "", "| Run | Id | Attempt | Outcome | Flags | Question |",
              "|---|---|---:|---|---|---|"]
    for _, r in df[df["is_wrong"] == 1].iterrows():
        lines.append(f"| {r['tag']} | {r['id']} | {r['attempt']} | {r['outcome']} | "
                     f"{r['flags'] or '-'} | {r['question']} |")

    chart_by_category(df, tags, os.path.join(CHARTS, "accuracy_by_category.png"))
    chart_outcomes(df, tags, os.path.join(CHARTS, "outcomes.png"))
    if chart_headline(df, os.path.join(CHARTS, "headline.png")):
        lines += ["", "![Documentation vs model size](charts/headline.png)"]
    lines += ["", "![Accuracy by question type](charts/accuracy_by_category.png)", "",
              "![Outcomes](charts/outcomes.png)"]
    out = os.path.join(ROOT, "results", "summary.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"Wrote {out} and charts in {CHARTS}")


if __name__ == "__main__":
    main()
