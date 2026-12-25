# Fishkee Decks

Official flashcard decks for the Fishkee app.

Each top-level folder is a **collection**; each `.fishkee` file in it is a **deck**; images and sounds live in the
collection's `media/` folder. In the app you can add a single deck, a whole collection, or browse everything.

| Collection | Decks |
|---|---|
| Languages | Dutch Basics, French Basics, German Basics, German Numbers & Time, Italian Basics, Italian Food & Drink, Japanese Basics, Polish Basics, Portuguese Basics, Spanish Basics, Spanish Travel Phrases |
| Food | Fruits & Vegetables |
| Geography | Africa on the Map, African Capitals, Asia on the Map, Asian Capitals, Continents, Europe on the Map, European Capitals, Flags of Africa, Flags of Asia, Flags of Europe, Flags of Oceania, Flags of the Americas, North & Central American Capitals, Oceania Capitals, South America Countries, South American Capitals, The Americas on the Map, US States & Capitals, US States on the Map, World Landmarks |
| Chemistry | Common Ions & Charges, Periodic Table Atomic Numbers, Periodic Table |
| Physics | Circuit Symbols, Physical Constants, SI Units |
| Astronomy | Constellations, Planets & Moons, Space Missions |
| Animals | Animals, Birds, Dog Breeds |
| Human Body | Bones, Organs, Muscles |
| Music | Guitar Chords, Piano Chords, Reading Music |
| Art | Famous Paintings |
| Codes & Signals | Braille Alphabet, Flag Semaphore, Morse Code, Nautical Signal Flags |
| Games | Chess Openings |
| Math | Function Graphs, Geometric Shapes, Math Formulas, Multiplication Table, Roman Numerals, Squares & Square Roots |
| Computer Science | Big-O Complexity, Computer Science History, Git Commands, HTTP Status Codes, macOS Keyboard Shortcuts, Programming Definitions |

Paintings, animal photos, bird plates, space photos, food photos and body drawings are public domain or CC0; see `Animals/SOURCES.md`, `Art/SOURCES.md`, `Astronomy/SOURCES.md`, `Food/SOURCES.md` and `Human Body/SOURCES.md`.

Maps are drawn from [Natural Earth](https://www.naturalearthdata.com) data, which is in the public domain. Some borders
are disputed; the maps are simplified for learning and don't express a view on them.

Chess boards, chord diagrams, code signals, circuit symbols, shapes and graphs are drawn for this catalog; the chess
pieces come from the free font DejaVu Sans, see `Games/SOURCES.md`.

Music symbols are drawn with the open font Bravura; see `Music/SOURCES.md`.

Flags are in the public domain and landmark photos are public domain or CC0; see `Geography/SOURCES.md`.

## Contributing

See [GUIDELINES.md](GUIDELINES.md) for the deck format, accepted images and sounds, and content guidelines.
Before opening a pull request, check your changes:

```bash
python3 verify_fishkee.py .
```
