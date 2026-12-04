"""Paginated Unicode reports based exclusively on a private result snapshot."""

from functools import lru_cache
from io import BytesIO
from math import cos, pi, sin
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Polygon
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Table, TableStyle

from .psychometrics.instrument import Instrument
from .psychometrics.interpretation import build_interpretation
from .psychometrics.profile_strings import Locale, translate_profile

ROOT = Path(__file__).resolve().parent
DOMAINS = "OCEAN"
INK = colors.HexColor("#211938")
MUTED = colors.HexColor("#544976")
ACCENT = colors.HexColor("#5D3EAD")
SOFT = colors.HexColor("#F1EDF9")
WORDS = {
    "en": (
        "Your personality profile",
        "Executive summary",
        "Big Five domain scores",
        "Facet analysis",
        "Cross-trait patterns",
        "Methodology and provenance",
        "Response quality",
        "Saved AI reflection",
        "Scale position",
        "Raw score",
        "These positions span each scale's possible range. Population percentiles and personal confidence intervals are unavailable.",
        "Use these observations as prompts for reflection. Circumstances, language, and how you responded can affect the profile.",
        "Response patterns can reflect the situation or how you used the response scale.",
        "Unclassified",
        "No predefined contrast was flagged.",
        "Questionnaire language",
    ),
    "ru": (
        "Ваш профиль личности",
        "Краткий обзор",
        "Пять доменов",
        "Анализ граней",
        "Сочетания черт",
        "Методика и источники",
        "Качество ответов",
        "Сохранённое пояснение ИИ",
        "Положение на шкале",
        "Исходный балл",
        "Это положения в пределах возможного диапазона шкал. Популяционные процентили и индивидуальные доверительные интервалы недоступны.",
        "Используйте наблюдения для размышления. На профиль могут влиять обстоятельства, язык и способ ответа.",
        "Особенности ответов могут отражать обстановку или использование шкалы ответа.",
        "Без классификации",
        "Заданные сочетания не выделены.",
        "Язык опросника",
    ),
    "kk": (
        "Тұлғалық бейініңіз",
        "Қысқаша шолу",
        "Бес сала бойынша нәтиже",
        "Қырларды талдау",
        "Қасиеттердің үйлесімі",
        "Әдістеме мен дереккөздер",
        "Жауап сапасы",
        "Сақталған ЖИ түсіндірмесі",
        "Шкаладағы орны",
        "Бастапқы балл",
        "Бұл мәндер әр шкаланың мүмкін ауқымындағы орынды көрсетеді. Популяциялық пайыздық ранг пен жеке сенімділік аралығы берілмейді.",
        "Бақылауларды ойлануға пайдаланыңыз. Жағдай, тіл және жауап беру тәсілі бейінге әсер етуі мүмкін.",
        "Жауап үлгілері жағдайға немесе жауап шкаласын қолдануға байланысты болуы мүмкін.",
        "Жіктелмеген",
        "Алдын ала анықталған айқын үйлесім табылмады.",
        "Сауалнама тілі",
    ),
}


@lru_cache(maxsize=1)
def register_fonts():
    for alias, file in (("Noto", "Regular"), ("NotoBold", "Bold")):
        pdfmetrics.registerFont(TTFont(alias, str(ROOT / "report_fonts" / f"NotoSans-{file}.ttf")))


def radar(values):
    drawing = Drawing(130, 120)
    angles = [pi / 2 - 2 * pi * i / 5 for i in range(5)]

    def points(radii):
        return [
            coordinate
            for angle, r in zip(angles, radii, strict=True)
            for coordinate in (65 + r * cos(angle), 60 + r * sin(angle))
        ]

    for fraction in (0.25, 0.5, 0.75, 1):
        drawing.add(
            Polygon(
                points([51 * fraction] * 5),
                strokeColor=colors.HexColor("#B8A8D8"),
                fillColor=None,
                strokeWidth=0.6,
            )
        )
    edge = points([51] * 5)
    for x, y in zip(edge[::2], edge[1::2], strict=True):
        drawing.add(Line(65, 60, x, y, strokeColor=colors.HexColor("#B8A8D8"), strokeWidth=0.5))
    drawing.add(
        Polygon(
            points([51 * float(v) / 100 for v in values]),
            strokeColor=ACCENT,
            fillColor=colors.HexColor("#C5B3F0"),
            strokeWidth=2,
        )
    )
    return drawing


def report_pdf(
    bank: Instrument,
    result: dict,
    locale: Locale = "en",
    *,
    questionnaire="en",
    narrative: dict | None = None,
    avatar: str | None = None,
) -> bytes:
    register_fonts()
    w = WORDS[locale]
    profile = translate_profile(build_interpretation(result), locale)
    dest = BytesIO()
    doc = SimpleDocTemplate(
        dest,
        pagesize=A4,
        rightMargin=49,
        leftMargin=49,
        topMargin=42,
        bottomMargin=47,
        title="PERSONA | " + w[0],
        author="PERSONA",
    )
    body = ParagraphStyle("body", fontName="Noto", fontSize=10, leading=15, textColor=INK, spaceAfter=7)
    small = ParagraphStyle("small", parent=body, fontSize=9, leading=13, textColor=MUTED)
    h1 = ParagraphStyle("title", parent=body, fontName="NotoBold", fontSize=30, leading=37, spaceAfter=11)
    h2 = ParagraphStyle(
        "section",
        parent=body,
        fontName="NotoBold",
        fontSize=15,
        leading=21,
        spaceBefore=12,
        keepWithNext=True,
    )
    h3 = ParagraphStyle(
        "subsection",
        parent=body,
        fontName="NotoBold",
        fontSize=11,
        leading=16,
        spaceBefore=6,
        keepWithNext=True,
    )

    def paragraph(data, style=body):
        return Paragraph(escape(str(data)), style)

    story = [
        paragraph("PERSONA  /  " + bank.name, small),
        paragraph(w[0], h1),
        paragraph(
            f"{result['finalized_at'][:10]}  •  {bank.version}  •  {w[15]} {questionnaire.upper()}", small
        ),
    ]
    if (
        avatar
        and avatar.replace("-", "").isascii()
        and avatar.replace("-", "").isalpha()
        and len(avatar) <= 30
    ):
        image = (
            ROOT.parents[1]
            / "apps"
            / "web"
            / "public"
            / "assets"
            / "characters"
            / "portraits"
            / f"{avatar}.webp"
        )
        if image.is_file():
            story = [
                Table(
                    [[story, Image(str(image), width=108, height=108)]],
                    colWidths=[372, 124],
                    style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE")],
                    hAlign="LEFT",
                )
            ]
    story.extend([paragraph(w[1], h2), paragraph(w[10]), paragraph(w[11])])
    high = profile["relative_profile"]
    if high:
        story.append(
            paragraph(
                " · ".join(f"{profile['domains'][a['code']]['label']} {a['position']:.1f}" for a in high)
            )
        )
    story.append(paragraph(w[2], h2))
    rows = [[paragraph(w[8], small), paragraph("0–100", small)]]
    scores = []
    for domain in DOMAINS:
        score = result["domains"][domain]["normalized_scale_score"]
        scores.append(score)
        rows.append([paragraph(profile["domains"][domain]["label"]), paragraph(f"{score:.1f}")])
    values = Table(rows, colWidths=[175, 50])
    values.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), SOFT), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(
        Table(
            [[values, radar(scores)]],
            colWidths=[254, 130],
            style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE")],
            hAlign="LEFT",
        )
    )
    story.append(paragraph(w[4], h2))
    if not profile["patterns"]:
        story.append(paragraph(w[14]))
    for item in profile["patterns"]:
        evidence = " / ".join(
            f"{(profile['facets'] | profile['domains'])[e['code']]['label']} {e['position']:.1f}"
            for e in item["evidence"]
        )
        story.append(
            KeepTogether(
                [paragraph(evidence, h3), paragraph(item["reflection"]), paragraph(item["question"], small)]
            )
        )
    if narrative:
        story.append(paragraph(w[7], h2))
        for note in narrative.get("observations", [])[:5]:
            story.append(paragraph(f"{note['text']} [{', '.join(note['evidence'])}]"))
        story.extend(paragraph(question, small) for question in narrative.get("questions", [])[:5])
    for domain in DOMAINS:
        data = [[paragraph(w[8], small), paragraph(w[9], small), paragraph("0–100", small)]]
        for code, scale in sorted(result["facets"].items()):
            if code.startswith(domain):
                facet = profile["facets"][code]
                data.append(
                    [
                        paragraph(f"{facet['label']}. {facet['definition']}", small),
                        paragraph(f"{scale['raw_score']} / {scale['raw_maximum']}", small),
                        paragraph(f"{scale['normalized_scale_score']:.1f}", small),
                    ]
                )
        table = Table(data, colWidths=[345, 68, 70], repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), SOFT),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.25, SOFT),
                ]
            )
        )
        story.append(
            KeepTogether(
                [
                    *([paragraph(w[3], h2)] if domain == DOMAINS[0] else []),
                    paragraph(profile["domains"][domain]["label"], h3),
                    paragraph(profile["domains"][domain]["definition"], small),
                    table,
                ]
            )
        )
    story.extend(
        [
            paragraph(w[6], h2),
            paragraph(w[12]),
            paragraph(", ".join(result["quality"]["flags"]) if result["quality"]["flags"] else "—", small),
            paragraph(w[5], h2),
            paragraph(w[10]),
            paragraph(w[11]),
            paragraph(
                f"IPIP · {bank.name} · {bank.version} · {result['scoring_version']} · {profile['version']}",
                small,
            ),
            paragraph(bank.source, small),
            paragraph("Johnson (2014) · https://doi.org/10.1016/j.jrp.2014.05.003", small),
        ]
    )

    def footer(canvas, state):
        canvas.setFont("Noto", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(49, 29, f"PERSONA  •  {bank.name}")
        canvas.drawRightString(A4[0] - 49, 29, str(state.page))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return dest.getvalue()
