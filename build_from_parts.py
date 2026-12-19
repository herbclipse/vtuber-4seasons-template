"""Build rig layers from separately DRAWN parts (parts_src/*.png, generated per part on chroma green by an image model
from vtuber_base.jpg; see parts_src/gen_with_codex.py). Each part is a complete shape including what other parts hide,
so nothing has to be cut out of the flattened picture. Facial features (eyes/brows/nose/mouth/blush) keep the existing layers.
"""
from pathlib import Path
import numpy as np
from PIL import Image
from rebuild_all_layers import save_psd

ROOT = Path(__file__).parent
SRC, OUT = ROOT / "parts_src", ROOT / "layers"
MAP = {"hair_back": "03_hair_back", "body": "05_body", "face_base": "04_head", "hair_side_L": "07_side_L", "hair_side_R": "08_side_R", "hair_bangs": "06_bangs",
       **{f"outfit_{s}": f"outfit_{s}" for s in ("spring", "summer", "autumn", "winter")}}
FEATURES = ["blush_L", "blush_R", "sclera_L", "sclera_R", "iris_L", "iris_R", "eyelash_L", "eyelash_R",
            "eyebrow_L", "eyebrow_R", "nose", "mouth_closed"]
ORDER = ["hair_back", "body", "outfit_spring", "outfit_summer", "outfit_autumn", "outfit_winter", "face_base",
         *FEATURES, "hair_side_L", "hair_side_R", "hair_bangs"]


def key_green(path: Path) -> np.ndarray:
    a = np.array(Image.open(path).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    spill = g - np.maximum(r, b)
    alpha = 1 - np.clip((spill - 20) / 110.0, 0, 1)
    g2 = np.where(spill > 0, np.maximum(r, b), g)            # despill the anti-aliased edge
    out = np.dstack([r, g2, b, alpha * 255]).clip(0, 255).astype(np.uint8)
    out[out[..., 3] < 8] = 0
    return out


def main() -> None:
    layers = {}
    for name, src in MAP.items():
        layers[name] = key_green(SRC / f"{src}.png")
    for name in FEATURES:
        layers[name] = np.array(Image.open(OUT / f"{name}.png").convert("RGBA"))
        if name.startswith("blush"):
            layers[name][..., :3] = (255, 140, 160)      # constant colour: a blurred non-premultiplied RGB gave a grey halo
    for stale in ("ear_L", "ear_R", "hair_front", "ears", "head_base"):
        (OUT / f"{stale}.png").unlink(missing_ok=True)
    for name in ORDER:
        Image.fromarray(layers[name], "RGBA").save(OUT / f"{name}.png")
    save_psd({n: layers[n] for n in ORDER}, ROOT / "vtuber_layers.psd")
    print("layers:", len(ORDER))


if __name__ == "__main__":
    main()
