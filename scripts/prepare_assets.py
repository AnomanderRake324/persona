"""Validate original 2D illustrations and publish the versioned runtime assets."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from editorial_illustrations import CHARACTERS
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "apps" / "web" / "public" / "assets"
VECTORS = ROOT / "assets" / "character-vectors"
DOMAINS = {
    "O": ("#7650b5", "M10 32 L24 6 L38 32 L24 42 Z"),
    "C": ("#326e65", "M9 12 H39 V36 H9 Z M17 25 L22 30 L32 18"),
    "E": ("#966424", "M8 25 H18 L22 9 L28 39 L32 23 H40"),
    "A": (
        "#a54668",
        "M24 39 L9 24 Q4 12 16 10 Q21 10 24 15 Q28 10 33 10 Q44 13 39 24 Z",
    ),
    "N": ("#536c9a", "M24 7 L41 24 L24 41 L7 24 Z M16 25 H21 L24 17 L28 31 L32 23"),
}


def svg(path, color):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" rx="13" fill="{color}" fill-opacity=".12"/><path d="{path}" fill="none" stroke="{color}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def checked_render(path, minimum):
    with Image.open(path) as source:
        source.load()
        if source.mode != "RGBA":
            raise ValueError(f"Render lacks an alpha channel: {path.name}")
        image = source.copy()
    alpha = image.getchannel("A")
    if min(image.size) < minimum or alpha.getextrema() != (0, 255):
        raise ValueError(f"Expected a high-resolution transparent render: {path.name}")
    silhouette = alpha.point(lambda value: 255 if value > 224 else 0).getbbox()
    if not silhouette:
        raise ValueError(f"No opaque subject: {path.name}")
    left, top, right, bottom = silhouette
    # Portraits intentionally crop the torso below the neckline.
    full_body = path.stem.endswith("-full")
    if top <= 2 or (full_body and (left <= 2 or right >= image.width - 2 or bottom >= image.height - 2)):
        raise ValueError(f"Subject overlaps the frame boundary: {path.name}")
    return image


def outputs(editorial):
    for name in (
        "characters/portraits",
        "characters/full-body",
        "domains",
        "facets",
        "assessments",
        "onboarding",
        "illustrations",
        "backgrounds",
        "research",
        "social",
        "branding",
        "icons",
    ):
        (PUBLIC / name).mkdir(parents=True, exist_ok=True)
    renders = {}
    for character in CHARACTERS:
        for destination, pose, minimum in (("full-body", "full", 700), ("portraits", "portrait", 480)):
            image = checked_render(editorial / f"{character.id}-{pose}.png", minimum)
            renders[character.id, destination] = image
    for (slug, destination), image in renders.items():
        image.save(PUBLIC / f"characters/{destination}" / f"{slug}.webp", quality=90, method=4)
    for domain, (color, pattern) in DOMAINS.items():
        (PUBLIC / "domains" / f"{domain.lower()}.svg").write_text(svg(pattern, color), encoding="utf-8")
        for i in range(1, 7):
            offset = 8 + 4 * i
            geometry = f"M9 35 L{offset} {7 + i} L39 35 Z M{11 + i} 26 H{30 + i} M23 31 L{offset} 15"
            (PUBLIC / "facets" / f"{domain.lower()}{i}.svg").write_text(
                svg(geometry, color), encoding="utf-8"
            )
    for folder, name, domain in (
        ("branding", "mark", "O"),
        ("icons", "app", "O"),
        ("assessments", "standard", "E"),
        ("assessments", "extended", "C"),
        ("onboarding", "start", "O"),
        ("illustrations", "completed", "C"),
        ("illustrations", "empty", "A"),
        ("illustrations", "recover", "N"),
        ("illustrations", "report", "E"),
        ("research", "calibration", "N"),
        ("research", "adaptive", "O"),
        ("social", "template", "A"),
        ("backgrounds", "facet-grid", "O"),
    ):
        color, path = DOMAINS[domain]
        (PUBLIC / folder / (name + ".svg")).write_text(svg(path, color), encoding="utf-8")
    hero = Image.new("RGBA", (850, 460))
    grid = ImageDraw.Draw(hero)
    for i in range(21):
        x = 28 + i * 40
        for j in range(10):
            y = 28 + j * 38
            grid.ellipse((x, y, x + 3, y + 3), fill=(176, 157, 220, 119))
    for x, y, slug in (
        (25, 23, "architect"),
        (496, 29, "creator"),
        (254, -14, "investigator"),
    ):
        original = Image.open(PUBLIC / "characters/full-body" / f"{slug}.webp").convert("RGBA")
        alpha = original.getchannel("A").point(lambda value: 255 if value > 120 else 0)
        bounds = alpha.getbbox()
        if bounds:
            x0, y0, x1, y1 = bounds
            original = original.crop(
                (
                    max(0, x0 - 35),
                    max(0, y0 - 32),
                    min(original.width, x1 + 35),
                    min(original.height, y1 + 45),
                )
            )
        original.thumbnail((225, 390), Image.Resampling.LANCZOS)
        hero.alpha_composite(
            original,
            (x + (320 - original.width) // 2, y + (390 - original.height) // 2),
        )
    hero.save(PUBLIC / "illustrations" / "hero.webp", quality=89, method=5)
    (ROOT / "apps" / "web" / "app" / "icon.svg").write_text(
        svg(DOMAINS["O"][1], DOMAINS["O"][0]), encoding="utf-8"
    )


def catalog():
    files = [*PUBLIC.rglob("*"), *VECTORS.glob("*.svg"), *(ROOT / "backend/app/report_fonts").glob("*")]
    assets = []
    for file in sorted(p for p in files if p.is_file()):
        font = file.suffix in (".ttf", ".txt")
        studio = (
            "characters" in file.relative_to(ROOT).parts or file.parent == VECTORS or file.name == "hero.webp"
        )
        generator = "scripts/editorial_illustrations.py" if studio else "scripts/prepare_assets.py"
        assets.append(
            {
                "path": file.relative_to(ROOT).as_posix(),
                "format": file.suffix[1:],
                "bytes": file.stat().st_size,
                "sha256": sha256(file.read_bytes()).hexdigest(),
                "author": "Noto Project authors" if font else "PERSONA",
                "source": "https://github.com/notofonts/noto-fonts" if font else generator,
                "license": "OFL-1.1" if font else "Apache-2.0",
                "attribution": "bundled font copyright and OFL notice" if font else "repository notice",
                "modifications": "none"
                if font
                else "authored vector illustration or compressed WebP derivative",
            }
        )
    manifest = {
        "version": "persona-assets-0.2.0-editorial-2d",
        "medium": "original 2D editorial vector illustration",
        "assets": assets,
        "characters": [
            {
                "id": c.id,
                "name": c.name,
                "role": c.role,
                "accessory": c.prop,
                "portrait": f"/assets/characters/portraits/{c.id}.webp",
                "full_body": f"/assets/characters/full-body/{c.id}.webp",
                "portrait_source": f"assets/character-vectors/{c.id}-portrait.svg",
                "full_body_source": f"assets/character-vectors/{c.id}-full.svg",
            }
            for c in CHARACTERS
        ],
    }
    return (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--editorial", type=Path, help="Transparent 2D raster staging directory")
    args = parser.parse_args()
    dst = ROOT / "assets" / "manifest.json"
    dst.parent.mkdir(exist_ok=True)
    registry = ROOT / "apps/web/lib/character-registry.json"
    if not args.check:
        if args.editorial is None:
            parser.error("Supply --editorial from rasterize-characters.mjs")
        outputs(args.editorial)
    manifest = catalog()
    characters = json.loads(manifest)["characters"]
    web_data = [
        {key: entry[key] for key in ("id", "name", "portrait", "full_body")}
        for entry in sorted(characters, key=lambda row: row["id"] != "neutral")
    ]
    web_bytes = (json.dumps(web_data, indent=2) + "\n").encode()
    if args.check:
        if dst.read_bytes() != manifest or registry.read_bytes() != web_bytes:
            raise SystemExit("Asset checksums or character registry changed")
    else:
        dst.write_bytes(manifest)
        registry.write_bytes(web_bytes)
    print(len(json.loads(manifest)["assets"]), "checksummed assets")
