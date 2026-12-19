"""Separate ears from hair, add anime hair shading/highlights, and blend neck seams."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAYERS_DIR = Path("/Users/mincheol.oh/.gemini/antigravity/scratch/vtuber-rig-test/layers")


def add_hair_detail(arr: np.ndarray, is_bangs: bool = False) -> np.ndarray:
    """Add soft cel-shading at tips and subtle gloss highlight band while preserving black ink."""
    out = arr.copy().astype(np.float32)
    h, w, _ = out.shape
    lum = 0.299 * out[:, :, 0] + 0.587 * out[:, :, 1] + 0.114 * out[:, :, 2]
    # Apply only to bright hair fill pixels (not dark outlines, not transparent)
    fill_mask = (lum > 185) & (out[:, :, 3] > 180)

    yy = np.arange(h)[:, None]
    if is_bangs:
        # Subtle tip shadow near bottom of bangs (y=325..378)
        tip_t = np.clip((yy - 325.0) / 50.0, 0.0, 1.0)
        # Soft angel-ring gloss around y=268
        gloss = np.exp(-((yy - 268.0) / 14.0) ** 2)
    else:
        # Side & back hair: shadow near bottom tips (y=535..675) and behind neck
        tip_t = np.clip((yy - 535.0) / 120.0, 0.0, 1.0)
        gloss = np.exp(-((yy - 335.0) / 18.0) ** 2)

    # Cool-lavender cel tint for tips
    shade_r = 232.0
    shade_g = 234.0
    shade_b = 244.0

    strength = tip_t * 0.55
    for c, target in enumerate((shade_r, shade_g, shade_b)):
        out[:, :, c] = np.where(
            fill_mask,
            out[:, :, c] * (1.0 - strength) + target * strength,
            out[:, :, c],
        )

    # Add bright white gloss highlight band
    for c in range(3):
        out[:, :, c] = np.where(
            fill_mask,
            np.clip(out[:, :, c] + gloss * 18.0, 0, 255),
            out[:, :, c],
        )

    return np.clip(out, 0, 255).astype(np.uint8)


def feather_top_edge(arr: np.ndarray, y_start: int, fade_px: int = 18) -> np.ndarray:
    """Smoothly fade alpha at top anchor edge to avoid hard horizontal seams."""
    out = arr.copy()
    for dy in range(fade_px):
        y = y_start + dy
        if 0 <= y < out.shape[0]:
            factor = dy / float(fade_px)
            # Keep dark ink crisp, fade white fill
            lum = 0.299 * out[y, :, 0] + 0.587 * out[y, :, 1] + 0.114 * out[y, :, 2]
            white_px = lum > 170
            out[y, white_px, 3] = (out[y, white_px, 3].astype(np.float32) * factor).astype(np.uint8)
    return out


def main() -> None:
    face = np.array(Image.open(LAYERS_DIR / "face_base.png").convert("RGBA"))
    side_l = np.array(Image.open(LAYERS_DIR / "hair_side_L.png").convert("RGBA"))
    side_r = np.array(Image.open(LAYERS_DIR / "hair_side_R.png").convert("RGBA"))
    back = np.array(Image.open(LAYERS_DIR / "hair_back.png").convert("RGBA"))
    bangs = np.array(Image.open(LAYERS_DIR / "hair_bangs.png").convert("RGBA"))

    # 1. Move ear outlines from side_l/side_r onto face_base, and erase from hair!
    # Left ear ink: x=293..310, y=410..505; Right ear ink: x=714..731, y=410..505
    for arr_src, x0, x1 in ((side_l, 293, 310), (side_r, 714, 731)):
        sub = arr_src[410:505, x0:x1]
        lum = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
        ear_ink = (lum < 210) & (sub[:, :, 3] > 60)
        # Copy ear ink + soft skin fill onto face_base
        face_sub = face[410:505, x0:x1]
        face_sub[ear_ink] = sub[ear_ink]
        face[410:505, x0:x1] = face_sub
        # Fill white skin inside ear on face_base
        # Erase ear ink from side hair & back hair (replace with white hair interior)
        sub[ear_ink] = [255, 255, 255, 255]
        arr_src[410:505, x0:x1] = sub

        bsub = back[410:505, x0:x1]
        blum = 0.299 * bsub[:, :, 0] + 0.587 * bsub[:, :, 1] + 0.114 * bsub[:, :, 2]
        bear = (blum < 210) & (bsub[:, :, 3] > 60)
        bsub[bear] = [255, 255, 255, 255]
        back[410:505, x0:x1] = bsub

    # 2. Add subtle bangs cast shadow on forehead of face_base (y=325..376, x=365..659)
    for y in range(325, 376):
        t = 1.0 - (y - 325) / 51.0
        sub_f = face[y, 365:659]
        lum_f = 0.299 * sub_f[:, 0] + 0.587 * sub_f[:, 1] + 0.114 * sub_f[:, 2]
        skin = (lum_f > 235) & (sub_f[:, 3] > 200)
        # Soft warm shadow
        sub_f[skin, 0] = np.clip(255 - 10 * t, 0, 255).astype(np.uint8)
        sub_f[skin, 1] = np.clip(255 - 14 * t, 0, 255).astype(np.uint8)
        sub_f[skin, 2] = np.clip(255 - 12 * t, 0, 255).astype(np.uint8)
        face[y, 365:659] = sub_f

    # 3. Add hair cel-shading + gloss + feather top edges
    side_l = feather_top_edge(add_hair_detail(side_l, is_bangs=False), 260, 20)
    side_r = feather_top_edge(add_hair_detail(side_r, is_bangs=False), 260, 20)
    back = add_hair_detail(back, is_bangs=False)
    bangs = feather_top_edge(add_hair_detail(bangs, is_bangs=True), 218, 16)

    Image.fromarray(face, "RGBA").save(LAYERS_DIR / "face_base.png")
    Image.fromarray(side_l, "RGBA").save(LAYERS_DIR / "hair_side_L.png")
    Image.fromarray(side_r, "RGBA").save(LAYERS_DIR / "hair_side_R.png")
    Image.fromarray(back, "RGBA").save(LAYERS_DIR / "hair_back.png")
    Image.fromarray(bangs, "RGBA").save(LAYERS_DIR / "hair_bangs.png")

    # 4. Blend neck shading seam on outfit_*.png (smooth gradient from white neck to collar shadow)
    for s in ("spring", "summer", "autumn", "winter"):
        op = LAYERS_DIR / f"outfit_{s}.png"
        oarr = np.array(Image.open(op).convert("RGBA")).astype(np.float32)
        # Sample average skin color at y=668, x=490..534
        sample_y = 640 if s == "winter" else 667
        sample = oarr[sample_y, 490:534, :3].mean(axis=0)
        # Blend across y=(sample_y-35)..sample_y inside x=446..577
        for y in range(sample_y - 35, sample_y):
            t = (y - (sample_y - 35)) / 35.0
            row = oarr[y, 446:577]
            lum_r = 0.299 * row[:, 0] + 0.587 * row[:, 1] + 0.114 * row[:, 2]
            white_r = (lum_r > 220) & (row[:, 3] > 200)
            for c in range(3):
                row[white_r, c] = 255.0 * (1.0 - t) + sample[c] * t
            oarr[y, 446:577] = row
        Image.fromarray(np.clip(oarr, 0, 255).astype(np.uint8), "RGBA").save(op)

    print("Polished ears, hair shading/highlights, forehead shadow, and neck seams!")


if __name__ == "__main__":
    main()
