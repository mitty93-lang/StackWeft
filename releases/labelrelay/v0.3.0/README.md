# LabelRelay Platform v0.3.0
Local text and raster-image classification workspace
**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**

StackWeft catalogue SW-05-02 (labeling platforms), market offering SWO-0007 (Label Studio). This independently implemented single-user product covers the complete local human classification lifecycle: a configurable project, import, work queue, skip or classify, approval, correction, persistent revision history, and portable labeled dataset export. It preserves the original LabelRelay digit annotation desk as a separate exact nested ZIP, not a replacement. All sample data are synthetic objects.

## Launch

Python 3.10+ only, no external Python packages, no Internet connection. Unpack this archive into a new directory, then run:

```sh
python platform_app.py --db my-projects.sqlite serve
```

Open http://127.0.0.1:8781 in a browser. Create a project with a name, text or image input and at least two choices. Select single or multiple choices at project creation. Schemas remain fixed once created to protect existing annotations. Import a JSON task array or select raster files directly for image projects. The demo text import is `examples/text.json` (choices Fruit, Other); image import is `examples/images.json` (choose Bright, Dark).

The project list shows reviewed counts. Open a project and use the filter, queue and page controls. Select a task, choose labels, optionally add a note, and Save label. An explicit Approve review moves the task to reviewed. Skip defers pending tasks; later label or reopen them. A correction creates a new revision and resets approval. Reopen clears active choices, preserving the old event. Complete export requires every task to have explicit review; draft export works at any stage. All mutations are transactionally saved and stale concurrent decisions reject rather than overwrite. A second process can reopen the same DB; stop all writers before copying it for backup.

## Import and interoperability
Text JSON accepts `{"id":"unique-id","data":{"text":"..."}}` or `{"id":"unique-id","text":"..."}`. A CSV with `id,text` columns is accepted by the CLI. Image JSON accepts local raster bytes in `image_base64` and an optional display `name`; the browser converts selected local raster files into that format. Remote or absolute asset URLs are not fetched, SVG and HTML are not accepted, and existing annotations are not silently imported. Import is atomic, duplicate IDs within the project reject the whole batch. Max 10,000 rows per batch, 32 MiB request/file, 8 MiB per image, 200,000 characters per text.

ZIP export contains `workspace.json` (exact task states and revision audit history), `label-studio-config.xml` (Text or Image and Choices), `label-studio-tasks.json` (Label Studio classification task/result structure), raster files under assets/, and SHA256SUMS. To move to Label Studio, configure its authorized local file serving for the extracted assets and replace relative asset paths with its locally served URLs. No live Label Studio import has been tested here. The CSV includes IDs, states, JSON choices and data references; potential formula prefixes in text/ID are escaped, so use the ZIP workspace.json for exact literal roundtrip data. CSV does not carry image bytes. Draft exports include unresolved tasks with blank annotations.

## CLI walkthrough
```sh
python platform_app.py --db demo.sqlite create Demo text Fruit Other
python platform_app.py --db demo.sqlite import 1 examples/text.json
python platform_app.py --db demo.sqlite tasks 1
python platform_app.py --db demo.sqlite action 1 1 0 label Fruit
python platform_app.py --db demo.sqlite action 1 1 1 review
python platform_app.py --db demo.sqlite action 1 2 0 label Other
python platform_app.py --db demo.sqlite action 1 2 1 review
python platform_app.py --db demo.sqlite action 1 3 0 label Fruit
python platform_app.py --db demo.sqlite action 1 3 1 review
python platform_app.py --db demo.sqlite history 1 1
python platform_app.py --db demo.sqlite export 1 reviewed.zip --complete
```
Choose a different DB path for a new workspace; CLI export refuses overwrite. IDs above are for the fresh database only.

## Architecture and safety
```
Browser UI or CLI -> input validation -> SQLite transaction
                               | -> task revision check
                               | -> explicit label/review event
                               | -> read-transaction export
                               + -> local raster storage
```
The app binds IPv4 loopback only. Host validation, same-origin mutation token, content-type restrictions, CSP and escaped text protect local use. This is a trusted-user personal workspace, not a multi-user or Internet deployment. Its DB and exported datasets contain the user's data, so use only data you have rights to process and store them appropriately. No automatic labels, remote scraping, external storage, surveillance, biometric identification or public endpoints. Image signatures are checked, not full image semantic validation. No full parity claim: bounding boxes, polygons, transcription, cloud integrations, authentication/teams and enterprise collaboration are outside this edition.

## Verification
`python -m unittest -v` exercises project creation, schema, atomic import, classification/review, stale rejection, persistent restart, image/export, spreadsheet safety, native CLI and HTTP endpoints. `node --check app.js` checks browser script syntax. Browser executable in the engineering environment was unavailable; native HTTP workflow passed, full visual browser testing remains outstanding. The nested digit edition retains its original 20 tests, fitted artifacts, data provenance and license separately.

## Sources and license
Product references consulted: https://labelstud.io/guide/tasks ; https://labelstud.io/guide/export ; https://labelstud.io/templates/image_classification.html . Original code and UI written independently; no market-offering code copied. Existing exact LabelRelay Annotation Desk v0.2.0 nested ZIP SHA256 372da0b78f4deefad2442c835fa66ce09e224c8773335b0ec4a8cf93fec86f6f. New v0.3.0 first-party material is licensed under LicenseRef-NULLIFY-Attribution-1.0 (see LICENSE-SYNTHICSOFT-ATTRIBUTION). The historical MIT notice in LICENSE applies only to material originally distributed under MIT in the exact nested digit edition; all original grants and third-party data terms remain intact.
