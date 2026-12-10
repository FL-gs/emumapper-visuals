"""
Checks catalog.json and the images it points to.

    python scripts/validate.py                 check this folder
    python scripts/validate.py --base ../base  also compare with an earlier copy of the repo
"""

import argparse
import hashlib
import json
import os
import re
import sys

from PIL import Image

SCHEMA = 1
MAX_KB = 400
MIN_WIDTH = 500
MAX_WIDTH = 1200

ID = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
DEVICE_ID = re.compile(r"^[0-9a-f]{4}:[0-9a-f]{4}$")
IMAGE_PATH = re.compile(r"^images/[a-z0-9_]+/[a-z0-9_]+\.webp$")

errors = []
warnings = []


def error(where, message):
    errors.append(f"{where}: {message}")


def warn(where, message):
    warnings.append(f"{where}: {message}")


def text(value):
    return isinstance(value, str) and value.strip() != ""


def strings(value):
    return isinstance(value, list) and all(text(v) for v in value)


def load(root):
    with open(os.path.join(root, "catalog.json"), encoding="utf-8") as f:
        return json.load(f)


def colours_of(catalog):
    return {
        colour.get("id"): colour
        for model in catalog.get("models", [])
        for colour in model.get("colours", [])
    }


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_image(root, where, path):
    full = os.path.join(root, path)
    if not os.path.isfile(full):
        error(where, f"image {path} not found")
        return
    size_kb = os.path.getsize(full) / 1024
    if size_kb > MAX_KB:
        error(where, f"image is {size_kb:.0f} KB, the limit is {MAX_KB} KB")
    try:
        with Image.open(full) as image:
            if image.format != "WEBP":
                error(where, f"image is {image.format}, it must be WebP")
            width, _ = image.size
            if not MIN_WIDTH <= width <= MAX_WIDTH:
                error(where, f"image is {width} px wide, it must be {MIN_WIDTH}-{MAX_WIDTH} px")
            if "A" not in image.getbands():
                error(where, "image has no transparency, the background must be transparent")
            elif image.getchannel("A").getextrema()[0] == 255:
                error(where, "image background is not transparent")
    except Exception as exc:
        error(where, f"image cannot be opened ({exc})")


def check_model(root, model, index, model_ids, colour_ids, device_ids, names, used_images):
    where = f"model {model.get('id', index)}"

    model_id = model.get("id")
    if not isinstance(model_id, str) or not ID.match(model_id):
        error(where, "id must be lowercase letters, digits and _ (e.g. 8bitdo_ultimate_2c)")
    elif model_id in model_ids:
        error(where, "id is used twice")
    model_ids.add(model_id)

    kind = model.get("type")
    if kind not in ("controller", "console"):
        error(where, 'type must be "controller" or "console"')
    for field in ("brand", "model"):
        if not text(model.get(field)):
            error(where, f"{field} is missing")

    match = model.get("match")
    if not isinstance(match, dict):
        error(where, "match is missing")
        match = {}

    if kind == "controller":
        ids = match.get("ids", [])
        model_names = match.get("names", [])
        if not isinstance(ids, list) or not all(isinstance(i, str) and DEVICE_ID.match(i) for i in ids):
            error(where, 'match.ids must look like "2dc8:301b" (lowercase hex)')
            ids = []
        if not isinstance(model_names, list) or not all(isinstance(n, str) for n in model_names):
            error(where, "match.names must be a list of texts")
            model_names = []
        for name in model_names:
            if name != name.lower() or not name.strip():
                error(where, f'match name "{name}" must be lowercase and not empty')
        for device_id in ids:
            if device_id in device_ids:
                error(where, f"match id {device_id} is already used by {device_ids[device_id]}")
            device_ids[device_id] = model_id
        for name in model_names:
            if name in names:
                error(where, f'match name "{name}" is already used by {names[name]}')
            names[name] = model_id
        if not ids and not model_names:
            warn(where, "no match ids or names, it can only be picked by hand")
    elif kind == "console":
        device = match.get("device")
        if not isinstance(device, dict) or not text(device.get("manufacturer")) or not strings(device.get("models")) \
                or not device.get("models"):
            error(where, "match.device needs a manufacturer and a list of models")
        built_in = match.get("builtIn", [])
        if not isinstance(built_in, list) or not all(
                isinstance(b, dict) and isinstance(b.get("id"), str) and DEVICE_ID.match(b["id"])
                and text(b.get("name")) for b in built_in):
            error(where, 'match.builtIn must be a list like {"id": "2020:0112", "name": "Xbox Wireless Controller"}')

    colours = model.get("colours")
    if not isinstance(colours, list) or not colours:
        error(where, "colours is missing")
        return

    own = set()
    for colour_index, colour in enumerate(colours):
        cwhere = f"{where} / colour {colour.get('id', colour_index)}"
        colour_id = colour.get("id")
        if not isinstance(colour_id, str) or not ID.match(colour_id):
            error(cwhere, "id must be lowercase letters, digits and _ (e.g. ultimate_2c_mint)")
        elif colour_id in colour_ids:
            error(cwhere, "id is used twice")
        colour_ids.add(colour_id)
        own.add(colour_id)

        revision = colour.get("revision")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            error(cwhere, "revision must be a whole number from 1")

        name = colour.get("name")
        if not isinstance(name, dict) or not text(name.get("en")):
            error(cwhere, 'name needs at least an English text, e.g. { "en": "Black", "fr": "Noir" }')
        elif not all(text(v) for v in name.values()):
            error(cwhere, "every name must be filled in")

        swatches = colour.get("swatches")
        if not isinstance(swatches, list) or len(swatches) != 2 or not all(isinstance(s, str) and HEX.match(s) for s in swatches):
            error(cwhere, 'swatches must be two colours like "#1C1C1E"')

        if not text(colour.get("author")):
            error(cwhere, "author is missing")
        if "source" in colour and not text(colour.get("source")):
            error(cwhere, "source must be filled in, or left out")

        image = colour.get("image")
        if not isinstance(image, str) or not IMAGE_PATH.match(image):
            error(cwhere, "image must look like images/<brand>/<name>.webp, lowercase")
        else:
            if image in used_images:
                error(cwhere, f"image {image} is already used by {used_images[image]}")
            used_images[image] = colour_id
            check_image(root, cwhere, image)

    default = model.get("defaultColour")
    if default is not None and default not in own:
        error(where, f"defaultColour {default} is not one of its colours")


def check_unused_images(root, used_images):
    for folder, _, files in os.walk(os.path.join(root, "images")):
        for name in files:
            path = os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/")
            if path not in used_images:
                error(path, "image is not used in catalog.json")


def check_against_base(root, catalog, base_root):
    base = colours_of(load(base_root))
    current = colours_of(catalog)
    for colour_id, old in base.items():
        new = current.get(colour_id)
        if new is None:
            error(f"colour {colour_id}", "was published and cannot be removed or renamed, people may have picked it")
            continue
        old_revision = old.get("revision", 1)
        new_revision = new.get("revision", 1)
        if isinstance(new_revision, int) and new_revision < old_revision:
            error(f"colour {colour_id}", f"revision went down from {old_revision} to {new_revision}")
        old_image = os.path.join(base_root, old.get("image", ""))
        new_image = os.path.join(root, new.get("image", ""))
        if os.path.isfile(old_image) and os.path.isfile(new_image) \
                and digest(old_image) != digest(new_image) and new_revision == old_revision:
            warn(f"colour {colour_id}", "picture replaced, its revision is raised after the merge")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--base")
    args = parser.parse_args()

    try:
        catalog = load(args.root)
    except Exception as exc:
        print(f"catalog.json cannot be read: {exc}")
        return 1

    if catalog.get("schema") != SCHEMA:
        error("catalog.json", f"schema must be {SCHEMA}")
    version = catalog.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        error("catalog.json", "version must be a whole number of at least 1")
    models = catalog.get("models")
    if not isinstance(models, list):
        error("catalog.json", "models is missing")
        models = []

    model_ids, colour_ids, device_ids, names, used_images = set(), set(), {}, {}, {}
    for index, model in enumerate(models):
        if not isinstance(model, dict):
            error(f"model {index}", "must be an object")
            continue
        check_model(args.root, model, index, model_ids, colour_ids, device_ids, names, used_images)
    check_unused_images(args.root, used_images)

    if args.base and os.path.isfile(os.path.join(args.base, "catalog.json")):
        check_against_base(args.root, catalog, args.base)
        base_version = load(args.base).get("version")
        if isinstance(version, int) and isinstance(base_version, int) and version < base_version:
            error("catalog.json", f"version went down from {base_version} to {version}; leave it as it is, it is raised after the merge")

    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    for message in warnings:
        print(f"::warning::{message}" if in_actions else f"warning  {message}")
    for message in errors:
        print(f"::error::{message}" if in_actions else f"error    {message}")

    colours = len(colour_ids)
    if errors:
        print(f"\n{len(errors)} problem(s) found.")
        return 1
    print(f"\nOK: {len(model_ids)} models, {colours} colours.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
