#!/usr/bin/env python3
"""Build the app's sprite strips from the character sheet.

    python3 tools/extract_sheet.py [art/sheet.webp] [--preview out.png]

The sheet has a transparent background. Under the header, each action is one
row: 4 poodle frames on the left half, 4 papillon frames on the right half.
Rows and cells are found from the alpha channel; within a cell, tiny marks
(motion lines, Zzz) are dropped and the rest (dog, bowl, ball, shadow) kept.
Every frame is placed on a shared canvas with its lowest pixel on the ground
and the dog centred, so animations don't jump.
"""
import argparse
import os
from collections import deque

from PIL import Image

ROW_NAMES = ["walk", "eat", "play", "wag", "yawn", "sleep", "jump"]
LABEL_RIGHT = 150      # labels live left of this x
MIN_BLOB = 120         # pixels; smaller marks are dropped
ALPHA = 128

# app action -> [(sheet row, frame index, op)], op: None, "breathe", "left", "right"
ACTIONS = {
    "base":      [("yawn", 0, None)],
    "walk":      [("walk", i, None) for i in range(4)],
    "run":       [("jump", i, None) for i in range(4)],
    "sit":       [("yawn", 0, None), ("yawn", 0, "breathe")],
    "lie":       [("sleep", 0, None), ("sleep", 0, "breathe")],
    "sleep":     [("sleep", i, None) for i in range(4)],
    "eat":       [("eat", i, None) for i in range(4)],
    "drink":     [("eat", 2, None), ("eat", 3, None)],
    "play_ball": [("play", i, None) for i in range(4)],
    "bark":      [("yawn", 0, None), ("yawn", 2, None)],
    "wag":       [("wag", i, None) for i in range(4)],
    "yawn":      [("yawn", i, None) for i in range(4)],
    "scratch":   [("yawn", 0, "left"), ("yawn", 0, "right")],
}


def runs(values, thresh, min_len):
    out, s = [], None
    for i, v in enumerate(list(values) + [0]):
        if v > thresh and s is None:
            s = i
        if v <= thresh and s is not None:
            if i - s >= min_len:
                out.append((s, i - 1))
            s = None
    return out


def blobs(img):
    """Connected opaque regions of an RGBA image: list of pixel lists."""
    a = img.getchannel("A").load()
    w, h = img.size
    seen = [[False] * w for _ in range(h)]
    found = []
    for sy in range(h):
        for sx in range(w):
            if seen[sy][sx] or a[sx, sy] < ALPHA:
                continue
            pts, q = [], deque([(sx, sy)])
            seen[sy][sx] = True
            while q:
                x, y = q.popleft()
                pts.append((x, y))
                for nx in (x - 1, x, x + 1):
                    for ny in (y - 1, y, y + 1):
                        if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and a[nx, ny] >= ALPHA:
                            seen[ny][nx] = True
                            q.append((nx, ny))
            found.append(pts)
    return found


def clean_cell(cell):
    """Keep big blobs only. Returns (image, x-centre of the dog)."""
    bs = blobs(cell)
    keep = [b for b in bs if len(b) >= MIN_BLOB]
    out = Image.new("RGBA", cell.size, (0, 0, 0, 0))
    src, dst = cell.load(), out.load()
    for b in keep:
        for x, y in b:
            dst[x, y] = src[x, y]
    # also keep semi-transparent edge pixels next to kept ones (anti-aliasing)
    a = out.getchannel("A")
    bbox = a.getbbox()
    dog = max(keep, key=len)
    cx = (min(p[0] for p in dog) + max(p[0] for p in dog)) / 2
    out = out.crop(bbox)
    return out, cx - bbox[0]


def split(sheet):
    a = sheet.getchannel("A").load()
    w, h = sheet.size
    rows = runs([sum(a[x, y] >= ALPHA for x in range(LABEL_RIGHT, w)) for y in range(h)], 2, 20)
    rows = rows[1:]  # first band is the big header portrait
    if len(rows) != len(ROW_NAMES):
        raise SystemExit(f"expected {len(ROW_NAMES)} rows, found {len(rows)}: {rows}")
    table = {}
    for name, (y0, y1) in zip(ROW_NAMES, rows):
        cols = runs([sum(a[x, y] >= ALPHA for y in range(y0, y1 + 1)) for x in range(w)], 0, 1)
        # merge marks that sit right next to a dog (motion lines, ball) into cells
        cells = []
        for c in cols:
            if c[0] < LABEL_RIGHT:
                continue
            if cells and c[0] - cells[-1][1] <= 12:
                cells[-1] = (cells[-1][0], c[1])
            else:
                cells.append(c)
        # cells that are too narrow are stray marks
        cells = [c for c in cells if c[1] - c[0] >= 20]
        if len(cells) != 8:
            raise SystemExit(f"row {name}: expected 8 cells, found {len(cells)}: {cells}")
        table[name] = [clean_cell(sheet.crop((x0, y0 - 2, x1 + 1, y1 + 3))) for x0, x1 in cells]
    return table


def apply_op(im, op):
    if op is None:
        return im
    w, h = im.size
    if op == "breathe":
        top = int(h * 0.6)
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        out.paste(im.crop((0, 0, w, top)).resize((w, top - 1), Image.NEAREST), (0, 1))
        lower = im.crop((0, top, w, h))
        out.paste(lower, (0, top), lower)
        return out
    if op in ("left", "right"):
        out = Image.new("RGBA", (w + 1, h), (0, 0, 0, 0))
        out.paste(im, (0 if op == "left" else 1, 0))
        return out
    raise ValueError(op)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet", nargs="?", default=os.path.join(here, "..", "art", "sheet.webp"))
    ap.add_argument("--out", default=os.path.join(here, "..", "app", "src", "main", "assets", "dogs"))
    ap.add_argument("--preview")
    a = ap.parse_args()

    table = split(Image.open(a.sheet).convert("RGBA"))
    previews = []
    for di, name in enumerate(("dog1", "dog2")):
        frames = {act: [(apply_op(table[r][di * 4 + i][0], op), table[r][di * 4 + i][1])
                        for r, i, op in seq] for act, seq in ACTIONS.items()}
        # shared canvas: wide enough for every frame centred on the dog
        half = max(max(cx, im.width - cx) for v in frames.values() for im, cx in v)
        cw = int(half * 2) + 2
        ch = max(im.height for v in frames.values() for im, _ in v) + 1
        d = os.path.join(a.out, name)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith(".png"):
                os.remove(os.path.join(d, f))
        for act, ims in frames.items():
            if act == "base":
                ims[0][0].save(os.path.join(d, "base.png"))
                continue
            strip = Image.new("RGBA", (cw * len(ims), ch), (0, 0, 0, 0))
            for i, (im, cx) in enumerate(ims):
                strip.paste(im, (i * cw + int(cw / 2 - cx), ch - im.height), im)
            strip.save(os.path.join(d, f"{act}_{len(ims)}.png"))
            previews.append((di, act, strip))
        print(name, "canvas", cw, ch)

    if a.preview:
        acts = [k for k in ACTIONS if k != "base"]
        wmax = max(s.width for _, _, s in previews)
        hmax = max(s.height for _, _, s in previews)
        sheet = Image.new("RGBA", (wmax * 2 + 10, (hmax + 4) * len(acts)), (255, 0, 255, 255))
        for di, act, s in previews:
            sheet.paste(s, (di * (wmax + 10), acts.index(act) * (hmax + 4)), s)
        sheet.save(a.preview)


if __name__ == "__main__":
    main()
