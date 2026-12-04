"""Verify the archived mapping against the author workbook (requires xlrd)."""

import argparse
import json
import re
import unicodedata
from hashlib import sha256
from pathlib import Path

import xlrd

ROOT = Path(__file__).resolve().parents[1]


def canonical(wording: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFKC", wording).casefold() if char.isalnum())


def verify(workbook: Path, codebook: Path) -> None:
    bank_file = ROOT / "datasets" / "original" / "ipip-neo-120.1.0.0.json"
    bank = json.loads(bank_file.read_bytes())
    mapping = json.loads((ROOT / "research/config/johnson-ipip120-map.json").read_bytes())
    for name, source in (
        ("pinned_bank_sha256", bank_file),
        ("author_key_sha256", workbook),
        ("codebook_sha256", codebook),
    ):
        if sha256(source.read_bytes()).hexdigest() != mapping[name]:
            raise ValueError(f"{name} failed its source digest check")
    by_code = {
        (item["facet"], item["direction"], canonical(item["wording"])): item["id"] for item in bank["items"]
    }
    sheet = xlrd.open_workbook(workbook).sheet_by_index(0)
    if sheet.row_values(0) != ["Full#", "Short#", "Sign", "Key", "Facet", "Item"]:
        raise ValueError("Unexpected author workbook columns")
    actual = {}
    for row in range(1, sheet.nrows):
        _, short, sign, facet, _, wording = sheet.row_values(row)
        if not isinstance(short, float) or short <= 0:
            continue
        position = int(short)
        key = re.fullmatch(r"([+-])([OCEAN][1-6])", sign.strip())
        if key is None or key[2] != facet or position in actual or short != position:
            raise ValueError("Unexpected source scoring key")
        actual[position] = by_code.get((facet, 1 if key[1] == "+" else -1, canonical(wording)))
    if set(actual) != set(range(1, 121)) or [actual[i] for i in range(1, 121)] != mapping["positions"]:
        raise ValueError("Archive item positions or scoring keys did not reproduce")
    unmatched = [number for number in actual if actual[number] is None]
    if unmatched != [58]:
        raise ValueError("Unexpected mismatch coverage")
    print("Verified 119 of 120 archived item positions and keys; position 58 is a wording variant.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--codebook", type=Path, required=True)
    options = parser.parse_args()
    verify(options.workbook, options.codebook)
