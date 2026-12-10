"""
Run after a push to main: raises the revision of each colour whose picture changed without one,
then the catalogue version if anything in the catalogue changed.

    python scripts/bump.py <commit before the push>

Prints the commit message, or nothing when there is nothing to raise.
"""

import json
import re
import subprocess
import sys

CATALOG = "catalog.json"


def git(*args, binary=False):
    result = subprocess.run(["git", *args], capture_output=True, check=False)
    if result.returncode != 0:
        return None
    return result.stdout if binary else result.stdout.decode("utf-8")


def colours(catalog):
    return {colour["id"]: colour
            for model in catalog.get("models", [])
            for colour in model.get("colours", [])
            if isinstance(colour, dict) and "id" in colour}


def main():
    before = sys.argv[1]
    text = open(CATALOG, encoding="utf-8").read()
    old_text = git("show", f"{before}:{CATALOG}")
    if old_text is None:
        return
    old = colours(json.loads(old_text))
    new = colours(json.loads(text))

    raised = []
    for colour_id, colour in new.items():
        previous = old.get(colour_id)
        if previous is None or colour.get("revision") != previous.get("revision"):
            continue
        old_image = git("show", f"{before}:{previous.get('image', '')}", binary=True)
        new_image = git("show", f"HEAD:{colour.get('image', '')}", binary=True)
        if old_image is None or new_image is None or old_image == new_image:
            continue
        revision = colour["revision"] + 1
        pattern = re.compile(r'("id": "' + re.escape(colour_id) + r'", "revision": )\d+')
        text, count = pattern.subn(lambda m: m.group(1) + str(revision), text, count=1)
        if count:
            raised.append(f"{colour_id}: revision {revision - 1} to {revision}")

    if not raised and text == old_text:
        return

    match = re.search(r'^  "version": (\d+),$', text, re.M)
    if not match:
        raise SystemExit("catalog.json has no version line")
    version = int(match.group(1)) + 1
    text = text[:match.start(1)] + str(version) + text[match.end(1):]
    open(CATALOG, "w", encoding="utf-8", newline="\n").write(text)

    print(f"Raise the catalogue version to {version}")
    if raised:
        print()
        print("\n".join(raised))


if __name__ == "__main__":
    main()
