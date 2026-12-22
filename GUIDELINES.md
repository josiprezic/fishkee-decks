# Creating Fishkee decks

This guide explains how to make flashcard decks for the Fishkee app: what a
deck file looks like, which images and sounds are accepted, how to organize decks into collections, how to publish
them on GitHub, and how to update them later without breaking anyone's learning progress.

You can follow it to make a single deck, a collection of decks, or a whole catalog of collections.

> **Easiest start:** make the deck in the Fishkee app (it handles images, sounds and ids for you), then share it.
> The shared file contains everything described below and can be published as is.

---

## 1. What you can publish

| Level | What it is | On GitHub |
|---|---|---|
| **Deck** | One set of cards | One `.fishkee` file |
| **Collection** | A group of related decks (e.g. “Geography”) | A folder of `.fishkee` files plus a `media/` folder |
| **Catalog** | All your collections | A GitHub repository; each top-level folder is a collection |

People can add one deck, one collection, or your whole catalog to Fishkee.

```
my-fishkee-decks/                     ← catalog (a GitHub repository)
├── Geography/                        ← collection
│   ├── _collection.json              ← optional: display name, description, order
│   ├── european-capitals.fishkee     ← deck
│   ├── world-flags.fishkee           ← deck
│   └── media/                        ← images and sounds for this collection's decks
│       ├── 3fa4…c9.jpg
│       └── 81b0…2e.m4a
└── Languages/
    ├── spanish-basics.fishkee
    └── media/
```

- Put each deck **directly in its collection folder**.
- All decks in a collection share that collection's `media/` folder. Someone who adds just one deck only downloads the
  images and sounds that deck uses.
- Don't put decks at the top level of the repository, and don't keep old copies or backups of decks in the repository:
  every `.fishkee` file is shown as a deck. Use Git history for older versions.
- A catalog can hold at most **100 decks**.

---

## 2. The deck file

A deck is a UTF-8 JSON file ending in `.fishkee`. The file name is only for you — what identifies the deck is the
`id` inside it.

```json
{
  "formatVersion": 2,
  "id": "spanish-basics",
  "version": 1,
  "name": "Spanish Basics",
  "description": "Everyday words and phrases.",
  "presentationEmoji": "🇪🇸",
  "presentationColorHex": "#E4572E",
  "cards": [
    {
      "id": "hola",
      "frontText": "hola",
      "backText": "hello",
      "frontAudio": "media/81b0…2e.m4a"
    },
    {
      "id": "gato",
      "frontText": "",
      "frontImage": "media/3fa4…c9.jpg",
      "frontImageAlt": "A cat sitting on a windowsill",
      "backText": "el gato"
    }
  ]
}
```

### Deck fields

| Field | Required | Rules |
|---|---|---|
| `formatVersion` | yes | `1` for text-only decks, `2` if any card has an image or sound. |
| `id` | yes | Permanent id of the deck. 1–128 characters: letters, digits, `.`, `-`, `_`; starts with a letter or digit. **Never change it** (see [Updating](#5-updating-a-published-deck)). |
| `version` | yes | Whole number, starting at `1`. Increase it every time you change the deck. |
| `name` | yes | Title, up to 36 characters. Must be unique within your catalog. |
| `description` | yes | Up to 100 characters. May be `""`. |
| `presentationEmoji` | no | Emoji shown on the deck's tile (up to 8 symbols). |
| `presentationColorHex` | no | Tile color as `#RRGGBB`, e.g. `#E4572E`. |
| `randomized` | no | Shuffles cards when loaded. Leave it out for published decks — the order would change every time the app refreshes. |
| `cards` | yes | 1 to 2000 cards. |

### Card fields

| Field | Required | Rules |
|---|---|---|
| `id` | yes | Permanent id of the card, unique within the deck (same characters as the deck `id`). Learners' progress is attached to it. Short ids like `"hola"` or `"c001"` are fine. |
| `frontText`, `backText` | yes | Up to 400 characters each; may be `""` if that side has an image or sound. |
| `frontImage`, `backImage` | no | An image from the collection's `media/` folder (see [Images](#images)). |
| `frontImageAlt`, `backImageAlt` | no | A short description of the image for people using VoiceOver, up to 200 characters. Strongly recommended for every image. |
| `frontAudio`, `backAudio` | no | A sound from the collection's `media/` folder (see [Sounds](#sounds)). |

Every side of every card needs **text, an image, or a sound** (or a mix).

### Writing text

- Text is shown on one line per side: line breaks and repeated spaces become a single space.
- Keep it short. Cards are small; a word or a short phrase reads best. Long text shrinks to fit.
- With an image on the same side, text appears below the image.
- In quizzes, answers are made from the back text of cards. Cards whose back is only an image are quizzed the other
  way round (the image is the question, the front text is the answer). Cards without any text can't be quizzed.

---

## 3. Images and sounds

### Images

| | |
|---|---|
| **Formats** | JPEG (`.jpg`, `.jpeg`), PNG (`.png`), HEIC (`.heic`) |
| **Shape** | Best is 7:10, the card's shape: it covers the whole card. Images close to it are trimmed slightly to fit; square and wide ones are shown whole on a matching color. If the side also has text, the middle square of the image is shown above it, so keep the subject in the middle. Don't add borders. |
| **Recommended size** | 840 × 1200 pixels, or 1200 on the longer side for other shapes. At least 600. |
| **File size** | Up to 2 MB each. A 1200 × 1200 JPEG at good quality is usually 150–300 KB. |
| **Transparency** | PNG transparency is fine; the card background shows through. |
| **Description** | Add `frontImageAlt` / `backImageAlt` so the image is accessible. Don't put the answer in the front image's description. |

### Sounds

| | |
|---|---|
| **Formats** | AAC in `.m4a` (recommended), `.aac`, MP3 (`.mp3`) |
| **Length** | Up to 30 seconds. A word or a short phrase is ideal. |
| **File size** | Up to 2 MB each. Mono AAC at 48–64 kbps keeps a 3-second clip around 20–30 KB. |
| **Quality** | Trim silence at the start and end; keep the volume consistent across a deck. |

Formats not listed above (e.g. GIF, WebP, SVG, WAV, OGG, video) are not supported.

### Naming media files

Media files are named after their contents: the file's **SHA-256 checksum** (64 hexadecimal characters) followed by
its extension, e.g. `3fa4…c9.jpg`. This means a file can never be overwritten by a different one with the same name,
and an image used by several decks is stored once.

Get the checksum, then rename the file:

| System | Command |
|---|---|
| macOS | `shasum -a 256 photo.jpg` |
| Linux | `sha256sum photo.jpg` |
| Windows (PowerShell) | `Get-FileHash photo.jpg -Algorithm SHA256` |

Put the file in the collection's `media/` folder and refer to it from the card as `media/<checksum>.<ext>`, spelled
exactly like the file name. If you edit a file later, its checksum changes — rename it again and update the cards.
The [verifier](#6-checking-before-you-publish) tells you the correct name of any file that doesn't match.

Decks made in the Fishkee app already use these names.

### Storing media on GitHub

- Commit media files directly. **Don't use Git LFS** — files stored in LFS can't be downloaded by the app.
- Keep each deck's images and sounds under 100 MB in total, and the whole repository well under 1 GB.
- Unused files in `media/` do no harm; delete them whenever you like.

---

## 4. Collections

A collection is a top-level folder in your repository. Its folder name is shown as the collection title, or you can
add an optional `_collection.json`:

```json
{ "name": "Geography", "description": "Countries, capitals and flags.", "order": 1 }
```

| Field | Rules |
|---|---|
| `name` | Title shown in the app, up to 36 characters. |
| `description` | Up to 100 characters. |
| `order` | Whole number. Collections are sorted by it (lowest first); collections without one come after, alphabetically. |

All fields are optional.

### Adding a deck that was shared from the app

A deck shared from Fishkee is a `.fishkeepack` file. It's a ZIP archive: rename it to `.zip` if needed and unzip it.
Inside are `deck.fishkee` and a `media/` folder.

1. Move `deck.fishkee` into the collection folder and give it a descriptive name, e.g. `spanish-basics.fishkee`.
2. Copy the files from its `media/` folder into the collection's `media/` folder.

---

## 5. Updating a published deck

People who add your deck keep a copy in their library. When you publish a new version, Fishkee offers them an update
and tells them what changed before they accept it.

To update a deck:

1. Edit its `.fishkee` file.
2. **Keep the deck `id`.**
3. **Keep the `id` of every card that stays** — also when you change its text, image or sound.
4. Give new cards new ids. Never reuse the id of a removed card for a different card.
5. **Increase `version`** (e.g. from `3` to `4`). Without a higher version, nobody is offered the update.
6. Add any new media to `media/`, then commit.

How learners' progress is affected:

| Change | Effect on progress |
|---|---|
| Edit a card's text, image or sound (same `id`) | Kept |
| Add cards | Kept; the new cards are new material |
| Reorder cards | Kept |
| Remove a card | Progress on that card is lost; all other cards keep theirs |
| Change a card's `id` | Same as removing the card and adding a new one |

Changing the deck `id` makes it a different deck: people who added it won't get updates, and it will appear as a
separate deck. Renaming the `.fishkee` file is fine, and so is moving it to another collection — copy the images and
sounds it uses into that collection's `media/` folder too.

To update a collection, add or remove `.fishkee` files (and edit `_collection.json`). People who added the collection
can add your new decks from the app.

---

## 6. Checking before you publish

Use the verifier script to check a deck, a collection or your whole catalog. It needs
[Python 3](https://www.python.org/downloads/) and nothing else.

```bash
python3 verify_fishkee.py Languages/spanish-basics.fishkee   # one deck
python3 verify_fishkee.py Languages                          # one collection
python3 verify_fishkee.py .                                  # the whole catalog
```

It reports **errors** (must be fixed — the app would reject or misread something) and **warnings** (works, but
probably not what you want), and ends with “Ready to publish.” or “Not ready to publish.” Add `--strict` to treat
warnings as errors.

It checks everything in this guide, including: required fields and limits, unique deck ids, card ids and titles,
media paths, that every media file exists with exactly the same name (letter case included), that each file's name
matches its checksum, file sizes, image shape and size, Git LFS, unknown field names (typos), and unused media.

Not checked: sound length, and whether your content follows the guidelines below.

---

## 7. Content guidelines

- **Only publish what you have the right to share.** Use your own photos, recordings and text, or material whose
  license allows redistribution (e.g. public domain or a suitable Creative Commons license) — and give credit where the
  license asks for it, for example in your repository's README.
- **No personal data.** Don't include other people's names, faces, voices, contact details or other personal
  information without their permission.
- **Keep it appropriate for learners.** No hateful, violent, sexual or otherwise harmful content.
- **Be accurate.** Learners trust the back of the card; double-check answers, spelling and pronunciation.
- **Make it accessible.** Describe images, keep text readable, and use clear recordings.
- Everything in a public GitHub repository is public, including its history. Don't commit anything you wouldn't want
  others to see.

---

## Checklist

- [ ] Decks are in collection folders; media is in the collection's `media/` folder.
- [ ] Every deck has `formatVersion`, a permanent `id`, a `version`, a unique `name`, and a `description`.
- [ ] Every card has a permanent `id`, and each side has text, an image or a sound.
- [ ] Images are JPEG/PNG/HEIC (1200 pixels on the longer side recommended), sounds are M4A/AAC/MP3 up to 30 seconds, each file ≤ 2 MB.
- [ ] Media files are named by their SHA-256 checksum and referenced with exactly that name.
- [ ] Images have descriptions.
- [ ] No Git LFS; no old copies of decks.
- [ ] When changing a published deck: same ids, higher `version`.
- [ ] You have the right to share all content.
- [ ] `python3 verify_fishkee.py .` says “Ready to publish.”
