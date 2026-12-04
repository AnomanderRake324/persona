"""Recreate the item banks from pinned public-domain IPIP scoring pages."""

import argparse
import hashlib
import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets"
SOURCES = {
    120: ("https://www.ipip.ori.org/30FacetNEO-PI-RItems.htm", "ipip120.html"),
    300: ("https://www.ipip.ori.org/newNEOFacetsKey.htm", "ipip300.html"),
}
DOMAINS = "NEOAC"


def clean(cell: str) -> str:
    return " ".join(html.unescape(re.sub("<[^>]+>", "", cell)).split())


def parse(path: Path, count: int) -> dict:
    page = path.read_bytes().decode("cp1252")
    # Split at facet headings that precede the keyed rows in the two source layouts.
    blocks = re.split(r"\b([NEOAC][1-6])\s*:\s*", page)
    items = []
    facets = {}
    for code, block in zip(blocks[1::2], blocks[2::2], strict=True):
        title = clean(re.split(r"<(?:table|/tr)\b", block, maxsplit=1, flags=re.IGNORECASE)[0])
        facets[code] = re.split(r"\s*\(", title, maxsplit=1)[0].strip().title()
        direction = None
        position = 0
        rows = re.findall(
            r"<tr\b[^>]*>\s*<td\b[^>]*>((?:(?!<td\b).)*?)</td>\s*"
            r"<td\b[^>]*>((?:(?!<td\b).)*?)</td>\s*</tr>",
            block,
            re.IGNORECASE | re.DOTALL,
        )
        for key, wording in rows:
            key, wording = clean(key), clean(wording)
            if "keyed" in key.lower():
                direction = 1 if key.startswith("+") else -1
            elif key:
                raise ValueError(f"Unexpected key marker: {key!r}")
            if not wording:
                continue
            if direction is None or "keyed" in wording.lower():
                raise ValueError(f"Unkeyed item in {code}")
            position += 1
            items.append(
                {
                    "id": f"neo{count}-{code}-{position:02d}",
                    "wording": wording,
                    "language": "en",
                    "domain": code[0],
                    "facet": code,
                    "direction": direction,
                    "translation_status": "original",
                    "calibration_status": "unavailable",
                }
            )
    expected = {f"{domain}{i}" for domain in DOMAINS for i in range(1, 7)}
    if set(facets) != expected or Counter(i["facet"] for i in items) != dict.fromkeys(expected, count // 30):
        raise ValueError(f"Unexpected facet/item counts in {path}: {Counter(i['facet'] for i in items)}")
    if len({i["wording"] for i in items}) != count:
        raise ValueError("Duplicate item wording")
    # Rotate domains within facet number, then repeat for the next item per facet.
    items.sort(
        key=lambda item: (
            item["id"][-2:],
            item["facet"][1],
            DOMAINS.index(item["domain"]),
        )
    )
    return {
        "instrument": f"ipip-neo-{count}",
        "version": "1.0.0",
        "name": f"IPIP-NEO-{count}",
        "framework": "big-five",
        "source": SOURCES[count][0],
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "license": "public-domain",
        "response_scale": [
            "Very inaccurate",
            "Moderately inaccurate",
            "Neither inaccurate nor accurate",
            "Moderately accurate",
            "Very accurate",
        ],
        "missing_policy": "complete-only-v1",
        "order": "persona-domain-interleave-v1",
        "facets": facets,
        "items": items,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify instead of writing")
    check = parser.parse_args().check
    files = {}
    for count, (_, name) in SOURCES.items():
        bank = parse(DATA / "sources" / name, count)
        files[f"original/ipip-neo-{count}.1.0.0.json"] = (
            json.dumps(bank, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        ).encode()
    hashes = {path: hashlib.sha256(body).hexdigest() for path, body in files.items()}
    files["original/manifest.json"] = (json.dumps(hashes, sort_keys=True, indent=2) + "\n").encode()
    for path, body in files.items():
        target = DATA / path
        if check:
            if target.read_bytes() != body:
                raise SystemExit(f"Integrity mismatch: {path}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
    print(
        f"Verified {len(hashes)} original instrument banks" if check else f"Imported {len(hashes)} item banks"
    )


if __name__ == "__main__":
    main()
