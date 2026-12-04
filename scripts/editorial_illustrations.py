"""Draw the original PERSONA 2D character library from authored vector paths."""

import argparse
from dataclasses import dataclass
from pathlib import Path

INK = "#302638"
CREAM = "#FFF0D9"


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    role: str
    outfit: str
    primary: str
    shade: str
    accent: str
    skin: str
    skin_shade: str
    hair: str
    hair_style: str
    prop: str
    pose: str
    legs: str
    glasses: bool = False
    lean: int = 0


CHARACTERS = (
    Character(
        "strategist",
        "Strategist",
        "Plans with a folded notebook",
        "tailoring",
        "#522D61",
        "#39254D",
        "#EBB38B",
        "#BC7858",
        "#95543F",
        "#38273E",
        "wave",
        "notebook",
        "cradle",
        "cross",
        lean=-3,
    ),
    Character(
        "investigator",
        "Investigator",
        "Examines a clue with a lens",
        "field",
        "#2B6661",
        "#20534E",
        "#DDB76C",
        "#EFBB90",
        "#BF7F64",
        "#5C3D36",
        "bob",
        "lens",
        "lens",
        "close",
        True,
        3,
    ),
    Character(
        "architect",
        "Architect",
        "Studies a rolled drawing",
        "coat",
        "#3C5979",
        "#2F4361",
        "#D89B72",
        "#88533F",
        "#613A37",
        "#2E242B",
        "fade",
        "blueprint",
        "wide_cradle",
        "wide",
        lean=-2,
    ),
    Character(
        "innovator",
        "Innovator",
        "Holds a vessel up to the light",
        "stand",
        "#9B4C61",
        "#763950",
        "#F1BC7F",
        "#E8A478",
        "#B86D54",
        "#553135",
        "curl",
        "flask",
        "raise",
        "open",
        lean=3,
    ),
    Character(
        "visionary",
        "Visionary",
        "Frames a small brass prism",
        "wrap",
        "#533E72",
        "#392A55",
        "#E8BC91",
        "#A76247",
        "#794739",
        "#2D2334",
        "knot",
        "prism",
        "present",
        "close",
        lean=-5,
    ),
    Character(
        "explorer",
        "Explorer",
        "Consults a pocket compass",
        "vest",
        "#45664C",
        "#314C3A",
        "#DDAA6F",
        "#CE895F",
        "#9C5D44",
        "#4B3A3D",
        "brim",
        "compass",
        "walk",
        "stride",
        lean=-3,
    ),
    Character(
        "creator",
        "Creator",
        "Mixes color on a palette",
        "apron",
        "#8E4665",
        "#6C3656",
        "#E9CBA2",
        "#E5AA7F",
        "#AF7156",
        "#352A39",
        "curlbob",
        "palette",
        "mix",
        "open",
        lean=4,
    ),
    Character(
        "observer",
        "Observer",
        "Lifts a pair of binoculars",
        "knit",
        "#456D80",
        "#355269",
        "#E8A075",
        "#B67753",
        "#92563C",
        "#402C37",
        "quiff",
        "binoculars",
        "observe",
        "close",
        True,
        -3,
    ),
    Character(
        "organizer",
        "Organizer",
        "Keeps a pencil and clipboard at hand",
        "wrapcoat",
        "#91603C",
        "#6F493C",
        "#EFE0AC",
        "#D5986B",
        "#A26548",
        "#3F2A33",
        "braid",
        "clipboard",
        "tuck",
        "cross",
        lean=-4,
    ),
    Character(
        "guardian",
        "Guardian",
        "Carries a patterned lantern",
        "tunic",
        "#4D527E",
        "#393E64",
        "#C0C7DF",
        "#E8B591",
        "#B07A63",
        "#493338",
        "cloud",
        "lantern",
        "low",
        "wide",
        lean=1,
    ),
    Character(
        "builder",
        "Builder",
        "Carries a mallet and tool belt",
        "workwear",
        "#AD6D43",
        "#82503E",
        "#E6C692",
        "#A56247",
        "#794234",
        "#382C31",
        "cap",
        "mallet",
        "shoulder",
        "wide",
        lean=4,
    ),
    Character(
        "coordinator",
        "Coordinator",
        "Checks a pocket radio",
        "vest",
        "#64704C",
        "#414E37",
        "#E4A889",
        "#D18D65",
        "#A3604B",
        "#583642",
        "side",
        "radio",
        "listen",
        "close",
        lean=-4,
    ),
    Character(
        "connector",
        "Connector",
        "Holds two paper loops together",
        "bomber",
        "#914B71",
        "#683951",
        "#EDBB9D",
        "#AB735A",
        "#7D493D",
        "#2F293D",
        "cloud",
        "links",
        "unfold",
        "open",
        lean=2,
    ),
    Character(
        "diplomat",
        "Diplomat",
        "Offers a sealed envelope",
        "tailoring",
        "#306964",
        "#24524E",
        "#E5AA84",
        "#E1A880",
        "#AA6E59",
        "#593B39",
        "silk",
        "envelope",
        "offer",
        "close",
        lean=-4,
    ),
    Character(
        "performer",
        "Performer",
        "Rehearses with a microphone",
        "halfwrap",
        "#A64658",
        "#78394A",
        "#EFC880",
        "#955B43",
        "#703E37",
        "#362A42",
        "high",
        "microphone",
        "sing",
        "cross",
        lean=4,
    ),
    Character(
        "adventurer",
        "Adventurer",
        "Unfolds a trail map",
        "utility",
        "#465B76",
        "#33445E",
        "#CCD29A",
        "#D3986E",
        "#A76954",
        "#574039",
        "hood",
        "map",
        "map",
        "stride",
        lean=-3,
    ),
    Character(
        "neutral",
        "Neutral",
        "Default artwork for any report",
        "cardigan",
        "#706087",
        "#514664",
        "#DDC8BD",
        "#BC805F",
        "#925742",
        "#483745",
        "side",
        "none",
        "relax",
        "close",
    ),
)

# The path registry describes garment cuts, folds, and seams in the standing coordinate system.
GARMENTS = {
    "tailoring": (
        "M128 146Q143 140 157 144L185 148Q201 150 207 179L201 228 208 266Q181 279 159 259L151 271 111 269 117 223 112 181Q111 158 128 146Z",
        "M153 147 138 175l14 2-10 12 21 34 19-48-17-26Z",
        "M159 220q-1 24 2 40m-41-34h23m34 3 21-3",
    ),
    "field": (
        "M127 148l21-9 41 8q20 6 23 28l-8 45 9 68q-49 13-102-5l4-54-4-50q0-20 16-31Z",
        "M143 146l-5 19 22 9 21-7 1-17 10-1 3 28-36 9-36-20 10-19Z",
        "M158 184v103m-35-68 25 1v28l-26-2m46-25 27-1 3 26-28 2",
    ),
    "coat": (
        "M129 146q29-11 56-1 20 6 27 32l-10 50 15 73q-20 11-49 6l-11-27-11 25-39-8 12-69-7-53q2-20 17-28Z",
        "M143 145 131 166l20 10-11 12 22 45 19-66-12-22Z",
        "M159 224v52m-36-52 24 12m28 0 22-10",
    ),
    "stand": (
        "M127 150l16-11 34 1 15 9q19 9 19 36l-9 40 3 40q-47 13-91 0l2-49-6-35q-3-20 17-31Z",
        "M139 144l4-9 33 2 3 12-16 12-22-6Z",
        "M169 150l16 19-9 29-7 49m-39-24 21 6m35-6 13-5",
    ),
    "wrap": (
        "M139 144l19-1 31 4 21 24 14 100q-39 16-62 1l-41 17-16-22 9-77-10-17Z",
        "M139 145q-18 14-34 27l101 84 17-27-22-63-18-19-18 42Z",
        "M110 172q47 45 111 89m-86-80 37 37m-59 46 39-10",
    ),
    "vest": (
        "M127 149l24-7 37 10 17 22-3 53 7 43q-45 14-92-1l3-42-7-48Z",
        "M139 145q10 27 24 39l19-34 13 5-13 55 4 59-42 2 3-65-19-51Z",
        "M161 184v80m-36-55h22l1 23-24-2m52-22h22l1 22-21 2",
    ),
    "apron": (
        "M128 147l20-6 38 1q21 10 23 26l-10 50 3 49q-37 11-91-1l7-48-6-41q-1-22 16-30Z",
        "M134 145l8-3 11 59 28 1 3-56 10 5-5 60 15 75q-42 18-84 1l12-75Z",
        "M143 233q13-8 36-3l1 28q-22 9-40 1Zm-8-81 9 52m47-52-5 52",
    ),
    "knit": (
        "M128 148q31-13 60-2 26 9 25 32l-10 49 5 34q-49 14-95-1l6-35-10-44q-4-24 19-33Z",
        "M141 144q21 17 38-2l9 9q-19 27-53 3Zm-24 104q41 9 88 0l3 13q-46 13-94-1Z",
        "M125 184q34 11 67-1m-70 36q34 11 76-2m-73 37 1 7m12-5v8m13-7v9m13-9v9m12-10v8m14-10v9",
    ),
    "wrapcoat": (
        "M129 145l25-5 36 10 16 23-2 47 10 76q-35 16-59 0l-44 8 8-77-8-45q-1-23 18-37Z",
        "M137 144l15-4 44 77-9 13-60-70Zm-22 78 90-9 2 13-93 9Z",
        "M125 239 119 291m51-63 14 64m-14-65q6 21 42 30",
    ),
    "tunic": (
        "M123 149l25-10 32 4 26 13 5 29-12 46 13 48-28 11-24-13-42 14-6-28 7-44-8-40Z",
        "M136 147l12-5 13 25 15-22 22 9-9 16-30 14-29-23Z",
        "M158 181v101m-40-51q28 8 83-1m-82 8q38 10 83-1",
    ),
    "workwear": (
        "M127 147l21-8 36 7 22 15 7 23-9 39 1 47q-49 15-94-1l7-49-8-39q-1-21 17-34Z",
        "M137 147l10-4 10 38 21 1 6-38 10 4-4 55 13 59-87 1 14-63Z",
        "M116 233h87m-78 2 3 16h15l3-17m11-33h26v18h-27Z",
    ),
    "bomber": (
        "M126 149l24-8 34 6 22 10 9 27-13 42 4 26q-40 20-94 0l6-25-8-40q-7-23 16-38Z",
        "M142 145q18 18 38 0l9 7q-25 24-53 2Zm-27 96q37 10 89-1l3 13q-49 15-96-1Z",
        "M162 161v92m-36-36 17-16m41 2 14 16",
    ),
    "halfwrap": (
        "M123 150l29-8 36 2 22 20-9 64 13 39-53 9-18-12-31 4 7-43-10-45Z",
        "M132 147l21-7 32 54 28 17-7 21-44-19-55-47Z",
        "M113 167q38 37 96 57m-72-37 12 15m30 39 22 8",
    ),
    "utility": (
        "M127 145l27-7 31 9 21 16 6 22-11 45 9 43q-51 20-98-2l7-49-9-42Z",
        "M139 145l15-7 29 9-8 34-29-1-12-26Zm-14 78 28 0 1 30-30-1Zm47 0 23-5 3 31-25 3Z",
        "M160 180v85m-34-32h26m22-3 22-4",
    ),
    "cardigan": (
        "M127 149l22-9 35 7 24 13 5 25-11 39 8 48q-46 16-98-1l7-45-8-45q-5-21 16-32Z",
        "M138 145l21 33 20-33 9 5-20 47 1 76-14 1-1-76-24-48Z",
        "M122 230q13 4 26 2m26 0 24-4m-75 32h24m28 1 24-4",
    ),
}

ARM = {
    "rest_left": (
        "M119 159Q103 164 99 195l-9 43q-3 10 7 13l13 2 7-16 11-44 9-21q-3-10-18-13Z",
        (101, 252, 14),
    ),
    "rest_right": ("M198 161q17 8 19 29l9 44q1 11-8 16l-12-2-5-17-10-36-7-23Z", (216, 253, -14)),
    "fold_left": ("M118 159q-15 5-19 24l-8 47q0 13 15 14l45-11-3-18-35 6 12-30 11-16Z", (150, 224, -75)),
    "fold_right": ("M195 160q19 4 23 26l10 32q2 13-13 17l-43-8 2-17 29 4-11-27-11-15Z", (174, 218, 82)),
    "reach_left": (
        "M118 158q-20 1-26 27l-7 21-30-20-9 13q24 32 44 35 13 0 21-17l15-32 9-18Z",
        (48, 193, -46),
    ),
    "reach_right": (
        "M196 157q18 7 24 28l8 15 31-20 9 13q-12 21-38 33-15 5-24-13l-18-31-9-13Z",
        (265, 187, 54),
    ),
    "lift_left": ("M117 157q-12 5-20 24l-7 18-17-38-15 6q8 48 25 61 15 12 25-10l23-43Z", (65, 162, -68)),
    "lift_right": (
        "M194 156q21 4 29 26l8 12 14-35 16 5q-5 41-17 54-13 15-25 0l-29-30-10-19Z",
        (253, 157, 38),
    ),
    "eye_left": ("M116 156q-17 4-22 26l-1 29q8 17 21 8 16-13 30-53l-14-11-16 28 7-14Z", (143, 151, 15)),
    "hip_right": ("M197 162q18 3 29 32l9 25q4 13-8 20l-23 8-5-15 15-12-17-27-16-24Z", (203, 237, 49)),
    "pocket_left": (
        "M119 157Q104 162 99 181l-13 35q-4 11 8 17l31 11 8-16-23-12 18-29 8-21Z",
        (129, 235, -75),
    ),
}

POSES = {
    "cradle": ("fold_left", "rest_right", "left", (156, 205, -11)),
    "lens": ("lift_left", "rest_right", "left", (60, 144, -11)),
    "wide_cradle": ("fold_left", "fold_right", "right", (159, 215, 8)),
    "raise": ("rest_left", "lift_right", "right", (257, 135, 11)),
    "present": ("reach_left", "hip_right", "left", (44, 169, -7)),
    "walk": ("rest_left", "fold_right", "right", (178, 210, 12)),
    "mix": ("fold_left", "reach_right", "left", (153, 215, -13)),
    "observe": ("eye_left", "fold_right", "left", (153, 133, -4)),
    "tuck": ("pocket_left", "fold_right", "right", (186, 220, 15)),
    "low": ("rest_left", "reach_right", "right", (271, 223, -8)),
    "shoulder": ("lift_left", "hip_right", "left", (59, 146, -23)),
    "listen": ("rest_left", "lift_right", "right", (256, 142, 13)),
    "unfold": ("reach_left", "reach_right", "right", (262, 158, 9)),
    "offer": ("pocket_left", "reach_right", "right", (263, 174, -11)),
    "sing": ("eye_left", "reach_right", "left", (140, 150, -22)),
    "map": ("fold_left", "fold_right", "left", (163, 208, 4)),
    "relax": ("pocket_left", "rest_right", "right", (0, 0, 0)),
}

LEGS = {
    "close": ("M116 238l43 1-5 73-8 79-25 1-6-78Z", "M155 236l42 2 4 72-1 81-26 1-9-78Z", (131, 185)),
    "open": ("M116 239l46 0-12 77-24 76-25-1 17-87Z", "M161 238l38 4 3 68 20 79-26 4-28-80Z", (112, 211)),
    "wide": ("M116 240l44 0-9 71-32 83-25-1 19-94Z", "M156 240l43 0 5 63 23 91-29 1-26-83Z", (105, 216)),
    "cross": ("M156 241h41l-1 60-31 89-23-3 15-81Z", "M116 239l47 0 7 62 19 88-25 7-35-76Z", (154, 176)),
    "stride": ("M119 240l45-1-10 74-37 78-24-4 18-84Z", "M159 239l39 1 6 67 24 68-24 8-36-69Z", (104, 216)),
}

HAIR = {
    "wave": (
        "M131 112q-19-36 5-54 37-18 62 12 10 11 1 33l-8 14-7-43q-14 19-45 18Z",
        "M129 85q20 4 47-21m-28 16 20-12m14 2q14 10 13 24",
    ),
    "bob": (
        "M128 130q-14-19-9-49 2-25 29-31 28-6 47 17 16 22 7 62l-19 7 1-46-36-12-10 31 6 26Z",
        "M129 114q-7-41 19-55m37 13q10 15 11 42",
    ),
    "fade": (
        "M128 106q-4-15-3-32 0-13 14-22 32-12 53 13 5 8 1 33l-10 6-2-25q-35 9-45 2l-1 22Z",
        "M132 73q15-16 39-13m-15 6q21-5 30 5",
    ),
    "curl": (
        "M126 106q-9-11-5-24-4-9 4-15 0-10 13-13 5-11 16-8 10-7 20 0 11-2 15 9 13 3 13 17 9 13-7 31l-11-19q-15 3-24-5-12 9-22 1l-4 24Z",
        "M133 71q4-11 12-10m7 9q7 8 15-3m10-4q10-3 12 9",
    ),
    "knot": (
        "M127 112q-10-22 0-41 10-16 29-17 4-18 18-18 18 1 21 15 0 8-7 15 11 12 4 36l-12 12-2-29q-19 8-38-2l-3 27Z",
        "M134 78q10-13 39-17m-5-9q4-9 13-6",
    ),
    "brim": ("M125 101q-2-21 9-42l32-11 24 14 6 36-10 14-7-25-44 11-4 12Z", "M135 70q20-9 49-2"),
    "curlbob": (
        "M126 136q-17-4-15-20-7-13 0-23-4-16 8-25 0-14 16-16 7-12 20-8 17-6 30 7 12-3 18 13 14 7 10 23 10 14-1 24 2 16-16 22l-15-4 5-36q-26-2-36-19-3 18-16 23l8 37Z",
        "M122 85q1-15 12-17m6-8q7-9 15-4m26 4q15 6 17 19m2 13 5 17",
    ),
    "quiff": (
        "M126 119q-9-34 5-49 10-12 34-14 11-1 16-15 17 17 9 36l9 9-10 25-8-24q-17 5-31-7l-12 17-4 18Z",
        "M131 84q13-17 41-17m-5-3q15-4 17-12",
    ),
    "braid": (
        "M128 117q-13-16-8-39 8-28 34-29 28 0 40 26l1 40-9 4-7-33-36-4-9 35Z",
        "M125 84q14-18 31-23m8-1q15 4 21 17",
    ),
    "cloud": (
        "M126 116q-10-6-10-17-10-8-4-19-4-13 8-21 5-12 18-10 8-11 23-5 14-8 26 5 13-1 18 11 12 5 10 18 6 11-4 20 0 18-16 25l-12-29q-19 0-23-14-11 16-24 10l2 20Z",
        "M120 77q5-14 16-14m23-9q9 4 12 15m17-11q13 5 14 20",
    ),
    "cap": (
        "M127 108q-10-18-4-35 8-23 32-25 27-5 42 15 6 14-2 41l-10 7-5-27-43 2-4 22Z",
        "M132 77q25-9 55-5",
    ),
    "side": (
        "M126 108q-7-23 2-39 12-19 37-18 24 1 33 23l-3 32-9 9-9-35q-14 12-37 6l-7 21Z",
        "M132 73q17-14 35-13m6 5q12 5 19 16",
    ),
    "silk": (
        "M128 121q-19-27-8-47 12-24 39-24 28-1 39 24 8 15-7 46l-11 4 1-33-41-9-6 36Z",
        "M125 96q-1-18 16-30m19-7q14 5 35 26",
    ),
    "high": (
        "M128 123q-16-26-8-43 3-12 16-20-2-20 14-25 17-10 26 6 1 10-2 16 24 5 27 31l-7 34-11-7-1-30q-12 7-29-3l-17 14 4 21Z",
        "M137 76q18-13 38-10m-21-26q-8 7-6 17",
    ),
    "hood": (
        "M120 125q-13-30-1-54 12-29 42-30 24 1 39 25 11 23-2 61l-21-8 7-44q-22 13-43-1l-4 47Z",
        "M119 103q-3-30 20-49m41 0q25 15 20 49",
    ),
}


def path(d, fill=INK, width=1.3, stroke=INK, opacity=1):
    return (
        f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
        f'stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}"/>'
    )


def line(d, color=INK, width=1.5, opacity=1):
    return path(d, "none", width, color, opacity)


def oval(x, y, rx, ry, fill, opacity=1):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" opacity="{opacity}"/>'


def group(content, transform=""):
    return f'<g transform="{transform}">{content}</g>' if transform else f"<g>{content}</g>"


def hand(color, shade, x, y, angle):
    shape = path("M-8-9Q-1-13 7-9l2 8q5 5 2 12-4 6-13 3-8-4-9-14Z", color, 1.2)
    return group(shape + line("M-9-3q5 3 6 6m2 4 5 2", shade, 1.1), f"translate({x} {y}) rotate({angle})")


def props(kind, accent):
    match kind:
        case "notebook":
            return (
                path("M-19-28 15-27l5 50-37 3Z", "#F7DFB0")
                + path("M-22-31 14-32l1 51-38 4Z", accent)
                + line("M-17-28 10-29m-23 10 19-1m-19 6 12-1m0 24 8-8 1 9", "#745064", 1.5)
            )
        case "lens":
            return (
                path("M2 10h8l6 25-8 2Z", "#935D57")
                + oval(0, 0, 20, 20, INK)
                + oval(0, 0, 17, 17, accent)
                + oval(0, 0, 13, 13, "#AFCFD0")
                + line("M-10 4 3-10m-7 17 10-10", "#fff", 1.6, 0.8)
            )
        case "blueprint":
            return (
                path("M-33-13q9-3 18-1l40 3 4 25-51 1q-12-4-11-15Z", "#D9DFC9")
                + path("M18-11q13-6 18 0l1 23q-5 8-13 2l-4-8Z", "#9CAA9D")
                + line("M-23 2 12 5m-30-9 6 12m3-7 12 2m-28 4 20 3", "#54807D", 1.45)
            )
        case "flask":
            return (
                path("M-5-26h12L6-11l15 22q5 11-5 14h-30q-10-2-8-12L-7-8Z", "#D9ECE0")
                + path("M-15 5q10 5 27-1l8 11q2 5-4 6h-31q-6 0-4-6Z", "#65998C", 0.8)
                + path("M-9-28q6-3 18 0v6H-9Z", accent)
                + oval(4, 8, 2, 2, CREAM)
                + oval(-5, 13, 2.2, 2.2, CREAM)
                + line("M-13 4l-5 11", "#fff", 1.5)
            )
        case "prism":
            return (
                path("M-20-3-4-20 18-11 21 10 1 22-19 12Z", accent)
                + path("M-20-3 2 4 1 22-19 12Z", "#B97A65", 0.9)
                + path("M2 4 18-11l3 21L1 22Z", "#DA9A76", 0.9)
                + line("M-29-20l-6-6M19-23l4-7m8 23 7-1", "#A67579", 1.5)
            )
        case "compass":
            return (
                oval(0, 0, 20, 20, INK)
                + oval(0, 0, 17, 17, accent)
                + oval(0, 0, 13, 13, CREAM)
                + path("M0-12 6 6l-6-2-6 4Z", "#966353", 0.8)
                + line("M-10 0h3m14 0h3M0 7v4", "#667875", 1.1)
            )
        case "palette":
            return (
                path(
                    "M-29 3q-5-16 12-23 17-10 35 0 12 7 7 16-3 5-10 3-10-3-12 3-1 5 8 8 2 8-11 13-23 2-29-20Z",
                    "#EAC7A2",
                )
                + oval(-14, -7, 5, 4, "#C47182")
                + oval(-2, -12, 5, 4, "#796491")
                + oval(9, -10, 4, 4, "#679184")
                + oval(-17, 4, 5, 4, "#DCA460")
                + line("M13 15 29-24", "#4E5060", 2.6)
                + path("M26-22q1-8 8-10 2 8-3 13Z", "#825E69", 0.8)
            )
        case "binoculars":
            return (
                path("M-21-5 19-9 24 8-25 11Z", "#3F425A")
                + path("M-24-8-9-11-6 12l-17 4Z", "#56757F")
                + path("M8-12 21-13l8 20-18 7Z", "#56757F")
                + oval(-16, 9, 8, 7, INK)
                + oval(19, 6, 8, 7, INK)
                + oval(-16, 9, 5, 4, accent)
                + oval(19, 6, 5, 4, accent)
            )
        case "clipboard":
            return (
                path("M-18-26h36v51h-36Z", "#97634E")
                + path("M-14-21h29v41h-29Z", CREAM, 0.6)
                + path("M-7-29H7l2 10H-9Z", accent)
                + line("M-8-9h17m-17 8h17m-17 8H6m-14 7h14", "#7F6A6D", 1.35)
            )
        case "lantern":
            return (
                line("M-10-17q0-18 10-18t10 18", INK, 2.2)
                + path("M-13-15 13-15 16 17-16 17Z", "#A7B8B2")
                + path("M-7-11 7-11 8 13-8 13Z", "#F3CB7E", 0.75)
                + path("M-13-20H13l4 7h-34ZM-17 16h34l-3 6h-28Z", accent)
                + line("M-1-8V9", "#FFF2C9", 2.2)
            )
        case "mallet":
            return (
                path("M-4-15H5L4 28h-8Z", "#AC7655")
                + path("M-24-22q22-7 46-1l5 12-5 8-46 2-4-11Z", "#735763")
                + path("M-21-19 15-22l2 15-38 4Z", accent, 0.8)
            )
        case "radio":
            return (
                line("M9-15 14-40", INK, 2.7)
                + path("M-13-16 12-16 15 24-14 25Z", "#485858")
                + path("M-8-10H7v12H-8Z", accent, 0.7)
                + line("M-8 8H8m-16 4H8m-16 4H8", "#A6BEA2", 1.4)
            )
        case "links":
            return (
                line("M-28 5q-2-17 13-24t22 9Q15 2 4 11t-21 4", "#683951", 9)
                + line("M-28 5q-2-17 13-24t22 9Q15 2 4 11t-21 4", accent, 6.3)
                + line("M-4-7q8-18 21-14 14 7 8 22-5 11-23 14", "#683951", 8.5)
                + line("M-4-7q8-18 21-14 14 7 8 22-5 11-23 14", "#C87685", 5.8)
            )
        case "envelope":
            return (
                path("M-25-14h52v32h-52Z", "#F1D2AA")
                + path("M-25-14 0 7l27-21Z", "#EAC296")
                + line("M-25 17-6 3m32 14L8 3", "#B48472", 1)
                + oval(1, 5, 5, 5, "#A75067")
            )
        case "microphone":
            return (
                path("M-5-8h10l-2 33H-3Z", "#565060")
                + oval(0, -12, 10, 13, INK)
                + oval(0, -14, 8, 9, accent)
                + line("M-5-17H5m-6 4h7m-6 4h6", "#805968", 1.1)
                + line("M0 23q-1 16 14 21", INK, 1.6)
            )
        case "map":
            return (
                path("M-36-18l22 6 25-9 25 10-3 30-23-6-25 8-24-8Z", "#EBDEB3")
                + path("M-14-12 10-21l-1 34-24 9Z", "#D4D2AA", 0.9)
                + line("M-31 4q17-19 31-5T28-5m-50-4 6-3m35 18 6 1", "#778B71", 2)
                + oval(25, -4, 3, 3, "#B3656C")
            )
        case _:
            return ""


def face(c, index):
    hair_outline, hair_detail = HAIR[c.hair_style]
    shape = (
        path("M144 113q2 19-4 30l20 14 20-12q-8-6-7-30Z", c.skin_shade)
        + path("M128 88q-8-7-10 2-1 10 10 16m61-18q7-7 10 1 1 10-11 16", c.skin)
        + path("M130 75q6-15 28-15 24 0 32 18l-2 29-8 19-16 9-17-4-12-15-7-21Z", c.skin, 1.35)
        + path("M182 78q6 8 5 16-2 24-18 36l-8 4 9-10 9-17Z", c.skin_shade, 0, opacity=0.50)
        + oval(141, 101, 5, 2.3, "#B95E66", 0.29)
        + oval(175, 101, 5, 2.3, "#B95E66", 0.25)
        + line("M142 87q5-3 10-1m13 0q6-3 11 1", c.hair, 1.9)
        + oval(147, 93, 2.4, 2.6, INK)
        + oval(171, 93, 2.4, 2.6, INK)
        + line("M157 94l-2 9 4 2", c.skin_shade, 1.45)
        + line(("M153 113q6 4 13-1" if index % 3 else "M153 112q6 3 12 1"), "#773D4D", 1.5)
    )
    if index in (1, 6, 8, 12):
        shape += oval(128, 109, 2.2, 3, "#EEDBA6")
    if index in (2, 7, 11):
        shape += line("M146 113q2 8 12 11 10 0 16-8", c.skin_shade, 3.2, 0.45)
    if c.hair_style in ("braid", "silk"):
        shape = (
            path("M132 93q-2 19-10 39-9 10-7 37l11 15 12-9-8-18 6-26 4-28Z", c.hair)
            + line("M121 157l8 6m-9 4 10 4m-7 5 6 2", c.accent, 1.3)
            + shape
        )
    shape += path(hair_outline, c.hair) + line(hair_detail, "#FFE5CC", 1.55, 0.23)
    if c.hair_style in ("brim", "cap"):
        shade = "#82644F" if c.hair_style == "brim" else "#6C6B50"
        shape += path("M124 74q-1-23 25-30 29-5 45 17l2 16-30 9Z", shade)
        shape += path("M117 78q17-10 49-9 36 1 43 10 8 12-27 14-56-1-65-15Z", c.accent)
        shape += line("M125 74q26 11 69 1", "#5D4749", 2)
    if c.hair_style == "hood":
        shape += line("M124 113q-10-29 3-47t32-19q25 3 38 32l1 28", c.accent, 2.15)
    if c.glasses:
        shape += line(
            "M133 92q2-9 12-8 12 0 12 8t-11 9q-11 0-13-9Zm28 0q1-9 12-9 12 0 12 8-2 9-12 9t-12-8Zm-4 0 4-1",
            "#413449",
            1.65,
        ) + line("M134 91l-7-3m56 2 7-4", "#413449", 1.25)
    width = (
        1.01,
        0.95,
        1.06,
        1.01,
        0.97,
        1.03,
        0.99,
        0.94,
        1.04,
        1.02,
        1.04,
        0.95,
        1.08,
        0.96,
        1.00,
        1.02,
        1.00,
    )[index]
    return group(shape, f"rotate({c.lean} 160 124) translate(160 0) scale({width} 1) translate(-160 0)")


def garment(c):
    body, textile, stitches = GARMENTS[c.outfit]
    return (
        path(body, c.primary)
        + path("M186 164q19 20 15 49l7 39q-25 9-34 4l-1-42Z", c.shade, 0, opacity=0.38)
        + path(textile, c.accent, 0.95)
        + line(stitches, CREAM, 1.15, 0.65)
        + oval(161, 205, 2.2, 2.4, c.accent)
        + oval(161, 220, 2.1, 2.3, c.accent)
    )


def sleeve(c, name, shade):
    d, (x, y, angle) = ARM[name]
    cuff = group(path("M-10-12 10-12 10-6-9-5Z", c.accent, 0.85), f"translate({x} {y}) rotate({angle})")
    return path(d, shade) + cuff + hand(c.skin, c.skin_shade, x, y, angle)


def lower_body(c):
    rear, front, feet = LEGS[c.legs]
    trouser = "#484458" if c.outfit != "workwear" else "#425653"
    if c.outfit in ("field", "vest", "utility"):
        trouser = "#4C524B"
    art = path(rear, trouser) + path(front, "#545066" if trouser == "#484458" else "#59645B")
    for i, x in enumerate(feet):
        y = 389 if c.legs != "stride" or i == 0 else 379
        boot = (
            path("M-12-9 8-8l6 8 12 6q5 6 0 11l-36 0-7-5Z", c.shade, 1.5)
            + path("M-16 11q18 6 43 1l1 6-38 1-7-5Z", "#352D40", 0.9)
            + line("M1 0 12 2m-9 2 12 2", CREAM, 1.1, 0.53)
        )
        angle = -9 if i == 0 else 5
        art += group(boot, f"translate({x} {y}) rotate({angle})")
    if c.legs == "wide":
        art += line("M134 282l-8 30-17 49m77-70 7 23 17 48", "#D5BCCB", 1.3, 0.36)
    elif c.legs == "stride":
        art += line("M132 284l-17 48m77-46 14 56", "#D5BCCB", 1.35, 0.36)
    else:
        art += line("M134 284q-5 34-6 67m53-65 7 59", "#D5BCCB", 1.3, 0.33)
    return art


def art(c, index, portrait):
    left_arm, right_arm, _, (x, y, angle) = POSES[c.pose]
    if portrait:
        view = (86, 27, 148, 148)
        dim = (520, 520)
    else:
        view = (0, 5, 320, 438)
        dim = (760, 1040)
    paths = "" if portrait else oval(158, 400, 90, 11, "url(#ground)")
    if portrait:
        paths += sleeve(c, "rest_left", c.shade) + sleeve(c, "rest_right", c.primary) + garment(c)
    else:
        left = sleeve(c, left_arm, c.shade)
        if left_arm in {"fold_left", "pocket_left", "eye_left"}:
            paths += lower_body(c) + garment(c) + left
        else:
            paths += lower_body(c) + left + garment(c)
        paths += sleeve(c, right_arm, c.primary)
    paths += face(c, index)
    # The near-hand props can overlap the silhouette. They are intentional accessories.
    if not portrait:
        paths += group(props(c.prop, c.accent), f"translate({x} {y}) rotate({angle})")
        if c.id == "creator":
            brush = line("M0 13 1-18", "#5D4553", 2.8) + path("M-4-17q1-7 6-9 5 4 1 9Z", "#BD7E83")
            paths += group(brush, "translate(268 177) rotate(28)")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{dim[0]}" height="{dim[1]}" '
        f'viewBox="{" ".join(map(str, view))}" role="img" aria-label="{c.name}">'
        '<defs><radialGradient id="ground"><stop stop-color="#45355B" stop-opacity=".24"/>'
        '<stop offset=".62" stop-color="#665777" stop-opacity=".10"/>'
        '<stop offset="1" stop-color="#665777" stop-opacity="0"/></radialGradient></defs>'
        "<g>" + paths + "</g></svg>\n"
    )


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    for index, character in enumerate(CHARACTERS):
        for label, portrait in (("full", False), ("portrait", True)):
            (out / f"{character.id}-{label}.svg").write_text(
                art(character, index, portrait), encoding="utf-8", newline="\n"
            )
    print(f"Generated {len(CHARACTERS) * 2} original vector illustrations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    generate(parser.parse_args().out)
