# PaperVeil v0.1.0

PaperVeil makes a new, image-only PDF from local document page rasters after replacing the exact pixels inside approved redaction rectangles. It never edits the original PDF, draws a reversible cover layer, sends pages to a model, or copies PDF objects to the result. It emits a ZIP containing only the reconstructed PDF and a reproducible receipt. This covers the manual irreversible export subset of StackWeft SW-14-04, Privacy and redaction tools.

A reviewer must choose the correct pages and boxes. This command does not find sensitive text, verify that a reviewer masked everything, or make a document anonymous. The raster copy loses text search, accessibility tags, links, signatures and interactive forms. Keep the source and intermediate rasters private; share only the independently reviewed output. The receipt is for internal verification and does not include source pages, file names, or extracted text, but its fingerprints can identify exact source raster versions.

## Run the included blank source demonstration

Extract the ZIP and run in Python 3.10+. Python's standard library suffices for reconstructing and verifying already-rendered pages.

    python -B paperveil.py produce fixture-plan.json fixture masked.zip
    python -B paperveil.py verify fixture-plan.json fixture masked.zip
    python -B -m unittest discover -v

Open the redacted.pdf inside masked.zip and independently confirm the rectangular coverage. The demonstration includes compressed raster extracts of two pages from the public **blank** IRS Form W-9. It uses no completed taxpayer form or taxpayer information.

## Use on authorized local pages

Render all necessary pages into Poppler-style binary P6 RGB PPM files in a private directory using a local approved renderer. For the sourced demonstration, the exact local render command was:

    pdftoppm -r 75 fw9.pdf sourcepages/page

The manifest names each page, exact SHA-256 of the uncompressed PPM, scale DPI, and integer rectangles [left, top, right, bottom]. Right and bottom are excluded; coordinates originate at the top left. Masking intersects no other pixels. Rectangles may overlap and every selected page must be deliberately listed, even if it has no rects. Use the same DPI and geometry as the plan. Canonical PPM or .ppm.gz is accepted. Export to a new ZIP path and run exact rebuild verification before sharing. Reviewers should inspect the final output and validate coverage on the same rendering. Render sources with a trusted local tool; this tool does not open or execute original PDFs.

## Independent evidence

The exact public [IRS blank form](https://www.irs.gov/pub/irs-pdf/fw9.pdf) (Rev. March 2024) was retrieved with SHA-256 2d420cbb4123dcf1fb82595b2359cfbb5d81f00b9df9d359fcc7af361d093f53. The original was a six-page fillable XFA PDF with an original metadata stream and JavaScript present. Using full-local-plan.json on all six rendered pages, independent Poppler inspection found six output pages, no form, no JavaScript, no metadata stream and no extractable text. Independent image extraction and pixel comparison verified all masked and unaffected pixels; 91,512 pixels were covered, of which 88,211 changed. The original six-page input PDF is not bundled. FULL-SOURCE-PROOF.json records that separate qualification; the ZIP fixture exercises two pages without requiring Poppler.

Original fixture form design is credited to the U.S. Internal Revenue Service; the blank form is a U.S. government work. The cropped concept is a deliberate redaction demonstration, not an official form or agency endorsement. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code MIT. No trained model or registry addition.
