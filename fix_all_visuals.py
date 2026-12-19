"""Fix transparent shirt interior, two-tone neck cutoff, and forehead gray bar across all layers."""
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

LAYERS_DIR = Path("/Users/mincheol.oh/.gemini/antigravity/scratch/vtuber-rig-test/layers")
BRAIN = Path("/Users/mincheol.oh/.gemini/antigravity/brain/5f2fccbd-24be-4cc9-a4fb-7b9f6bc092cd")

SOURCES = {
    "spring": BRAIN / "outfit_spring_1797656424205.jpg",
    "summer": BRAIN / "outfit_summer_1797656423730.jpg",
    "autumn": BRAIN / "outfit_autumn_1797656422462.jpg",
    "winter": BRAIN / "outfit_winter_1797656423393.jpg",
}


def remove_strict_outer_bg(arr: np.ndarray) -> np.ndarray:
    """Flood-fill ONLY the outer #F0F0F0 background, stopping strictly at any dark outline."""
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)
    bg_ref = np.array([241, 241, 241], dtype=np.int16)
    dist = np.abs(rgb - bg_ref).max(axis=2)
    # Strict threshold so it never leaks through thin outlines into white shirts
    is_bg = (dist <= 12) & (rgb.min(axis=2) >= 224)

    bg_mask = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not bg_mask[y, x]:
                bg_mask[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not bg_mask[y, x]:
                bg_mask[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not bg_mask[ny, nx] and is_bg[ny, nx]:
                bg_mask[ny, nx] = True
                q.append((ny, nx))

    out = arr.copy()
    out[bg_mask, 3] = 0
    return out


def main() -> None:
    # 1. Fix forehead hard gray bar on face_base.png (make forehead pure clean #FFFFFF)
    face_path = LAYERS_DIR / "face_base.png"
    face = np.array(Image.open(face_path).convert("RGBA"))
    sub_fh = face[220:380, 355:669]
    lum_fh = 0.299 * sub_fh[:, :, 0] + 0.587 * sub_fh[:, :, 1] + 0.114 * sub_fh[:, :, 2]
    skin_fh = (lum_fh > 220) & (sub_fh[:, :, 3] > 180)
    sub_fh[skin_fh, 0] = 255
    sub_fh[skin_fh, 1] = 255
    sub_fh[skin_fh, 2] = 255
    face[220:380, 355:669] = sub_fh
    Image.fromarray(face, "RGBA").save(face_path)

    # 2. Re-extract all 4 outfits cleanly with 100% opaque shirt interior & uniform neck
    for season, src_path in SOURCES.items():
        arr = remove_strict_outer_bg(np.array(Image.open(src_path).convert("RGBA")))
        out = np.zeros_like(arr)
        out[676:, :] = arr[676:, :]

        if season == "winter":
            out[636:676, 265:760] = arr[636:676, 265:760]
            out[630:665, 220:442] = [0, 0, 0, 0]
            out[630:665, 582:804] = [0, 0, 0, 0]
        else:
            out[660:676, 435:589] = arr[660:676, 435:589]
            out[674:688, 340:418] = [0, 0, 0, 0]
            out[674:688, 606:684] = [0, 0, 0, 0]

        # Ensure zero transparent holes inside torso (fill enclosed alpha==0 between left/right opaque bounds)
        for y in range(685, 1024):
            opaque_xs = np.where(out[y, :, 3] > 200)[0]
            if len(opaque_xs) >= 2:
                lx, rx = opaque_xs[0], opaque_xs[-1]
                hole = out[y, lx:rx + 1, 3] == 0
                if hole.any():
                    out[y, lx:rx + 1][hole] = [255, 255, 255, 255]

        # Make neck color uniform: sample skin tone at collar (y=666 or y=640 for winter) and extend up cleanly
        sample_y = 640 if season == "winter" else 666
        neck_top_y = 638 if season == "winter" else 665
        # Use clean white-ivory skin (#FFFDFC) matching face_base, and blend softly at collar
        img = Image.fromarray(out, "RGBA")
        draw = ImageDraw.Draw(img)
        draw.ellipse([443, 555, 580, 615], fill=(255, 255, 255, 255))
        draw.rectangle([443, 585, 580, neck_top_y], fill=(255, 255, 255, 255))
        draw.line([(443, 585), (443, neck_top_y)], fill=(25, 25, 25, 255), width=4)
        draw.line([(580, 585), (580, neck_top_y)], fill=(25, 25, 25, 255), width=4)

        # Softly blend any neck shadow just above collar over 24px
        oarr = np.array(img).astype(np.float32)
        sample = oarr[sample_y, 495:529, :3].mean(axis=0)
        for y in range(neck_top_y - 32, neck_top_y + 2):
            t = min(1.0, (y - (neck_top_y - 32)) / 32.0)
            row = oarr[y, 446:577]
            lum_r = 0.299 * row[:, 0] + 0.587 * row[:, 1] + 0.114 * row[:, 2]
            white_r = (lum_r > 220) & (row[:, 3] > 200)
            for c in range(3):
                row[white_r, c] = 255.0 * (1.0 - t) + sample[c] * t
            oarr[y, 446:577] = row

        Image.fromarray(np.clip(oarr, 0, 255).astype(np.uint8), "RGBA").save(LAYERS_DIR / f"outfit_{season}.png")
        print(f"Fixed outfit_{season}.png")


if __name__ == "__main__":
    main()
