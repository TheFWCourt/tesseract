#!/usr/bin/env python3
"""Experimental Tesseract policy for digit, amount and date field crops."""
import argparse
import datetime
import json
import os
import re
import subprocess

POLICIES = {
    "digits": ("0123456789", r"[0-9]+"),
    "amount": ("0123456789$,.()+-", r"(?:[-+]?\$?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{2})?|\(\$?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{2})?\))"),
    "date": ("0123456789-", r"[0-9]{4}-[0-9]{2}-[0-9]{2}"),
}


def valid(text, kind, length=None):
    if not re.fullmatch(POLICIES[kind][1], text) or (length is not None and len(text) != length):
        return False
    if kind == "date":
        try:
            datetime.date.fromisoformat(text)
        except ValueError:
            return False
    return True


def decide(baseline, constrained, kind="digits", length=None):
    """All handwriting remains review-required until independently calibrated."""
    b, c = baseline.strip(), constrained.strip()
    bv, cv = valid(b, kind, length), valid(c, kind, length)
    if bv and cv and b == c:
        return {"text": b, "review": True, "reason": "agreement_unverified", "baseline": b, "constrained": c}
    proposed = c if cv else b if bv else None
    return {"text": proposed, "review": True, "reason": "disagreement" if bv or cv else "invalid",
            "baseline": b, "constrained": c}


def run(binary, image, kind, *, tessdata=None, psm=7, timeout=30):
    args = [binary, os.fspath(image), "stdout", "--psm", str(psm)]
    if tessdata:
        args += ["--tessdata-dir", os.fspath(tessdata)]
    def recognize(extra):
        return subprocess.run(args + extra, capture_output=True, text=True,
                              check=True, timeout=timeout).stdout.strip()
    return recognize([]), recognize(["-c", "tessedit_char_whitelist=" + POLICIES[kind][0]])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image", help="Already cropped single field")
    p.add_argument("--kind", choices=POLICIES, default="digits")
    p.add_argument("--length", type=int, help="Optional exact character length")
    p.add_argument("--tesseract", default="tesseract")
    p.add_argument("--tessdata-dir")
    p.add_argument("--psm", type=int, choices=(7, 8, 13), default=7)
    a = p.parse_args()
    b,c = run(a.tesseract, a.image, a.kind, tessdata=a.tessdata_dir, psm=a.psm)
    print(json.dumps(decide(b,c,a.kind,a.length), ensure_ascii=False))


if __name__ == "__main__":
    main()
