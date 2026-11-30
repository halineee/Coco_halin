#!/usr/bin/env python3
"""Hand-built chibi pixel dogs with real leg animation.

    python3 tools/make_sprites.py            # writes app/src/main/assets/dogs/*
    python3 tools/make_sprites.py --preview out.png

Each dog is assembled from small pixel parts (ears, head, body, legs, tail),
each with its own outline, and posed per frame. Output per dog:
base.png plus one horizontal strip per action, named <action>_<frames>.png,
which the app plays instead of its fallback motion. All sprites face RIGHT.
"""
import argparse
import os

from PIL import Image

W, H = 52, 38          # frame size
GROUND = H - 1         # last row paws touch

OUTLINE = (61, 43, 40, 255)

DOGS = {
    # Papillon: dark brown-grey ears/patches, tan accents.
    "dog1": {"M": (92, 74, 70), "T": (192, 138, 90), "patch": True},
    # Golden-orange companion.
    "dog2": {"M": (214, 140, 72), "T": (242, 186, 122), "patch": True},
}

BASE_COLORS = {
    "O": OUTLINE,
    "W": (255, 250, 242, 255),
    "S": (233, 220, 205, 255),
    "E": (27, 19, 17, 255),
    "H": (255, 255, 255, 255),
    "N": (42, 29, 27, 255),
    "P": (246, 165, 165, 255),
    "K": (240, 122, 138, 255),   # tongue
    "R": (184, 74, 90, 255),     # open mouth
    "b": (217, 154, 78, 255),    # bread
    "B": (243, 210, 154, 255),
}

# ---------------------------------------------------------------- parts ----
HEAD = [
    "....OOOOOOOOOO....",
    "..OOMMMMWWMMMMOO..",
    ".OMMMMMMWWMMMMMMO.",
    "OMMMMMMWWWWMMMMMMO",
    "OMMMMMMWWWWMMMMMMO",
    "OMMMMMMWWWWMMMMMMO",
    "OMMMMMWWWWWWMMMMMO",
    "OMMTTWWWWWWWWTTMMO",
    "OWWWWWWWWWWWWWWWWO",
    "OWWWWWWWWWWWWWWWWO",
    ".OWWWWWWWWWWWWWWO.",
    "..OOWWWWWWWWWWOO..",
    "....OOOOOOOOOO....",
]

EAR_L = [
    "OO........",
    "OMOOO.....",
    "OMMMMOO...",
    "OMMTTMMOO.",
    ".OMTTTMMMO",
    ".OMMTTMMO.",
    "..OMMMMMO.",
    "...OOMMMO.",
    ".....OOO..",
]
EAR_R = [row[::-1] for row in EAR_L]

TAIL_UP = [
    "....OOOO....",
    "..OOWWWWOO..",
    ".OWWWSWWWWO.",
    "OWWSWWWWSWO.",
    "OWSWWMMWWO..",
    "OWWWMMMWO...",
    ".OWWWMMO....",
    "..OWWWO.....",
    "...OWWO.....",
    "....OO......",
]
TAIL_LEFT = [
    "..OOOO....",
    ".OWWWWOO..",
    "OWWSWWWWO.",
    "OWSWWMMWO.",
    ".OWWWMMMO.",
    "..OOWWMMO.",
    "....OWWO..",
    ".....OWO..",
    "......O...",
]
TAIL_RIGHT = [
    ".....OOOO.",
    "...OOWWWWO",
    "..OWWWSWWO",
    "..OWMMWSWO",
    "..OMMMWWO.",
    "..OMMWWO..",
    "..OWWO....",
    "..OWO.....",
    "...O......",
]
TAIL_DOWN = [
    "....OOO...",
    "...OWWWO..",
    "..OWWSWO..",
    ".OWSWWO...",
    ".OWWMO....",
    "OWWMO.....",
    "OWWO......",
    ".OO.......",
]

BREAD = [
    "....OOOO",
    "..OObBbO",
    ".ObBbBO.",
    "ObBbBO..",
    "ObbOO...",
    ".OO.....",
]
BREAD = [r.replace("O", "o") for r in BREAD]  # darker bread outline, see palette


def colors_for(dog):
    c = dict(BASE_COLORS)
    c["M"] = dog["M"] + (255,)
    c["T"] = dog["T"] + (255,)
    c["o"] = (140, 90, 50, 255)
    return c


def stamp(img, grid, x, y, pal, flip=False):
    px = img.load()
    for r, row in enumerate(grid):
        if flip:
            row = row[::-1]
        for col, ch in enumerate(row):
            if ch == ".":
                continue
            X, Y = x + col, y + r
            if 0 <= X < img.width and 0 <= Y < img.height:
                px[X, Y] = pal[ch]


def shape(w, h, fill, rounded=2, patch=None):
    """Rounded blob with outline, as a grid of chars."""
    g = [["." for _ in range(w)] for _ in range(h)]
    for y in range(h):
        for x in range(w):
            # cut corners for roundness
            dx = min(x, w - 1 - x)
            dy = min(y, h - 1 - y)
            if dx + dy < rounded:
                continue
            g[y][x] = fill
    # patch
    if patch:
        for (x, y) in patch:
            if 0 <= x < w and 0 <= y < h and g[y][x] != ".":
                g[y][x] = "M"
    # outline
    out = [row[:] for row in g]
    for y in range(h):
        for x in range(w):
            if g[y][x] == ".":
                continue
            edge = x == 0 or y == 0 or x == w - 1 or y == h - 1
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if not (0 <= nx < w and 0 <= ny < h) or g[ny][nx] == ".":
                    edge = True
            if edge:
                out[y][x] = "O"
    return ["".join(r) for r in out]


def leg(length, far=False, bent=False):
    """3-wide leg with a paw. far legs are shaded."""
    f = "S" if far else "W"
    rows = ["O" + f * 3 + "O"] * max(1, length - 1)
    rows.append("OOOOO")
    return rows


def flat_leg(length, far=False):
    """Leg stretched horizontally forward (lying down / play bow)."""
    f = "S" if far else "W"
    return [
        "O" * (length + 1) + ".",
        "O" + f * length + "O",
        "O" + f * length + "O",
        "O" * (length + 1) + ".",
    ]


def face(img, hx, hy, pal, eyes="open", mouth="smile", blush=True):
    px = img.load()

    def put(x, y, ch):
        X, Y = hx + x, hy + y
        if 0 <= X < img.width and 0 <= Y < img.height:
            px[X, Y] = pal[ch]

    for ex in (4, 12):
        if eyes == "open":
            for dx in (0, 1):
                for dy in (5, 6, 7):
                    put(ex + dx, dy, "E")
            put(ex, 5, "H")
        elif eyes == "closed":       # sleepy line
            put(ex - 1, 6, "E"); put(ex, 7, "E"); put(ex + 1, 7, "E"); put(ex + 2, 6, "E")
        elif eyes == "happy":        # ^ ^
            put(ex - 1, 7, "E"); put(ex, 6, "E"); put(ex + 1, 6, "E"); put(ex + 2, 7, "E")
    # nose
    put(8, 8, "N"); put(9, 8, "N"); put(8, 9, "N"); put(9, 9, "N")
    if blush:
        put(2, 9, "P"); put(3, 9, "P"); put(14, 9, "P"); put(15, 9, "P")
    if mouth == "smile":
        put(7, 10, "O"); put(10, 10, "O"); put(8, 11, "O") if False else None
    elif mouth == "w":
        put(7, 10, "O"); put(8, 10, "W"); put(9, 10, "W"); put(10, 10, "O")
        put(8, 11, "O"); put(9, 11, "O")
    elif mouth == "tongue":
        put(7, 10, "O"); put(10, 10, "O"); put(8, 10, "K"); put(9, 10, "K"); put(8, 11, "K"); put(9, 11, "K")
    elif mouth == "open":
        for x in (7, 8, 9, 10):
            put(x, 10, "R")
        for x in (8, 9):
            put(x, 11, "R")
        put(8, 11, "K"); put(9, 11, "K")


# ---------------------------------------------------------------- poses ----
def pose(dog, p):
    """p: dict describing the frame. Returns RGBA image W x H."""
    pal = colors_for(dog)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    by = p.get("bob", 0)
    kind = p.get("kind", "stand")

    head_x, head_y = 26 + p.get("hx", 0), 9 + by + p.get("hy", 0)
    tail = p.get("tail", TAIL_UP)

    if kind in ("stand", "bow"):
        body_x, body_y, body_w, body_h = 8, 21 + by, 22, 11
        body_bottom = body_y + body_h - 1
        legs = p.get("legs", {})

        def leg_at(x, key, far, front):
            dx, lift = legs.get(key, (0, 0))
            if kind == "bow" and front:
                stamp(img, flat_leg(7, far), x + 2 + dx, GROUND - 3, pal)
                return
            top = body_bottom - 2          # tucked into the body: never detaches
            length = GROUND - lift - top + 1
            stamp(img, leg(length, far=far), x + dx, top, pal)

        leg_at(12, "back_far", True, False)
        leg_at(25, "front_far", True, True)
        stamp(img, tail, 1, body_y - 8 + p.get("ty", 0), pal)
        patch = [(x, y) for x in range(4, 12) for y in range(0, 5) if (x - 8) ** 2 + (y - 1) ** 2 < 14] if dog["patch"] else None
        body = shape(body_w, body_h, "W", rounded=3, patch=patch)
        if kind == "bow":
            stamp(img, body, body_x, body_y - 2, pal)
        else:
            stamp(img, body, body_x, body_y, pal)
        leg_at(8, "back_near", False, False)
        leg_at(21, "front_near", False, True)
        head_y = body_y - 10 + p.get("hy", 0)
        if kind == "bow":
            head_y += 5
            head_x += 2

    elif kind == "sit":
        # haunch on the ground, upright chest, straight front legs
        stamp(img, tail, 3, 19 + by + p.get("ty", 0), pal)
        haunch = shape(16, 14, "W", rounded=4, patch=[(x, y) for x in range(2, 9) for y in range(0, 5)] if dog["patch"] else None)
        stamp(img, haunch, 8, GROUND - 13, pal)
        chest = shape(12, 14, "W", rounded=3)
        stamp(img, chest, 18, 18 + by, pal)
        sl = p.get("scratch")
        if sl is not None:
            # back leg raised towards the ear, wiggling
            pass
        else:
            stamp(img, flat_leg(5), 6, GROUND - 3, pal)  # back paw resting
        stamp(img, leg(7, far=True), 24, GROUND - 8, pal)
        stamp(img, leg(7), 20, GROUND - 8, pal)
        if sl is not None:
            stamp(img, leg(6), 17 + sl, 15 + 2 * sl, pal)
        head_x, head_y = 23 + p.get("hx", 0), 7 + by + p.get("hy", 0)

    elif kind == "lie":
        stamp(img, tail if tail is not TAIL_UP else TAIL_DOWN, 0, 24 + p.get("ty", 0), pal)
        patch = [(x, y) for x in range(4, 13) for y in range(0, 4)] if dog["patch"] else None
        body = shape(26, 10, "W", rounded=3, patch=patch)
        stamp(img, body, 6, GROUND - 9 + by, pal)
        stamp(img, flat_leg(7, far=True), 28, GROUND - 5, pal)
        stamp(img, flat_leg(8), 26, GROUND - 3, pal)
        head_x, head_y = 24 + p.get("hx", 0), 17 + by + p.get("hy", 0)

    # ears behind head, head on top, then face
    ear_dy = p.get("ear", 0)
    stamp(img, EAR_L, head_x - 5, head_y - 7 + ear_dy, pal)
    stamp(img, EAR_R, head_x + 13, head_y - 7 + ear_dy, pal)
    stamp(img, HEAD, head_x, head_y, pal)
    face(img, head_x, head_y, pal, p.get("eyes", "open"), p.get("mouth", "w"))
    if p.get("bread"):
        stamp(img, BREAD, head_x + 9, head_y + 8, pal)
    return img


def walk(n_lift=2, run=False, bread=False):
    frames = []
    a = 2 if not run else 3
    seq = [
        {"front_near": (a, n_lift), "back_far": (a, n_lift), "front_far": (-a, 0), "back_near": (-a, 0)},
        {"front_near": (0, 0), "back_far": (0, 0), "front_far": (0, 0), "back_near": (0, 0)},
        {"front_near": (-a, 0), "back_far": (-a, 0), "front_far": (a, n_lift), "back_near": (a, n_lift)},
        {"front_near": (0, 0), "back_far": (0, 0), "front_far": (0, 0), "back_near": (0, 0)},
    ]
    bobs = [0, -1, 0, -1] if not run else [-2, 0, -2, 0]
    tails = [TAIL_UP, TAIL_LEFT, TAIL_UP, TAIL_RIGHT]
    for i, legs in enumerate(seq):
        frames.append({"kind": "stand", "legs": legs, "bob": bobs[i], "tail": tails[i],
                       "ear": 1 if (run and i % 2 == 0) else 0,
                       "mouth": "tongue" if run else "w", "bread": bread})
    return frames


ACTIONS = {
    "walk": walk(),
    "run": walk(n_lift=3, run=True),
    "carry_bread": walk(bread=True),
    "sit": [{"kind": "sit"}, {"kind": "sit", "eyes": "closed"} if False else {"kind": "sit"},
            {"kind": "sit"}, {"kind": "sit", "eyes": "closed"}],
    "lie": [{"kind": "lie"}, {"kind": "lie"}, {"kind": "lie", "tail": TAIL_LEFT},
            {"kind": "lie", "tail": TAIL_DOWN}],
    "sleep": [{"kind": "lie", "eyes": "closed", "mouth": "w", "hy": 1, "ear": 1},
              {"kind": "lie", "eyes": "closed", "mouth": "w", "hy": 1, "ear": 1, "bob": -1}],
    "eat": [{"kind": "stand", "hx": 4, "hy": 8, "eyes": "happy", "mouth": "w"},
            {"kind": "stand", "hx": 4, "hy": 9, "eyes": "happy", "mouth": "open"}],
    "drink": [{"kind": "stand", "hx": 4, "hy": 8, "eyes": "closed", "mouth": "tongue"},
              {"kind": "stand", "hx": 4, "hy": 9, "eyes": "closed", "mouth": "w"}],
    "wag": [{"kind": "stand", "tail": TAIL_LEFT, "eyes": "happy", "mouth": "tongue"},
            {"kind": "stand", "tail": TAIL_UP, "eyes": "happy", "mouth": "tongue", "bob": -1},
            {"kind": "stand", "tail": TAIL_RIGHT, "eyes": "happy", "mouth": "tongue"},
            {"kind": "stand", "tail": TAIL_UP, "eyes": "happy", "mouth": "tongue", "bob": -1}],
    "yawn": [{"kind": "sit"}, {"kind": "sit", "eyes": "closed", "mouth": "open", "hy": -1},
             {"kind": "sit", "eyes": "closed", "mouth": "open", "hy": -1}, {"kind": "sit", "eyes": "closed"}],
    "scratch": [{"kind": "sit", "scratch": 0, "eyes": "happy", "hx": -1},
                {"kind": "sit", "scratch": 1, "eyes": "happy", "hx": -1}],
    "play_ball": [{"kind": "bow", "tail": TAIL_LEFT, "eyes": "happy", "mouth": "tongue"},
                  {"kind": "bow", "tail": TAIL_RIGHT, "eyes": "happy", "mouth": "tongue"},
                  {"kind": "stand", "bob": -3, "legs": {"front_near": (2, 2), "front_far": (2, 2)},
                   "tail": TAIL_UP, "eyes": "happy", "mouth": "tongue"},
                  {"kind": "stand", "tail": TAIL_UP, "eyes": "open", "mouth": "tongue"}],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "dogs"))
    ap.add_argument("--preview")
    a = ap.parse_args()

    rows = []
    for name, dog in DOGS.items():
        d = os.path.join(a.out, name)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith(".png"):
                os.remove(os.path.join(d, f))
        pose(dog, {"kind": "stand"}).save(os.path.join(d, "base.png"))
        row = []
        for action, frames in ACTIONS.items():
            imgs = [pose(dog, p) for p in frames]
            strip = Image.new("RGBA", (W * len(imgs), H), (0, 0, 0, 0))
            for i, im in enumerate(imgs):
                strip.paste(im, (i * W, 0))
            strip.save(os.path.join(d, f"{action}_{len(imgs)}.png"))
            row.append((action, imgs))
        rows.append(row)

    if a.preview:
        s = 5
        maxf = max(len(f) for f in ACTIONS.values())
        sheet = Image.new("RGBA", ((W * maxf + 4) * s * 2, (H + 2) * s * len(ACTIONS)), (246, 244, 238, 255))
        for di, row in enumerate(rows):
            for ai, (action, imgs) in enumerate(row):
                for fi, im in enumerate(imgs):
                    big = im.resize((W * s, H * s), Image.NEAREST)
                    sheet.paste(big, ((di * (W * maxf + 4) + fi * W) * s, ai * (H + 2) * s), big)
        sheet.save(a.preview)


if __name__ == "__main__":
    main()
