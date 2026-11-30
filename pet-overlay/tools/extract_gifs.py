#!/usr/bin/env python3
"""Cut the two dogs out of side-by-side animated GIFs and build sprite strips.

    python3 tools/extract_gifs.py GIF_DIR [--out assets/dogs] [--preview out.png]

Each GIF frame holds two panels separated by black: left = dog1 (poodle),
right = dog2 (papillon), each on a grey background. For every frame the
background is removed by flood-filling from the panel edge through pixels that
are not part of the dark outline, the largest blob is kept, and the dog is
placed bottom-centred on a shared canvas so the animation doesn't jump.

Which GIF frames become which action is set in ACTIONS below.
"""
import argparse
import os
from collections import deque

from PIL import Image, ImageFilter

DOG_NAMES = ("dog1", "dog2")

# action -> list of frames, played in order. A frame is (gif, index) or
# (gif, index, op) where op is "breathe" (chest slightly lower), "left"/"right"
# (shifted one pixel) or "up<N>" (lifted N pixels, for hops).
# Frames where the source GIF crops the dog (left/right panel edge) are
# rejected by check_edges(); only ALLOW_EDGE may touch an edge.
SIT, SIT_SMILE = (5, 0), (5, 1)
EAT = (2, 6)             # the only eating frame with both dogs fully in view
POODLE = {
    "base":      [SIT],
    "walk":      [(3, 0), (3, 1), (3, 3), (3, 4)],
    "run":       [(3, 1, "up4"), (3, 2, "up8"), (3, 3, "up4"), (3, 4)],
    "sit":       [SIT, SIT + ("breathe",)],
    "lie":       [(4, 0), (4, 0, "breathe")],
    "sleep":     [(4, 0), (4, 0, "breathe")],
    "eat":       [EAT, EAT + ("breathe",)],
    "drink":     [EAT, EAT + ("breathe",)],
    "play_ball": [(3, 0), (3, 1, "up6"), (3, 2, "up8"), (3, 3)],
    "bark":      [SIT, SIT_SMILE],
    "wag":       [SIT_SMILE, SIT_SMILE + ("breathe",)],
    "yawn":      [SIT, SIT_SMILE, SIT_SMILE, SIT],
    "scratch":   [SIT + ("left",), SIT + ("right",)],
}
PAPILLON = dict(POODLE)
# Lying papillon's nose just touches the panel edge but nothing is cut off.
ALLOW_EDGE = {("dog1", 4, 0), ("dog2", 4, 0)}
ACTIONS = {"dog1": POODLE, "dog2": PAPILLON}


DARK = 95          # luminance below this counts as outline
BG_TOL = 34        # colour distance to the panel's background colour


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def panels(frame):
    """Column ranges of the two content panels in this frame."""
    px = frame.load()
    w, h = frame.size
    cols = []
    for x in range(w):
        n = sum(1 for y in range(h) if px[x, y][3] > 0 and sum(px[x, y][:3]) > 60)
        cols.append(n > h * 0.3)
    runs, s = [], None
    for x, v in enumerate(cols + [False]):
        if v and s is None:
            s = x
        if not v and s is not None:
            runs.append((s, x - 1))
            s = None
    runs = [r for r in runs if r[1] - r[0] > 40]
    return runs[:2]


def row_range(frame, x0, x1):
    px = frame.load()
    h = frame.height
    rows = [y for y in range(h)
            if sum(1 for x in range(x0, x1 + 1) if px[x, y][3] > 0 and sum(px[x, y][:3]) > 60)
            > (x1 - x0) * 0.5]
    return rows[0], rows[-1]


def cut_dog(panel):
    """Return RGBA image of just the dog (transparent elsewhere)."""
    p = panel.convert("RGBA")
    w, h = p.size
    px = p.load()
    border = [px[x, 0] for x in range(w)] + [px[x, h - 1] for x in range(w)] + \
             [px[0, y] for y in range(h)] + [px[w - 1, y] for y in range(h)]
    border = [c for c in border if lum(c) >= DARK]
    border.sort(key=lum)
    bgs = [border[len(border) * q // 10] for q in (1, 3, 5, 7, 9)]  # gradient samples

    def is_dark(c):
        return lum(c) < DARK

    def bgish(c):
        r, g, b = c[:3]
        sat = max(r, g, b) - min(r, g, b)
        near = min(sum((c[i] - k[i]) ** 2 for i in range(3)) for k in bgs) ** 0.5
        return near < BG_TOL or (sat < 22 and 110 < lum(c) < 215)

    # Thicken the outline by one pixel so compression gaps don't leak.
    dark = [[is_dark(px[x, y]) for x in range(w)] for y in range(h)]
    thick = [[dark[y][x] or any(
        0 <= x + dx < w and 0 <= y + dy < h and dark[y + dy][x + dx]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) for x in range(w)] for y in range(h)]

    bg = [[False] * w for _ in range(h)]
    q = deque()
    for x in range(w):
        q.append((x, 0)); q.append((x, h - 1))
    for y in range(h):
        q.append((0, y)); q.append((w - 1, y))
    while q:
        x, y = q.popleft()
        if bg[y][x] or thick[y][x] or not bgish(px[x, y]):
            continue
        bg[y][x] = True
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx]:
                q.append((nx, ny))
    # Outline pixels that touch only background on the outside stay (they are
    # the dog's edge); the thickened ring that we added is removed again.
    keep = [[not bg[y][x] and (dark[y][x] or not thick[y][x] or not bgish(px[x, y]))
             for x in range(w)] for y in range(h)]

    # Largest connected blob = the dog.
    seen = [[False] * w for _ in range(h)]
    best = []
    for sy in range(h):
        for sx in range(w):
            if seen[sy][sx] or not keep[sy][sx]:
                continue
            blob, q = [], deque([(sx, sy)])
            seen[sy][sx] = True
            while q:
                x, y = q.popleft()
                blob.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and keep[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            if len(blob) > len(best):
                best = blob
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    op = out.load()
    for x, y in best:
        op[x, y] = px[x, y][:3] + (255,)
    # Fill pinholes inside the dog.
    a = out.getchannel("A").filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    full = Image.composite(p, Image.new("RGBA", (w, h), (0, 0, 0, 0)), a)
    bbox = a.getbbox()
    cut = full.crop(bbox) if bbox else full
    # Remember whether the dog runs into the panel edge (= cropped in the source).
    cut.info["edge"] = "".join(n for n, hit in (("L", bbox[0] <= 1), ("R", bbox[2] >= w - 1), ("T", bbox[1] <= 1), ("B", bbox[3] >= h - 1)) if hit) if bbox else ""
    return cut


def apply_op(im, op):
    """Synthesise an extra frame from a cut-out (bottom of image = feet)."""
    if op is None:
        return im
    w, h = im.size
    if op == "breathe":
        # Squash the top 60% by one pixel: a gentle breath.
        top = int(h * 0.6)
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        upper = im.crop((0, 0, w, top)).resize((w, top - 1), Image.NEAREST)
        out.paste(upper, (0, 1))
        lower = im.crop((0, top, w, h))
        out.paste(lower, (0, top), lower)
        return out
    if op in ("left", "right"):
        out = Image.new("RGBA", (w + 1, h), (0, 0, 0, 0))
        out.paste(im, (0 if op == "left" else 1, 0))
        return out
    if op.startswith("up"):
        n = int(op[2:])
        out = Image.new("RGBA", (w, h + n), (0, 0, 0, 0))
        out.paste(im, (0, 0))
        return out
    raise ValueError(op)


def check_edges(frames):
    bad = []
    for name in DOG_NAMES:
        di = DOG_NAMES.index(name)
        for act, seq in ACTIONS[name].items():
            for f in seq:
                edge = frames[f[0]][f[1]][di].info.get("edge", "")
                if ("L" in edge or "R" in edge) and (name, f[0], f[1]) not in ALLOW_EDGE:
                    bad.append(f"{name} {act}: gif {f[0]} frame {f[1]} touches edge {edge}")
    if bad:
        raise SystemExit("cropped source frames used:\n  " + "\n  ".join(sorted(set(bad))))


def load_frames(gif_dir):
    cache = {}
    for n in sorted({f[0] for dog in ACTIONS.values() for v in dog.values() for f in v}):
        im = Image.open(os.path.join(gif_dir, f"{n}.gif"))
        frames = []
        for k in range(im.n_frames):
            im.seek(k)
            f = im.convert("RGBA").copy()
            ps = panels(f)
            dogs = []
            for (x0, x1) in ps:
                y0, y1 = row_range(f, x0, x1)
                dogs.append(cut_dog(f.crop((x0 + 1, y0 + 1, x1, y1))))
            frames.append(dogs)
        cache[n] = frames
    return cache


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gif_dir")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "dogs"))
    ap.add_argument("--preview")
    a = ap.parse_args()

    frames = load_frames(a.gif_dir)
    check_edges(frames)
    previews = []
    for name in DOG_NAMES:
        di = DOG_NAMES.index(name)
        cuts = {act: [apply_op(frames[f[0]][f[1]][di], f[2] if len(f) > 2 else None)
                      for f in seq] for act, seq in ACTIONS[name].items()}
        cw = max(im.width for v in cuts.values() for im in v) + 2
        ch = max(im.height for v in cuts.values() for im in v) + 1
        d = os.path.join(a.out, name)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith(".png"):
                os.remove(os.path.join(d, f))
        for act, ims in cuts.items():
            if act == "base":
                ims[0].save(os.path.join(d, "base.png"))
                continue
            strip = Image.new("RGBA", (cw * len(ims), ch), (0, 0, 0, 0))
            for i, im in enumerate(ims):
                strip.paste(im, (i * cw + (cw - im.width) // 2, ch - im.height), im)
            strip.save(os.path.join(d, f"{act}_{len(ims)}.png"))
            previews.append((name, act, strip))
        print(name, "canvas", cw, ch)

    if a.preview:
        rows = len(ACTIONS["dog1"]) - 1
        wmax = max(s.width for _, _, s in previews)
        hmax = max(s.height for _, _, s in previews)
        sheet = Image.new("RGBA", (wmax * 2 + 10, (hmax + 4) * rows), (255, 0, 255, 255))
        for i, (name, act, s) in enumerate(previews):
            col = DOG_NAMES.index(name)
            row = [k for k in ACTIONS[name] if k != "base"].index(act)
            sheet.paste(s, (col * (wmax + 10), row * (hmax + 4)), s)
        sheet.save(a.preview)


if __name__ == "__main__":
    main()
