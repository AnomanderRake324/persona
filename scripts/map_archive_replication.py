"""Verify intersection of original 120 and 300 item positions in Johnson's workbook."""

import argparse
import hashlib
import json
import re
from pathlib import Path

import xlrd
from verify_archive_mapping import canonical

ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    a = parser.parse_args()
    prior = json.loads((ROOT / "research/config/johnson-ipip120-map.json").read_bytes())
    if hashlib.sha256(a.workbook.read_bytes()).hexdigest() != prior["author_key_sha256"]:
        raise ValueError("Workbook bytes do not match the archive mapping")
    longform = json.loads((ROOT / "datasets/original/ipip-neo-300.1.0.0.json").read_bytes())["items"]
    exact = {(i["facet"], i["direction"], canonical(i["wording"])): i["id"] for i in longform}
    rows = xlrd.open_workbook(a.workbook).sheet_by_index(0)
    ids = {}
    for index in range(1, rows.nrows):
        full, short, signed, facet, _, wording = rows.row_values(index)
        if not isinstance(short, float) or not 1 <= short <= 120:
            continue
        item = prior["positions"][int(short) - 1]
        if item is None:
            continue
        parsed = re.fullmatch(r"([+-])([OCEAN][1-6])", signed.strip())
        if not parsed or parsed[2] != facet:
            raise ValueError("Unrecognized published key")
        mapped = exact.get((facet, 1 if parsed[1] == "+" else -1, canonical(wording)))
        if mapped:
            ids[item] = {"archive_300_position": int(full), "installed_300_id": mapped}
    if len(ids) != 119 or len({p["archive_300_position"] for p in ids.values()}) != 119:
        raise ValueError(f"Expected 119 exact common items, got {len(ids)}")
    output = {"author_key_sha256": prior["author_key_sha256"], "matches": ids}
    blob = (json.dumps(output, indent=2, sort_keys=True) + "\n").encode()
    path = ROOT / "research/config/johnson-overlap.json"
    if a.write:
        path.write_bytes(blob)
    elif path.read_bytes() != blob:
        raise ValueError("Stored overlap mapping differs from the original workbook")
    print("Verified 119 exactly mapped common item positions")
