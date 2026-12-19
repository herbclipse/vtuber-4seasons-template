"""Ownership-based split of the single source line art into disjoint layers.

Every source pixel is given to exactly ONE layer, so nothing is drawn twice and nothing can "peel off" when parts move:
  face_base  : skin + the jaw contour ink (y >= YJ, distance <= 4px from the skin)
  features   : ink strictly inside the skin region (eyes / brows / nose / mouth)  -> separate layers
  ear_L/R    : ear arc + skin fill
  hair_front : every other hair pixel (ink + white fill), one layer so strands never get cut by a layer border
  hair_back  : plain white silhouette behind the head (no ink)
  body       : y >= 676 minus hair tips / neck remnants
"""
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

YJ = 535            # below this row the skin boundary is the jaw contour (owned by face); above it, the hair edge (owned by hair)
HAIR_BOTTOM = 706   # hair tips reach ~y=690 in the source
NECK_X = (430, 594)
FLICK = {"L": (363, 393, 434, 448), "R": (631, 661, 434, 448)}   # eye-corner lash flick poking past the skin edge: belongs to the eyelash layer
EARS = {"L": (290, 311, 416, 502), "R": (713, 734, 416, 502)}   # x0, x1, y0, y1 (right ear mirrored in x)


def lum_of(a):
    return 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]


def dil(mask, r):
    k = 2 * r + 1
    return np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 0


def ink_alpha(lum):
    return np.clip((232.0 - lum) / (232.0 - 115.0) * 255.0, 0, 255).astype(np.uint8)


def skin_mask(src):
    lum = lum_of(src)
    free = lum > 205
    h, w = free.shape
    x0, y0, x1, y1 = 300, 150, 724, 700
    m = np.zeros((h, w), bool)
    q = deque([(512, 520)]); m[520, 512] = True
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if x0 <= nx < x1 and y0 <= ny < y1 and free[ny, nx] and not m[ny, nx]:
                m[ny, nx] = True; q.append((nx, ny))
    S = m.copy()
    for y in range(372, 700):           # eyes/brows connect to the hair-edge ink, so fill each row between its extremes
        xs = np.where(m[y])[0]
        if len(xs):
            S[y, xs[0]:xs[-1] + 1] = True
    return S, lum


def split_all(src, skin_rgb):
    S, lum = skin_mask(src)
    h, w = S.shape
    yy = np.arange(h)[:, None] * np.ones((1, w), int)
    xx = np.ones((h, 1), int) * np.arange(w)[None, :]
    ia = ink_alpha(lum)
    ring4 = dil(S, 4) & ~S
    jaw = (yy >= YJ) & (yy <= 664)
    face_ink = ring4 & jaw & (ia > 0)
    ring_all = ring4 & jaw

    # ---- face_base ----
    A0 = src[:, :, 3] > 0
    Hpre = A0 & ~S & ~ring_all & (yy < HAIR_BOTTOM)
    skin = np.where(jaw, dil(S, 2), S | (dil(S, 6) & Hpre))   # above the jaw the skin only tucks UNDER hair pixels, never pokes out
    skin &= ~((yy > 664))
    alpha = np.array(Image.fromarray((skin * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)))
    face = np.zeros((h, w, 4), np.uint8)
    face[:, :, 0], face[:, :, 1], face[:, :, 2] = skin_rgb
    face[:, :, 3] = alpha
    face[face_ink, :3] = src[face_ink, :3]
    face[face_ink, 3] = np.maximum(face[face_ink, 3], ia[face_ink])

    # ---- ears (own arc + skin up to the first hair strand) ----
    ears = {}
    ear_zone = np.zeros((h, w), bool)
    for side, (ex0, ex1, ey0, ey1) in EARS.items():
        e = np.zeros((h, w, 4), np.uint8)
        box_ink = np.zeros((h, w), bool)
        box_ink[ey0:ey1, ex0:ex1] = ia[ey0:ey1, ex0:ex1] > 60
        for y in range(ey0, ey1):
            xs = np.where(box_ink[y])[0]
            if not len(xs):
                continue
            if side == "L":
                e[y, xs[0]:ex1, :3] = skin_rgb; e[y, xs[0]:ex1, 3] = 255
            else:
                e[y, ex0:xs[-1] + 1, :3] = skin_rgb; e[y, ex0:xs[-1] + 1, 3] = 255
        e[box_ink, :3] = src[box_ink, :3]
        e[box_ink, 3] = ia[box_ink]
        ears[side] = e
        ear_zone[ey0:ey1, ex0:ex1] = True

    # ---- hair_front ----
    A = src[:, :, 3] > 0
    H = A & ~S & ~ring_all & (yy < HAIR_BOTTOM)
    H &= ~((yy >= 640) & (xx >= NECK_X[0]) & (xx <= NECK_X[1]))
    for x in range(436, 589):            # everything under the chin between the neck lines is neck, not hair
        col = np.where(S[:, x])[0]
        if len(col):
            H[col.max() + 1:, x] = False
    flick_zone = {}
    for side, (fx0, fx1, fy0, fy1) in FLICK.items():
        z = np.zeros((h, w), bool); z[fy0:fy1, fx0:fx1] = True
        flick_zone[side] = z
        H &= ~z
    hair = src.copy()
    hair[~H] = 0
    hair[ear_zone] = 0                  # ear (own layer) is drawn behind the hair, hair_back gives the white backing

    # ---- hair_back: white silhouette only ----
    Hb = (dil(H, 3) | (dil(S, 3) & (yy <= 600))) & (yy <= 640)
    Hb &= ~((yy >= 598) & (xx >= 440) & (xx <= 584))      # keep the neck column free: hair_back must not hide the neck
    back = np.zeros((h, w, 4), np.uint8)
    back[Hb] = (255, 255, 255, 255)

    return dict(S=S, lum=lum, ink=ia, face=face, ears=ears, hair=hair, back=back, H=H, ring=ring_all, ear_zone=ear_zone, flick=flick_zone)
