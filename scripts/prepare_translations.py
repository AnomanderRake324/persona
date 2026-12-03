"""Build separately pinned draft adaptations from the aligned bilingual sources."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "datasets"
DRAFT = ROOT / "translated"
SOURCES = dict(
    zip(
        "ACOEN",
        (
            "agreeableness",
            "conscientiousness",
            "openness",
            "extraversion",
            "neuroticism",
        ),
        strict=True,
    )
)
SCALES = {
    "ru": [
        "Совсем не похоже",
        "Скорее не похоже",
        "Ни похоже, ни не похоже",
        "Скорее похоже",
        "Очень похоже",
    ],
    "kk": [
        "Мүлде сәйкес емес",
        "Көбіне сәйкес емес",
        "Бейтарап",
        "Көбіне сәйкес",
        "Толық сәйкес",
    ],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(payload):
    return (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def generate():
    raw = (ROOT / "original" / "ipip-neo-300.1.0.0.json").read_bytes()
    donors = json.loads(raw)["items"]
    table = {}
    for domain, name in SOURCES.items():
        rows = sorted(
            (item for item in donors if item["id"].split("-")[-2][0] == domain),
            key=lambda row: row["id"],
        )
        translated = (DRAFT / f"{name}.v0.2.tsv").read_text(encoding="utf-8").splitlines()
        for row, pair in zip(rows, translated, strict=True):
            langs = pair.split("|")
            if len(langs) != 2 or any(not text.strip() or len(text) > 400 for text in langs):
                raise ValueError(f"Invalid draft for {row['id']}")
            table[
                (
                    row["wording"],
                    row["facet"] if "facet" in row else row["id"].split("-")[-2],
                )
            ] = langs
            table[row["wording"]] = langs
    manifest = {}
    files = {}
    for source in sorted((ROOT / "original").glob("ipip-neo-*.json")):
        bank = json.loads(source.read_bytes())
        for index, (language, scale) in enumerate(SCALES.items()):
            packed = {
                "instrument": bank["instrument"],
                "base_version": bank["version"],
                "source_sha256": sha(source.read_bytes()),
                "language": language,
                "adaptation_version": "0.2.0-draft.1",
                "status": "draft",
                "method": "machine-assisted provisional rendering; independent review pending",
                "response_scale": scale,
                "items": {row["id"]: table[row["wording"]][index] for row in bank["items"]},
            }
            name = f"{bank['instrument']}.{language}.draft.json"
            files[name] = encode(packed)
            manifest[name] = sha(files[name])
    files["manifest.json"] = encode(manifest)
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, data in generate().items():
        path = DRAFT / name
        if args.check:
            if path.read_bytes() != data:
                raise SystemExit(f"Translation mismatch: {name}")
        else:
            path.write_bytes(data)
    print("Verified both complete RU/KK overlays")
