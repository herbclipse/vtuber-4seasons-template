"""Rebuild all ~23 VTuber layers cleanly from source art with unified skin tone, separated nose/ears/blush, almond sclera, clean eyelashes/irises, uncropped hair, tapered necks, and full PSD."""
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from layer_split import split_all, HAIR_BOTTOM, NECK_X
import pytoshop
from pytoshop import layers as psd_layers

SRC_BASE = Path("/Users/mincheol.oh/.gemini/antigravity/scratch/vtuber-rig-test/vtuber_base.jpg")
BRAIN = Path("/Users/mincheol.oh/.gemini/antigravity/brain/5f2fccbd-24be-4cc9-a4fb-7b9f6bc092cd")
LAYERS_DIR = Path("/Users/mincheol.oh/.gemini/antigravity/scratch/vtuber-rig-test/layers")
PSD_PATH = Path("/Users/mincheol.oh/.gemini/antigravity/scratch/vtuber-rig-test/vtuber_layers.psd")

OUTFIT_SOURCES = {
    "spring": BRAIN / "outfit_spring_1797656424205.jpg",
    "summer": BRAIN / "outfit_summer_1797656423730.jpg",
    "autumn": BRAIN / "outfit_autumn_1797656422462.jpg",
    "winter": BRAIN / "outfit_winter_1797656423393.jpg",
}

SKIN_RGB = (255, 245, 240)       # #FFF5F0 warm anime skin
SKIN_SHADOW = (243, 211, 201)    # #F3D3C9 soft neck/ear shadow


def remove_strict_outer_bg(arr: np.ndarray) -> np.ndarray:
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)
    bg_ref = np.array([241, 241, 241], dtype=np.int16)
    dist = np.abs(rgb - bg_ref).max(axis=2)
    is_bg = (dist <= 12) & (rgb.min(axis=2) >= 224)
    bg_mask = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not bg_mask[y, x]:
                bg_mask[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not bg_mask[y, x]:
                bg_mask[y, x] = True; q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not bg_mask[ny, nx] and is_bg[ny, nx]:
                bg_mask[ny, nx] = True; q.append((ny, nx))
    out = arr.copy()
    out[bg_mask, 3] = 0
    return out


def extract_ink(arr: np.ndarray, y0: int, y1: int, x0: int, x1: int) -> np.ndarray:
    layer = np.zeros_like(arr)
    sub = arr[y0:y1, x0:x1].copy()
    lum = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
    alpha = np.clip((232.0 - lum) / (232.0 - 115.0) * 255.0, 0, 255).astype(np.uint8)
    sub[:, :, 3] = np.minimum(sub[:, :, 3], alpha)
    layer[y0:y1, x0:x1] = sub
    return layer


def make_sclera_from_lash(lash: np.ndarray, x0: int, x1: int, cx: int) -> np.ndarray:
    """Eye white = exactly the gap between the upper lash line and the lower lid line of the real art (never pokes outside the eye)."""
    out = np.zeros((1024, 1024, 4), np.uint8)
    a = lash[:, :, 3] > 90
    for x in range(x0, x1):
        ys = np.where(a[410:492, x])[0] + 410
        up = ys[ys < 462]
        if not len(up):
            continue
        top = int(up.max()) + 1
        lo = ys[ys > 468]
        bot = min(int(lo.min()) - 1 if len(lo) else 476, 476)
        if bot - top >= 3:
            out[top:bot, x] = (255, 255, 255, 255)
    env = Image.new("L", (1024, 1024), 0)
    ImageDraw.Draw(env).ellipse([cx - 38, 431, cx + 38, 478], fill=255)       # almond envelope: nothing outside the eye opening
    out[:, :, 3] = (out[:, :, 3].astype(int) * (np.array(env) > 0)).astype(np.uint8)
    img = Image.fromarray(out, "RGBA")
    return np.array(img.filter(ImageFilter.GaussianBlur(0.8)))


def make_almond_sclera(cx: int, cy: int) -> np.ndarray:
    """Clean almond-shaped sclera matching the eye opening (no white square!)."""
    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.polygon([
        (cx - 42, cy - 8),
        (cx - 18, cy - 22),
        (cx + 12, cy - 22),
        (cx + 38, cy - 8),
        (cx + 32, cy + 16),
        (cx + 10, cy + 25),
        (cx - 16, cy + 25),
        (cx - 34, cy + 14),
    ], fill=(255, 255, 255, 255))
    return np.array(img)


def make_crisp_iris(cx: int, cy: int, r: int = 21) -> np.ndarray:
    """High-res, anti-aliased anime iris with gradient, pupil, and twin catchlights."""
    # Draw at 4x supersampling for silky smooth edges
    scale = 4
    s_img = Image.new("RGBA", (1024 * scale, 1024 * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(s_img)
    scx, scy, sr = cx * scale, cy * scale, r * scale
    # Outer dark ring
    d.ellipse([scx - sr, scy - sr, scx + sr, scy + sr], fill=(32, 32, 38, 255))
    # Mid iris body
    r2 = int(sr * 0.86)
    d.ellipse([scx - r2, scy - r2, scx + r2, scy + r2], fill=(58, 58, 68, 255))
    # Lower soft glow
    r3 = int(sr * 0.72)
    d.ellipse([scx - r3, scy - int(sr * 0.1), scx + r3, scy + r2], fill=(92, 92, 106, 255))
    # Crisp dark pupil
    rp = int(sr * 0.44)
    d.ellipse([scx - rp, scy - rp, scx + rp, scy + rp], fill=(16, 16, 20, 255))
    # Main top-left catchlight
    hr = int(sr * 0.24)
    d.ellipse([scx - int(sr * 0.56), scy - int(sr * 0.58), scx - int(sr * 0.56) + hr * 2, scy - int(sr * 0.58) + hr * 2], fill=(255, 255, 255, 255))
    # Secondary small catchlight
    sr2 = int(sr * 0.11)
    d.ellipse([scx + int(sr * 0.28), scy + int(sr * 0.28), scx + int(sr * 0.28) + sr2 * 2, scy + int(sr * 0.28) + sr2 * 2], fill=(255, 255, 255, 235))
    return np.array(s_img.resize((1024, 1024), Image.Resampling.LANCZOS))


def make_clean_eyelash(src: np.ndarray, y0: int, y1: int, x0: int, x1: int, iris_cx: int, iris_cy: int) -> np.ndarray:
    """Extract ONLY upper/lower lashes & crease from clean source, completely excluding iris."""
    raw = extract_ink(src, y0, y1, x0, x1)
    for fy in range(y0, y1):
        for fx in range(x0, x1):
            dx = fx - iris_cx
            dy = fy - iris_cy
            # Exclude circular iris region cleanly (radius 25.5, below upper lash y >= 432)
            if dx * dx + dy * dy <= 25.5 * 25.5 and 432 <= fy <= 475:
                raw[fy, fx] = [0, 0, 0, 0]
    return raw


def make_face_base(src: np.ndarray):
    """Skin fill = region enclosed by the source ink around the face (holes for eyes/brows/mouth filled), plus real jaw ink."""
    from collections import deque
    lum = (0.299 * src[:, :, 0] + 0.587 * src[:, :, 1] + 0.114 * src[:, :, 2])
    free = lum > 205
    h, w = free.shape
    x0, y0, x1, y1 = 300, 150, 724, 700
    m = np.zeros((h, w), bool); q = deque([(512, 520)]); m[520, 512] = True
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if x0 <= nx < x1 and y0 <= ny < y1 and free[ny, nx] and not m[ny, nx]:
                m[ny, nx] = True; q.append((nx, ny))
    # fill holes (eyes, brows, mouth, nose): flood the outside, whatever is unreached is inside
    out = np.zeros((h, w), bool); q = deque([(0, 0)]); out[0, 0] = True
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not m[ny, nx] and not out[ny, nx]:
                out[ny, nx] = True; q.append((nx, ny))
    filled = ~out
    mimg = Image.fromarray((filled * 255).astype(np.uint8))
    grown2 = np.array(mimg.filter(ImageFilter.MaxFilter(5))) > 0       # tuck 2px under the ink (chin)
    grown5 = np.array(mimg.filter(ImageFilter.MaxFilter(11))) > 0      # temples/forehead: tuck 5px under hair so turning never shows a gap
    gm = grown5.copy(); gm[560:, :] = grown2[560:, :]
    grown = Image.fromarray((gm * 255).astype(np.uint8))
    shrunk = mimg.filter(ImageFilter.MinFilter(13))
    grown_a = np.array(grown) > 0
    alpha = np.array(Image.fromarray((grown_a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
    face = np.zeros((h, w, 4), np.uint8)
    face[:, :, 0], face[:, :, 1], face[:, :, 2], face[:, :, 3] = SKIN_RGB[0], SKIN_RGB[1], SKIN_RGB[2], alpha
    # real jaw/cheek ink ring below the eyes
    ring = (np.array(mimg.filter(ImageFilter.MaxFilter(15))) > 0) & ~(np.array(shrunk) > 0)
    ring[:500, :] = False
    ink_a = np.clip((232.0 - lum) / (232.0 - 115.0) * 255.0, 0, 255)
    ink_a = np.where(ring, ink_a, 0).astype(np.uint8)
    ink = ink_a > 0
    face[ink, 0] = src[ink, 0]; face[ink, 1] = src[ink, 1]; face[ink, 2] = src[ink, 2]
    face[:, :, 3] = np.maximum(face[:, :, 3], ink_a)
    return face, np.array(grown)


def make_soft_blush(cx: int, cy: int, face_mask: np.ndarray) -> np.ndarray:
    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 34, cy - 18, cx + 34, cy + 18], fill=(255, 125, 150, 62))
    img = img.filter(ImageFilter.GaussianBlur(radius=10))
    arr = np.array(img)
    inner = np.array(Image.fromarray(((face_mask > 0) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(6))) / 255.0
    arr[:, :, 3] = (arr[:, :, 3] * inner).astype(np.uint8)  # never spill onto hair/outside face
    return arr


def make_ear(src: np.ndarray, side: str) -> np.ndarray:
    """Half-moon ear that peeks out beside the inner hair strand (matches the source art), skin filled with inner shadow."""
    big = 4
    img = Image.new("RGBA", (1024 * big, 1024 * big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, rx, ry = (313, 460, 19, 40) if side == "L" else (711, 460, 19, 40)
    box = [(cx - rx) * big, (cy - ry) * big, (cx + rx) * big, (cy + ry) * big]
    d.ellipse(box, fill=(*SKIN_RGB, 255), outline=(24, 24, 24, 255), width=4 * big // 1)
    ib = [(cx - rx + 7) * big, (cy - ry + 12) * big, (cx + rx - 3) * big, (cy + ry - 12) * big]
    d.arc(ib, start=100, end=260, fill=(222, 178, 168, 255), width=3 * big) if side == "L" else d.arc(ib, start=280, end=80, fill=(222, 178, 168, 255), width=3 * big)
    arr = np.array(img.resize((1024, 1024), Image.Resampling.LANCZOS))
    if side == "L":
        arr[:, cx + 1:] = 0     # only the part left of the inner hair strand is visible
    else:
        arr[:, :cx] = 0
    return arr


def draw_tapered_neck(img: Image.Image, neck_bottom_y: int, chest=None, line_end=None) -> Image.Image:
    """Draw an anatomically tapered neck (not a straight pipe) extending cleanly behind the head."""
    base = img
    img = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Taper from wider behind jaw (x=444..580 at y=550) -> slightly narrower mid-neck (448..576 at y=635) -> flaring into trapezius at bottom
    pts = [
        (444, 555), (580, 555),
        (576, 635), (584, neck_bottom_y),
        (440, neck_bottom_y), (448, 635),
    ]
    d.polygon(pts, fill=(*SKIN_RGB, 255))
    # Soft chin shadow: strongest right under the chin (y~640), fading out by y~700
    for y in range(560, neck_bottom_y):
        wgt = 0.5 * float(np.clip(1 - (y - 640) / 60.0, 0, 1))
        col = [SKIN_RGB[i] * (1 - wgt) + SKIN_SHADOW[i] * wgt for i in range(3)]
        if chest is not None and y > 640:   # blend into the outfit art's own chest tone so there is no step at the collar
            k = float(np.clip((y - 640) / max(1, neck_bottom_y - 640), 0, 1))
            col = [col[i] * (1 - k) + chest[i] * k for i in range(3)]
        col = tuple(int(c) for c in col)
        t = max(0.0, (y - 635) / max(1, (neck_bottom_y - 635)))
        lx = int(448 - 8 * t) if y > 635 else 448
        rx = int(576 + 8 * t) if y > 635 else 576
        d.line([(lx, y), (rx, y)], fill=(*col, 255))
    # Crisp tapered neck outlines
    le = line_end or neck_bottom_y
    d.line([(444, 555), (448, 635), (440, le)], fill=(25, 25, 25, 255), width=4, joint="curve")
    d.line([(580, 555), (576, 635), (584, le)], fill=(25, 25, 25, 255), width=4, joint="curve")
    # feather the neck bottom so it melts into the outfit art instead of ending in a hard horizontal edge
    arr = np.array(img)
    fade = 3
    for i in range(fade):
        y = neck_bottom_y - 1 - i
        if 0 <= y < arr.shape[0]:
            arr[y, :, 3] = (arr[y, :, 3] * (i / fade)).astype(np.uint8)
    arr[neck_bottom_y:, :, 3] = 0
    return Image.alpha_composite(base, Image.fromarray(arr, "RGBA"))


def add_hair_shading(arr: np.ndarray, is_bangs: bool = False) -> np.ndarray:
    out = arr.copy().astype(np.float32)
    h, w, _ = out.shape
    lum = 0.299 * out[:, :, 0] + 0.587 * out[:, :, 1] + 0.114 * out[:, :, 2]
    fill_mask = (lum > 185) & (out[:, :, 3] > 180)
    yy = np.arange(h)[:, None]
    if is_bangs:
        tip_t = np.clip((yy - 320.0) / 55.0, 0.0, 1.0)
        gloss = np.exp(-((yy - 265.0) / 14.0) ** 2)
    else:
        tip_t = np.clip((yy - 535.0) / 120.0, 0.0, 1.0)
        gloss = np.exp(-((yy - 335.0) / 18.0) ** 2)

    strength = tip_t * 0.55
    for c, target in enumerate((232.0, 234.0, 244.0)):
        out[:, :, c] = np.where(fill_mask, out[:, :, c] * (1.0 - strength) + target * strength, out[:, :, c])
    for c in range(3):
        out[:, :, c] = np.where(fill_mask, np.clip(out[:, :, c] + gloss * 18.0, 0, 255), out[:, :, c])
    return np.clip(out, 0, 255).astype(np.uint8)


def save_psd(layers_dict: dict[str, np.ndarray], psd_path: Path) -> None:
    h, w, _ = next(iter(layers_dict.values())).shape
    psd = pytoshop.PsdFile(num_channels=4, height=h, width=w, color_mode=pytoshop.enums.ColorMode.rgb)
    records = []
    for name, arr in layers_dict.items():
        ys, xs = np.where(arr[:, :, 3] > 0)
        if len(ys) == 0:
            top, bottom, left, right = 0, 1, 0, 1
        else:
            top, bottom, left, right = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        c = np.ascontiguousarray(arr[top:bottom, left:right])
        comp = pytoshop.enums.Compression.raw
        channels = {
            0: psd_layers.ChannelImageData(image=c[:, :, 0], compression=comp),
            1: psd_layers.ChannelImageData(image=c[:, :, 1], compression=comp),
            2: psd_layers.ChannelImageData(image=c[:, :, 2], compression=comp),
            -1: psd_layers.ChannelImageData(image=c[:, :, 3], compression=comp),
        }
        records.append(psd_layers.LayerRecord(top=top, left=left, bottom=bottom, right=right, name=name, channels=channels, opacity=255))
    psd.layer_and_mask_info.layer_info.layer_records = records
    with open(psd_path, "wb") as f:
        psd.write(f)


def main() -> None:
    src = remove_strict_outer_bg(np.array(Image.open(SRC_BASE).convert("RGBA")))

    parts = split_all(src, SKIN_RGB)
    S = parts["S"]
    face_base = parts["face"]
    face_mask = np.array(Image.fromarray((S * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)))

    def inside(layer):            # features may only contain ink that is inside the skin region
        out = layer.copy(); out[~S] = 0; return out

    nose = inside(extract_ink(src, 516, 538, 502, 520))
    blush_l = make_soft_blush(412, 512, face_mask)
    blush_r = make_soft_blush(612, 512, face_mask)
    ear_l, ear_r = parts["ears"]["L"], parts["ears"]["R"]

    iris_l = make_crisp_iris(426, 452, 21)
    iris_r = make_crisp_iris(598, 452, 21)
    eyelash_l = inside(make_clean_eyelash(src, 410, 488, 362, 470, 426, 452))
    eyelash_r = inside(make_clean_eyelash(src, 410, 488, 554, 662, 598, 452))
    eyebrow_l = inside(extract_ink(src, 372, 396, 362, 472))
    eyebrow_r = inside(extract_ink(src, 372, 396, 550, 662))
    for lash, side in ((eyelash_l, "L"), (eyelash_r, "R")):
        z = parts["flick"][side]
        ink = extract_ink(src, 0, 1024, 0, 1024)
        lash[z] = ink[z]
    sclera_l = make_sclera_from_lash(eyelash_l, 364, 472, 426)
    sclera_r = make_sclera_from_lash(eyelash_r, 552, 660, 598)
    mouth_closed = inside(extract_ink(src, 572, 592, 474, 550))

    hair_front = add_hair_shading(parts["hair"], is_bangs=False)
    hair_back = add_hair_shading(parts["back"], is_bangs=False)

    # 5. Clean Body & 4 Seasonal Outfits with tapered anatomical necks
    body = np.zeros_like(src)
    body[676:, :] = src[676:, :]
    body[674:HAIR_BOTTOM, :NECK_X[0]] = [0, 0, 0, 0]       # hair tips now live in hair_front
    body[674:HAIR_BOTTOM, NECK_X[1]:] = [0, 0, 0, 0]
    body_img = draw_tapered_neck(Image.fromarray(body, "RGBA"), 684)
    body = np.array(body_img)

    outfits = {}
    for season, src_path in OUTFIT_SOURCES.items():
        o_raw = remove_strict_outer_bg(np.array(Image.open(src_path).convert("RGBA")))
        o_out = np.zeros_like(o_raw)
        o_out[676:, :] = o_raw[676:, :]
        if season == "winter":
            o_out[600:676, 265:760] = o_raw[600:676, 265:760]
            # scarf yarn continues above y=636 around the neck: copy only scarf-coloured pixels so the top is not cut flat
            up = o_raw[585:636, 265:760]
            up_scarf = (up[:, :, 0].astype(int) > up[:, :, 1].astype(int) + 75) & (up[:, :, 0].astype(int) > up[:, :, 2].astype(int) + 25) & (up[:, :, 3] > 0)
            o_out[585:636, 265:760][up_scarf] = up[up_scarf]
            # drop only the white hair pixels in the corners; keep yarn + outline so the scarf keeps its natural sloped top edge
            for (x0, x1) in ((220, 442), (582, 804)):
                reg = o_out[600:665, x0:x1]
                lum = 0.299 * reg[:, :, 0] + 0.587 * reg[:, :, 1] + 0.114 * reg[:, :, 2]
                red = (reg[:, :, 0].astype(int) > reg[:, :, 1].astype(int) + 75)
                reg[~(red | (lum < 70))] = [0, 0, 0, 0]
            # wipe the source chin/neck remnants (black curve + white wedge) between the scarf and the chin; keep scarf yarn only
            reg = o_out[600:676, 446:578]
            is_scarf = (reg[:, :, 0].astype(int) > reg[:, :, 1].astype(int) + 75) & (reg[:, :, 0].astype(int) > reg[:, :, 2].astype(int) + 25)
            reg[~is_scarf] = [0, 0, 0, 0]

        for y in range(685, 1024):
            ox = np.where(o_out[y, :, 3] > 200)[0]
            if len(ox) >= 2:
                lx, rx = ox[0], ox[-1]
                hole = o_out[y, lx:rx + 1, 3] == 0
                if hole.any():
                    o_out[y, lx:rx + 1][hole] = [255, 255, 255, 255]

        neck_bot = 672
        if season == "winter":
            # the art's own neck (with its baked chevron shadow) is replaced by the drawn neck all the way down to the scarf
            reg = o_out[676:764, 446:578]
            reg[reg[:, :, 1] >= 150] = [0, 0, 0, 0]      # scarf yarn + its outline are dark (green < 150); the art's skin tones are not
            o_scarf = o_out.copy()
            chest = (251, 232, 224)
            o_img = draw_tapered_neck(Image.fromarray(o_out, "RGBA"), 762, chest, line_end=688)
        else:
            chest = tuple(int(v) for v in o_raw[neck_bot + 12, 512, :3])
            o_img = draw_tapered_neck(Image.fromarray(o_out, "RGBA"), neck_bot + 8, chest)
        if season == "winter":   # scarf stays in front of the neck
            o_arr = np.array(o_img)
            sc = o_out[:, :, 3] > 0
            sc[:585] = False; sc[:, :440] = False; sc[:, 584:] = False; sc[772:] = False
            sc &= (o_out[:, :, 1] < 150)
            sc[:676] &= (o_out[:676, :, 0].astype(int) > o_out[:676, :, 1].astype(int) + 75)
            o_arr[sc] = o_out[sc]
            o_img = Image.fromarray(o_arr, "RGBA")
        outfits[f"outfit_{season}"] = np.array(o_img)

    all_layers = {
        "body": body,
        **outfits,
        "hair_back": hair_back,
        "ear_L": ear_l,
        "ear_R": ear_r,
        "face_base": face_base,
        "blush_L": blush_l,
        "blush_R": blush_r,
        "sclera_L": sclera_l,
        "sclera_R": sclera_r,
        "iris_L": iris_l,
        "iris_R": iris_r,
        "eyelash_L": eyelash_l,
        "eyelash_R": eyelash_r,
        "eyebrow_L": eyebrow_l,
        "eyebrow_R": eyebrow_r,
        "nose": nose,
        "mouth_closed": mouth_closed,
        "hair_front": hair_front,
    }

    for name, arr in all_layers.items():
        Image.fromarray(arr, "RGBA").save(LAYERS_DIR / f"{name}.png")

    save_psd(all_layers, PSD_PATH)
    print(f"Rebuilt {len(all_layers)} clean layers and updated {PSD_PATH}")


if __name__ == "__main__":
    main()
