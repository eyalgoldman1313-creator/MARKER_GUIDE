"""Render exam pages to grayscale 1000px-wide WebP images.

Reads : data/exam-pages.json (source key -> 0-based pages to render; written by
        build_exam_index.py) and data/sources.json (source key -> PDF path
        relative to the project folder, i.e. the parent of the repo folder).
Writes: exams/<source key>/<page>.webp   (quality 30, method 6)
Failures are listed in the output and the exit code is 1.

Usage: python render_pages.py <repo_dir> [quality]
"""
import json
import os
import sys
from multiprocessing import Pool

import pymupdf
from PIL import Image

repo = os.path.abspath(sys.argv[1])
QUALITY = int(sys.argv[2]) if len(sys.argv) > 2 else 30
project = os.path.dirname(repo)


def work(args):
    key, path, pages = args
    out_dir = os.path.join(repo, "exams", key)
    os.makedirs(out_dir, exist_ok=True)
    doc = pymupdf.open(path)
    failed = []
    for p in pages:
        try:
            page = doc[p]
            z = 1000 / page.rect.width
            pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), colorspace=pymupdf.csGRAY, alpha=False)
            im = Image.frombytes("L", (pix.width, pix.height), pix.samples)
            im.save(os.path.join(out_dir, f"{p}.webp"), "WEBP", quality=QUALITY, method=6)
        except Exception as e:  # noqa: BLE001
            failed.append((key, p, repr(e)))
    return failed


if __name__ == "__main__":
    sources = json.load(open(os.path.join(repo, "data", "sources.json"), encoding="utf-8"))
    pages = json.load(open(os.path.join(repo, "data", "exam-pages.json")))
    jobs = []
    for key, plist in pages.items():
        path = os.path.normpath(os.path.join(project, sources[key]))
        n = 6
        chunks = [plist[i::n] for i in range(n)]
        jobs += [(key, path, c) for c in chunks if c]
    with Pool(6) as pool:
        failed = [f for r in pool.map(work, jobs) for f in r]
    print("failed:", failed)
    sys.exit(1 if failed else 0)
