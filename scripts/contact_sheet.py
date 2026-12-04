"""Lay out a reviewed 17-character contact sheet using the runtime artwork."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "apps/web/public/assets"
FONTS = ROOT / "backend/app/report_fonts"


def sheet(output):
    manifest = json.loads((ROOT / "assets/manifest.json").read_bytes())
    entries = manifest["characters"]
    assert len(entries) == 17
    page = Image.new("RGBA", (2010, 1210), "#f3eff9")
    draw = ImageDraw.Draw(page)
    title = ImageFont.truetype(str(FONTS / "NotoSans-Bold.ttf"), 50)
    subtitle = ImageFont.truetype(str(FONTS / "NotoSans-Regular.ttf"), 20)
    label = ImageFont.truetype(str(FONTS / "NotoSans-Bold.ttf"), 22)
    secondary = ImageFont.truetype(str(FONTS / "NotoSans-Regular.ttf"), 17)
    draw.text((42, 32), "PERSONA Character Studio", font=title, fill="#271c44")
    draw.text(
        (44, 101),
        "17 editorial characters  /  Original 2D editorial illustrations  /  Selected by the user",
        font=subtitle,
        fill="#5a4b73",
    )
    for index, item in enumerate(entries):
        col, row = index % 6, index // 6
        row_padding = 164 if row == 2 else 0
        x, y = 32 + 327 * col + row_padding, 150 + 345 * row
        draw.rounded_rectangle(
            (x, y, x + 311, y + 322),
            radius=20,
            fill="#ffffff",
            outline="#e0d7ed",
            width=2,
        )
        full = Image.open(PUBLIC / "characters/full-body" / (item["id"] + ".webp")).convert("RGBA")
        mask = full.getchannel("A").point(lambda p: 255 if p > 132 else 0)
        box = mask.getbbox()
        if not box:
            raise ValueError(f"No visible artwork for {item['id']}")
        x0, y0, x1, y1 = box
        full = full.crop(
            (
                max(0, x0 - 22),
                max(0, y0 - 12),
                min(full.width, x1 + 22),
                min(full.height, y1 + 30),
            )
        )
        full.thumbnail((145, 243), Image.Resampling.LANCZOS)
        page.alpha_composite(full, (x + 21 + (145 - full.width) // 2, y + 17 + (243 - full.height) // 2))
        portrait = Image.open(PUBLIC / "characters/portraits" / (item["id"] + ".webp")).convert("RGBA")
        portrait.thumbnail((132, 132), Image.Resampling.LANCZOS)
        draw.rounded_rectangle((x + 162, y + 47, x + 293, y + 180), radius=16, fill="#efe9f7")
        page.alpha_composite(portrait, (x + 162, y + 47))
        draw.text((x + 16, y + 263), item["name"], font=label, fill="#2c204b")
        highlight = item["accessory"].replace("none", "neutral default")
        draw.text((x + 16, y + 290), highlight, font=secondary, fill="#625577")
    output.parent.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    sheet(cli.parse_args().out)
