#!/usr/bin/env python3
"""Turn a dog photo into a small pixel-art sprite for the app.

    python3 tools/pixelate.py photo.jpg app/src/main/assets/dogs/dog1/base.png

Best input: the whole dog seen from the side, on a plain background.
Steps: cut the dog out (rembg if installed, else flood-fill the background from
the edges), crop, shrink to --height pixels, reduce to --colors colours, and
add a dark 1-px outline. The sprite must face RIGHT; pass --flip if the dog in
the photo faces left.
"""
import argparse
from collections import deque

from PIL import Image, ImageFilter


def remove_background(img, tolerance):
    try:
        from rembg import remove  # optional, much better on busy backgrounds
        return remove(img.convert("RGBA"))
    except ImportError:
        pass
    img = img.convert("RGBA")
    w, h = img.size
    px = img.load()
    # Background colour = average of the four corners.
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    bg = tuple(sum(c[i] for c in corners) // 4 for i in range(3))

    def is_bg(c):
        return sum((c[i] - bg[i]) ** 2 for i in range(3)) <= tolerance ** 2

    seen = bytearray(w * h)
    q = deque()
    for x in range(w):
        q.append((x, 0)); q.append((x, h - 1))
    for y in range(h):
        q.append((0, y)); q.append((w - 1, y))
    while q:
        x, y = q.popleft()
        i = y * w + x
        if seen[i]:
            continue
        seen[i] = 1
        c = px[x, y]
        if c[3] == 0 or is_bg(c):
            px[x, y] = (0, 0, 0, 0)
            if x > 0: q.append((x - 1, y))
            if x < w - 1: q.append((x + 1, y))
            if y > 0: q.append((x, y - 1))
            if y < h - 1: q.append((x, y + 1))
    return img


def keep_largest_blob(img):
    """Drop stray specks left by background removal; keep the dog."""
    w, h = img.size
    px = img.load()
    seen = bytearray(w * h)
    best = []
    for sy in range(h):
        for sx in range(w):
            if seen[sy * w + sx] or not px[sx, sy][3]:
                continue
            blob, q = [], deque([(sx, sy)])
            seen[sy * w + sx] = 1
            while q:
                x, y = q.popleft()
                blob.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and px[nx, ny][3]:
                        seen[ny * w + nx] = 1
                        q.append((nx, ny))
            if len(blob) > len(best):
                best = blob
    keep = set(best)
    for y in range(h):
        for x in range(w):
            if px[x, y][3] and (x, y) not in keep:
                px[x, y] = (0, 0, 0, 0)
    return img


def outline(img, color):
    w, h = img.size
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    out.paste(img, (1, 1))
    src = out.copy().load()
    dst = out.load()
    for y in range(h + 2):
        for x in range(w + 2):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w + 2 and 0 <= ny < h + 2 and src[nx, ny][3]:
                    dst[x, y] = color
                    break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("out")
    ap.add_argument("--height", type=int, default=40, help="sprite height in pixels")
    ap.add_argument("--colors", type=int, default=16)
    ap.add_argument("--tolerance", type=int, default=40, help="background colour distance")
    ap.add_argument("--flip", action="store_true", help="mirror so the dog faces right")
    ap.add_argument("--crop", help="x0,y0,x1,y1 region of the photo to use")
    ap.add_argument("--no-outline", action="store_true")
    a = ap.parse_args()

    img = Image.open(a.photo)
    img.load()
    if a.crop:
        img = img.crop(tuple(int(v) for v in a.crop.split(",")))
    img.thumbnail((800, 800))  # plenty for a 40-px sprite, keeps it fast
    img = remove_background(img, a.tolerance)
    # Clean the cut-out edge a little, then crop to the dog.
    alpha = img.getchannel("A").filter(ImageFilter.MedianFilter(3))
    img.putalpha(alpha)
    img = keep_largest_blob(img)
    img = img.crop(img.getchannel("A").getbbox())
    if a.flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)

    w = max(1, round(img.width * a.height / img.height))
    small = img.resize((w, a.height), Image.BOX)

    rgb = small.convert("RGB").quantize(colors=a.colors, method=Image.Quantize.MEDIANCUT,
                                         dither=Image.Dither.NONE).convert("RGBA")
    mask = small.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    rgb.putalpha(mask)
    if not a.no_outline:
        rgb = outline(rgb, (52, 40, 36, 255))
    rgb.save(a.out)
    print(f"wrote {a.out} ({rgb.width}x{rgb.height})")


if __name__ == "__main__":
    main()
