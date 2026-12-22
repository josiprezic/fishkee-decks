# Fishkee Decks

Official flashcard decks for the Fishkee app.

Each top-level folder is a **collection**; each `.fishkee` file in it is a **deck**; images and sounds live in the
collection's `media/` folder. In the app you can add a single deck, a whole collection, or browse everything.

| Collection | Decks |
|---|---|
| Languages | Dutch Basics, French Basics, German Basics, German Numbers & Time, Italian Basics, Italian Food & Drink, Japanese Basics, Polish Basics, Portuguese Basics, Spanish Basics, Spanish Travel Phrases |
| Geography | African Capitals, Asian Capitals, Continents, European Capitals, European Countries, North & Central American Capitals, Oceania Capitals, South America Countries, South American Capitals, US States & Capitals |
| Chemistry | Common Ions & Charges, Periodic Table Atomic Numbers, Periodic Table |
| Physics | Physical Constants, SI Units |
| Math | Math Formulas, Multiplication Table, Roman Numerals, Squares & Square Roots |
| Computer Science | Big-O Complexity, Computer Science History, Git Commands, HTTP Status Codes, macOS Keyboard Shortcuts, Programming Definitions |

Maps are drawn from [Natural Earth](https://www.naturalearthdata.com) data, which is in the public domain.

## Contributing

See [GUIDELINES.md](GUIDELINES.md) for the deck format, accepted images and sounds, and content guidelines.
Before opening a pull request, check your changes:

```bash
python3 verify_fishkee.py .
```
