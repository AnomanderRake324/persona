"""Compact fixed-layout, downloadable English PDF based on immutable scores."""

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from .psychometrics.instrument import DOMAINS, Instrument

DOMAIN_NAMES = dict(
    zip(
        DOMAINS,
        ("Openness", "Conscientiousness", "Extraversion", "Agreeableness", "Neuroticism"),
        strict=True,
    )
)
ACCENT = colors.HexColor("#633DD1")
INK = colors.HexColor("#17182A")
MUTED = colors.HexColor("#55596F")
SOFT = colors.HexColor("#EAE3FC")


def report_pdf(bank: Instrument, result: dict) -> bytes:
    buffer = BytesIO()
    c = Canvas(buffer, pagesize=A4, pageCompression=1)
    c.setTitle(f"PERSONA | {bank.name} personality report")
    width, height = A4

    def line(y: float, value: str, size: int = 11, bold: bool = False, color=INK, x: int = 44) -> None:
        c.setFillColor(color)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x, height - y, value)

    def bar(y: float, value: float, x: float, length: float) -> None:
        c.setFillColor(SOFT)
        c.roundRect(x, height - y, length, 6, 3, fill=1, stroke=0)
        if value:
            c.setFillColor(ACCENT)
            c.roundRect(
                x, height - y, length * value / 100, 6, min(3, length * value / 200), fill=1, stroke=0
            )

    def footer(page: int) -> None:
        c.setStrokeColor(SOFT)
        c.line(44, 40, width - 44, 40)
        line(
            height - 25,
            f"PERSONA   |   {bank.name}   |   Version {bank.version}   |   {page}/2",
            9,
            color=MUTED,
        )

    line(53, "PERSONA", 11, True, ACCENT)
    line(99, "Your personality profile", 33, True)
    line(
        124,
        f"{bank.name}  /  {result['finalized_at'][:10]} UTC  /  {result['scoring_version']}",
        11,
        color=MUTED,
    )
    line(173, "Big Five domain scores", 18, True)
    line(194, "Scale position from 0 to 100", 10, color=MUTED)
    for i, domain in enumerate(DOMAINS):
        y = 231 + i * 49
        score = result["domains"][domain]
        value = score["normalized_scale_score"]
        line(y, DOMAIN_NAMES[domain], 12, True)
        bar(y + 17, value, 44, 400)
        line(y + 13, f"{value:.1f}", 13, True, ACCENT, 465)

    line(504, "Scoring and intended use", 17, True)
    for i, text in enumerate(
        [
            "Raw scores sum keyed item responses. Reverse-keyed values use six minus the answer.",
            "Scale position is 100 x (raw - minimum) / (maximum - minimum).",
            "Population percentiles, standardized scores and individual error bounds are unavailable.",
            "Use this self-report for reflection. Clinical and high-stakes decisions are outside its scope.",
        ]
    ):
        line(530 + i * 18, text, 10, color=MUTED)
    line(630, "Response quality", 17, True)
    flags = {
        "dominant_option": "One response option was used frequently",
        "long_string": "Long run of identical responses",
        "missing_run": "Run of unanswered items",
        "alternating_pattern": "Long alternating response pattern",
        "short_recorded_intervals": "Many short recorded response intervals",
        "keyed_facet_disagreement": "Several differently keyed facet items diverged",
    }
    labels = [flags[flag] for flag in result["quality"]["flags"] if flag in flags]
    for i, label in enumerate(labels or ["No configured patterns were flagged."]):
        line(651 + i * 16, label, 10, color=MUTED)
    footer(1)
    c.showPage()
    line(53, "PERSONA", 11, True, ACCENT)
    line(94, "Thirty personality facets", 28, True)
    line(117, "Raw score and scale position for each facet", 10, color=MUTED)
    for i, domain in enumerate(DOMAINS):
        top = 149 + 126 * i
        line(top, DOMAIN_NAMES[domain], 13, True, ACCENT)
        for j in range(1, 7):
            code = f"{domain}{j}"
            score = result["facets"][code]
            y = top + j * 15
            line(y, bank.facets[code], 10)
            line(y, f"{score['raw_score']} / {score['raw_maximum']}", 9, color=MUTED, x=243)
            bar(y + 1, score["normalized_scale_score"], 305, 127)
            line(y, f"{score['normalized_scale_score']:.1f}", 9, True, x=455)
    footer(2)
    c.showPage()
    c.save()
    return buffer.getvalue()
