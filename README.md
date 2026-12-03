# Fishkee Decks

Official flashcard decks for the Fishkee app.

Each top-level folder is a **collection**; each `.fishkee` file in it is a **deck**; images and sounds live in the
collection's `media/` folder. In the app you can add a single deck, a whole collection, or browse everything.

| Collection | Decks |
|---|---|
| Chemistry | Common Ions & Charges, Periodic Table, Periodic Table Atomic Numbers |
| Computer Science | Computer Science History, Programming Definitions |
| Geography | European Capitals, European Countries, South America Countries |
| Languages | German, Italian, Japanese, Polish and Spanish Basics |

## Contributing

See [GUIDELINES.md](GUIDELINES.md) for the deck format, accepted images and sounds, and content guidelines.
Before opening a pull request, check your changes:

```bash
python3 verify_fishkee.py .
```
