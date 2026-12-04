"""Render each exported report page and verify localized extractable text."""

import argparse
from pathlib import Path

import pypdfium2 as pdfium

EXPECTED = {
    "en": ("Your personality profile", "Facet analysis"),
    "ru": ("Ваш профиль личности", "Анализ граней"),
    "kk": ("Тұлғалық бейініңіз", "Қырларды талдау"),
}


def run(folder):
    for lang, terms in EXPECTED.items():
        pdf = pdfium.PdfDocument(str(folder / f"report-sample-{lang}.pdf"))
        total_text = []
        for index, page in enumerate(pdf, 1):
            total_text.append(page.get_textpage().get_text_range())
            page.render(scale=1.15).to_pil().save(folder / f"report-{lang}-page-{index}.png")
        normalized = " ".join(" ".join(total_text).split())
        assert len(pdf) >= 2 and all(word in normalized for word in terms), lang
        assert "\ufffd" not in " ".join(total_text), lang
        print(lang, len(pdf), "rendered and text-verified pages")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    run(cli.parse_args().output)
