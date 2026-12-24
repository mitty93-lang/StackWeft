# ShelfThread v0.1.0

ShelfThread is a private reading-note vault for readers, students and librarians. It suggests broad shelves for a title, saves your notes and confirmed tags in a local database, and searches the notes by word or tag. Suggestions never write a tag. To replace a saved note without overwriting someone else's revision, pass the last revision digest shown by the tool.

    python shelfthread.py suggest "The History of Electricity"
    python -c "from pathlib import Path; Path('reading-note.txt').write_text('Read the first chapter and compare it with the optics references.', encoding='utf-8')"
    python shelfthread.py save reading.db electricity "The History of Electricity" --note-file reading-note.txt --tag science
    python shelfthread.py find reading.db optics --tag science

The included batch example uses six actual public catalogue records. Run the following from the unpacked download:

    python shelfthread.py suggest --batch verified-run/example.json
    python -m unittest -v

Python 3.10+ and standard library only. The SQLite file and user notes stay local. The tool does not download books, classify entire texts, or synchronize your notes. It stores local note content as ordinary SQLite data; keep its file under your usual local access controls.

[Model card](MODEL-CARD.md) · [Source and replay](PROVENANCE.md) · [Complete weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
