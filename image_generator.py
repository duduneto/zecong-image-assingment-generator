#!/usr/bin/env python3
"""
Overlay assignment data onto assets/images/assignment_base.png.
Adjust TEXT_* coordinates below to align with the printed form.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# --- Tunable text positions (x, y), anchor top-left of text. Image size: 1026x1364 ---
# Nome: | Ajudante: | Data: | Número da parte:
TEXT_NOME = (220, 170)
TEXT_AJUDANTE = (300, 270)
TEXT_DATA = (220, 370)
TEXT_NUMERO_PARTE = (580, 490)
NUMERO_PARTE_POSITION = (500, 435)
TEXT_COLOR = (0, 0, 0)
FONT_SIZE = 52

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_IMAGE = SCRIPT_DIR / "assets" / "images" / "assignment_base.png"
DEFAULT_INPUT = SCRIPT_DIR / "input.json"
OUTPUT_ROOT = SCRIPT_DIR / "output"


def _load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        p = Path(path)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _normalize_assignments(raw: object) -> list[dict]:
    """Accept flat list or legacy nested list [[{...}], ...]."""
    if not isinstance(raw, list):
        raise ValueError('"assignments" must be a list')
    if not raw:
        return []
    first = raw[0]
    if isinstance(first, list):
        out: list[dict] = []
        for group in raw:
            if isinstance(group, list):
                out.extend(item for item in group if isinstance(item, dict))
            elif isinstance(group, dict):
                out.append(group)
        return out
    return [item for item in raw if isinstance(item, dict)]


def _date_folder_name(date_str: str) -> str:
    return date_str.replace("/", "_").strip()


def generate(input_path: Path) -> tuple[Path, int]:
    if not BASE_IMAGE.is_file():
        raise FileNotFoundError(f"Base image not found: {BASE_IMAGE}")

    data = json.loads(input_path.read_text(encoding="utf-8"))
    if "date" not in data or "assignments" not in data:
        raise ValueError('JSON must contain "date" and "assignments"')

    date_str = str(data["date"])
    assignments = _normalize_assignments(data["assignments"])
    if not assignments:
        raise ValueError('"assignments" must contain at least one entry')

    out_dir = OUTPUT_ROOT / _date_folder_name(date_str)
    out_dir.mkdir(parents=True, exist_ok=True)

    font = _load_font(FONT_SIZE)

    for idx, item in enumerate(assignments, start=1):
        publishers = item.get("publishers") or []
        nome = str(publishers[0]["name"]) if len(publishers) > 0 else ""
        ajudante = str(publishers[1]["name"]) if len(publishers) > 1 else ""
        number = str(item.get("number", ""))
        parte = str(item.get("title", ""))

        img = Image.open(BASE_IMAGE).convert("RGBA")
        draw = ImageDraw.Draw(img)

        for xy, text, font_size in (
            (TEXT_NOME, nome, FONT_SIZE),
            (TEXT_AJUDANTE, ajudante, FONT_SIZE),
            (TEXT_DATA, date_str, FONT_SIZE),
            (NUMERO_PARTE_POSITION, number, 98),
            (TEXT_NUMERO_PARTE, parte, 36),
        ):
            draw.text(xy, text, fill=TEXT_COLOR, font=_load_font(font_size))

        out_path = out_dir / f"assignment_{idx:02d}.png"
        img.convert("RGB").save(out_path, "PNG")

    return out_dir, len(assignments)


def main() -> None:
    input_path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_INPUT
    if not input_path.is_file():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    out_dir, n = generate(input_path)
    print(f"Wrote {n} image(s) to {out_dir}")


if __name__ == "__main__":
    main()
