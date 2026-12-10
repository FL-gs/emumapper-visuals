"""
Draws the preview and the summary table of a visual pull request again, from the
catalogue as it is now on the pull request branch.

Used when someone edits a pull request by hand, for example to fix the swatches,
so the preview always shows what will be merged.

    python scripts/refresh_preview.py --base main-catalog.json --out OUT

Writes OUT/preview.png and OUT/pr.md for the colours that are new or changed
compared with the base catalogue. Exit code 2 when nothing changed.
"""

import argparse
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from from_issue import CATALOGUE, LIGHT, ROOT, preview, swatch_cell  # noqa: E402


def colours_by_id(catalogue):
    return {c["id"]: (m, c) for m in catalogue["models"] for c in m["colours"]}


def row(model, colour, new_model):
    path = os.path.join(ROOT, colour["image"])
    with Image.open(path) as image:
        size = f"{os.path.getsize(path) // 1024} KB, {image.width}×{image.height}"
    names = ", ".join(f"{k}: {v}" for k, v in colour["name"].items())
    lines = [
        f"| Model | {model['brand']} {model['model']}{' (new)' if new_model else ''} |",
        f"| Colour | {names} |",
        f"| Swatches | {swatch_cell(colour['swatches'])} |",
        f"| Picture | `{colour['image']}` ({size}) |",
        f"| Author | @{colour.get('author', 'unknown')} |",
    ]
    if colour.get("source"):
        lines.append(f"| Source | {colour['source']} |")
    return "| | |\n|---|---|\n" + "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Draw a visual pull request preview again.")
    parser.add_argument("--base", required=True, help="catalog.json of the branch the pull request goes into")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    with open(args.base, encoding="utf-8") as f:
        base = json.load(f)
    with open(CATALOGUE, encoding="utf-8") as f:
        current = json.load(f)

    old = colours_by_id(base)
    base_models = {m["id"] for m in base["models"]}
    changed = [(m, c) for cid, (m, c) in colours_by_id(current).items() if old.get(cid, (None, None))[1] != c]
    if not changed:
        print("No new or changed colour.")
        return 2

    os.makedirs(args.out, exist_ok=True)
    sheets = []
    tables = []
    for model, colour in changed:
        with Image.open(os.path.join(ROOT, colour["image"])) as image:
            target = os.path.join(args.out, f"{colour['id']}.png")
            preview(image.convert("RGBA"), target, colour["swatches"])
        sheets.append(Image.open(target))
        tables.append(row(model, colour, model["id"] not in base_models))
        print(f"{colour['id']}: swatches {colour['swatches']}")

    width = max(s.width for s in sheets)
    combined = Image.new("RGB", (width, sum(s.height for s in sheets)), LIGHT)
    top = 0
    for sheet in sheets:
        combined.paste(sheet, (0, top))
        top += sheet.height
    combined.save(os.path.join(args.out, "preview.png"), "PNG", optimize=True)

    with open(os.path.join(args.out, "pr.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(tables))
    return 0


if __name__ == "__main__":
    sys.exit(main())
