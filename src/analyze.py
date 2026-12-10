"""Summarise all scored runs into results/summary.md and two charts.

Usage:  python src/analyze.py                 (real model runs only)
        python src/analyze.py --include-mock  (also the mock dry runs)
"""
import argparse
import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, SCORED_DIR  # noqa: E402
from label_causes import CAUSES, SHORT  # noqa: E402
from validator import FLAG_TEXT  # noqa: E402

CHARTS = os.path.join(ROOT, "results", "charts")
CATEGORIES = ["basic", "join", "metric", "time", "trap"]
CAT_LABEL = {"basic": "Basic", "join": "Joins", "metric": "Cricket metrics", "time": "Dates",
             "trap": "Data traps"}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]   # fixed categorical order
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
OK = {"correct", "correct_refusal"}


TRAP_TYPES = [   # (label, pattern searched in the question's trap note)
    ("0-based overs", r"0-based"),
    ("Extras and legal balls", r"wides|no-balls|byes|extra_type|legal"),
    ("Name and venue variants", r"appears as|recorded as|bangalore|daredevils|renamed|no city"),
    ("Misleading column (eliminator)", r"eliminator"),
    ("Ties and LIMIT 1", r"level on"),
    ("Dismissal rules", r"run outs?|dismissal"),
    ("Data that does not exist", r"no salary|no match stage"),
    ("Derived values", r"no bowling_team|gaps-and-islands"),
    ("Integer division", r"integer division"),
    ("Today's date", r"date\('now'\)"),
]
BOOT_N, BOOT_SEED = 5000, 7


def pct(x):
    return f"{100 * x:.0f}%"


def acc_of(df, model=None, mode=None):
    d = df
    if model is not None:
        d = d[d["model"] == model]
    if mode is not None:
        d = d[d["mode"] == mode]
    return d["ok"].mean()


def uncertainty_lines(df, tags):
    """Accuracy per run and the two headline gains, each with a 95% bootstrap interval."""
    import numpy as np
    ids = df["id"].unique()
    # per-question accuracy table: rows = question, cols = (model, mode)
    tab = df.groupby(["id", "model", "mode"])["ok"].mean().unstack(["model", "mode"])
    rng = np.random.default_rng(BOOT_SEED)
    draws = rng.integers(0, len(ids), size=(BOOT_N, len(ids)))
    arr = tab.to_numpy()
    boot = arr[draws].mean(axis=1)           # BOOT_N x columns
    col = {c: i for i, c in enumerate(tab.columns)}

    def ci(values, point):
        lo, hi = np.percentile(values, [2.5, 97.5])
        return f"{100 * point:.0f}% ({100 * lo:.0f} to {100 * hi:.0f})"

    def gap(values, point):
        lo, hi = np.percentile(values, [2.5, 97.5])
        return f"{100 * point:+.0f} pts ({100 * lo:+.0f} to {100 * hi:+.0f})"

    lines = ["", "## Uncertainty", "",
             f"95% intervals from a bootstrap over questions ({BOOT_N} resamples of the "
             f"{len(ids)} questions, all attempts of a question kept together).", "",
             "| Run | Accuracy (95% interval) |", "|---|---:|"]
    for tag in tags:
        d = df[df["tag"] == tag]
        c = col[(d["model"].iloc[0], d["mode"].iloc[0])]
        lines.append(f"| {tag} | {ci(boot[:, c], arr[:, c].mean())} |")
    models = list(dict.fromkeys(df["model"]))
    modes = set(df["mode"])
    effects = []
    if {"schema", "notes"} <= modes:
        for m in models:
            if (m, "notes") in col and (m, "schema") in col:
                a, b = col[(m, "schema")], col[(m, "notes")]
                effects.append((f"Data dictionary, {m.split('/')[-1]}",
                                gap(boot[:, b] - boot[:, a], arr[:, b].mean() - arr[:, a].mean())))
    if len(models) == 2:
        small, big = sorted(models, key=lambda m: acc_of(df, m, "schema"))
        for mode in ("schema", "notes"):
            if (small, mode) in col and (big, mode) in col:
                a, b = col[(small, mode)], col[(big, mode)]
                effects.append((f"Bigger model ({big.split('/')[-1]} vs {small.split('/')[-1]}), "
                                f"{mode}", gap(boot[:, b] - boot[:, a],
                                               arr[:, b].mean() - arr[:, a].mean())))
    if effects:
        lines += ["", "| Change | Effect on accuracy (95% interval) |", "|---|---:|"]
        lines += [f"| {name} | {val} |" for name, val in effects]
        lines += ["", "An interval that includes 0 means the change could be noise at this sample size."]
    return lines


def trap_lines(df):
    """Accuracy on the questions behind each kind of data trap, with and without notes."""
    import re
    qs = {q["id"]: q for q in json.load(open(os.path.join(ROOT, "questions", "questions.json"),
                                             encoding="utf-8"))}
    rows = []
    for label, pat in TRAP_TYPES:
        ids = [i for i, q in qs.items() if q.get("trap") and re.search(pat, q["trap"], re.I)]
        d = df[df["id"].isin(ids)]
        if not len(d):
            continue
        cells = [pct(d[d["mode"] == m]["ok"].mean()) if (d["mode"] == m).any() else "-"
                 for m in ("schema", "notes")]
        rows.append(f"| {label} | {len(ids)} | " + " | ".join(cells) + " |")
    return ["", "## Which data traps caused the errors", "",
            "Questions are grouped by the trap written in `questions.json` (a question can have "
            "two). Accuracy is pooled over all models and attempts.", "",
            "| Trap | Questions | Schema only | With notes |", "|---|---:|---:|---:|"] + rows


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
    title = "A one-page data dictionary beat a bigger model"
    gains = 100 * (acc["notes"] - acc["schema"])
    sub = "Share of answers correct, 50 IPL questions x 3 attempts per setup"
    sub += f". Data dictionary: +{gains.min():.0f} to +{gains.max():.0f} pts for every model."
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


def cause_lines(df):
    """What went wrong in each wrong answer, from the root_cause column (src/label_causes.py)."""
    w = df[(df["is_wrong"] == 1) & (df["root_cause"] != "")]
    if not len(w):
        return []
    cnt = w.groupby("root_cause").size().sort_values(ascending=False)
    lines = ["", "## Root causes of wrong answers", "",
             f"{len(w)} wrong answers across all runs, each given one cause by reading its SQL "
             "against the verified SQL (`src/label_causes.py`).", "",
             "| Cause | What went wrong | Wrong answers | Share | Schema only | With notes |",
             "|---|---|---:|---:|---:|---:|"]
    for cause, n in cnt.items():
        sub = w[w["root_cause"] == cause]
        lines.append(f"| {cause} | {CAUSES.get(cause, '')} | {n} | {pct(n / len(w))} | "
                     f"{(sub['mode'] == 'schema').sum()} | {(sub['mode'] == 'notes').sum()} |")
    return lines


def chart_causes(df, path):
    w = df[(df["is_wrong"] == 1) & (df["root_cause"] != "")]
    if not len(w):
        return False
    cnt = w.groupby("root_cause").size().sort_values()
    fig, ax = plt.subplots(figsize=(8, 0.9 + 0.38 * len(cnt)))
    ys = list(range(len(cnt)))
    ax.barh(ys, cnt.values, color=SERIES[0], height=0.62)
    for y, v in zip(ys, cnt.values):
        ax.text(v + 1, y, f"{v}", va="center", fontsize=9, color=TEXT)
    ax.set_yticks(ys, [SHORT.get(c, c) for c in cnt.index], fontsize=9, color=TEXT)
    ax.set_xlim(0, cnt.max() * 1.12)
    ax.set_xlabel("Wrong answers (all runs)", color=MUTED)
    ax.set_title("What the wrong answers got wrong", loc="left", color=TEXT, fontweight="bold")
    style(ax)
    fig.tight_layout()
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

    lines += uncertainty_lines(df, tags)
    lines += trap_lines(df)
    lines += cause_lines(df)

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
    if chart_causes(df, os.path.join(CHARTS, "root_causes.png")):
        lines += ["", "![Root causes](charts/root_causes.png)"]
    if chart_headline(df, os.path.join(CHARTS, "headline.png")):
        lines += ["", "![Documentation vs model size](charts/headline.png)"]
    lines += ["", "![Accuracy by question type](charts/accuracy_by_category.png)", "",
              "![Outcomes](charts/outcomes.png)"]
    out = os.path.join(ROOT, "results", "summary.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"Wrote {out} and charts in {CHARTS}")


if __name__ == "__main__":
    main()
