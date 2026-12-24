# ShelfThread Reading Notebook v0.2.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

ShelfThread combines local title-based shelf suggestions with a simple personal reading notebook. Confirm your own tags, save notes, search by words and tags, retain revision history, compare exact revisions, restore an earlier note to a new history event, and export only selected notes. All data stays local.

## Quick start

Python 3.10+, standard library. Extract. Suggest shelves using the original model:

```sh
python -B shelfthread.py suggest "The History of Electricity"
python -B shelfthread.py suggest --batch verified-run/example.json
```

Create note.txt containing your own note. Then:

```sh
python -B notebook.py save reading.db electricity "The History of Electricity" --note-file note.txt --tag science
python -B shelfthread.py find reading.db optics --tag science
python -B notebook.py history reading.db electricity
```

To edit, update your local note file, then run the save command again with --expected CURRENT_REV --expected-event CURRENT_EVENT using the exact current entry rev and history event digest printed by the prior save or history. Stale edits reject. Compare and restore with:

```sh
python -B notebook.py diff reading.db electricity 1 2
python -B notebook.py restore reading.db electricity 1 --expected CURRENT_REV --expected-event CURRENT_EVENT
python -B notebook.py export reading.db selected.json electricity
python -B -m unittest discover -v
```

Restore preserves history, and a restored content digest cannot trick the event-head guard into accepting a stale edit. An existing v0.1.0 note is imported into the history at its first approved edit using its prior content rev; note creation/import and every subsequent edit are transactional. Continue using notebook.py for edits after history begins; a legacy save that changes the current record outside the history is detected as a conflict.

## Data and support

Original shelfthread.py retains title suggestion, training, legacy save and local search; model suggestions never write tags. Notebook adds private checked history and selected-note export (max 100 entries), 500 revisions per note. Stores ordinary SQLite and local JSON, not encryption, identity authentication or external backups. Protect your local files. History is a local consistency chain, not a signed legal record. No external sites, accounts, downloads of books or synchronization.

The complete original weights and all four frozen output artifacts are retained. Source is Project Gutenberg factual catalogue metadata (CC0 marker in bibliographic RDF), not the ebooks. See MODEL-CARD.md and PROVENANCE.md for details and original held-out evaluation. No new model is claimed. Original MIT grant retained; exact first-party Synthicsoft attribution license included.
