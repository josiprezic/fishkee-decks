#!/usr/bin/env python3
"""
Fishkee deck verifier.

Checks Fishkee decks, collections and whole catalog repositories against the rules the app enforces
(see docs/deck-guidelines.md), plus a few things the app can't check for you: typos in field names,
media file names that only match on a case-insensitive disk, unused media, and image shape.

Usage:
    python3 verify_fishkee.py PATH [PATH ...] [--strict]

PATH can be:
    a deck file          Languages/spanish-basics.fishkee
    a collection folder  Languages/
    a catalog repository .   (every top-level folder is a collection)

Exit code 0 when there are no errors (warnings allowed; with --strict warnings fail too), 1 otherwise.
Needs only Python 3.8+ (standard library).
"""

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata

# ---------------------------------------------------------------------------------------------------------------------
# Limits — keep in sync with the app (FishkeeDeckSchema / MediaLimits).
# ---------------------------------------------------------------------------------------------------------------------

DECK_FILE_MAX_BYTES = 5 * 1024 * 1024
TITLE_MAX = 36
DESCRIPTION_MAX = 100
EMOJI_MAX = 8
CARD_SIDE_MAX = 400
CARDS_MIN, CARDS_MAX = 1, 2000
ALT_TEXT_MAX = 200
MEDIA_FILE_MAX_BYTES = 2 * 1024 * 1024
DECK_MEDIA_MAX_BYTES = 100 * 1024 * 1024
CATALOG_DECKS_MAX = 100
IMAGE_STANDARD_PX = 1200
FORMAT_VERSIONS = {1, 2}

IMAGE_EXTS = {"jpg", "jpeg", "png", "heic"}
AUDIO_EXTS = {"m4a", "mp3", "aac"}

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
MEDIA_PATH_RE = re.compile(r"^media/([0-9A-Fa-f]{64})\.([A-Za-z0-9]+)$")

DECK_KEYS = {"formatVersion", "id", "version", "name", "description", "presentationEmoji",
             "presentationColorHex", "randomized", "cards"}
CARD_KEYS = {"id", "frontText", "backText", "frontImage", "frontImageAlt", "frontAudio",
             "backImage", "backImageAlt", "backAudio"}
COLLECTION_KEYS = {"name", "description", "order"}
COLLECTION_META = "_collection.json"
DECK_EXT = ".fishkee"

# ---------------------------------------------------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------------------------------------------------


class Report:
    def __init__(self):
        self.items = []  # (level, where, message)

    def error(self, where, msg):
        self.items.append(("ERROR", where, msg))

    def warn(self, where, msg):
        self.items.append(("WARN", where, msg))

    @property
    def errors(self):
        return sum(1 for i in self.items if i[0] == "ERROR")

    @property
    def warnings(self):
        return sum(1 for i in self.items if i[0] == "WARN")

    def print(self):
        by_where = {}
        for level, where, msg in self.items:
            by_where.setdefault(where, []).append((level, msg))
        def natural(key):  # "card 9" before "card 10"
            return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", key)]
        for where in sorted(by_where, key=natural):
            print(f"\n{where}")
            for level, msg in sorted(by_where[where], key=lambda x: x[0] != "ERROR"):
                print(f"  {level:<5} {msg}")


# ---------------------------------------------------------------------------------------------------------------------
# Text helpers (match the app's normalization and character counting)
# ---------------------------------------------------------------------------------------------------------------------


def normalized(text):
    """Line breaks and runs of whitespace become one space; leading/trailing whitespace removed."""
    return " ".join(text.split())


def char_count(text):
    """Approximate user-visible characters (grapheme clusters), as the app counts them."""
    count = 0
    joining = False
    prev_regional = False
    for ch in text:
        cp = ord(ch)
        if cp == 0x200D:  # zero-width joiner: next symbol belongs to the previous one
            joining = True
            continue
        if (unicodedata.category(ch) in ("Mn", "Me") or 0xFE00 <= cp <= 0xFE0F
                or 0x1F3FB <= cp <= 0x1F3FF or 0xE0020 <= cp <= 0xE007F):
            continue
        if joining:
            joining = False
            continue
        if 0x1F1E6 <= cp <= 0x1F1FF:  # flags are pairs of regional indicators
            if prev_regional:
                prev_regional = False
                continue
            prev_regional = True
            count += 1
            continue
        prev_regional = False
        count += 1
    return count


def rel(path, base):
    try:
        return os.path.relpath(path, base)
    except ValueError:
        return path


# ---------------------------------------------------------------------------------------------------------------------
# Media inspection
# ---------------------------------------------------------------------------------------------------------------------


def exact_name_exists(folder, name):
    """True only if a file with exactly this name (same letter case) exists — GitHub is case-sensitive even when
    your disk isn't."""
    try:
        return name in os.listdir(folder)
    except OSError:
        return False


def sniff_kind(data):
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) > 12 and data[4:8] == b"ftyp":
        brand = data[8:12]
        if brand in (b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1"):
            return "heic"
        return "mp4audio"
    if data.startswith(b"ID3") or (len(data) > 1 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
        return "mpegaudio"  # MP3 or ADTS AAC
    if data.startswith(b"version https://git-lfs"):
        return "lfs"
    return None


def image_size(data, kind):
    try:
        if kind == "png" and len(data) >= 24:
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        if kind == "jpeg":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                    i += 2
                    continue
                length = int.from_bytes(data[i + 2:i + 4], "big")
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    h = int.from_bytes(data[i + 5:i + 7], "big")
                    w = int.from_bytes(data[i + 7:i + 9], "big")
                    return w, h
                i += 2 + length
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------------------------------------------------
# Deck
# ---------------------------------------------------------------------------------------------------------------------


class DeckResult:
    def __init__(self, path):
        self.path = path
        self.id = None
        self.name = None
        self.media_names = set()  # file names (as written) this deck references
        self.media_bytes = 0
        self.ok = False


def check_string(report, where, value, field, max_len, required=True):
    if value is None:
        if required:
            report.error(where, f"`{field}` is missing.")
        return None
    if not isinstance(value, str):
        report.error(where, f"`{field}` must be text.")
        return None
    text = normalized(value)
    if len(text) > 0 and char_count(text) > max_len:
        report.error(where, f"`{field}` is {char_count(text)} characters; the maximum is {max_len}.")
    return text


def verify_deck(path, report, base, media_cache):
    where = rel(path, base)
    result = DeckResult(path)
    size = os.path.getsize(path)
    if size > DECK_FILE_MAX_BYTES:
        report.error(where, f"File is {size / 1048576:.1f} MB; the maximum is 5 MB.")
        return result
    try:
        with open(path, "rb") as f:
            raw = f.read()
        if raw.startswith(b"version https://git-lfs"):
            report.error(where, "This is a Git LFS pointer, not the deck. Don't store decks or media in Git LFS.")
            return result
        deck = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        report.error(where, "File isn't UTF-8 text.")
        return result
    except json.JSONDecodeError as e:
        report.error(where, f"Not valid JSON: {e.msg} (line {e.lineno}, column {e.colno}).")
        return result
    if not isinstance(deck, dict):
        report.error(where, "The file must contain one JSON object.")
        return result

    for key in deck:
        if key not in DECK_KEYS:
            report.warn(where, f"Unknown field `{key}` (ignored by the app — typo?).")

    fv = deck.get("formatVersion")
    if not isinstance(fv, int) or isinstance(fv, bool) or fv not in FORMAT_VERSIONS:
        report.error(where, "`formatVersion` must be 1 (text only) or 2 (with images or sounds).")

    deck_id = deck.get("id")
    if deck_id is None:
        report.error(where, "`id` is missing. Every catalog deck needs a permanent id (e.g. \"spanish-basics\").")
    elif not isinstance(deck_id, str) or not ID_RE.match(deck_id):
        report.error(where, f"`id` {json.dumps(deck_id)} is invalid: use 1–128 letters, digits, dots, dashes or "
                            "underscores, starting with a letter or digit.")
    else:
        result.id = deck_id

    version = deck.get("version")
    if version is None:
        report.error(where, "`version` is missing. Use 1 for a new deck and increase it whenever the deck changes.")
    elif not isinstance(version, int) or isinstance(version, bool) or version < 1:
        report.error(where, "`version` must be a whole number, 1 or higher.")

    name = check_string(report, where, deck.get("name"), "name", TITLE_MAX)
    if name is not None and not name:
        report.error(where, "`name` is empty.")
    result.name = name or None
    check_string(report, where, deck.get("description"), "description", DESCRIPTION_MAX)

    emoji = deck.get("presentationEmoji")
    if emoji is not None:
        if not isinstance(emoji, str):
            report.error(where, "`presentationEmoji` must be text.")
        elif char_count(normalized(emoji)) > EMOJI_MAX:
            report.error(where, f"`presentationEmoji` has more than {EMOJI_MAX} symbols.")
    color = deck.get("presentationColorHex")
    if color is not None and (not isinstance(color, str) or (color.strip() and not COLOR_RE.match(color.strip()))):
        report.error(where, "`presentationColorHex` must look like #RRGGBB (e.g. #E4572E).")
    randomized = deck.get("randomized")
    if randomized is not None and not isinstance(randomized, bool):
        report.error(where, "`randomized` must be true or false.")
    elif randomized:
        report.warn(where, "`randomized` is on: catalog decks are re-read on every refresh, so the cards (and "
                           "lessons) would reshuffle each time. Leave it off for catalog decks.")

    cards = deck.get("cards")
    if not isinstance(cards, list):
        report.error(where, "`cards` must be a list.")
        return result
    if not CARDS_MIN <= len(cards) <= CARDS_MAX:
        report.error(where, f"The deck has {len(cards)} cards; it needs between {CARDS_MIN} and {CARDS_MAX}.")

    deck_dir = os.path.dirname(path)
    media_dir = os.path.join(deck_dir, "media")
    seen_card_ids = {}
    seen_media = set()
    has_media = False

    for index, card in enumerate(cards, start=1):
        cwhere = f"{where} · card {index}"
        if not isinstance(card, dict):
            report.error(cwhere, "Each card must be a JSON object.")
            continue
        for key in card:
            if key not in CARD_KEYS:
                report.warn(cwhere, f"Unknown field `{key}` (ignored by the app — typo?).")
        cid = card.get("id")
        if cid is None:
            report.error(cwhere, "`id` is missing. Every card needs a permanent id, unique in the deck.")
        elif not isinstance(cid, str) or not ID_RE.match(cid):
            report.error(cwhere, f"`id` {json.dumps(cid)} is invalid: use 1–128 letters, digits, dots, dashes or "
                                 "underscores, starting with a letter or digit.")
        elif cid in seen_card_ids:
            report.error(cwhere, f"`id` \"{cid}\" is already used by card {seen_card_ids[cid]}.")
        else:
            seen_card_ids[cid] = index
            cwhere = f"{where} · card {index} ({cid})"

        for side in ("front", "back"):
            text = check_string(report, cwhere, card.get(f"{side}Text"), f"{side}Text", CARD_SIDE_MAX)
            side_has_media = False
            for kind, exts in (("Image", IMAGE_EXTS), ("Audio", AUDIO_EXTS)):
                field = f"{side}{kind}"
                value = card.get(field)
                if value is None:
                    continue
                side_has_media = True
                has_media = True
                if not isinstance(value, str):
                    report.error(cwhere, f"`{field}` must be a path like media/<sha256>.<ext>.")
                    continue
                m = MEDIA_PATH_RE.match(value)
                if not m:
                    report.error(cwhere, f"`{field}` \"{value}\" must be exactly media/<64-character SHA-256>.<ext>.")
                    continue
                digest, ext = m.group(1), m.group(2)
                if ext.lower() not in exts:
                    allowed = ", ".join(sorted(exts))
                    report.error(cwhere, f"`{field}` must be one of: {allowed} (found .{ext}).")
                    continue
                file_name = value[len("media/"):]
                result.media_names.add(file_name)
                check_media_file(report, cwhere, field, media_dir, file_name, digest, ext.lower(), kind,
                                 media_cache, result, seen_media)
            if text is not None and not text and not side_has_media:
                report.error(cwhere, f"The {side} is empty: it needs text, an image or a sound.")
            alt = card.get(f"{side}ImageAlt")
            if alt is not None:
                if not isinstance(alt, str):
                    report.error(cwhere, f"`{side}ImageAlt` must be text.")
                elif char_count(normalized(alt)) > ALT_TEXT_MAX:
                    report.error(cwhere, f"`{side}ImageAlt` is longer than {ALT_TEXT_MAX} characters.")
                if card.get(f"{side}Image") is None:
                    report.warn(cwhere, f"`{side}ImageAlt` is set but there is no `{side}Image`.")
            elif card.get(f"{side}Image") is not None:
                report.warn(cwhere, f"`{side}Image` has no `{side}ImageAlt` description (used by VoiceOver).")

    if has_media and fv == 1:
        report.warn(where, "Cards use images or sounds: set `formatVersion` to 2.")
    if result.media_bytes > DECK_MEDIA_MAX_BYTES:
        report.error(where, f"Media used by this deck totals {result.media_bytes / 1048576:.1f} MB; "
                            f"the maximum is {DECK_MEDIA_MAX_BYTES // 1048576} MB.")
    result.ok = True
    return result


def check_media_file(report, where, field, media_dir, file_name, digest, ext, kind, cache, result, seen):
    path = os.path.join(media_dir, file_name)
    if not exact_name_exists(media_dir, file_name):
        if os.path.exists(path):
            report.error(where, f"`{field}`: media/{file_name} exists only with different letter case. "
                                "GitHub is case-sensitive — make the name in the deck match the file exactly.")
        else:
            report.error(where, f"`{field}`: media/{file_name} is missing (expected next to the deck, in media/).")
        return
    if path not in cache:
        with open(path, "rb") as f:
            data = f.read()
        cache[path] = (data, hashlib.sha256(data).hexdigest())
    data, actual = cache[path]
    if file_name not in seen:
        seen.add(file_name)
        result.media_bytes += len(data)
    sniffed = sniff_kind(data[:64])
    if sniffed == "lfs":
        report.error(where, f"media/{file_name} is a Git LFS pointer. Commit media files directly, without LFS.")
        return
    if actual != digest.lower():
        report.error(where, f"media/{file_name}: the name doesn't match the file's contents. "
                            f"This file should be named {actual}.{ext} (and referenced as media/{actual}.{ext}).")
    if len(data) > MEDIA_FILE_MAX_BYTES:
        report.error(where, f"media/{file_name} is {len(data) / 1048576:.1f} MB; the maximum is 2 MB per file.")
    if kind == "Image":
        expected = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "heic": "heic"}[ext]
        if sniffed and sniffed != expected:
            report.warn(where, f"media/{file_name} has a .{ext} name but looks like {sniffed.upper()} data.")
        size = image_size(data, sniffed)
        if size:
            w, h = size
            if max(w, h) > 3 * min(w, h):
                report.warn(where, f"media/{file_name} is {w}×{h}; such a long, narrow image will look tiny on a card.")
            if max(w, h) > IMAGE_STANDARD_PX:
                report.warn(where, f"media/{file_name} is {w}×{h}; 1200 pixels on the longer side is enough and keeps "
                                   "downloads small.")
            elif max(w, h) < 600:
                report.warn(where, f"media/{file_name} is only {w}×{h}; it may look blurry on cards (1200 pixels on the "
                                   "longer side recommended).")
    else:
        if sniffed not in ("mp4audio", "mpegaudio"):
            report.warn(where, f"media/{file_name} doesn't look like an M4A, AAC or MP3 sound.")


# ---------------------------------------------------------------------------------------------------------------------
# Collection / catalog
# ---------------------------------------------------------------------------------------------------------------------


def verify_collection_meta(folder, report, base):
    path = os.path.join(folder, COLLECTION_META)
    if not os.path.isfile(path):
        return
    where = rel(path, base)
    try:
        with open(path, "rb") as f:
            meta = json.loads(f.read().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        report.error(where, f"Not valid JSON ({e}). The app ignores the whole file.")
        return
    if not isinstance(meta, dict):
        report.error(where, "Must be one JSON object. The app ignores the whole file.")
        return
    for key in meta:
        if key not in COLLECTION_KEYS:
            report.warn(where, f"Unknown field `{key}` (ignored — typo?).")
    if "name" in meta:
        n = meta["name"]
        if not isinstance(n, str):
            report.error(where, "`name` must be text.")
        elif char_count(normalized(n)) > TITLE_MAX:
            report.warn(where, f"`name` is longer than {TITLE_MAX} characters and will be cut.")
    if "description" in meta:
        d = meta["description"]
        if not isinstance(d, str):
            report.error(where, "`description` must be text.")
        elif char_count(normalized(d)) > DESCRIPTION_MAX:
            report.warn(where, f"`description` is longer than {DESCRIPTION_MAX} characters and will be cut.")
    if "order" in meta and (not isinstance(meta["order"], int) or isinstance(meta["order"], bool)):
        report.error(where, "`order` must be a whole number.")


def deck_files_in(folder):
    return sorted(os.path.join(folder, n) for n in os.listdir(folder)
                  if n.lower().endswith(DECK_EXT) and os.path.isfile(os.path.join(folder, n)))


def verify_collection(folder, report, base, media_cache):
    where = rel(folder, base) or "."
    verify_collection_meta(folder, report, base)
    decks = [verify_deck(p, report, base, media_cache) for p in deck_files_in(folder)]
    if not decks:
        report.warn(where, "No .fishkee decks directly in this folder.")
    # Decks deeper inside the collection need their own media/ next to them; flag them so it's a conscious choice.
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "media"]
        if root == folder:
            continue
        for n in files:
            if n.lower().endswith(DECK_EXT):
                report.warn(rel(os.path.join(root, n), base),
                            "Deck is in a subfolder. Keep decks directly in the collection folder "
                            "(its media would have to be in a media/ folder next to it).")
    check_media_folder(folder, decks, report, base)
    return decks


def check_media_folder(folder, decks, report, base):
    media_dir = os.path.join(folder, "media")
    if not os.path.isdir(media_dir):
        return
    used = set()
    for d in decks:
        used |= d.media_names
    for name in sorted(os.listdir(media_dir)):
        path = os.path.join(media_dir, name)
        if name.startswith(".") or os.path.isdir(path):
            continue
        where = rel(path, base)
        m = re.match(r"^([0-9A-Fa-f]{64})\.([A-Za-z0-9]+)$", name)
        if not m or m.group(2).lower() not in IMAGE_EXTS | AUDIO_EXTS:
            report.warn(where, "Not a Fishkee media file name (<sha256>.<ext> with a supported type); "
                               "the app never uses it.")
        elif name not in used:
            report.warn(where, "Not used by any deck in this collection (safe to delete).")


def check_unique(report, decks, scope_where):
    by_id, by_name = {}, {}
    for d in decks:
        if not d.ok:
            continue
        if d.id:
            by_id.setdefault(d.id, []).append(d)
        if d.name:
            by_name.setdefault(d.name.lower(), []).append(d)
    for deck_id, group in by_id.items():
        if len(group) > 1:
            files = ", ".join(rel(d.path, scope_where) for d in group)
            report.error(rel(group[0].path, scope_where), f"Deck id \"{deck_id}\" is used by more than one deck: {files}. "
                                                         "Ids must be unique; the app would show only the first.")
    for _, group in by_name.items():
        if len(group) > 1:
            files = ", ".join(rel(d.path, scope_where) for d in group)
            report.error(rel(group[0].path, scope_where), f"Title \"{group[0].name}\" is used by more than one deck: "
                                                         f"{files}. Titles must be unique in a catalog.")


def verify_catalog(root, report, base, media_cache):
    all_decks = []
    collections = 0
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if name.startswith(".") or not os.path.isdir(path):
            continue
        has_decks = any(fn.lower().endswith(DECK_EXT) for _, _, fs in os.walk(path) for fn in fs)
        if not has_decks:
            continue
        collections += 1
        all_decks += verify_collection(path, report, base, media_cache)
    root_decks = deck_files_in(root)
    for p in root_decks:
        report.warn(rel(p, base), "Deck at the repository root shows up as a “Repository root” collection. "
                                  "Put decks in a collection folder.")
        all_decks.append(verify_deck(p, report, base, media_cache))
    if os.path.isdir(os.path.join(root, "media")) and root_decks:
        check_media_folder(root, [d for d in all_decks if os.path.dirname(d.path) == root], report, base)
    if len(all_decks) > CATALOG_DECKS_MAX:
        report.error(rel(root, base) or ".", f"The catalog has {len(all_decks)} decks; the app can load at most "
                                             f"{CATALOG_DECKS_MAX}.")
    attrs = os.path.join(root, ".gitattributes")
    if os.path.isfile(attrs):
        with open(attrs, encoding="utf-8", errors="replace") as f:
            if "filter=lfs" in f.read():
                report.warn(".gitattributes", "Git LFS is configured. Decks and media must be committed directly; "
                                              "LFS files can't be downloaded by the app.")
    check_unique(report, all_decks, base)
    return all_decks, collections


# ---------------------------------------------------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------------------------------------------------


def classify(path):
    if os.path.isfile(path):
        return "deck"
    if any(n.lower().endswith(DECK_EXT) for n in os.listdir(path)) and not any(
            os.path.isdir(os.path.join(path, n)) and n != "media" and not n.startswith(".")
            and any(fn.lower().endswith(DECK_EXT) for _, _, fs in os.walk(os.path.join(path, n)) for fn in fs)
            for n in os.listdir(path)):
        return "collection"
    return "catalog"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Verify Fishkee decks, collections and catalog repositories before publishing.")
    parser.add_argument("paths", nargs="+", help="deck file, collection folder, or catalog repository folder")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(argv)

    report = Report()
    cache = {}
    deck_total = 0
    base = os.getcwd()
    for raw in args.paths:
        path = os.path.abspath(raw)
        if not os.path.exists(path):
            report.error(raw, "No such file or folder.")
            continue
        kind = classify(path)
        if kind == "deck":
            if not path.lower().endswith(DECK_EXT):
                report.error(rel(path, base), "Deck files must end in .fishkee.")
                continue
            verify_deck(path, report, base, cache)
            deck_total += 1
            print(f"Checked deck {rel(path, base)}")
        elif kind == "collection":
            decks = verify_collection(path, report, base, cache)
            check_unique(report, decks, base)
            deck_total += len(decks)
            print(f"Checked collection {rel(path, base) or '.'} ({len(decks)} decks)")
        else:
            decks, collections = verify_catalog(path, report, base, cache)
            deck_total += len(decks)
            print(f"Checked catalog {rel(path, base) or '.'} ({collections} collections, {len(decks)} decks)")

    report.print()
    failed = report.errors > 0 or (args.strict and report.warnings > 0)
    print(f"\n{deck_total} deck(s): {report.errors} error(s), {report.warnings} warning(s). "
          + ("Not ready to publish." if failed else "Ready to publish."))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
