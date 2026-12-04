"""Convert the pinned Johnson archival prefix without case or demographic columns."""

import argparse
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from app.psychometrics.instrument import registry

ARCHIVE_SHA256 = "b01a76bce164bc6a98ef8a6891ddb478870b4b6e598223abd2bcf217694c4bab"
MAP = Path(__file__).with_name("config") / "johnson-ipip120-map.json"


def convert(source: Path, destination: Path) -> dict:
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("The published prefix must match the analysis input digest")
    bank, digest = registry()[("ipip-neo-120", "1.0.0")]
    mapping = json.loads(MAP.read_bytes())
    if mapping["pinned_bank_sha256"] != digest:
        raise ValueError("Archive mapping is for a different item-bank version")
    positions = mapping["positions"]
    keyed = {item.id: item.direction for item in bank.items}
    matched = [item for item in positions if item is not None]
    if len(positions) != 120 or len(set(matched)) != 119 or set(matched) - set(keyed):
        raise ValueError("Unexpected archive mapping coverage")
    counts = Counter()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow([f"I{i + 1}" for i in range(len(positions))])
        for row in raw.splitlines()[:-1]:
            counts["complete_records_in_prefix"] += 1
            if len(row) != 151:
                raise ValueError("Unexpected fixed-record length")
            age = row[7:9].strip()
            if not age.isdigit() or not 18 <= int(age) <= 90:
                counts["excluded_by_age"] += 1
                continue
            result = []
            for item, value in zip(positions, row[31:], strict=True):
                response = value - ord("0")
                if item is None or response not in range(1, 6):
                    result.append("")
                else:
                    result.append(6 - response if keyed[item] == -1 else response)
            writer.writerow(result)
            counts["adult_records_mapped"] += 1
    return {
        **counts,
        "raw_prefix_sha256": ARCHIVE_SHA256,
        "mapping_sha256": sha256(MAP.read_bytes()).hexdigest(),
        "mapped_csv_sha256": sha256(destination.read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(convert(args.input, args.out), indent=2))


if __name__ == "__main__":
    main()
