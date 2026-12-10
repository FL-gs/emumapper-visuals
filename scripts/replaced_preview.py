"""
Shows the pictures a pull request replaces, the published one next to the new one.

    python scripts/replaced_preview.py --base origin/main --head <commit> --out OUT

Reads everything with git, so it never runs anything from the pull request.
Writes OUT/replaced.png and OUT/comment.md. Exit code 2 when no picture is replaced.
"""

import argparse
import io
import json
import os
import subprocess
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from from_issue import LIGHT  # noqa: E402

CELL = (480, 340)
PAD = 30


def show(ref, path, binary=False):
    result = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, check=False)
    if result.returncode != 0:
        return None
    return result.stdout if binary else result.stdout.decode("utf-8")


def colours(text):
    catalogue = json.loads(text)
    return {c["id"]: (m, c) for m in catalogue.get("models", []) for c in m.get("colours", [])}


def picture(data):
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    image.thumbnail(CELL, Image.LANCZOS)
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    base = colours(show(args.base, "catalog.json"))
    head_text = show(args.head, "catalog.json")
    head = colours(head_text) if head_text else base

    replaced = []
    for colour_id, (model, colour) in head.items():
        if colour_id not in base:
            continue
        old = show(args.base, base[colour_id][1].get("image", ""), binary=True)
        new = show(args.head, colour.get("image", ""), binary=True)
        if old and new and old != new:
            replaced.append((model, colour, old, new))
    if not replaced:
        sys.exit(2)

    width = CELL[0] * 2 + PAD * 3
    height = (CELL[1] + PAD) * len(replaced) + PAD
    sheet = Image.new("RGB", (width, height), LIGHT)
    lines = []
    for index, (model, colour, old, new) in enumerate(replaced):
        top = PAD + index * (CELL[1] + PAD)
        for column, data in enumerate((old, new)):
            try:
                image = picture(data)
            except Exception:
                continue
            left = PAD + column * (CELL[0] + PAD)
            sheet.paste(image, (left + (CELL[0] - image.width) // 2, top + (CELL[1] - image.height) // 2), image)
        name = colour.get("name", {})
        name = name.get("en", colour["id"]) if isinstance(name, dict) else name
        lines.append(f"{index + 1}. **{model.get('brand', '')} {model.get('model', '')}, {name}** "
                     f"(`{colour['image']}`)")

    os.makedirs(args.out, exist_ok=True)
    sheet.save(os.path.join(args.out, "replaced.png"), "PNG", optimize=True)
    with open(os.path.join(args.out, "comment.md"), "w", encoding="utf-8") as f:
        f.write("### Pictures replaced\n\n"
                "This pull request replaces the picture of:\n\n" + "\n".join(lines) + "\n\n"
                "Left: the picture now, right: the new one, in the same order. "
                "If one of them is the wrong controller, the file name is wrong.\n\n"
                "![replaced pictures](IMAGE_URL)\n")


if __name__ == "__main__":
    main()
