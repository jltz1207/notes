"""Build an Anki .apkg from an Anki text-import file in this folder.

Usage:
    pip install genanki
    python build_apkg.py docker/docker_20261220.txt   # -> docker/docker_20261220.apkg

Paths are relative to this folder; the .apkg is written next to the .txt.

The .txt must use the headers this folder uses:
    #separator:tab, #html:true, #guid column:1, #deck column:2, #tags column:5
Columns: guid, deck, front, back, tags (space-separated).

The guid column becomes the Anki note guid, so re-importing a rebuilt .apkg
updates existing cards instead of duplicating them, and review history is kept.
"""
import hashlib
import sys
from pathlib import Path

import genanki

# Fixed id: changing it makes Anki treat the cards as a different note type.
MODEL_ID = 1738402913

MODEL = genanki.Model(
    MODEL_ID,
    "Basic (jason-notes)",
    fields=[{"name": "Front"}, {"name": "Back"}],
    templates=[{
        "name": "Card 1",
        "qfmt": "{{Front}}",
        "afmt": '{{FrontSide}}<hr id="answer">{{Back}}',
    }],
    css=(
        ".card { font-family: sans-serif; font-size: 18px; text-align: left;"
        " line-height: 1.5; color: black; background-color: white; }\n"
        ".nightMode.card { color: #eee; background-color: #222; }\n"
        "code { font-family: Consolas, monospace; font-size: 0.9em;"
        " background: rgba(127,127,127,0.15); padding: 0 3px; border-radius: 3px; }\n"
    ),
)


def deck_id(name: str) -> int:
    # Stable id per deck name, in the range Anki expects.
    return int(hashlib.sha1(name.encode("utf-8")).hexdigest()[:8], 16) + (1 << 30)


def build(txt: Path) -> Path:
    decks: dict[str, genanki.Deck] = {}
    for line in txt.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        guid, deck, front, back, tags = line.split("\t")
        if deck not in decks:
            decks[deck] = genanki.Deck(deck_id(deck), deck)
        decks[deck].add_note(genanki.Note(
            model=MODEL, fields=[front, back], guid=guid, tags=tags.split(),
        ))
    out = txt.with_suffix(".apkg")
    genanki.Package(list(decks.values())).write_to_file(out)
    total = sum(len(d.notes) for d in decks.values())
    print(f"{total} notes in {len(decks)} decks -> {out.name}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for arg in sys.argv[1:]:
        build(Path(__file__).parent / arg)
