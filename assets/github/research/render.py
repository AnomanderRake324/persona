"""Render the README's research figures from the published aggregate artifacts."""

import json
import re
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUTPUT = Path(__file__).resolve().parent
RESULTS = OUTPUT.parents[2] / "research" / "results" / "v02"
PAPER = "#f6f3ee"
INK = "#292533"
MUTED = "#645b70"
GRID = "#dbd1e1"
ACCENT = "#605082"
STRATEGIES = [
    ("full", "Full fixed", "o"),
    ("random", "Random fixed", "v"),
    ("stratified", "Stratified fixed", "^"),
    ("optimized", "Optimized fixed", "s"),
    ("fisher", "Fisher CAT", "+"),
    ("posterior_information", "Posterior information CAT", "x"),
    ("persona", "PERSONA CAT", "D"),
]

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": GRID,
        "axes.facecolor": PAPER,
        "figure.facecolor": PAPER,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "svg.fonttype": "path",
        "svg.hashsalt": "persona-v0.2-research-figures",
    }
)


def load(filename):
    return json.loads((RESULTS / filename).read_text(encoding="utf-8"))


def publish(figure, name):
    path = OUTPUT / name
    figure.savefig(path, metadata={"Date": None, "Creator": "PERSONA"})
    plt.close(figure)
    svg = path.read_text(encoding="utf-8")
    svg = re.sub(
        r' d="([^"]+)"', lambda match: ' d="' + " ".join(match[1].split()) + '"', svg
    )
    path.write_text(svg, encoding="utf-8", newline="\n")


def chart_style(ax, axis="y"):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, linewidth=0.7)
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.tick_params(length=0, pad=5)


def header(figure, title, subtitle):
    figure.text(0.055, 0.91, title, fontsize=20, weight="bold")
    figure.text(0.055, 0.845, subtitle, fontsize=11, color=MUTED)


def item_curves():
    parameters = load("grm-C.json")
    item = next(item for item in parameters["items"] if item["id"] == "neo120-C1-01")
    theta = np.linspace(-4, 4, 401)
    thresholds = np.asarray(item["thresholds"])
    cumulative = 1 / (
        1 + np.exp(-item["discrimination"] * (theta[:, None] - thresholds))
    )
    tails = np.column_stack((np.ones(len(theta)), cumulative, np.zeros(len(theta))))
    probabilities = -np.diff(tails, axis=1)
    colors = ("#503b74", "#8867a7", "#aa5f70", "#427477", "#504959")
    styles = ("-", "--", "-.", ":", "-")
    figure, ax = plt.subplots(figsize=(11, 4.8))
    header(
        figure,
        "Response probabilities for one archival item",
        "Conscientiousness · neo120-C1-01 · five keyed categories",
    )
    for i, (color, style) in enumerate(zip(colors, styles, strict=True)):
        ax.plot(
            theta,
            probabilities[:, i],
            label=str(i + 1),
            color=color,
            linestyle=style,
            linewidth=2.3,
        )
    chart_style(ax)
    ax.set(
        xlabel="Latent trait (θ)",
        ylabel="Response probability",
        xlim=(-4, 4),
        ylim=(0, 1.02),
    )
    ax.set_yticks(np.arange(0, 1.01, 0.25), ["0", "0.25", "0.50", "0.75", "1.00"])
    ax.legend(title="Keyed category", ncols=5, loc="upper center", frameon=False)
    figure.subplots_adjust(left=0.092, right=0.945, top=0.758, bottom=0.15)
    publish(figure, "item-curves.svg")


def comparisons():
    datasets = [
        (
            "Synthetic simulation",
            "Generating traits",
            load("adaptive-synthetic.json")["summary"],
        ),
        (
            "Held-out archival replay",
            "Shared-item full-bank EAP",
            load("adaptive-empirical.json")["summary"],
        ),
    ]

    figure, axes = plt.subplots(1, 2, figsize=(11, 5.4), sharey=True)
    header(
        figure,
        "Assessment length and error",
        "Recorded mean item counts and RMSE across paired runs",
    )
    for ax, (title, reference, summary) in zip(axes, datasets, strict=True):
        ax.set_title(
            title + "\nReference: " + reference,
            loc="left",
            fontsize=12,
            weight="semibold",
            pad=11,
        )
        for key, label, marker in STRATEGIES:
            row = summary[key]
            emphasized = key in {"persona", "optimized"}
            ax.scatter(
                row["mean_length"],
                row["rmse"],
                marker=marker,
                s=64 if emphasized else 46,
                c=ACCENT if emphasized else "#7E7785",
                linewidths=1.1,
                label=label,
                zorder=4 if emphasized else 3,
            )
        ax.set(xlim=(23, 127), ylim=(-0.025, 0.465), xlabel="Mean administered items")
        ax.set_xticks((30, 40, 60, 80, 100, 120))
        chart_style(ax, "both")
    axes[0].set_ylabel("Root mean square error")
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(
        handles,
        labels,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.018),
        frameon=False,
        ncols=4,
        fontsize=9.5,
    )
    figure.subplots_adjust(left=0.093, right=0.95, top=0.721, bottom=0.235, wspace=0.26)
    publish(figure, "length-error.svg")

    figure, axes = plt.subplots(1, 2, figsize=(11, 5.2), sharey=True)
    header(
        figure,
        "Adaptive and fixed-form benchmarks",
        "RMSE by strategy · within-panel comparisons use the same reference",
    )
    ticks = list(range(len(STRATEGIES)))
    for ax, (title, reference, summary) in zip(axes, datasets, strict=True):
        ax.set_title(title, loc="left", fontsize=13, weight="bold", pad=12)
        values = [summary[key]["rmse"] for key, _, _ in STRATEGIES]
        ax.barh(
            ticks,
            values,
            color=[
                ACCENT if key == "persona" else "#b8adc3" for key, _, _ in STRATEGIES
            ],
            height=0.56,
        )
        for i, value in enumerate(values):
            annotation = "0 (reference)" if value == 0 else f"{value:.3f}"
            ax.text(value + 0.009, i, annotation, va="center", fontsize=10)
        ax.set(xlim=(0, 0.49), xlabel="RMSE")
        ax.set_xticks((0, 0.1, 0.2, 0.3, 0.4))
        chart_style(ax, "x")
    axes[0].set_yticks(ticks, [label for _, label, _ in STRATEGIES])
    axes[0].invert_yaxis()
    figure.subplots_adjust(left=0.23, right=0.956, top=0.742, bottom=0.15, wspace=0.26)
    publish(figure, "benchmarks.svg")


if __name__ == "__main__":
    item_curves()
    comparisons()
