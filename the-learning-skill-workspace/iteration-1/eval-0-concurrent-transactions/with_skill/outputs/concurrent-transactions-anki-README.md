# Postgres Isolation & Concurrency — Anki Deck Import

This folder contains an Anki-compatible TSV file with **22 cards**.

## How to import into Anki

1. Open Anki (https://apps.ankiweb.net if you don't have it).
2. Click **File → Import** (or press Ctrl/Cmd+Shift+I).
3. Select `concurrent-transactions-anki.tsv`.
4. In the import dialog:
   - **Type:** Basic
   - **Deck:** Postgres Isolation & Concurrency (or pick / create another)
   - **Field separator:** Tab
   - **Allow HTML in fields:** ON (the file uses some HTML for formatting)
5. Click **Import**.

## Reviewing

- Anki will schedule cards using its FSRS / SM-2 algorithm. Just hit "Show Answer", then rate Again / Hard / Good / Easy.
- Aim for ~20 minutes a day — short, daily reviews beat long weekend cram sessions.
- If you find yourself failing the same card repeatedly, the card is probably testing too much at once. Edit it and split.

## Updating the deck

If you re-run the generator and re-import, Anki will update existing cards based on the front field as the unique key. New cards will be added; existing card scheduling is preserved.
