"""Unified character transparency pipeline — server-side ground truth.

Rules (forever):
  R>245 ∧ G>245 ∧ B>245  → alpha 0
  R<15  ∧ G<15  ∧ B<15   → alpha 0
  green-dominant chroma  → alpha 0  (gen output safety)
  bright near-grayscale halo → alpha 0
  dark near-grayscale halo  → alpha 0

Run on ALL 4 characters. Source can be .jpg or .png. Output is always char-{id}.png.
Sofia is the pass/fail canary — she ships through the same code path.
"""
import sys
from pathlib import Path
from PIL import Image

PUB = Path('/app/frontend/public')
TARGETS = ['chris', 'sofia', 'fabio', 'nora']

def key_image(src: Path, dst: Path) -> bool:
    if not src.exists():
        print(f'SKIP missing: {src.name}'); return False
    im = Image.open(src).convert('RGBA')
    px = im.load()
    w, h = im.size
    keyed = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            mx, mn = max(r, g, b), min(r, g, b)
            # white halo
            if r > 245 and g > 245 and b > 245:
                px[x, y] = (0, 0, 0, 0); keyed += 1; continue
            # black halo
            if r < 15 and g < 15 and b < 15:
                px[x, y] = (0, 0, 0, 0); keyed += 1; continue
            # green chroma
            if g > 110 and g > r + 25 and g > b + 25:
                px[x, y] = (0, 0, 0, 0); keyed += 1; continue
            # bright gray halo (JPG fringe)
            if mx > 230 and (mx - mn) < 22:
                px[x, y] = (0, 0, 0, 0); keyed += 1; continue
            # dark gray halo
            if mx < 30 and (mx - mn) < 12:
                px[x, y] = (0, 0, 0, 0); keyed += 1; continue
    im.save(dst, 'PNG')
    pct = (keyed / (w * h)) * 100
    print(f'OK {src.name} → {dst.name}  ({keyed} px keyed, {pct:.1f}% of {w}x{h})')
    return True

def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else TARGETS
    for cid in only:
        # Prefer existing .png, fall back to .jpg
        src_png = PUB / f'char-{cid}.png'
        src_jpg = PUB / f'char-{cid}.jpg'
        src = src_png if src_png.exists() else src_jpg
        dst = PUB / f'char-{cid}.png'
        key_image(src, dst)

if __name__ == '__main__':
    main()
