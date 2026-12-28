#!/usr/bin/env python3
"""Experimental fixed-column report extractor for Tesseract word TSV."""
import argparse
import csv
import json
import math
import re
import sys
from collections import defaultdict
from statistics import median


def extract(stream, columns, *, min_conf=70, skip=None, row_tolerance=0.5):
    """Return rows and review evidence; x limits are pixels, left inclusive."""
    if not columns or len({c[0] for c in columns}) != len(columns):
        raise ValueError("unique column names required")
    if any(not (0 <= a < b) for _, a, b in columns):
        raise ValueError("invalid column range")
    ordered = sorted(columns, key=lambda c: c[1])
    if any(a[2] > b[1] for a, b in zip(ordered, ordered[1:])):
        raise ValueError("column ranges overlap")
    if not 0 < row_tolerance <= 1 or not 0 <= min_conf <= 100:
        raise ValueError("invalid tolerance or confidence")
    reader = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
    required = {"level", "page_num", "left", "top", "width", "height", "conf", "text"}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError("expected Tesseract TSV header")
    pages = defaultdict(list)
    for rec in reader:
        if rec["level"] != "5" or not (rec["text"] or "").strip():
            continue
        page, x, y, w, h = (int(rec[k]) for k in ("page_num", "left", "top", "width", "height"))
        conf = float(rec["conf"])
        if page < 1 or min(x, y) < 0 or min(w, h) <= 0 or not math.isfinite(conf):
            raise ValueError("invalid word geometry or confidence")
        pages[page].append((x, y, w, h, conf, rec["text"]))
    result = []
    for page, words in sorted(pages.items()):
        tolerance = max(1, median(w[3] for w in words) * row_tolerance)
        rows = []
        for word in sorted(words, key=lambda w: (w[1] + w[3] / 2, w[0])):
            center = word[1] + word[3] / 2
            if not rows or abs(center - rows[-1][0]) > tolerance:
                rows.append((center, [word]))
            else:
                rows[-1][1].append(word)
        for _, line in rows:
            line.sort(key=lambda w: w[0])
            raw = " ".join(w[5] for w in line)
            if skip and skip.search(raw):
                continue
            cells = {name: [] for name, _, _ in columns}
            review = []
            for x, y, w, h, conf, word in line:
                hits = [name for name, a, b in columns if a <= x + w/2 < b]
                if not hits:
                    review.append({"reason": "outside_columns", "text": word, "box": [x,y,w,h]})
                    continue
                name = hits[0]
                cells[name].append(word)
                a, b = next((a,b) for n,a,b in columns if n == name)
                if x < a or x+w > b:
                    review.append({"reason": "crosses_boundary", "column": name, "text": word})
                if conf < min_conf:
                    review.append({"reason": "low_confidence", "column": name, "text": word, "confidence": conf})
            result.append({"page": page, "top": min(w[1] for w in line),
                           "cells": {k: " ".join(v) for k,v in cells.items()},
                           "raw": raw, "review": review})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tsv", type=argparse.FileType("r", encoding="utf-8"))
    p.add_argument("--column", nargs=3, action="append", required=True, metavar=("NAME","LEFT","RIGHT"))
    p.add_argument("--skip-regex", help="Explicit header/footer regex; omitted rows are excluded.")
    p.add_argument("--min-confidence", type=float, default=70)
    p.add_argument("--row-tolerance", type=float, default=0.5)
    p.add_argument("--format", choices=("json","csv"), default="json")
    args = p.parse_args()
    cols = [(n, int(a), int(b)) for n,a,b in args.column]
    rows = extract(args.tsv, cols, min_conf=args.min_confidence,
                   skip=re.compile(args.skip_regex) if args.skip_regex else None,
                   row_tolerance=args.row_tolerance)
    if args.format == "json":
        json.dump(rows, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        writer = csv.writer(sys.stdout)
        writer.writerow(["page", "top", *[c[0] for c in cols], "review", "raw"])
        for r in rows:
            writer.writerow([r["page"], r["top"], *r["cells"].values(), json.dumps(r["review"]), r["raw"]])


if __name__ == "__main__":
    main()
