#!/usr/bin/env python3
"""Compare unrestricted and allowlisted Tesseract on labelled field crops.
Directory contains truth.json mapping relative image filenames to exact strings.
No corpus included; use independent, properly licensed handwriting samples.
"""
import argparse
import json
import pathlib
import subprocess
import tempfile
import time
from numeric_field import decide, POLICIES

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus", type=pathlib.Path)
    p.add_argument("--tesseract", default="tesseract")
    p.add_argument("--tessdata-dir")
    p.add_argument("--kind", choices=POLICIES,default="digits")
    p.add_argument("--length",type=int)
    a=p.parse_args()
    truth=json.loads((a.corpus/"truth.json").read_text())
    names=sorted(truth)
    with tempfile.TemporaryDirectory() as tmp:
        listing=pathlib.Path(tmp)/"images.txt"
        listing.write_text("\n".join(str((a.corpus/n).resolve()) for n in names)+"\n")
        command=[a.tesseract,str(listing),"stdout","--psm","7"]
        if a.tessdata_dir: command+=["--tessdata-dir",a.tessdata_dir]
        outputs=[]
        times=[]
        for extra in ([],["-c","tessedit_char_whitelist="+POLICIES[a.kind][0]]):
            start=time.monotonic()
            raw=subprocess.run(command+extra,check=True,capture_output=True,text=True).stdout
            times.append(round(time.monotonic()-start,3))
            pages=raw.split("\f")
            if pages[-1].strip()=="" and len(pages)==len(names)+1: pages.pop()
            if len(pages)!=len(names):
                raise RuntimeError(f"Expected {len(names)} pages, got {len(pages)}; cannot align predictions safely")
            outputs.append([s.strip() for s in pages])
        results=[decide(b,c,a.kind,a.length) for b,c in zip(*outputs)]
        targets=[truth[n] for n in names]
        print(json.dumps({"fields":len(names),"baseline_exact":sum(b==t for b,t in zip(outputs[0],targets)),
            "constrained_exact":sum(c==t for c,t in zip(outputs[1],targets)),
            "candidate_exact":sum(r["text"]==t for r,t in zip(results,targets)),
            "review":sum(r["review"] for r in results),
            "wrong_agreements":sum(r["reason"]=="agreement_unverified" and r["text"]!=t for r,t in zip(results,targets)),
            "unflagged_wrong":sum(not r["review"] and r["text"]!=t for r,t in zip(results,targets)),
            "seconds_baseline_and_constrained":times},indent=2))
if __name__=="__main__": main()
