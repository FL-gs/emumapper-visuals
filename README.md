# EmuMapper visuals

Controller and console pictures used by EmuMapper.

EmuMapper reads `catalog.json`, finds the model of each controller that connects, and downloads its picture the first time it is needed. Pictures are then kept on the device, so they still show offline.

Anyone can add a controller or a new colour. The easiest way is the **[helper tool](https://fl-gs.github.io/emumapper-visuals/)**: it prepares the picture, shows how it looks in the app, and fills in [the form](../../issues/new?template=new-visual.yml) for you. It can also be done by hand: see [CONTRIBUTING.md](CONTRIBUTING.md).

## How it is organised

```
catalog.json              list of models and their colours
app-version.json          latest EmuMapper version and where to get it
images/<brand>/<name>.webp
scripts/validate.py       checks the catalogue and the pictures
scripts/from_issue.py     turns the form into a picture and a catalogue entry
scripts/colours.json      colour names in English and French
```

`version` at the top of `catalog.json` is raised automatically after every change merged into `main`, so EmuMapper knows which catalogue is the newest. Leave it as it is.

A **model** is one controller or console (8BitDo Ultimate 2C). Each model has one or more **colours**, and each colour has one picture.

```json
{
  "id": "8bitdo_ultimate_2c",
  "type": "controller",
  "brand": "8BitDo",
  "model": "Ultimate 2C",
  "match": { "names": ["8bitdo ultimate 2c"], "ids": ["2dc8:301b"] },
  "defaultColour": "ultimate_2c_mint",
  "colours": [
    {
      "id": "ultimate_2c_mint",
      "revision": 1,
      "name": { "en": "Mint", "fr": "Menthe" },
      "swatches": ["#CDEFE3", "#F0655A"],
      "image": "images/8bitdo/ultimate_2c_mint.webp",
      "author": "EmuMapper"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `match.ids` | `vendor:product` ids of the controller, in lowercase hex. The most reliable way to recognise it. |
| `match.names` | Parts of the name Android gives the controller, in lowercase. Used when no id matches; the longest match wins. |
| `match.device` | Consoles only: maker and model of the device (`Build.MANUFACTURER`, `Build.MODEL`). |
| `match.builtIn` | Consoles only, optional: `vendor:product` id and Android name of the built-in controls, one per controller style. Both must match for EmuMapper to recognise them on first launch. |
| `defaultColour` | Colour shown until the player picks one. The first colour if left out. |
| `revision` | Raised by one each time the picture of a colour is replaced, so devices download it again. Raised automatically after the merge. |
| `swatches` | Two colours used for the round colour button in the app. |
| `author` | Who added the picture. |

A colour `id` never changes once it is published: players' choices are saved with it.

## Pictures and trademarks

Pictures and brand names belong to their owners and are only used here to identify the products. If you own a picture and want it removed, [open an issue](../../issues) and it will be taken down.
