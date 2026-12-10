# Adding a visual

Thanks for helping.

## The easy way: the helper tool

1. Open the **[helper tool](https://fl-gs.github.io/emumapper-visuals/)** and drop your picture (PNG or WebP, background removed).
2. Fill in the brand, the model and the colour, and check the colour dots.
3. Copy the picture, open the form: everything is filled in. Paste the picture in it and send it.

The form can also be used on its own: [a new issue with the **New controller picture** form](../../issues/new?template=new-visual.yml).

After sending, the picture is converted, named, its colours and translations are found, and a pull request is opened for review. If something is wrong, a comment on your issue says what to fix.

## By hand, with a pull request

For people used to GitHub. A pull request changes `catalog.json` and adds one picture per colour. A check runs on every pull request; the maintainer then looks at the picture and accepts it or not.

### 1. The picture

- **WebP**, **transparent background**
- Controller seen **from the front**, centred, with little empty space around it
- **500 to 1200 px wide** (800 px is ideal), **400 KB at most**
- An official product picture is fine: cut the controller out so the background is transparent.

Save it as `images/<brand>/<model>_<colour>.webp`, all lowercase with `_` instead of spaces, for example `images/8bitdo/ultimate_2c_mint.webp`.

### 2. The catalogue

**New colour of a model already listed:** add an entry to its `colours`.

**New model:** add a model to `models`, copying an existing one. Pick ids in lowercase with `_`:
- model id: `<brand>_<model>`, e.g. `8bitdo_ultimate_2c`
- colour id: `<model>_<colour>`, e.g. `ultimate_2c_mint`

Fill in `name` at least in English (`en`), and in other languages if you can. Put your GitHub name in `author`.

### 3. How EmuMapper recognises the controller

Give at least one of these in `match`.

**Its id (`ids`, best).** The vendor and product numbers of the controller, like `2dc8:301b`. One controller can have a different id over Bluetooth, USB cable and its own dongle: add the ones you know.
- On Android with adb: `adb shell cat /proc/bus/input/devices`, then read `Vendor=` and `Product=` on the lines just above the controller's name.
- On Windows (USB): Device Manager → the controller → Properties → Details → Hardware Ids, read `VID_xxxx` and `PID_xxxx`.

**Its name (`names`).** A part of the name Android shows for the controller, in lowercase. EmuMapper shows this name under "Player 1". Pick a part that is specific to the model: `8bitdo ultimate 2c`, not just `8bitdo`.

### 4. Replacing a picture

Upload the new picture with the same file name, in a new branch, and open a pull request. Nothing to change in `catalog.json`: once it is merged, the colour's `revision` is raised so devices download the new picture. The [helper tool](https://fl-gs.github.io/emumapper-visuals/) can prepare the file: drop the picture, type the brand, model and colour, and use the download button.

The pull request then gets a comment with the published picture next to the new one: check it is the right controller.

A published colour is never removed or renamed.

### 5. Check before sending (optional)

```
pip install pillow
python scripts/validate.py
```

GitHub runs the same check on your pull request.
