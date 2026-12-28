# Experimental handwritten field recognition

First step: a field-aware Tesseract wrapper, **not a new handwriting model**. Crops must contain one field. It compares unrestricted PSM 7 OCR with a character-allowlisted pass, validates grammar, retains both raw predictions, and emits a candidate for manual review. All candidates remain review-required, even when both passes agree. No silent numeric correction.

    python3 numeric_field.py field.png --kind digits --length 4
    python3 numeric_field.py field.png --kind amount
    python3 numeric_field.py field.png --kind date

Amounts use ASCII decimal notation, optional dollar sign, grouping commas, signs or accounting parentheses; date format is ISO YYYY-MM-DD and is calendar checked. No locale inference. Leading zeros are preserved. Other date formats, joined handwriting, and general text remain future work.

## Initial measurement (not a production benchmark)

Tesseract 5.5.1 on Apple silicon, existing English model, 99 synthetic four-digit field crops composed from real handwritten 8x8 digit glyphs (UCI optical digits data). This is a constructed field benchmark, not scans of handwritten forms. No dataset or Featherworks model is included here.

| Metric | Result |
|---|---:|
| Unrestricted exact fields | 22/99 |
| Allowlisted exact fields | 28/99 |
| Review candidate exact fields | 28/99 |
| Wrong agreements before review policy | 29 |
| Final review-required fields | 99/99 |

6 more exact fields is a useful signal, but accuracy remains poor; agreement is not independent verification. Only digits were measured, not amounts/dates. This is a starting point and must not be used for autonomous financial decisions.

Run python3 -m unittest -v test_numeric_field. To repeat with your own independent labelled corpus, place truth.json (filename -> exact text) alongside the cropped images, then run:

    python3 benchmark_numeric.py /path/to/corpus --length 4 --tesseract tesseract --tessdata-dir /path/to/tessdata

Next: writer-disjoint real handwritten field corpus; character-level error and exact amount/date rates; digit segmentation and a properly licensed digit/handwriting model, selective prediction calibrated on a held-out set, general handwriting later. Measure baseline and candidate on identical unseen images; never tune on the final holdout. No upstream performance/accuracy claim until validated.
