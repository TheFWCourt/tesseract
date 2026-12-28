# Experimental fixed-column report extraction

This independent, optional Python 3 tool turns Tesseract's existing word-level TSV into records. No engine changes, proprietary report-mining implementation, or external dependencies.

## Usage

Generate an actual TSV (not plain text renamed as TSV):

    tesseract invoice.png invoice --psm 6 -c tessedit_create_tsv=1 -c tessedit_create_txt=0
    python3 report_extract.py invoice.tsv --column description 0 400 --column quantity 400 530 --column amount 530 800 --format csv

Use pixel ranges matched to your input layout; the numbers above are illustrative, not automatic calibration. JSON is the default and includes raw OCR row text, page, top coordinate, cell text and review reasons. CSV includes the same fields. Use --skip-regex only with a deliberate header/footer rule. Blank cells stay blank. Low-confidence words, overlapping column boundaries and out-of-column words are flagged; no decimals or amounts are silently repaired.

## Validation and limits

Run python3 -m unittest -v test_report_extract. Two tests cover multi-page separation, geometric grouping, blanks, review flags, exclusion and malformed schema. Tested locally on constructed TSV. Not validated on a representative corpus of real reports. No automatic column detection, skew correction, merged cells or wrapped-line joining yet. OCR confidence is not calibrated; a lack of flags is not proof of correctness. CSV cells contain OCR text; treat as untrusted when importing into spreadsheets (do not evaluate formulas).

Next: actual multi-page reports; repeatable ground truth for row/column assignment, missing fields, numeric exactness and review burden. Add fixed-layout templates and page/header provenance before considering upstream submission. Keep this separate from core recognition.
