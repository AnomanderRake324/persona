"""Fit an identified, research-only graded response artifact from reviewed CSV data."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from app.psychometrics.instrument import registry

from .irt import Calibration, calibrate
from .validation import ingest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--artifact-version", required=True)
    parser.add_argument("--domain", choices=list("OCEAN"), required=True)
    parser.add_argument("--provenance", choices=["synthetic", "empirical-research"], required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    bank = registry()[(config["instrument"], config["version"])][0]
    matrix, _, flow = ingest(args.csv, bank, config.get("column_map"), args.domain)
    if len(matrix) < 100:
        parser.error("At least 100 complete responses are required for this CLI")
    selected = [(i.id, i.facet) for i in bank.items if i.domain == args.domain]
    items, optimizer = calibrate(matrix[[i for i, _ in selected]].to_numpy(), selected)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    diagnostics = asdict(
        Calibration(args.artifact_version, args.provenance, flow["dataset_sha256"], tuple(items))
    )
    args.out.with_suffix(".fit.json").write_text(
        json.dumps({"optimizer": optimizer, "flow": flow}, indent=2) + "\n",
        encoding="utf-8",
    )
    if not optimizer["converged"]:
        raise SystemExit("Optimizer did not converge. Diagnostics saved; no calibration artifact written.")
    args.out.write_text(json.dumps(diagnostics, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
