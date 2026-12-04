"""Record declared installed Python and locked npm licenses for release review."""

import importlib.metadata
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def python_inventory():
    out = []
    for distribution in importlib.metadata.distributions():
        m = distribution.metadata
        value = m.get("License-Expression") or m.get("License", "").strip()
        if not value or len(value) > 200 or "\n" in value:
            value = "; ".join(
                c.rsplit(" :: ", 1)[-1] for c in m.get_all("Classifier", []) if c.startswith("License ::")
            )
        out.append(
            {
                "name": m["Name"],
                "version": m["Version"],
                "declared_license": value or "manual review",
            }
        )
    return sorted(out, key=lambda row: row["name"].lower())


def npm_inventory():
    lock = json.loads((ROOT / "apps/web/package-lock.json").read_bytes())
    named = {}
    for path, info in lock["packages"].items():
        if not path or "version" not in info:
            continue
        name = path.split("node_modules/")[-1]
        named[(name, info["version"])] = {
            "name": name,
            "version": info["version"],
            "declared_license": info.get("license", "manual review"),
            "development": bool(info.get("dev")),
        }
    return sorted(named.values(), key=lambda row: (row["name"], row["version"]))


if __name__ == "__main__":
    record = {"python": python_inventory(), "npm": npm_inventory()}
    record["summaries"] = {
        ecosystem: dict(Counter(row["declared_license"] for row in values))
        for ecosystem, values in record.items()
    }
    (ROOT / "security/reports/declared-licenses.json").write_bytes(
        (json.dumps(record, indent=2) + "\n").encode()
    )
    print({ecosystem: len(record[ecosystem]) for ecosystem in ("python", "npm")})
