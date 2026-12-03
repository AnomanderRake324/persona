"""Render aggregate-only publication figures. Requires matplotlib."""

import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1] / "research/results/v02"
OUT = ROOT / "figures"
LABELS = {
    "full": "Full fixed",
    "random": "Random short",
    "stratified": "Stratified short",
    "optimized": "Optimized short",
    "fisher": "Fisher CAT",
    "posterior_information": "Posterior-information CAT",
    "persona": "PERSONA CAT",
}


def load(name):
    return json.loads((ROOT / name).read_bytes())


def save(fig, name):
    for extension in ("svg", "png"):
        fig.savefig(OUT / f"{name}.{extension}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.spines.right": False,
            "axes.spines.top": False,
        }
    )
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5), sharex=True)
    for ax, kind, title in zip(
        axes,
        ("synthetic", "empirical"),
        ("Synthetic latent-trait error", "Archival agreement with full-bank EAP"),
        strict=True,
    ):
        report = load(f"adaptive-{kind}.json")["summary"]
        ys = np.arange(len(LABELS))
        for i, key in enumerate(LABELS):
            stat = report[key]
            mean = stat["rmse"]
            interval = stat["seed_bootstrap_rmse_interval"]
            ax.errorbar(
                mean,
                i,
                xerr=[[max(0, mean - interval[0])], [max(0, interval[1] - mean)]],
                color="#5d3ead",
                capsize=3,
                fmt="o",
            )
            ax.text(
                0.49,
                i,
                f"{stat['mean_length']:.1f} items",
                va="center",
                fontsize=8,
                color="#4e4770",
            )
        ax.set(
            yticks=ys,
            yticklabels=list(LABELS.values()),
            xlim=(-0.015, 0.63),
            title=title,
            xlabel="Mean seed-level RMSE",
        )
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=0.22)
    fig.suptitle("Adaptive and fixed strategies across 20 paired seeds", weight="bold")
    fig.tight_layout()
    save(fig, "adaptive-comparison")

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    for domain, color in zip("OCEAN", ["#5d3ead", "#29776b", "#9a5b20", "#ad4567", "#5270a5"], strict=True):
        values = load(f"grm-{domain}.json")["test_information"]
        ax.plot(
            [v["theta"] for v in values],
            [v["conditional_se"] for v in values],
            color=color,
            marker=".",
            label=f"{domain} (23 mapped items)" if domain == "O" else domain,
        )
    ax.set(
        title="Archival GRM conditional precision",
        xlabel="Model theta",
        ylabel="Conditional standard error",
    )
    ax.legend(frameon=False)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    save(fig, "archival-precision")


if __name__ == "__main__":
    main()
