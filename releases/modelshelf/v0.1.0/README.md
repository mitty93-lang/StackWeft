# ModelShelf v0.1.0

Find a local model that fits a stated task, available space, minimum recorded evidence and permitted published weight licenses. Start with the six pinned StackWeft entries included here. ModelShelf prints a shortlist with reasons for holds, and checks the exact archive and embedded weights for a selected model without running it.

## Quick start

```sh
python modelshelf.py shelf.json --catalogue-sha256 190efa4d6b5645986f11534736123dabae75bfa8dd4a032933a6d0987b674718 request.json --policy-sha256 50e12f30eceaca7ed5576df6b616588a0b68553dc15dd21e91b3f20baa72feb8 --select flowlesson --archive demo/flowlesson.zip
python -B -m unittest test_modelshelf.py
```

The bundled example is the unchanged, already public MIT FlowLesson archive; its included source notices and underlying USGS evidence stay intact. ModelShelf itself is MIT. The shelf records exact model commit, archive digest, embedded weight digest, declared weight license and recorded holdout size. The sample offline historical forecast request surfaced one eligible model and verified its 15,685-byte archive. The scientific-regression request held both task-matching models because the registry did not explicitly declare their weight licenses. This workflow does not decide legal rights or compare benchmarks across tasks. It does not start a marketplace, load a model, call an API, install software, or buy anything.

Catalogue SW-29-01: tested first-party offline discovery and verified acquisition boundary. Checkout, sellers and marketplace operation are outside this release.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
