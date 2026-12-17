import json
import math
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SCRATCH = Path(__file__).resolve().parent.parent / "raw_assets"
HEAD_DIR = SCRATCH / "v9_head_gpt25"
BODY_DIR = SCRATCH / "v9_body_gpt25"
ALIGN_DIR = SCRATCH / "v93_align_gpt25"
V95_DIR = SCRATCH / "v95_assets_gpt25"
WORK_DIR = SCRATCH / "v9_work"
EXT_DIR = SCRATCH / "claude_sheet_ref" / "extracted"
AUDIT_DIR = SCRATCH / "audit_v95"
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

OUT_MODEL_DIR = Path(__file__).resolve().parent.parent / "public" / "model"
OUT_PARTS_DIR = OUT_MODEL_DIR / "parts"
OUT_PARTS_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1024, 1536
FCX = 512.0
CACHE_VER = "v95"

# 4x Super-Resolution Head ROI (rig x in [332..692], y in [0..340] -> 1440x1360 native 4K canvas!)
HD_S = 4
ROI_X0, ROI_Y0 = 332, 0
ROI_W, ROI_H = 360 * HD_S, 340 * HD_S


def load_rgba(path: Path) -> Image.Image:
    return Image.open(path).convert("RGBA")


def dilate_mask(mask: np.ndarray, iters: int = 1) -> np.ndarray:
    m = mask.copy()
    h, w = m.shape
    for _ in range(iters):
        p = np.pad(m, 1, mode="constant", constant_values=False)
        m = (
            p[0:h, 0:w] | p[0:h, 1:w + 1] | p[0:h, 2:w + 2] |
            p[1:h + 1, 0:w] | p[1:h + 1, 1:w + 1] | p[1:h + 1, 2:w + 2] |
            p[2:h + 2, 0:w] | p[2:h + 2, 1:w + 1] | p[2:h + 2, 2:w + 2]
        )
    return m


def drop_small_components(rgba: np.ndarray, min_area: int = 350, alpha_thresh: int = 20) -> np.ndarray:
    """Remove stray floating checkerboard dust specks while keeping every real hair/costume strand."""
    out = rgba.copy()
    solid = out[:, :, 3] > alpha_thresh
    h, w = solid.shape
    seen = np.zeros((h, w), dtype=bool)
    for y in range(h):
        for x in range(w):
            if solid[y, x] and not seen[y, x]:
                q = deque([(y, x)])
                seen[y, x] = True
                pts = [(y, x)]
                while q:
                    cy, cx = q.popleft()
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < h and 0 <= nx < w and solid[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                            pts.append((ny, nx))
                if len(pts) < min_area:
                    for py, px in pts:
                        out[py, px, 3] = 0
    return out


def pad_transparent_rgb(rgba: np.ndarray, iters: int = 8) -> np.ndarray:
    """Extend nearest opaque RGB into transparent pixels so WebGL2 mipmaps never bleed dark borders."""
    out = rgba.copy()
    a = out[:, :, 3]
    valid = a > 12
    if not valid.any() or valid.all():
        return out
    rgb = out[:, :, :3].astype(np.float32)
    h, w = a.shape
    for _ in range(iters):
        if valid.all():
            break
        pv = np.pad(valid, 1, mode="constant", constant_values=False)
        pr = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
        acc = np.zeros_like(rgb)
        cnt = np.zeros((h, w), dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                nv = pv[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
                acc += pr[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * nv[:, :, None]
                cnt += nv.astype(np.float32)
        fill = (~valid) & (cnt > 0.5)
        if not fill.any():
            break
        rgb = np.where(fill[:, :, None], acc / np.maximum(cnt[:, :, None], 1.0), rgb)
        valid = valid | fill
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return out


def remove_checkerboard_orange_hair(im: Image.Image) -> Image.Image:
    """Spotless checkerboard matting for vivid sunset-orange hair (bangs, back_hair, side_hair)."""
    rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
    if (rgba[:, :, 3] < 20).mean() > 0.15:
        return Image.fromarray(rgba, "RGBA")
    arr = rgba.astype(np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    rb = r - b
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    is_bg = (sat <= 24.0) & (rb <= 24.0) & (lum >= 115.0)
    h, w = r.shape
    vis = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not vis[y, x]:
                vis[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not vis[y, x]:
                vis[y, x] = True; q.append((y, x))

    # Seed interior neutral checkerboard pockets inside hair loops!
    pure_ck = (sat <= 15.0) & (lum >= 122.0)
    ys, xs = np.where(pure_ck & (~vis))
    for y, x in zip(ys, xs):
        vis[y, x] = True; q.append((int(y), int(x)))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not vis[ny, nx] and is_bg[ny, nx]:
                vis[ny, nx] = True
                q.append((ny, nx))

    alpha = np.where(vis, 0.0, 255.0)
    near2 = dilate_mask(vis, 2) & (~vis)
    edge = near2 & (rb < 60.0) & (lum > 118.0)
    alpha = np.where(edge, np.minimum(alpha, np.clip((rb - 18.0) / 40.0, 0.0, 1.0) * 255.0), alpha)
    alpha = np.where(near2 & (sat <= 20.0) & (lum > 125.0), 0.0, alpha)

    # Warm semi-transparent outer edge RGB so neutral grey checkerboard never muddies hair tips
    r_c, g_c, b_c = r.copy(), g.copy(), b.copy()
    is_semi = edge & (alpha > 10.0) & (alpha < 240.0)
    r_c = np.where(is_semi, np.clip(r * 1.05 + 6.0, 0, 255), r_c)
    b_c = np.where(is_semi, np.clip(b * 0.78, 0, 255), b_c)

    out = np.zeros_like(rgba)
    out[:, :, 0] = np.clip(r_c, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip(g_c, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip(b_c, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.where(alpha < 14.0, 0, np.clip(alpha, 0, 255)).astype(np.uint8)
    out = drop_small_components(out, min_area=260, alpha_thresh=18)
    return Image.fromarray(out, "RGBA")


def remove_checkerboard_bodice(im: Image.Image) -> Image.Image:
    """Contour-locked BFS checkerboard removal for anime cream/black bodice with dark ink outline."""
    rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
    if (rgba[:, :, 3] < 20).mean() > 0.15:
        return Image.fromarray(rgba, "RGBA")
    arr = rgba.astype(np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    is_bg = (sat <= 16.0) & (lum >= 115.0)
    h, w = r.shape
    vis = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not vis[y, x]:
                vis[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not vis[y, x]:
                vis[y, x] = True; q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not vis[ny, nx] and is_bg[ny, nx]:
                vis[ny, nx] = True
                q.append((ny, nx))

    alpha = np.where(vis, 0.0, 255.0)
    near1 = dilate_mask(vis, 1) & (~vis)
    fringe = near1 & (sat <= 22.0) & (lum >= 120.0)
    alpha = np.where(fringe, np.clip((185.0 - lum) / 65.0, 0.0, 1.0) * 255.0, alpha)
    rgba[:, :, 3] = np.where(alpha < 14.0, 0, np.clip(alpha, 0, 255)).astype(np.uint8)
    rgba = drop_small_components(rgba, min_area=600, alpha_thresh=20)
    return Image.fromarray(rgba, "RGBA")


def remove_white_bg_bfs(im: Image.Image, thresh: int = 246) -> Image.Image:
    """Clean white background removal for lossless repo A01 boots extraction."""
    rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
    r, g, b = rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2]
    is_bg = (r >= thresh) & (g >= thresh) & (b >= thresh)
    h, w = r.shape
    vis = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not vis[y, x]:
                vis[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not vis[y, x]:
                vis[y, x] = True; q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not vis[ny, nx] and is_bg[ny, nx]:
                vis[ny, nx] = True
                q.append((ny, nx))
    alpha = np.where(vis, 0.0, 255.0)
    near1 = dilate_mask(vis, 1) & (~vis)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    alpha = np.where(near1 & (lum > 225.0), np.clip((250.0 - lum) / 25.0, 0.0, 1.0) * 255.0, alpha)
    rgba[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def tight_crop_pil(im: Image.Image, alpha_thresh: int = 12) -> Image.Image:
    arr = np.array(im, dtype=np.uint8)
    ys, xs = np.where(arr[:, :, 3] > alpha_thresh)
    if len(xs) == 0:
        return Image.new("RGBA", (2, 2), (0, 0, 0, 0))
    return im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def find_bbox(arr: np.ndarray, alpha_thresh: int = 10):
    ys, xs = np.where(arr[:, :, 3] > alpha_thresh)
    if len(xs) == 0:
        return {"x": 0, "y": 0, "w": 1, "h": 1}
    return {"x": int(xs.min()), "y": int(ys.min()), "w": int(xs.max() - xs.min() + 1), "h": int(ys.max() - ys.min() + 1)}


def place_in_box(im: Image.Image, x0: int, y0: int, x1: int, y1: int, preserve_aspect: bool = True, anchor: str = "center", alpha_thresh: int = 12) -> np.ndarray:
    sub = tight_crop_pil(im, alpha_thresh)
    tw, th = max(1, x1 - x0), max(1, y1 - y0)
    sw, sh = sub.size
    if preserve_aspect:
        scale = min(tw / max(1, sw), th / max(1, sh))
        nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    else:
        nw, nh = tw, th
    resized = sub.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if anchor == "top":
        px = x0 + (tw - nw) // 2
        py = y0
    elif anchor == "bottom":
        px = x0 + (tw - nw) // 2
        py = y1 - nh
    else:
        px = x0 + (tw - nw) // 2
        py = y0 + (th - nh) // 2
    canvas.alpha_composite(resized, (px, py))
    return np.array(canvas, dtype=np.uint8)


def place_in_hd_roi(im: Image.Image, rx0: float, ry0: float, rx1: float, ry1: float, preserve_aspect: bool = True, anchor: str = "center", alpha_thresh: int = 12) -> np.ndarray:
    sub = tight_crop_pil(im, alpha_thresh)
    hx0 = int(round((rx0 - ROI_X0) * HD_S))
    hy0 = int(round((ry0 - ROI_Y0) * HD_S))
    hx1 = int(round((rx1 - ROI_X0) * HD_S))
    hy1 = int(round((ry1 - ROI_Y0) * HD_S))
    tw, th = max(1, hx1 - hx0), max(1, hy1 - hy0)
    sw, sh = sub.size
    if preserve_aspect:
        scale = min(tw / max(1, sw), th / max(1, sh))
        nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    else:
        nw, nh = tw, th
    resized = sub.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    if anchor == "top":
        px = hx0 + (tw - nw) // 2
        py = hy0
    elif anchor == "bottom":
        px = hx0 + (tw - nw) // 2
        py = hy1 - nh
    else:
        px = hx0 + (tw - nw) // 2
        py = hy0 + (th - nh) // 2
    canvas.alpha_composite(resized, (px, py))
    return np.array(canvas, dtype=np.uint8)


def crop_and_save(arr: np.ndarray, name: str, pad: int = 8):
    raw = find_bbox(arr, 10)
    x0 = max(0, raw["x"] - pad)
    y0 = max(0, raw["y"] - pad)
    x1 = min(W - 1, raw["x"] + raw["w"] - 1 + pad)
    y1 = min(H - 1, raw["y"] + raw["h"] - 1 + pad)
    w = x1 - x0 + 1
    h = y1 - y0 + 1
    patch = pad_transparent_rgb(arr[y0:y1 + 1, x0:x1 + 1], iters=6)
    Image.fromarray(patch, "RGBA").save(OUT_PARTS_DIR / f"{name}.png")
    return {"src": f"./model/parts/{name}.png?v={CACHE_VER}", "bounds": {"x": x0, "y": y0, "w": w, "h": h}, "rawBox": raw}


def crop_and_save_hd(arr_hd: np.ndarray, name: str, pad_rig: float = 4.0):
    raw = find_bbox(arr_hd, 10)
    pad = int(round(pad_rig * HD_S))
    x0 = max(0, raw["x"] - pad)
    y0 = max(0, raw["y"] - pad)
    x1 = min(ROI_W - 1, raw["x"] + raw["w"] - 1 + pad)
    y1 = min(ROI_H - 1, raw["y"] + raw["h"] - 1 + pad)
    w = x1 - x0 + 1
    h = y1 - y0 + 1
    patch = pad_transparent_rgb(arr_hd[y0:y1 + 1, x0:x1 + 1], iters=8)
    Image.fromarray(patch, "RGBA").save(OUT_PARTS_DIR / f"{name}.png")
    rig_bounds = {
        "x": round(ROI_X0 + x0 / HD_S, 3),
        "y": round(ROI_Y0 + y0 / HD_S, 3),
        "w": round(w / HD_S, 3),
        "h": round(h / HD_S, 3),
    }
    rig_raw = {
        "x": ROI_X0 + raw["x"] / HD_S,
        "y": ROI_Y0 + raw["y"] / HD_S,
        "w": raw["w"] / HD_S,
        "h": raw["h"] / HD_S,
    }
    return {"src": f"./model/parts/{name}.png?v={CACHE_VER}", "bounds": rig_bounds, "rawBox": rig_raw}


def alpha_composite(dst: np.ndarray, src: np.ndarray, dx: int, dy: int, opacity: float = 1.0):
    sh, sw = src.shape[:2]
    dh, dw = dst.shape[:2]
    x0, y0 = max(0, dx), max(0, dy)
    x1, y1 = min(dw, dx + sw), min(dh, dy + sh)
    if x1 <= x0 or y1 <= y0:
        return
    sx0, sy0 = x0 - dx, y0 - dy
    s = src[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)].astype(np.float32)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    sa = (s[:, :, 3:4] / 255.0) * opacity
    da = d[:, :, 3:4] / 255.0
    oa = sa + da * (1.0 - sa)
    safe = np.maximum(oa, 1e-5)
    rgb = (s[:, :, :3] * sa + d[:, :, :3] * da * (1.0 - sa)) / safe
    dst[y0:y1, x0:x1, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    dst[y0:y1, x0:x1, 3:4] = np.clip(oa * 255.0, 0, 255).astype(np.uint8)


def interp_curve(knots: list[tuple[float, float]], xs: np.ndarray, smooth_r: int = 10) -> np.ndarray:
    kx = np.array([k[0] for k in knots], dtype=np.float32)
    ky = np.array([k[1] for k in knots], dtype=np.float32)
    raw = np.interp(xs, kx, ky)
    if smooth_r <= 1:
        return raw
    t = np.arange(-smooth_r, smooth_r + 1, dtype=np.float32)
    ker = np.exp(-0.5 * (t / (smooth_r * 0.45)) ** 2)
    ker /= ker.sum()
    return np.convolve(np.pad(raw, smooth_r, mode="edge"), ker, mode="valid").astype(np.float32)


def inpaint_window_smooth(rgb: np.ndarray, mask: np.ndarray, x0: int, y0: int, x1: int, y1: int):
    h, w = rgb.shape[:2]
    x0, y0 = max(2, x0), max(2, y0)
    x1, y1 = min(w - 2, x1), min(h - 2, y1)
    ring = dilate_mask(mask, 5) & (~dilate_mask(mask, 1))
    ry, rx = np.where(ring[y0:y1, x0:x1])
    if len(rx) < 4:
        return
    ry = ry + y0
    rx = rx + x0
    ring_cols = rgb[ry, rx].astype(np.float32)
    my, mx = np.where(mask[y0:y1, x0:x1])
    for ly, lx in zip(my + y0, mx + x0):
        d2 = (rx - lx).astype(np.float32) ** 2 + (ry - ly).astype(np.float32) ** 2 + 1.5
        wt = 1.0 / (d2 * np.sqrt(d2))
        wt /= wt.sum()
        rgb[ly, lx] = np.clip((ring_cols * wt[:, None]).sum(axis=0), 0, 255)


def split_bodice_front_and_back_v9(bodice_clean: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    """
    True 3D Live2D capelet split for V9 Claude-chan bodice!
    Separates shaded inner capelet back-lining flaps (behind arms!) from front gold-trimmed capelet,
    ruffled high collar, jabot, blouse & black corset (in front of arms!).
    Measured directly on bodice_clean_grid.jpg (tight-cropped)!
    """
    sub = tight_crop_pil(bodice_clean, 20)
    # Place bodice centered at FCX=512, collar top y=222 -> corset bottom y=542 (height=320px, preserving aspect!)
    # Check aspect ratio of sub: ~1035 x 915 -> width at h=320 is ~362px -> Wait: in A01_grid_upper,
    # capelet shoulder outer span is x=305..705 (~400px!), collar top y=224, corset bottom y=545 (h=321px)!
    # Let's check exact sub aspect ratio: sub is ~1035 x 918 => w/h = 1.127; at w=396, h=351 -> y=220..571!
    tw = 376  # Matches canonical A01 slender aristocratic capelet & corset waist proportions!
    th = int(round(sub.height * tw / max(1, sub.width)))
    sub_r = sub.resize((tw, th), Image.Resampling.LANCZOS)
    arr = np.array(sub_r, dtype=np.uint8)
    print(f"Bodice placed size: {tw}x{th} (from tight {sub.size})")

    yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
    u = xx / max(1.0, tw - 1.0)
    v = yy / max(1.0, th - 1.0)

    # Normalized coordinates measured cleanly on bodice_clean_grid.jpg (tight crop spans x=25..1036, y=165..1084 of 1086x1448):
    # In normalized (u, v) of tight crop:
    # Left front gold hem: u=0.00->0.30, v=0.555 -> 0.455
    # Right front gold hem: u=0.70->1.00, v=0.455 -> 0.555
    # Left torso blouse curve: v=0.455..0.72, u=0.30 -> 0.265 -> 0.315
    # Right torso blouse curve: v=0.455..0.72, u=0.70 -> 0.735 -> 0.685
    xs_u = np.linspace(0.0, 1.0, tw, dtype=np.float32)
    ys_v = np.linspace(0.0, 1.0, th, dtype=np.float32)

    hem_L_v = interp_curve([(0.00, 0.558), (0.08, 0.548), (0.16, 0.525), (0.24, 0.492), (0.30, 0.458)], xs_u, smooth_r=5)[None, :]
    hem_R_v = interp_curve([(0.70, 0.458), (0.76, 0.492), (0.84, 0.525), (0.92, 0.548), (1.00, 0.558)], xs_u, smooth_r=5)[None, :]

    torso_L_u = interp_curve([(0.45, 0.305), (0.52, 0.278), (0.58, 0.268), (0.64, 0.288), (0.70, 0.320), (0.76, 0.330)], ys_v, smooth_r=5)[:, None]
    torso_R_u = interp_curve([(0.45, 0.695), (0.52, 0.722), (0.58, 0.732), (0.64, 0.712), (0.70, 0.680), (0.76, 0.670)], ys_v, smooth_r=5)[:, None]

    # Soft 2px masks for the shaded back-lining flaps hanging behind the front capelet hem
    flap_L = (
        np.clip((v - (hem_L_v - 0.002)) / 0.008, 0.0, 1.0)
        * np.clip(((torso_L_u + 0.003) - u) / 0.008, 0.0, 1.0)
        * np.clip((0.76 - v) / 0.02, 0.0, 1.0)
    )
    flap_R = (
        np.clip((v - (hem_R_v - 0.002)) / 0.008, 0.0, 1.0)
        * np.clip((u - (torso_R_u - 0.003)) / 0.008, 0.0, 1.0)
        * np.clip((0.76 - v) / 0.02, 0.0, 1.0)
    )
    is_back = np.clip(np.maximum(flap_L, flap_R), 0.0, 1.0)

    # Give capelet_back a subtle 5px upward overlap tucked BEHIND front hem so zero seam opens on breathing!
    back_L = (
        np.clip((v - (hem_L_v - 0.018)) / 0.010, 0.0, 1.0)
        * np.clip(((torso_L_u + 0.014) - u) / 0.010, 0.0, 1.0)
        * np.clip((0.76 - v) / 0.02, 0.0, 1.0)
    )
    back_R = (
        np.clip((v - (hem_R_v - 0.018)) / 0.010, 0.0, 1.0)
        * np.clip((u - (torso_R_u - 0.014)) / 0.010, 0.0, 1.0)
        * np.clip((0.76 - v) / 0.02, 0.0, 1.0)
    )
    back_mask = np.clip(np.maximum(back_L, back_R), 0.0, 1.0)

    front_arr = arr.copy()
    front_arr[:, :, 3] = np.clip(arr[:, :, 3].astype(np.float32) * (1.0 - is_back), 0, 255).astype(np.uint8)

    back_arr = arr.copy()
    back_arr[:, :, :3] = np.clip(arr[:, :, :3].astype(np.float32) * np.array([0.88, 0.85, 0.83]), 0, 255).astype(np.uint8)
    back_arr[:, :, 3] = np.clip(arr[:, :, 3].astype(np.float32) * back_mask, 0, 255).astype(np.uint8)

    px = int(round(FCX)) - tw // 2
    py = 219  # Ruffled stand-up collar cradles slender neck cleanly right beneath chin (y=220)!
    front_full = np.zeros((H, W, 4), dtype=np.uint8)
    back_full = np.zeros((H, W, 4), dtype=np.uint8)
    alpha_composite(front_full, front_arr, px, py, 1.0)
    alpha_composite(back_full, back_arr, px, py, 1.0)
    return front_full, back_full


def build_body_inner_v9(a01_rgba: np.ndarray, skin_rgb: np.ndarray) -> np.ndarray:
    """Build smooth porcelain neck + inner corset waist core + lossless A01 lace-up boots."""
    out = np.zeros((H, W, 4), dtype=np.uint8)
    fcx = int(round(FCX))
    line_col = np.array([138.0, 96.0, 88.0], dtype=np.float32)

    # Slender curved porcelain neck cylinder with soft warm chin ambient shadow matching B02!
    for y in range(194, 270):
        top_scale = math.sqrt(max(0.0, 1.0 - ((210 - y) / 16.0) ** 2)) if y < 210 else 1.0
        half_w = (17.2 + 3.4 * max(0.0, (y - 230) / 40.0)) * top_scale
        if half_w < 2.0:
            continue
        v_sh = 1.0 - 0.14 * max(0.0, min(1.0, (238.0 - y) / 26.0))
        for x in range(int(fcx - half_w - 3), int(fcx + half_w + 4)):
            dx = abs(x - fcx)
            if dx > half_w + 1.5:
                continue
            a = min(1.0, max(0.0, (half_w + 1.1 - dx) / 1.8))
            edge_dist = half_w - dx
            if y >= 216 and 0.0 <= edge_dist <= 1.25:
                rgb = line_col
            else:
                cyl = 1.0 - 0.07 * ((dx / max(1.0, half_w)) ** 2)
                rgb = skin_rgb * cyl * np.array([v_sh, v_sh * 0.94, v_sh * 0.93], dtype=np.float32)
            out[y, x, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
            out[y, x, 3] = int(round(a * 255.0))

    # Inner dark waist bridge (y=485..565) so zero gap ever opens between corset & pleated skirt during deep sway!
    for y in range(485, 565):
        hw = 54.0 + (y - 485) * 0.25
        for x in range(int(fcx - hw), int(fcx + hw)):
            out[y, x] = [34, 28, 26, 255]

    # Lossless cream lace-up boots extracted cleanly from A01_三视图_正面.png (re-centered cleanly to FCX=512)!
    boots_raw = a01_rgba[1345:1525, 420:595].copy()
    # Center boots horizontally at FCX=512
    b_ys, b_xs = np.where(boots_raw[:, :, 3] > 30)
    if len(b_xs) > 0:
        bx_mid = 0.5 * (b_xs.min() + b_xs.max())
        dst_x0 = int(round(FCX - bx_mid))
        alpha_composite(out, boots_raw, dst_x0, 1345, 1.0)
        # Smoothly extend upper boot shaft 30px upward behind ruffled petticoat hem so skirt sway never exposes empty air!
        ref_row = out[1362, :, :].copy()
        for y in range(1328, 1362):
            f_top = min(1.0, (y - 1328) / 12.0)
            sh = 0.80 + 0.20 * ((y - 1328) / 34.0)
            m = ref_row[:, 3] > 20
            out[y, m, :3] = np.clip(ref_row[m, :3].astype(np.float32) * sh, 0, 255).astype(np.uint8)
            out[y, m, 3] = np.maximum(out[y, m, 3], np.clip(ref_row[m, 3] * f_top, 0, 255).astype(np.uint8))

    return out


def build_arms_under_capelet_v9(arms_rgba: Image.Image, bodice_front: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Split native transparent v93_body_arms.png into symmetrical arm_R & arm_L seamlessly tucked under bodice_front!
    V9.4 FIX: NEVER clip rows at/below the capelet hem tip (which previously sliced an 8px horizontal gap across both sleeves!).
    Only trim pixels poking OUTSIDE the monotonic upper capelet shoulder slope above y_cape_tip, keeping ≥24px full overlap behind bodice_overlay!
    """
    sub = tight_crop_pil(arms_rgba, 15)
    sw, sh = sub.size
    arm_r_pil = sub.crop((0, 0, sw // 2, sh))
    arm_l_pil = sub.crop((sw // 2, 0, sw, sh))

    # Canonical A01 graceful slender outward A-pose arms cleanly outside skirt & bows (y=312..778)!
    arm_R = place_in_box(arm_r_pil, 248, 312, 430, 778, preserve_aspect=True, anchor="bottom")
    arm_L = place_in_box(arm_l_pil, 594, 312, 776, 778, preserve_aspect=True, anchor="bottom")

    front_solid = bodice_front[:, :, 3] > 120

    # Find exact row where capelet reaches its widest outer hem tips (monotonically sloping down from collar to outer tip)
    min_l_x, y_tip_R = W, 390
    max_r_x, y_tip_L = 0, 390
    for y in range(270, 420):
        b_xs = np.where(front_solid[y, :])[0]
        if len(b_xs) < 10:
            continue
        cl, cr = int(b_xs.min()), int(b_xs.max())
        if cl < min_l_x:
            min_l_x, y_tip_R = cl, y
        if cr > max_r_x:
            max_r_x, y_tip_L = cr, y
    print(f"Capelet outer hem tips: R=(x={min_l_x}, y={y_tip_R}), L=(x={max_r_x}, y={y_tip_L})")

    # Trim ONLY stray pixels strictly above the outer capelet shoulder slope (y < y_tip - 2)
    for arm_arr, side, y_tip in [(arm_R, "R", y_tip_R), (arm_L, "L", y_tip_L)]:
        for y in range(260, y_tip - 2):
            b_xs = np.where(front_solid[y, :])[0]
            if len(b_xs) < 10:
                continue
            cape_l, cape_r = int(b_xs.min()), int(b_xs.max())
            if side == "R":
                arm_arr[y, :min(W, cape_l + 2), 3] = 0
            else:
                arm_arr[y, max(0, cape_r - 2):, 3] = 0

        # Cast a soft 14px natural shadow strictly below the actual capelet wing hem onto emerging lantern sleeves
        x_rng = range(max(240, min_l_x - 6), 426) if side == "R" else range(598, min(784, max_r_x + 6))
        for x in x_rng:
            ys_f = np.where(front_solid[:424, x])[0]
            if len(ys_f) == 0:
                continue
            y_hem = int(ys_f.max())
            if y_hem < 365:
                continue
            for dy in range(0, 15):
                yy_s = y_hem + dy
                if 0 <= yy_s < H and arm_arr[yy_s, x, 3] > 20:
                    f_sh = 0.87 + 0.13 * (dy / 14.0)
                    arm_arr[yy_s, x, :3] = np.clip(arm_arr[yy_s, x, :3].astype(np.float32) * f_sh, 0, 255).astype(np.uint8)
    return arm_R, arm_L


def split_native_v9_eye_7layer(feat_full: np.ndarray, side: str, dst_cx_rig: float, dst_cy_rig: float):
    """
    SURGICAL NATIVE-RES (460x240 -> 4x HD) 7-LAYER LIVE2D EYE SPLITTER FOR V9 CLAUDE-CHAN (`v9_head_features_open.png`)!
    100% preserves her signature authentic droopy amber-gold aristocratic gaze (`琥珀金垂眼`, ZERO artificial rotation!):
      - Strips faint skin-shadow halo around upper crease & lower lashes!
      - Cleanly separates sclera, faceted amber iris (catchlights healed!), main/sub highlights, upper winged crimson-black lashes, lower lashes, and crease!
    Measured directly on `features_open_grid.jpg` (1254x1254)!
    """
    if side == "R":
        sub = feat_full[475:715, 60:520].copy()
        crease_knots = [(90, 68), (155, 50), (235, 38), (315, 38), (385, 50), (430, 70)]
        # Balanced iris-to-sclera outer corner at x_local=152 matching B02's serene almond-droop eyes!
        top_knots = [(152, 118), (185, 97), (225, 85), (272, 82), (318, 85), (360, 98), (394, 118)]
        bot_knots = [(152, 118), (168, 154), (200, 180), (244, 195), (294, 198), (346, 189), (378, 165), (394, 118)]
        x_open_min, x_open_max = 152.0, 394.0
        icx, icy, iris_rx, iris_ry = 294.0, 128.0, 90.0, 76.0
        hl1 = (302.0, 102.0, 16.0, 16.0)
        hl2 = (302.0, 184.0, 26.0, 14.0)
        outer_split_x, outer_split_y = 156.0, 124.0
    else:
        sub = feat_full[475:715, 734:1194].copy()
        crease_knots = [(30, 70), (75, 50), (145, 38), (225, 38), (305, 50), (370, 68)]
        top_knots = [(66, 118), (100, 98), (142, 85), (188, 82), (235, 85), (275, 97), (308, 118)]
        bot_knots = [(66, 118), (82, 165), (114, 189), (166, 198), (216, 195), (260, 180), (292, 154), (308, 118)]
        x_open_min, x_open_max = 66.0, 308.0
        icx, icy, iris_rx, iris_ry = 166.0, 128.0, 90.0, 76.0
        hl1 = (158.0, 102.0, 16.0, 16.0)
        hl2 = (158.0, 184.0, 26.0, 14.0)
        outer_split_x, outer_split_y = 304.0, 124.0

    sh, sw = sub.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xs_row = np.arange(sw, dtype=np.float32)
    y_crease = interp_curve(crease_knots, xs_row, smooth_r=10)[None, :]
    y_top = interp_curve(top_knots, xs_row, smooth_r=10)[None, :]
    y_bot = interp_curve(bot_knots, xs_row, smooth_r=10)[None, :]

    sub_f = sub.astype(np.float32)
    r, g, b, a = sub_f[:, :, 0], sub_f[:, :, 1], sub_f[:, :, 2], sub_f[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)

    # 1) CREASE — Keep ONLY the crisp slender dark-brown double-eyelid crease line (strip hazy pale skin shadow halo!)
    crease_band = np.clip((y_crease - yy + 4.0) / 5.0, 0.0, 1.0) * np.clip((yy - (y_crease - 28.0)) / 8.0, 0.0, 1.0)
    # Only dark crease ink (lum < 175) survives; pale porcelain eyeshadow haze (lum > 185) fades completely to 0!
    crease_ink = np.clip((192.0 - lum) / 72.0, 0.0, 1.0)
    crease_nat = np.zeros_like(sub)
    crease_nat[:, :, 0] = np.clip(r * 0.85, 0, 255).astype(np.uint8)
    crease_nat[:, :, 1] = np.clip(g * 0.78, 0, 255).astype(np.uint8)
    crease_nat[:, :, 2] = np.clip(b * 0.76, 0, 255).astype(np.uint8)
    crease_nat[:, :, 3] = np.clip(a * crease_band * crease_ink, 0, 255).astype(np.uint8)

    # 2) SCLERA (Eye White + Stencil Mask) — tucked cleanly behind upper/lower lashes
    ax_c = 0.5 * (x_open_min + x_open_max)
    ax_r = 0.5 * (x_open_max - x_open_min)
    nx = (xx - ax_c) / ax_r
    y_top_s = y_top - 4.0
    y_bot_s = y_bot + 2.5
    a_top = np.clip((yy - (y_top_s - 2.0)) / 3.5, 0.0, 1.0)
    a_bot = np.clip(((y_bot_s + 2.0) - yy) / 3.5, 0.0, 1.0)
    a_x = np.clip((1.01 - np.abs(nx)) / 0.045, 0.0, 1.0)
    a_open = np.where((y_bot - y_top) > 1.5, a_top * a_bot * a_x, 0.0)

    t_v = np.clip((yy - y_top) / np.maximum(6.0, y_bot - y_top), 0.0, 1.0)
    upper_lid_sh = np.power(np.clip(1.0 - t_v / 0.42, 0.0, 1.0), 1.35)
    corner_sh = np.power(np.clip(np.abs(nx), 0.0, 1.0), 2.3) * 0.30
    sclera_nat = np.zeros_like(sub)
    sclera_nat[:, :, 0] = np.clip(253.0 - upper_lid_sh * 36.0 - corner_sh * 22.0, 0, 255).astype(np.uint8)
    sclera_nat[:, :, 1] = np.clip(248.0 - upper_lid_sh * 44.0 - corner_sh * 32.0, 0, 255).astype(np.uint8)
    sclera_nat[:, :, 2] = np.clip(246.0 - upper_lid_sh * 42.0 - corner_sh * 30.0, 0, 255).astype(np.uint8)
    sclera_nat[:, :, 3] = np.clip(a_open * 255.0, 0, 255).astype(np.uint8)

    # 3) IRIS + CATCHLIGHT SEPARATION (100% Native Hand-Painted Amber Jewel Iris!)
    d_iris = np.hypot((xx - icx) / iris_rx, (yy - icy) / iris_ry)
    iris_rgb = sub_f[:, :, :3].copy()

    hl_main_nat = np.zeros_like(sub)
    hl_sub_nat = np.zeros_like(sub)

    d_hl1 = np.hypot((xx - hl1[0]) / hl1[2], (yy - hl1[1]) / hl1[3])
    is_hl1 = (d_hl1 < 1.0) & (lum > 165.0) & (sat < 85.0) & (yy > y_top - 2.0)
    hl1_a = np.clip((lum - 140.0) / 95.0, 0.0, 1.0) * np.clip((1.0 - d_hl1) / 0.28, 0.0, 1.0) * np.where(sat < 95.0, 1.0, 0.0)
    hl_main_nat[:, :, 0] = 255
    hl_main_nat[:, :, 1] = 253
    hl_main_nat[:, :, 2] = 248
    hl_main_nat[:, :, 3] = np.clip(hl1_a * 242.0, 0, 255).astype(np.uint8)

    # Lower honey-gold crescent luminescence
    d_sub_ring = np.exp(-((d_iris - 0.72) / 0.16) ** 2)
    y_sub_w = np.clip((yy - (icy + 22.0)) / 32.0, 0.0, 1.0) * np.clip(((icy + iris_ry - 4.0) - yy) / 14.0, 0.0, 1.0)
    hl_sub_nat[:, :, 0] = 255
    hl_sub_nat[:, :, 1] = 238
    hl_sub_nat[:, :, 2] = 174
    hl_sub_nat[:, :, 3] = np.clip(d_sub_ring * y_sub_w * 0.30 * 255.0, 0, 255).astype(np.uint8)

    # Heal main catchlight out of iris_rgb cleanly so EyeJelly specular parallax moves cleanly over real iris!
    heal_mask = dilate_mask(is_hl1, 2)
    inpaint_window_smooth(iris_rgb, heal_mask, int(hl1[0] - 26), int(hl1[1] - 26), int(hl1[0] + 26), int(hl1[1] + 26))

    # Extend upper hidden iris dome cleanly for look-down / wide-open!
    col_top_raw = np.zeros((sw, 3), dtype=np.float32)
    for x in range(sw):
        yt = float(y_top[0, x])
        sy0 = max(0, min(sh - 1, int(round(yt + 8))))
        sy1 = max(sy0 + 1, min(sh, int(round(yt + 18))))
        tc = np.median(iris_rgb[sy0:sy1, x], axis=0)
        if 0.299 * tc[0] + 0.587 * tc[1] + 0.114 * tc[2] > 125.0:
            tc = np.array([72.0, 38.0, 26.0], dtype=np.float32)
        col_top_raw[x] = tc
    k_t = np.arange(-12, 13, dtype=np.float32)
    ker_x = np.exp(-0.5 * (k_t / 5.5) ** 2); ker_x /= ker_x.sum()
    col_top_smooth = np.stack([np.convolve(np.pad(col_top_raw[:, c], 12, mode="edge"), ker_x, mode="valid") for c in range(3)], axis=-1)

    iris_nat = np.zeros_like(sub)
    for x in range(max(0, int(icx - iris_rx - 2)), min(sw, int(icx + iris_rx + 3))):
        yt = float(y_top[0, x])
        yb = float(y_bot[0, x])
        top_col = col_top_smooth[x]
        by_ref = max(0, min(sh - 1, int(round(yb - 5))))
        bot_col = iris_rgb[by_ref, x].copy()
        for y in range(max(0, int(icy - iris_ry - 2)), min(sh, int(icy + iris_ry + 3))):
            d = float(d_iris[y, x])
            if d > 1.0:
                continue
            rad_a = 1.0 if d < 0.93 else max(0.0, (1.0 - d) / 0.07)
            if y < yt + 14.0:
                # Smooth 16px feather blend between real iris & hidden upper dome -> ZERO horizontal seam line!
                dome_blend = min(1.0, max(0.0, (yt + 14.0 - y) / 16.0))
                t_up = min(1.0, max(0.0, (yt + 8.0 - y) / 28.0))
                limbal = min(1.0, max(0.0, (d - 0.84) / 0.14))
                dome_dark = np.array([48.0, 24.0, 16.0], dtype=np.float32)
                limb_col = np.array([30.0, 14.0, 10.0], dtype=np.float32)
                c_dome = top_col * (1.0 - 0.45 * t_up) + dome_dark * (0.45 * t_up)
                c_dome = c_dome * (1.0 - limbal * 0.72) + limb_col * (limbal * 0.72)
                c_real = iris_rgb[y, x].copy()
                c = c_real * (1.0 - dome_blend) + c_dome * dome_blend
                iris_nat[y, x, :3] = np.clip(c, 0, 255).astype(np.uint8)
                iris_nat[y, x, 3] = int(round(rad_a * 255))
            elif y > yb - 3.0:
                limbal = min(1.0, max(0.0, (d - 0.86) / 0.12))
                c = bot_col * (1.0 - limbal * 0.65) + np.array([62.0, 30.0, 20.0]) * (limbal * 0.65)
                iris_nat[y, x, :3] = np.clip(c, 0, 255).astype(np.uint8)
                iris_nat[y, x, 3] = int(round(rad_a * 255))
            else:
                c = iris_rgb[y, x].copy()
                clum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
                csat = float(max(c[0], c[1], c[2]) - min(c[0], c[1], c[2]))
                if d > 0.88 and clum > 142.0 and csat < 48.0:
                    rad_a *= max(0.0, (190.0 - clum) / 48.0)
                    c = np.array([46.0, 22.0, 15.0], dtype=np.float32)
                iris_nat[y, x, :3] = np.clip(c, 0, 255).astype(np.uint8)
                iris_nat[y, x, 3] = int(round(rad_a * 255))

    # Crisp micro-clarity boost on amber iris
    iris_pil = Image.fromarray(iris_nat, "RGBA")
    iris_rgb_sharp = iris_pil.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.3, percent=45, threshold=3))
    iris_nat[:, :, :3] = np.array(iris_rgb_sharp, dtype=np.uint8)

    # 4) LASHES UPPER — Pure bold espresso-black + crimson-brown winged upper lashes (ZERO skin haze, ZERO sclera/iris!)
    in_open_x = (xx >= x_open_min - 1.0) & (xx <= x_open_max + 1.0)
    below_crease = np.clip((yy - (y_crease + 1.0)) / 5.0, 0.0, 1.0)
    if side == "R":
        is_outer_zone = xx < outer_split_x
        is_inner_zone = xx > x_open_max - 2.0
    else:
        is_outer_zone = xx > outer_split_x
        is_inner_zone = xx < x_open_min + 2.0

    up_cut_open = np.clip(((y_top + 3.0) - yy) / 4.0, 0.0, 1.0)
    up_cut_outer = np.clip(((outer_split_y + 10.0) - yy) / 14.0, 0.0, 1.0)
    up_cut_inner = np.clip(((y_top + 10.0) - yy) / 8.0, 0.0, 1.0)
    up_zone = np.where(is_outer_zone, up_cut_outer, np.where(is_inner_zone, up_cut_inner, up_cut_open))

    # Strip pale porcelain eyeshadow haze (lum > 165 & low-sat) cleanly from above upper lash!
    pale_skin_fade = np.where(lum > 145.0, np.clip((182.0 - lum) / 37.0, 0.0, 1.0), 1.0)
    reject_sclera = (lum > 142.0) & (sat < 55.0) & (yy > y_top - 6.0)
    reject_amber = ((r - b) > 58.0) & (g > 95.0) & (yy > y_top - 3.0)
    up_alpha = a * below_crease * up_zone * pale_skin_fade * np.where(reject_sclera | reject_amber, 0.0, 1.0)
    lash_up_nat = np.zeros_like(sub)
    lash_up_nat[:, :, :3] = sub[:, :, :3]
    lash_up_nat[:, :, 3] = np.clip(up_alpha, 0, 255).astype(np.uint8)

    # 5) LASHES LOWER — Pure delicate reddish-brown lower lash line & tiny lashes (ZERO skin haze / sclera / iris!)
    lo_cut_open = np.clip((yy - (y_bot - 0.5)) / 3.5, 0.0, 1.0)
    lo_cut_outer = np.clip((yy - (outer_split_y - 2.0)) / 14.0, 0.0, 1.0)
    lo_zone = np.where(is_outer_zone, lo_cut_outer, np.where(in_open_x, lo_cut_open, 0.0))
    lo_skin_fade = np.where(lum > 155.0, np.clip((195.0 - lum) / 40.0, 0.0, 1.0), 1.0)
    reject_lo_iris = ((r - b) > 48.0) & (r > 155.0) & (g > 98.0) & (yy < y_bot + 6.0)
    reject_lo_sclera = (lum > 152.0) & (sat < 54.0) & (yy < y_bot + 6.0)
    lo_alpha = a * lo_zone * lo_skin_fade * np.where(reject_lo_iris | reject_lo_sclera, 0.0, 1.0)
    lash_lo_nat = np.zeros_like(sub)
    lash_lo_nat[:, :, :3] = sub[:, :, :3]
    lash_lo_nat[:, :, 3] = np.clip(lo_alpha, 0, 255).astype(np.uint8)

    # 6) V9.5 WATERY LOWER-LID TEAR FILM (`eye_moist`) — translucent crystal/champagne meniscus along lower eyelid rim (B08 委屈!)
    moist_nat = np.zeros_like(sub)
    # Meniscus hugs y_bot from inner to outer corner, pooling delicately on the outer-lower crescent
    side_pool = np.clip((0.55 - nx) / 1.15, 0.30, 1.0) if side == "R" else np.clip((nx + 0.55) / 1.15, 0.30, 1.0)
    band_h = 14.0 + 9.0 * side_pool
    y_meniscus_center = y_bot - band_h * 0.45
    m_v = np.exp(-((yy - y_meniscus_center) / (band_h * 0.44)) ** 2)
    m_x = np.clip((0.94 - np.abs(nx)) / 0.16, 0.0, 1.0)
    m_base = m_v * m_x * (0.62 + 0.36 * side_pool)
    # Crisp fine bright lower tear-line rim hugging y_bot - 4px (unmistakable watery glint at 100% AND 400%!)
    rim_v = np.exp(-((yy - (y_bot - 5.5)) / 3.2) ** 2) * m_x * (0.55 + 0.40 * side_pool)
    # Add 3 delicate pearlescent specular tear-beads along the lower tear meniscus (matching B08!)
    bead_nxs = (-0.54, -0.18, 0.24) if side == "R" else (0.54, 0.18, -0.24)
    bead_rxs = (17.0, 12.5, 9.5)
    bead_rys = (6.2, 4.8, 4.0)
    beads = np.zeros((sh, sw), dtype=np.float32)
    for bnx, brx, bry in zip(bead_nxs, bead_rxs, bead_rys):
        bx_c = ax_c + bnx * ax_r
        bx_i = max(0, min(sw - 1, int(round(bx_c))))
        by_c = float(y_bot[0, bx_i]) - 6.5
        bd = np.hypot((xx - bx_c) / brx, (yy - by_c) / bry)
        beads = np.maximum(beads, np.exp(-(bd * bd) * 1.9) * 0.98)
    m_tot = np.clip(np.maximum(np.maximum(m_base, rim_v), beads) * a_open, 0.0, 1.0)
    # Pearlescent pale champagne-white glint (pure luminous white on beads/rim, warm crystal mist on meniscus)
    bright_hi = np.clip(np.maximum(beads, rim_v), 0.0, 1.0)
    moist_nat[:, :, 0] = 255
    moist_nat[:, :, 1] = np.clip(244.0 + 11.0 * bright_hi, 0, 255).astype(np.uint8)
    moist_nat[:, :, 2] = np.clip(230.0 + 25.0 * bright_hi, 0, 255).astype(np.uint8)
    moist_nat[:, :, 3] = np.clip(m_tot * 248.0, 0, 255).astype(np.uint8)

    # Place all layers onto 4x HD Head ROI at EXACT canonical scale (1:1 aspect ratio, 0.0 deg rotation!)
    # Compact jewel-like eye width (46.5px including sweeping crimson wings) harmonizing inside the 112px oval face!
    rig_w = 46.5
    scale = (rig_w * HD_S) / sw  # strictly uniform scale_x == scale_y!
    nw = int(round(sw * scale))
    nh = int(round(sh * scale))

    eye_mid_y_nat = 136.0
    dst_x_hd = int(round((dst_cx_rig - ROI_X0) * HD_S - icx * scale))
    dst_y_hd = int(round((dst_cy_rig - ROI_Y0) * HD_S - eye_mid_y_nat * scale))

    # V9.4 CONSENSUS FIX: Recenter resting iris + highlights outward by ±2.0px rig (±8px HD)
    # so iris sits dead-center inside sclera (~2.8px symmetric margin on both inner & outer corners!)
    iris_recenter_rig = -2.0 if side == "R" else 2.0
    iris_recenter_hd = int(round(iris_recenter_rig * HD_S))

    def to_hd_roi(nat_arr: np.ndarray, dx_hd: int = 0) -> np.ndarray:
        pil = Image.fromarray(nat_arr, "RGBA").resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
        canvas.alpha_composite(pil, (dst_x_hd + dx_hd, dst_y_hd))
        return np.array(canvas, dtype=np.uint8)

    eye_cx_rig = ROI_X0 + (dst_x_hd + icx * scale) / HD_S + iris_recenter_rig
    eye_cy_rig = ROI_Y0 + (dst_y_hd + eye_mid_y_nat * scale) / HD_S

    return {
        "sclera": to_hd_roi(sclera_nat, 0),
        "iris": to_hd_roi(iris_nat, iris_recenter_hd),
        "hl_main": to_hd_roi(hl_main_nat, iris_recenter_hd),
        "hl_sub": to_hd_roi(hl_sub_nat, iris_recenter_hd),
        "moist": to_hd_roi(moist_nat, 0),
        "lash_up": to_hd_roi(lash_up_nat, 0),
        "lash_lo": to_hd_roi(lash_lo_nat, 0),
        "crease": to_hd_roi(crease_nat, 0),
        "center": [eye_cx_rig / W, eye_cy_rig / H],
        "cx": eye_cx_rig,
        "cy": eye_cy_rig,
    }


def draw_hd_starry_v9(eye_cx_rig: float, eye_cy_rig: float) -> np.ndarray:
    """Crisp 4K champagne-gold 4-point star glint for Starry / Wow expressions."""
    sz = 92
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    cx, cy = sz * 0.5, sz * 0.5
    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    star_d = np.power(dx / 26.0, 0.58) + np.power(dy / 28.0, 0.58)
    star_a = np.clip((1.0 - star_d) / 0.22, 0.0, 1.0)
    glow_a = np.exp(-((dx ** 2 + dy ** 2) / (2.0 * 13.0 ** 2))) * 0.45
    d_mini = np.hypot(xx - (cx + 14.0), yy - (cy - 13.0))
    mini_a = np.clip((4.8 - d_mini) / 2.0, 0.0, 1.0) * 0.90
    tot_a = np.clip(np.maximum(star_a, mini_a) + glow_a * (1.0 - star_a), 0.0, 1.0)
    core = np.clip(star_a * 1.15, 0.0, 1.0)
    arr = np.zeros((sz, sz, 4), dtype=np.uint8)
    arr[:, :, 0] = 255
    arr[:, :, 1] = np.clip(226.0 + 29.0 * core, 0, 255).astype(np.uint8)
    arr[:, :, 2] = np.clip(145.0 + 106.0 * core, 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.clip(tot_a * 245.0, 0, 255).astype(np.uint8)
    canvas = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    px = int(round((eye_cx_rig - ROI_X0) * HD_S - sz * 0.5))
    py = int(round((eye_cy_rig - ROI_Y0) * HD_S - sz * 0.5))
    canvas.alpha_composite(Image.fromarray(arr, "RGBA"), (px, py))
    return np.array(canvas, dtype=np.uint8)


def extract_clean_closed_mouth_hd(feat_full: np.ndarray) -> np.ndarray:
    """Extract clean hand-drawn serene closed lips from v9_head_features_open.png (stripping pale skin haze!)."""
    sub = feat_full[875:948, 540:714].copy().astype(np.float32)
    r, g, b, a = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2], sub[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    lip_keep = np.clip((218.0 - lum) / 48.0, 0.0, 1.0)
    yy, xx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]].astype(np.float32)
    gloss_zone = np.exp(-(((xx - 87.0) / 26.0) ** 2 + ((yy - 40.0) / 11.0) ** 2))
    keep = np.clip(np.maximum(lip_keep, gloss_zone * 0.65), 0.0, 1.0)
    out = sub.copy()
    out[:, :, 3] = np.clip(a * keep, 0, 255)
    lip_pil = Image.fromarray(out.astype(np.uint8), "RGBA")
    return place_in_hd_roi(lip_pil, FCX - 8.5, 191.0, FCX + 8.5, 198.0, preserve_aspect=True, anchor="center", alpha_thresh=16)


def extract_clean_nose_hd(feat_full: np.ndarray) -> np.ndarray:
    """Craft subtle crisp anime nose shadow dot matching B02_表情_平静.png (no bright white pill halo!)."""
    nose = np.zeros((ROI_H, ROI_W, 4), dtype=np.uint8)
    cx_hd = int(round((FCX - ROI_X0) * HD_S))
    cy_hd = int(round((174.5 - ROI_Y0) * HD_S))
    for y in range(cy_hd - 14, cy_hd + 18):
        for x in range(cx_hd - 8, cx_hd + 9):
            # Delicate vertical anime nose shadow stroke + tiny soft highlight to the left
            d_sh = math.hypot((x - (cx_hd + 0.5)) / 3.2, (y - (cy_hd + 3.0)) / 7.5)
            a_sh = math.pow(max(0.0, 1.0 - d_sh), 1.65) * 0.48
            d_hl = math.hypot((x - (cx_hd - 2.0)) / 2.6, (y - (cy_hd - 3.5)) / 3.6)
            a_hl = math.pow(max(0.0, 1.0 - d_hl), 1.9) * 0.14
            if a_sh > 0.01 or a_hl > 0.01:
                tot = a_sh + a_hl
                rn = (162.0 * a_sh + 255.0 * a_hl) / tot
                gn = (112.0 * a_sh + 248.0 * a_hl) / tot
                bn = (106.0 * a_sh + 245.0 * a_hl) / tot
                nose[y, x] = [int(round(rn)), int(round(gn)), int(round(bn)), int(round(min(1.0, tot) * 255))]
    return nose


def split_open_mouth_hd(arr: np.ndarray):
    rb = find_bbox(arr, 15)
    cavity = np.zeros_like(arr)
    teeth = np.zeros_like(arr)
    tongue = np.zeros_like(arr)
    lip_open = np.zeros_like(arr)
    if rb["h"] <= 2:
        return cavity, teeth, tongue, lip_open
    for y in range(rb["y"], rb["y"] + rb["h"]):
        ty = (y - rb["y"]) / max(1, rb["h"] - 1)
        for x in range(rb["x"], rb["x"] + rb["w"]):
            pr, pg, pb, pa = [int(v) for v in arr[y, x]]
            if pa < 16:
                continue
            lum = 0.299 * pr + 0.587 * pg + 0.114 * pb
            is_outline = lum < 112 or (ty < 0.15 and lum < 155)
            is_teeth = (not is_outline) and lum > 205 and (pr - pb) < 42 and ty < 0.40
            is_tongue = (not is_outline) and (not is_teeth) and pr > 180 and pg > 105 and ty > 0.30
            if is_outline:
                lip_open[y, x] = [pr, pg, pb, pa]
                cavity[y, x] = [132, 54, 52, int(pa * 0.85)]
            elif is_teeth:
                cavity[y, x] = [142, 60, 58, pa]
                teeth[y, x] = [min(255, pr + 6), min(255, pg + 6), min(255, pb + 6), pa]
            elif is_tongue:
                cavity[y, x] = [142, 60, 58, pa]
                tongue[y, x] = [pr, pg, pb, pa]
            else:
                cavity[y, x] = [pr, pg, pb, pa]
    return cavity, teeth, tongue, lip_open


def build_ear_with_earring_hd(earring_pil: Image.Image, side: str, skin_rgb: np.ndarray) -> np.ndarray:
    """Attach dainty porcelain anime earlobe cleanly behind top ring of the ultra-HD gold tassel earring!"""
    # Place earring at canonical ear position hugging the 112px face (x=456..568):
    # Right ear (viewer left): x=440..462, y=156..234; Left ear (viewer right): x=562..584, y=156..234
    # Slender, dainty gold tassel earrings matching canonical B02/A01 scale (ZERO overlap with flower_ornament_L!)
    if side == "R":
        ear_hd = place_in_hd_roi(earring_pil, 446.0, 174.0, 460.0, 222.0, preserve_aspect=True, anchor="top")
        ecx, ecy = (456.5 - ROI_X0) * HD_S, (171.0 - ROI_Y0) * HD_S
        sx = -1.0
    else:
        ear_hd = place_in_hd_roi(earring_pil, 564.0, 174.0, 578.0, 222.0, preserve_aspect=True, anchor="top")
        ecx, ecy = (567.5 - ROI_X0) * HD_S, (171.0 - ROI_Y0) * HD_S
        sx = 1.0

    # Paint a subtle, warm-shaded porcelain ear lobe snugly behind the cheek & earring hook!
    lobe = np.zeros_like(ear_hd)
    rx, ry = 6.2 * HD_S, 12.0 * HD_S
    y0, y1 = max(0, int(ecy - ry - 4)), min(ROI_H, int(ecy + ry + 4))
    x0, x1 = max(0, int(ecx - rx - 4)), min(ROI_W, int(ecx + rx + 4))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx - ecx) * sx
    dy = yy - ecy
    d = np.hypot((dx - dy * 0.14) / rx, dy / ry)
    ea = np.clip((1.0 - d) / 0.12, 0.0, 1.0)
    is_line = (d > 0.84) & (d <= 1.0)
    inner_sh = np.exp(-(((dx - rx * 0.12) / (rx * 0.45)) ** 2 + ((dy + ry * 0.05) / (ry * 0.55)) ** 2)) * 0.16
    col_line = np.array([128.0, 86.0, 80.0], dtype=np.float32)
    ear_skin = skin_rgb * np.array([0.96, 0.92, 0.92], dtype=np.float32)
    for c in range(3):
        base_c = ear_skin[c] * (1.0 - inner_sh)
        lobe[y0:y1, x0:x1, c] = np.clip(np.where(is_line, col_line[c], base_c), 0, 255).astype(np.uint8)
    lobe[y0:y1, x0:x1, 3] = np.clip(ea * 255.0, 0, 255).astype(np.uint8)

    # Composite gold tassel earring IN FRONT OF earlobe!
    alpha_composite(lobe, ear_hd, 0, 0, 1.0)
    return lobe


def extract_clean_v95_closed_lip_hd(im_rgba: Image.Image, x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    """Clean native RGBA GPT-2.5 closed lip delta (puff / grieved): keep razor-crisp rose-brown lip contour & soft
    warm lower-lip cushion while stripping overly pale chalky lower-lip skin haze so it blends seamlessly on face_base!"""
    sub = np.array(tight_crop_pil(im_rgba, 12), dtype=np.float32)
    r, g, b, a = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2], sub[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    # Keep dark crisp lip ink at 100%; softly feather bright pale-skin lower glow (lum > 188) to gentle natural tint!
    ink_keep = np.clip((206.0 - lum) / 48.0, 0.0, 1.0)
    warm_lip_keep = np.clip((sat - 10.0) / 30.0, 0.0, 1.0) * 0.42
    keep = np.clip(np.maximum(ink_keep, warm_lip_keep), 0.0, 1.0)
    out = sub.copy()
    # Warm slightly pale highlight pixels toward porcelain rose so zero chalky bright sticker ever shows!
    pale = lum > 182.0
    out[:, :, 0] = np.where(pale, r * 0.88 + 250.0 * 0.12, r)
    out[:, :, 1] = np.where(pale, g * 0.82 + 210.0 * 0.18, g)
    out[:, :, 2] = np.where(pale, b * 0.80 + 204.0 * 0.20, b)
    out[:, :, 3] = np.clip(a * keep, 0, 255)
    lip_pil = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
    return place_in_hd_roi(lip_pil, x0, y0, x1, y1, preserve_aspect=True, anchor="center", alpha_thresh=10)


def build_face_blush_detail_hd(face_base_hd: np.ndarray) -> np.ndarray:
    """V9.5 4K Anime Diagonal Blush Hatching (`face_blush_detail`, clipped by `face_base`) matching B04_表情_害羞.png!
    Delicate fine parallel rose-pink slanted lines (/// at ~23 deg) + soft translucent peach-rose wash under both eyes."""
    arr = np.zeros((ROI_H, ROI_W, 4), dtype=np.float32)
    yy_hd, xx_hd = np.mgrid[0:ROI_H, 0:ROI_W].astype(np.float32)
    xx = ROI_X0 + xx_hd / HD_S
    yy = ROI_Y0 + yy_hd / HD_S

    # Cheek centers strictly beneath right & left lower lids (eye_cy=151.5 -> cheek blush at y=167.5)
    cheeks = [(FCX - 28.5, 167.5), (FCX + 28.5, 167.5)]
    theta = math.radians(23.0)
    ct, st = math.cos(theta), math.sin(theta)
    pitch = 3.15  # 3.15 rig px spacing between crisp fine anime blush lines (~8 delicate strokes per cheek)

    total_wash = np.zeros((ROI_H, ROI_W), dtype=np.float32)
    total_hatch = np.zeros((ROI_H, ROI_W), dtype=np.float32)
    for cx, cy in cheeks:
        dx = xx - cx
        dy = yy - cy
        env_wash = np.exp(-((dx / 17.5) ** 2 + (dy / 9.2) ** 2) * 1.35)
        env_hatch = np.exp(-((dx / 15.0) ** 2 + (dy / 6.2) ** 2) * 1.45)
        # Slanted coordinate perpendicular to stroke direction (/// sloping up-right)
        u_rot = dx * ct + dy * st
        phase = np.abs(((u_rot + pitch * 0.5) % pitch) - pitch * 0.5)
        # Fine sub-pixel antialiased stroke (~0.72 rig px core width at 4x HD!)
        stroke = np.exp(-((phase / 0.42) ** 2))
        total_wash = np.maximum(total_wash, env_wash * 0.24)
        total_hatch = np.maximum(total_hatch, env_hatch * stroke * 0.62)

    # Tiny soft nose-bridge connecting blush whisper matching B04!
    nose_wash = np.exp(-(((xx - FCX) / 14.0) ** 2 + ((yy - 166.5) / 5.5) ** 2) * 1.6) * 0.14
    wash = np.clip(np.maximum(total_wash, nose_wash), 0.0, 0.32)
    hatch = np.clip(total_hatch, 0.0, 0.68)
    alpha = np.clip(wash + hatch * (1.0 - wash * 0.45), 0.0, 0.78) * (face_base_hd[:, :, 3] > 180)

    # Soft peach-rose wash blended with deeper rose-coral fine strokes
    w_ratio = hatch / np.maximum(alpha, 1e-4)
    w_ratio = np.clip(w_ratio, 0.0, 1.0)
    r_c = 250.0 * (1.0 - w_ratio) + 232.0 * w_ratio
    g_c = 158.0 * (1.0 - w_ratio) + 106.0 * w_ratio
    b_c = 154.0 * (1.0 - w_ratio) + 112.0 * w_ratio

    out = np.zeros((ROI_H, ROI_W, 4), dtype=np.uint8)
    out[:, :, 0] = np.clip(r_c, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip(g_c, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip(b_c, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return out


def split_bangs_and_crown_wisp_hd(bangs_hd: np.ndarray):
    """
    V9.4 NON-DESTRUCTIVE crown wisp extraction:
    Keeps sleek `v94_head_bangs.png` 100% intact (ZERO notch carved into crown!) while extracting a subtle
    feathered top-parting micro-wisp overlay for `ahoge` so crown physics stays alive with zero seam!
    """
    yy_hd, xx_hd = np.mgrid[0:ROI_H, 0:ROI_W].astype(np.float32)
    xx = ROI_X0 + xx_hd / HD_S
    yy = ROI_Y0 + yy_hd / HD_S

    # Soft feathered micro-tuft near the crown center parting (x=488..536, y=14..42)
    tuft_w = (
        np.clip((40.0 - yy) / 14.0, 0.0, 1.0)
        * np.clip((xx - 486.0) / 10.0, 0.0, 1.0)
        * np.clip((536.0 - xx) / 10.0, 0.0, 1.0)
    )
    ahoge_arr = bangs_hd.copy()
    ahoge_arr[:, :, 3] = np.clip(bangs_hd[:, :, 3].astype(np.float32) * tuft_w, 0, 255).astype(np.uint8)
    return bangs_hd.copy(), ahoge_arr


def build_neck_shadow(body_arr: np.ndarray, cx: float, chin_y: float) -> np.ndarray:
    """V9.4 Soft Gaussian chin cast shadow (max alpha ~64/255, zero hard bottom edge)."""
    sh = np.zeros_like(body_arr)
    icx = int(round(cx))
    ncy = int(round(chin_y)) + 4
    for y in range(max(0, ncy - 14), min(H, ncy + 26)):
        for x in range(max(0, icx - 24), min(W, icx + 25)):
            if body_arr[y, x, 3] < 120:
                continue
            dx = (x - cx) / 18.0
            dy = (y - ncy) / 12.5
            g = math.exp(-1.55 * (dx * dx + dy * dy))
            if g > 0.02:
                sh[y, x] = [156, 112, 106, int(round(g * 64.0))]
    return sh


def main():
    print("Building Claude-chan (11_Claude娘_Anthropic) V9.5 4K Flagship 49-Part Live2D Rig...")
    for f in OUT_PARTS_DIR.glob("*.png"):
        f.unlink()

    # Load canonical A01 master (for boots & master_front.png!)
    a01_rgb = Image.open(WORK_DIR / "a01_master_1024x1536.png").convert("RGB")
    a01_rgba_pil = remove_white_bg_bfs(a01_rgb, thresh=245)
    a01_rgba_pil.save(OUT_MODEL_DIR / "master_front.png")
    a01_rgba = np.array(a01_rgba_pil, dtype=np.uint8)

    # Load GPT-Image-2.5 Body & Costume Layers (V9.4 native transparent back_hair + V9.3 aligned parts!)
    im_back_hair_raw = np.array(load_rgba(V95_DIR / "v94_body_back_hair.png"), dtype=np.uint8)
    im_back_hair = Image.fromarray(drop_small_components(im_back_hair_raw, min_area=120, alpha_thresh=14), "RGBA")
    im_bodice = remove_checkerboard_bodice(load_rgba(BODY_DIR / "v9_body_bodice.png"))
    im_arms = load_rgba(ALIGN_DIR / "v93_body_arms.png")
    im_skirt = load_rgba(ALIGN_DIR / "v93_body_skirt.png")
    im_sash_bow = load_rgba(ALIGN_DIR / "v93_body_sash_and_bow.png")
    im_side_hair = load_rgba(ALIGN_DIR / "v93_body_side_hair.png")

    # Load GPT-Image-2.5 4K Head & Facial Feature Layers (V9.4 native transparent cohesive bangs + V9.5 mouth deltas!)
    im_face = load_rgba(HEAD_DIR / "v9_head_face_base.png")
    im_feat = load_rgba(HEAD_DIR / "v9_head_features_open.png")
    feat_full_arr = np.array(im_feat, dtype=np.uint8)
    im_bangs_raw = np.array(load_rgba(V95_DIR / "v94_head_bangs.png"), dtype=np.uint8)
    im_bangs = Image.fromarray(drop_small_components(im_bangs_raw, min_area=120, alpha_thresh=14), "RGBA")
    im_ornament = load_rgba(ALIGN_DIR / "v93_head_ornament_L.png")
    im_closed = load_rgba(HEAD_DIR / "v9_head_closed_eyes.png")
    im_ears = load_rgba(HEAD_DIR / "v9_head_ears.png")
    im_mouths = load_rgba(HEAD_DIR / "v9_head_mouths_sheet.png")
    im_mouth_puff = load_rgba(V95_DIR / "v95_mouth_puff_closed.png")
    im_mouth_grieved = load_rgba(V95_DIR / "v95_mouth_grieved.png")

    # Warm porcelain tone refinement on face_base (+6R, +4G, +1B -> luminous warm ivory matching B02, zero cool-grayness!)
    f_arr = np.array(im_face, dtype=np.float32)
    lum_f = 0.299 * f_arr[:, :, 0] + 0.587 * f_arr[:, :, 1] + 0.114 * f_arr[:, :, 2]
    skin_m = (f_arr[:, :, 3] > 200) & (lum_f > 180)
    f_arr[:, :, 0] = np.where(skin_m, np.clip(f_arr[:, :, 0] + 7.0, 0, 255), f_arr[:, :, 0])
    f_arr[:, :, 1] = np.where(skin_m, np.clip(f_arr[:, :, 1] + 4.5, 0, 255), f_arr[:, :, 1])
    f_arr[:, :, 2] = np.where(skin_m, np.clip(f_arr[:, :, 2] + 1.5, 0, 255), f_arr[:, :, 2])
    im_face = Image.fromarray(f_arr.astype(np.uint8), "RGBA")
    skin_rgb = np.median(f_arr[550:700, 550:700, :3].reshape(-1, 3), axis=0).astype(np.float32)
    print(f"Canonical warm porcelain skin RGB: {skin_rgb.round(1)}")

    # === 1. BACK HAIR (1024x1536, V9.4 100% native RGBA cascading curls matching A01 silhouette, 0% edge halo!) ===
    back_hair = place_in_box(im_back_hair, 136, 24, 888, 845, preserve_aspect=False, anchor="top")

    # === 2. TRUE 3D BODICE SPLIT (bodice_overlay in front of arms + capelet_back behind arms!) ===
    bodice_overlay, capelet_back = split_bodice_front_and_back_v9(im_bodice)

    # === 3. INNER BODY (porcelain neck + waist bridge + capelet_back + lossless A01 boots!) ===
    body_inner = build_body_inner_v9(a01_rgba, skin_rgb)
    alpha_composite(body_inner, capelet_back, 0, 0, 1.0)

    # === 4. SYMMETRICAL ARMS TUCKED SEAMLESSLY UNDER FRONT CAPELET ===
    arm_R, arm_L = build_arms_under_capelet_v9(im_arms, bodice_overlay)

    # === 5. UNOBSTRUCTED PLEATED LONG SKIRT (V9.3 A01-aligned low twin bows at y=745..915, 100% below fingertips!) ===
    sk_sub = tight_crop_pil(im_skirt, 20)
    sk_w, sk_h = sk_sub.size
    # Trim off the black corset waistband top 10.5% of v93_body_skirt so pleats tuck cleanly under bodice_overlay's corset!
    sk_trim = sk_sub.crop((0, int(sk_h * 0.105), sk_w, sk_h))
    skirt_pleated = place_in_box(sk_trim, 114, 476, 910, 1372, preserve_aspect=False, alpha_thresh=20)

    # V9.5 Dynamic Arm-Swing Polish: Smoothly taper upper skirt waist (y=476..592) strictly inside corset waist contour
    # so swinging arms wide (+1.0) NEVER exposes a flat horizontal scissors cut beside the black corset!
    yy_sk, xx_sk = np.mgrid[0:H, 0:W].astype(np.float32)
    sk_knots = [
        (476.0, 58.0),
        (490.0, 64.0),
        (505.0, 74.0),
        (520.0, 86.0),
        (540.0, 108.0),
        (565.0, 134.0),
        (595.0, 165.0),
    ]
    sk_max_hw = np.interp(yy_sk[:, 0], [k[0] for k in sk_knots], [k[1] for k in sk_knots])[:, None]
    dx_sk = np.abs(xx_sk - FCX)
    in_taper_y = yy_sk < 595.0
    # Smooth 2px anti-aliased clip + subtle 1.5px warm ink contour along the tapered hip transition (y=505..585)
    taper_a = np.where(in_taper_y, np.clip((sk_max_hw - dx_sk) / 2.2, 0.0, 1.0), 1.0)
    top_fade = np.clip((yy_sk - 480.0) / 14.0, 0.0, 1.0)
    skirt_pleated[:, :, 3] = np.clip(skirt_pleated[:, :, 3].astype(np.float32) * taper_a * top_fade, 0, 255).astype(np.uint8)
    hip_rim = (yy_sk >= 505.0) & (yy_sk <= 585.0) & (dx_sk >= sk_max_hw - 2.6) & (dx_sk <= sk_max_hw - 0.3) & (skirt_pleated[:, :, 3] > 60)
    skirt_pleated[:, :, 0] = np.where(hip_rim, np.clip(skirt_pleated[:, :, 0].astype(np.float32) * 0.45 + 32.0, 0, 255).astype(np.uint8), skirt_pleated[:, :, 0])
    skirt_pleated[:, :, 1] = np.where(hip_rim, np.clip(skirt_pleated[:, :, 1].astype(np.float32) * 0.40 + 22.0, 0, 255).astype(np.uint8), skirt_pleated[:, :, 1])
    skirt_pleated[:, :, 2] = np.where(hip_rim, np.clip(skirt_pleated[:, :, 2].astype(np.float32) * 0.40 + 20.0, 0, 255).astype(np.uint8), skirt_pleated[:, :, 2])

    # === 6. INDEPENDENT SWAYING VERTICAL CHEST RIBBON & WAIST ORANGE SASH ===
    sb_sub = tight_crop_pil(im_sash_bow, 20)
    sb_w, sb_h = sb_sub.size
    sb_arr = np.array(sb_sub)
    row_cnt = (sb_arr[:, :, 3] > 20).sum(axis=1)
    sb_gap = int(sb_h * 0.34)
    for y in range(int(sb_h * 0.22), int(sb_h * 0.50)):
        if row_cnt[y] <= 4:
            sb_gap = y
            break
    # Canonical vertical black gold-trimmed satin neck ribbon + 12-petal chrysanthemum brooch centered on ruffled collar!
    tassel_chest = place_in_box(sb_sub.crop((0, 0, sb_w, sb_gap)), 466, 244, 558, 366, preserve_aspect=True, anchor="top")
    # Hanging orange embroidered sash + black tail + gold bead tassels anchored cleanly at corset's right gold ring (y=490..958)!
    sash_raw = tight_crop_pil(sb_sub.crop((0, sb_gap, sb_w, sb_h)), 20)
    # Trim top 7% (duplicate top ring rim) and give generous width so sash reaches canonical A01 length (y=502..938)!
    sash_clean = sash_raw.crop((0, int(sash_raw.height * 0.07), sash_raw.width, sash_raw.height))
    tassel_skirt = place_in_box(sash_clean, 514, 502, 640, 948, preserve_aspect=True, anchor="top")

    # === 7. CHEST FRONT LONG SIDE-HAIR LOCKS (hair_side_R & hair_side_L — roots cleanly tucked OUTSIDE cheek aperture under bangs, ZERO flat top notch!) ===
    sh_sub = tight_crop_pil(im_side_hair, 20)
    sh_w, sh_h = sh_sub.size
    hair_side_R = place_in_box(sh_sub.crop((0, 0, sh_w // 2, sh_h)), 382, 174, 460, 566, preserve_aspect=True, anchor="top")
    hair_side_L = place_in_box(sh_sub.crop((sh_w // 2, 0, sh_w, sh_h)), 564, 174, 642, 566, preserve_aspect=True, anchor="top")
    # Smoothly feather top 20px root of chest side locks + trim any pixel intruding into open inner cheek (x=456..568 above y=214)
    for hs_arr, side in [(hair_side_R, "R"), (hair_side_L, "L")]:
        for y in range(174, 198):
            fade = (y - 174) / 24.0
            hs_arr[y, :, 3] = np.clip(hs_arr[y, :, 3].astype(np.float32) * fade, 0, 255).astype(np.uint8)
        for y in range(170, 214):
            t_y = (y - 170) / 44.0
            if side == "R":
                cut_x = int(round(454 + t_y * 8))
                hs_arr[y, cut_x:, 3] = 0
            else:
                cut_x = int(round(570 - t_y * 8))
                hs_arr[y, :cut_x, 3] = 0

    # === 8. 4x HD CANONICAL FACE BASE (STRICTLY preserve_aspect=True, chin_y=220.0, warm porcelain + subtle under-lip tone!) ===
    face_base_hd = place_in_hd_roi(im_face, FCX - 56.0, 79.4, FCX + 56.0, 220.0, preserve_aspect=True, anchor="bottom")
    # Add soft velvety warm-peach upper cheek bloom & ultra-subtle chin warmth so 264% close-ups glow naturally!
    fb_f = face_base_hd.astype(np.float32)
    yy_fb, xx_fb = np.mgrid[0:ROI_H, 0:ROI_W].astype(np.float32)
    rx_bl = (FCX - 30.0 - ROI_X0) * HD_S
    lx_bl = (FCX + 30.0 - ROI_X0) * HD_S
    y_bl = (169.0 - ROI_Y0) * HD_S
    d_r = np.hypot((xx_fb - rx_bl) / (18.0 * HD_S), (yy_fb - y_bl) / (10.5 * HD_S))
    d_l = np.hypot((xx_fb - lx_bl) / (18.0 * HD_S), (yy_fb - y_bl) / (10.5 * HD_S))
    bl_w = np.clip((np.exp(-d_r * d_r * 1.8) + np.exp(-d_l * d_l * 1.8)) * 0.16, 0.0, 0.20) * (fb_f[:, :, 3] > 200)
    bl_col = np.array([252.0, 178.0, 168.0], dtype=np.float32)
    fb_f[:, :, :3] = fb_f[:, :, :3] * (1.0 - bl_w[:, :, None]) + bl_col[None, None, :] * bl_w[:, :, None]
    face_base_hd[:, :, :3] = np.clip(fb_f[:, :, :3], 0, 255).astype(np.uint8)

    fb_hd = find_bbox(face_base_hd, 20)
    chin_y = ROI_Y0 + (fb_hd["y"] + fb_hd["h"] - 1) / HD_S
    print(f"4x HD Face Base bounds: x={ROI_X0 + fb_hd['x']/HD_S:.1f}..{ROI_X0 + (fb_hd['x']+fb_hd['w'])/HD_S:.1f} (w={fb_hd['w']/HD_S:.1f}), chin_y={chin_y:.1f}")
    face_blush_detail_hd = build_face_blush_detail_hd(face_base_hd)
    neck_shadow = build_neck_shadow(body_inner, FCX, chin_y)

    # === 9. 4x HD SYMMETRICAL EARS + DAINTY GOLD TASSEL EARRINGS ===
    e_sub = tight_crop_pil(im_ears, 20)
    ew, eh = e_sub.size
    ear_R_hd = build_ear_with_earring_hd(e_sub.crop((0, 0, ew // 2, eh)), "R", skin_rgb)
    ear_L_hd = build_ear_with_earring_hd(e_sub.crop((ew // 2, 0, ew, eh)), "L", skin_rgb)

    # === 10. 4x HD COHESIVE SILKY BANGS (V9.4 native RGBA, dead-centered on face aperture + full B02 temple volume!) + CROWN WISP + TEMPLE ORNAMENT ===
    bangs_unified_hd = place_in_hd_roi(im_bangs, FCX - 122.0, 14.0, FCX + 117.0, 239.0, preserve_aspect=False, anchor="top")
    hair_bangs_hd, ahoge_hd = split_bangs_and_crown_wisp_hd(bangs_unified_hd)

    # Sleek V9.3 temple ornament matching B02's exact angle & delicate tassel (completely clear of ear_L!)
    flower_ornament_L_hd = place_in_hd_roi(im_ornament, 554.0, 52.0, 634.0, 218.0, preserve_aspect=True, anchor="top")

    # === 11. 4x HD SURGICAL 8-LAYER DROOPY AMBER EYES (RECENTERED IRIS + WATERY MOIST!) + BROWS + NOSE + 5-MODE LIPS ===
    # Refined eye_cy=151.5 (shortens eye->chin to 68.5px, matching B02's poised cheek-to-chin balance!)
    eye_R = split_native_v9_eye_7layer(feat_full_arr, "R", dst_cx_rig=FCX - 28.2, dst_cy_rig=151.5)
    eye_L = split_native_v9_eye_7layer(feat_full_arr, "L", dst_cx_rig=FCX + 28.2, dst_cy_rig=151.5)

    brow_R_crop = tight_crop_pil(im_feat.crop((145, 395, 515, 460)), 16)
    brow_L_crop = tight_crop_pil(im_feat.crop((735, 395, 1105, 460)), 16)
    brow_R_hd = place_in_hd_roi(brow_R_crop, FCX - 47.0, 125.5, FCX - 10.0, 134.5, preserve_aspect=True, anchor="center")
    brow_L_hd = place_in_hd_roi(brow_L_crop, FCX + 10.0, 125.5, FCX + 47.0, 134.5, preserve_aspect=True, anchor="center")

    cl_w, cl_h = im_closed.size
    cl_R_crop = tight_crop_pil(im_closed.crop((0, 0, cl_w // 2, cl_h)), 16)
    cl_L_crop = tight_crop_pil(im_closed.crop((cl_w // 2, 0, cl_w, cl_h)), 16)
    # Note: eye_closed stays anchored at original eye socket center (before ±2px iris recenter)!
    eye_R_closed_hd = place_in_hd_roi(cl_R_crop, (FCX - 28.2) - 21.5, 151.5 - 7.5, (FCX - 28.2) + 20.5, 151.5 + 7.5, preserve_aspect=True, anchor="center")
    eye_L_closed_hd = place_in_hd_roi(cl_L_crop, (FCX + 28.2) - 20.5, 151.5 - 7.5, (FCX + 28.2) + 21.5, 151.5 + 7.5, preserve_aspect=True, anchor="center")

    # Starry gold eye glints centered on the recentered iris!
    starry_R_hd = draw_hd_starry_v9(eye_R["cx"], eye_R["cy"])
    starry_L_hd = draw_hd_starry_v9(eye_L["cx"], eye_L["cy"])

    # Nose + 5-Mode Mouths (Closed / Open Smile / Surprised O-Pout / Puff Closed B05 / Grieved B08!)
    nose_hd = extract_clean_nose_hd(feat_full_arr)
    mouth_closed_hd = extract_clean_closed_mouth_hd(feat_full_arr)
    mouth_puff_closed_hd = extract_clean_v95_closed_lip_hd(im_mouth_puff, FCX - 7.5, 191.5, FCX + 7.5, 197.5)
    mouth_grieved_hd = extract_clean_v95_closed_lip_hd(im_mouth_grieved, FCX - 8.5, 191.0, FCX + 8.5, 198.5)

    m_sub = tight_crop_pil(im_mouths, 20)
    mw, mh = m_sub.size
    m_arr = np.array(m_sub)
    m_rc = (m_arr[:, :, 3] > 20).sum(axis=1)
    m_gap = int(mh * 0.52)
    for y in range(int(mh * 0.30), int(mh * 0.72)):
        if m_rc[y] <= 4:
            m_gap = y
            break
    open_mouth_pil = tight_crop_pil(m_sub.crop((0, 0, mw, m_gap)), 20)
    pout_mouth_pil = tight_crop_pil(m_sub.crop((0, m_gap, mw, mh)), 20)
    open_mouth_hd = place_in_hd_roi(open_mouth_pil, FCX - 11.5, 188.0, FCX + 11.5, 203.0, preserve_aspect=True, anchor="center")
    mouth_cavity_hd, mouth_teeth_hd, mouth_tongue_hd, mouth_lip_open_hd = split_open_mouth_hd(open_mouth_hd)
    mouth_pout_hd = place_in_hd_roi(pout_mouth_pil, FCX - 5.5, 189.5, FCX + 5.5, 200.5, preserve_aspect=True, anchor="center")

    # === 12. SAVE ALL 49 PARTS + RIG.JSON ===
    saved = {
        "back_hair": crop_and_save(back_hair, "back_hair", 12),
        "body_inner": crop_and_save(body_inner, "body_inner", 8),
        "neck_shadow": crop_and_save(neck_shadow, "neck_shadow", 6),
        "skirt_pleated": crop_and_save(skirt_pleated, "skirt_pleated", 10),
        "arm_L": crop_and_save(arm_L, "arm_L", 10),
        "arm_R": crop_and_save(arm_R, "arm_R", 10),
        "bodice_overlay": crop_and_save(bodice_overlay, "bodice_overlay", 10),
        "tassel_skirt": crop_and_save(tassel_skirt, "tassel_skirt", 10),
        "tassel_chest": crop_and_save(tassel_chest, "tassel_chest", 8),
        "hair_side_R": crop_and_save(hair_side_R, "hair_side_R", 10),
        "hair_side_L": crop_and_save(hair_side_L, "hair_side_L", 10),

        # 4x Super-Res HD Head, Blush Detail, Eyes & 5-Mode Mouths
        "ear_R": crop_and_save_hd(ear_R_hd, "ear_R", 4),
        "ear_L": crop_and_save_hd(ear_L_hd, "ear_L", 4),
        "face_base": crop_and_save_hd(face_base_hd, "face_base", 6),
        "face_blush_detail": crop_and_save_hd(face_blush_detail_hd, "face_blush_detail", 4),
        "nose": crop_and_save_hd(nose_hd, "nose", 3),
        "eye_R_sclera": crop_and_save_hd(eye_R["sclera"], "eye_R_sclera", 2.5),
        "eye_L_sclera": crop_and_save_hd(eye_L["sclera"], "eye_L_sclera", 2.5),
        "eye_R_iris": crop_and_save_hd(eye_R["iris"], "eye_R_iris", 3),
        "eye_L_iris": crop_and_save_hd(eye_L["iris"], "eye_L_iris", 3),
        "eye_R_highlight_sub": crop_and_save_hd(eye_R["hl_sub"], "eye_R_highlight_sub", 2.5),
        "eye_L_highlight_sub": crop_and_save_hd(eye_L["hl_sub"], "eye_L_highlight_sub", 2.5),
        "eye_R_highlight_main": crop_and_save_hd(eye_R["hl_main"], "eye_R_highlight_main", 2.5),
        "eye_L_highlight_main": crop_and_save_hd(eye_L["hl_main"], "eye_L_highlight_main", 2.5),
        "eye_R_starry": crop_and_save_hd(starry_R_hd, "eye_R_starry", 3),
        "eye_L_starry": crop_and_save_hd(starry_L_hd, "eye_L_starry", 3),
        "eye_R_moist": crop_and_save_hd(eye_R["moist"], "eye_R_moist", 2.5),
        "eye_L_moist": crop_and_save_hd(eye_L["moist"], "eye_L_moist", 2.5),
        "eye_R_lashes_lower": crop_and_save_hd(eye_R["lash_lo"], "eye_R_lashes_lower", 2.5),
        "eye_L_lashes_lower": crop_and_save_hd(eye_L["lash_lo"], "eye_L_lashes_lower", 2.5),
        "eye_R_lashes_upper": crop_and_save_hd(eye_R["lash_up"], "eye_R_lashes_upper", 3),
        "eye_L_lashes_upper": crop_and_save_hd(eye_L["lash_up"], "eye_L_lashes_upper", 3),
        "eye_R_crease": crop_and_save_hd(eye_R["crease"], "eye_R_crease", 2.5),
        "eye_L_crease": crop_and_save_hd(eye_L["crease"], "eye_L_crease", 2.5),
        "eye_R_closed": crop_and_save_hd(eye_R_closed_hd, "eye_R_closed", 3),
        "eye_L_closed": crop_and_save_hd(eye_L_closed_hd, "eye_L_closed", 3),
        "mouth_cavity": crop_and_save_hd(mouth_cavity_hd, "mouth_cavity", 3),
        "mouth_tongue": crop_and_save_hd(mouth_tongue_hd, "mouth_tongue", 3),
        "mouth_teeth": crop_and_save_hd(mouth_teeth_hd, "mouth_teeth", 2.5),
        "mouth_lip_open": crop_and_save_hd(mouth_lip_open_hd, "mouth_lip_open", 3),
        "mouth_pout": crop_and_save_hd(mouth_pout_hd, "mouth_pout", 3),
        "mouth_closed": crop_and_save_hd(mouth_closed_hd, "mouth_closed", 3),
        "mouth_puff_closed": crop_and_save_hd(mouth_puff_closed_hd, "mouth_puff_closed", 3),
        "mouth_grieved": crop_and_save_hd(mouth_grieved_hd, "mouth_grieved", 3),
        "brow_R": crop_and_save_hd(brow_R_hd, "brow_R", 3),
        "brow_L": crop_and_save_hd(brow_L_hd, "brow_L", 3),
        "hair_bangs": crop_and_save_hd(hair_bangs_hd, "hair_bangs", 6),
        "flower_ornament_L": crop_and_save_hd(flower_ornament_L_hd, "flower_ornament_L", 5),
        "ahoge": crop_and_save_hd(ahoge_hd, "ahoge", 5),
    }

    head_pivot = [FCX / W, chin_y / H]
    neck_pivot = [FCX / W, 258.0 / H]
    mouth_center = [FCX / W, 194.5 / H]

    def top_c(k):
        rb = saved[k]["rawBox"]
        return [(rb["x"] + rb["w"] * 0.5) / W, rb["y"] / H]

    def mid_c(k):
        rb = saved[k]["rawBox"]
        return [(rb["x"] + rb["w"] * 0.5) / W, (rb["y"] + rb["h"] * 0.5) / H]

    ah_rb = saved["ahoge"]["rawBox"]
    ahoge_pivot = [(ah_rb["x"] + ah_rb["w"] * 0.5) / W, (ah_rb["y"] + ah_rb["h"] * 0.85) / H]

    raw_parts = [
        {"id": "back_hair", "name": "Tangerine Wavy Back Hair", "nameZh": "赤橙大波浪长后发（三段摆锤）", "group": "hair", "zIndex": 0, "pivot": [FCX / W, 86 / H], "meshCols": 16, "meshRows": 16, **saved["back_hair"]},
        {"id": "body_inner", "name": "Inner Body, Capelet Back Lining & Boots", "nameZh": "内搭躯干、披肩后衬与系带短靴", "group": "body", "zIndex": 1, "pivot": neck_pivot, "meshCols": 16, "meshRows": 36, **saved["body_inner"]},
        {"id": "neck_shadow", "name": "Dynamic Chin Shadow", "nameZh": "动态下颌颈影", "group": "body", "zIndex": 2, "pivot": [FCX / W, (chin_y + 8) / H], "meshCols": 6, "meshRows": 4, "clipBy": "body_inner", **saved["neck_shadow"]},
        {"id": "skirt_pleated", "name": "Three-Panel Baroque Pleated Skirt", "nameZh": "三片式金纹百褶长裙与菊花结", "group": "body", "zIndex": 3, "pivot": top_c("skirt_pleated"), "meshCols": 16, "meshRows": 16, **saved["skirt_pleated"]},
        {"id": "arm_L", "name": "Left Puffed Sleeve & Laced Cuff", "nameZh": "左臂泡泡袖与交叉系带束袖", "group": "body", "zIndex": 4, "pivot": [612 / W, 318 / H], "meshCols": 10, "meshRows": 14, **saved["arm_L"]},
        {"id": "arm_R", "name": "Right Puffed Sleeve & Laced Cuff", "nameZh": "右臂泡泡袖与交叉系带束袖", "group": "body", "zIndex": 5, "pivot": [412 / W, 318 / H], "meshCols": 10, "meshRows": 14, **saved["arm_R"]},
        {"id": "bodice_overlay", "name": "Ruffled Collar, Capelet & Black Corset", "nameZh": "荷叶边高领、菊花披肩与黑金束腰", "group": "body", "zIndex": 6, "pivot": neck_pivot, "meshCols": 14, "meshRows": 16, **saved["bodice_overlay"]},
        {"id": "tassel_skirt", "name": "Gold Ring & Orange Embroidered Sash", "nameZh": "金环腰链与橘红金纹长飘带", "group": "accessory", "zIndex": 7, "pivot": [562 / W, 502 / H], "meshCols": 8, "meshRows": 14, **saved["tassel_skirt"]},
        {"id": "tassel_chest", "name": "Chrysanthemum Brooch & Black Neck Bow", "nameZh": "领口橙菊胸针与黑金缎带领结", "group": "accessory", "zIndex": 8, "pivot": [FCX / W, 270 / H], "meshCols": 6, "meshRows": 8, **saved["tassel_chest"]},

        {"id": "ear_R", "name": "Right Ear & Gold Tassel Earring", "nameZh": "右耳与金色流苏耳坠", "group": "head", "zIndex": 9, "pivot": mid_c("ear_R"), "meshCols": 4, "meshRows": 6, **saved["ear_R"]},
        {"id": "ear_L", "name": "Left Ear & Gold Tassel Earring", "nameZh": "左耳与金色流苏耳坠", "group": "head", "zIndex": 10, "pivot": mid_c("ear_L"), "meshCols": 4, "meshRows": 6, **saved["ear_L"]},
        {"id": "face_base", "name": "Canonical Porcelain Face (4K HD)", "nameZh": "官设手绘瓷白脸底（4K 超清）", "group": "head", "zIndex": 11, "pivot": head_pivot, "meshCols": 14, "meshRows": 14, **saved["face_base"]},
        {"id": "face_blush_detail", "name": "Shy Cheek Blush Hatching (4K HD)", "nameZh": "害羞斜线红晕质感（B04）", "group": "face", "zIndex": 12, "pivot": head_pivot, "meshCols": 10, "meshRows": 6, "clipBy": "face_base", **saved["face_blush_detail"]},
        {"id": "nose", "name": "Nose (+2.5D Parallax)", "nameZh": "鼻尖（高景深视差）", "group": "face", "zIndex": 13, "pivot": mid_c("nose"), "meshCols": 2, "meshRows": 2, **saved["nose"]},

        {"id": "eye_R_sclera", "name": "Right Sclera (Mask)", "nameZh": "右眼眼白（蒙版）", "group": "face", "zIndex": 14, "pivot": eye_R["center"], "meshCols": 8, "meshRows": 4, **saved["eye_R_sclera"]},
        {"id": "eye_L_sclera", "name": "Left Sclera (Mask)", "nameZh": "左眼眼白（蒙版）", "group": "face", "zIndex": 15, "pivot": eye_L["center"], "meshCols": 8, "meshRows": 4, **saved["eye_L_sclera"]},
        {"id": "eye_R_iris", "name": "Right 4K Amber Jewel Iris", "nameZh": "右眼 4K 手绘琥珀金虹膜", "group": "face", "zIndex": 16, "pivot": eye_R["center"], "meshCols": 6, "meshRows": 6, "clipBy": "eye_R_sclera", **saved["eye_R_iris"]},
        {"id": "eye_L_iris", "name": "Left 4K Amber Jewel Iris", "nameZh": "左眼 4K 手绘琥珀金虹膜", "group": "face", "zIndex": 17, "pivot": eye_L["center"], "meshCols": 6, "meshRows": 6, "clipBy": "eye_L_sclera", **saved["eye_L_iris"]},
        {"id": "eye_R_highlight_sub", "name": "Right Honey Sub-Sparkle", "nameZh": "右眼蜜金下沿光晕", "group": "face", "zIndex": 18, "pivot": eye_R["center"], "meshCols": 4, "meshRows": 4, "clipBy": "eye_R_sclera", **saved["eye_R_highlight_sub"]},
        {"id": "eye_L_highlight_sub", "name": "Left Honey Sub-Sparkle", "nameZh": "左眼蜜金下沿光晕", "group": "face", "zIndex": 19, "pivot": eye_L["center"], "meshCols": 4, "meshRows": 4, "clipBy": "eye_L_sclera", **saved["eye_L_highlight_sub"]},
        {"id": "eye_R_highlight_main", "name": "Right Crystal Highlight", "nameZh": "右眼晶莹主高光", "group": "face", "zIndex": 20, "pivot": eye_R["center"], "meshCols": 4, "meshRows": 4, "clipBy": "eye_R_sclera", **saved["eye_R_highlight_main"]},
        {"id": "eye_L_highlight_main", "name": "Left Crystal Highlight", "nameZh": "左眼晶莹主高光", "group": "face", "zIndex": 21, "pivot": eye_L["center"], "meshCols": 4, "meshRows": 4, "clipBy": "eye_L_sclera", **saved["eye_L_highlight_main"]},
        {"id": "eye_R_starry", "name": "Right Golden Starry Glow", "nameZh": "右眼暖金星芒高光", "group": "face", "zIndex": 22, "pivot": eye_R["center"], "meshCols": 4, "meshRows": 4, "clipBy": "eye_R_sclera", **saved["eye_R_starry"]},
        {"id": "eye_L_starry", "name": "Left Golden Starry Glow", "nameZh": "左眼暖金星芒高光", "group": "face", "zIndex": 23, "pivot": eye_L["center"], "meshCols": 4, "meshRows": 4, "clipBy": "eye_L_sclera", **saved["eye_L_starry"]},
        {"id": "eye_R_moist", "name": "Right Watery Lower-Lid Tear Film", "nameZh": "右眼下睑水光雾泽（B08）", "group": "face", "zIndex": 24, "pivot": eye_R["center"], "meshCols": 6, "meshRows": 2, "clipBy": "eye_R_sclera", **saved["eye_R_moist"]},
        {"id": "eye_L_moist", "name": "Left Watery Lower-Lid Tear Film", "nameZh": "左眼下睑水光雾泽（B08）", "group": "face", "zIndex": 25, "pivot": eye_L["center"], "meshCols": 6, "meshRows": 2, "clipBy": "eye_L_sclera", **saved["eye_L_moist"]},
        {"id": "eye_R_lashes_lower", "name": "Right Lower Lash", "nameZh": "右眼纤细下睫毛", "group": "face", "zIndex": 26, "pivot": eye_R["center"], "meshCols": 6, "meshRows": 2, **saved["eye_R_lashes_lower"]},
        {"id": "eye_L_lashes_lower", "name": "Left Lower Lash", "nameZh": "左眼纤细下睫毛", "group": "face", "zIndex": 27, "pivot": eye_L["center"], "meshCols": 6, "meshRows": 2, **saved["eye_L_lashes_lower"]},
        {"id": "eye_R_lashes_upper", "name": "Right Droopy Crimson-Winged Upper Lash", "nameZh": "右眼红棕尾垂眼上睫毛（4K）", "group": "face", "zIndex": 28, "pivot": eye_R["center"], "meshCols": 8, "meshRows": 4, **saved["eye_R_lashes_upper"]},
        {"id": "eye_L_lashes_upper", "name": "Left Droopy Crimson-Winged Upper Lash", "nameZh": "左眼红棕尾垂眼上睫毛（4K）", "group": "face", "zIndex": 29, "pivot": eye_L["center"], "meshCols": 8, "meshRows": 4, **saved["eye_L_lashes_upper"]},
        {"id": "eye_R_crease", "name": "Right Double Eyelid", "nameZh": "右眼双眼皮褶皱", "group": "face", "zIndex": 30, "pivot": eye_R["center"], "meshCols": 6, "meshRows": 2, **saved["eye_R_crease"]},
        {"id": "eye_L_crease", "name": "Left Double Eyelid", "nameZh": "左眼双眼皮褶皱", "group": "face", "zIndex": 31, "pivot": eye_L["center"], "meshCols": 6, "meshRows": 2, **saved["eye_L_crease"]},
        {"id": "eye_R_closed", "name": "Right Closed Smile Lash", "nameZh": "右眼闭眼轻笑羽睫", "group": "face", "zIndex": 32, "pivot": eye_R["center"], "meshCols": 8, "meshRows": 4, **saved["eye_R_closed"]},
        {"id": "eye_L_closed", "name": "Left Closed Smile Lash", "nameZh": "左眼闭眼轻笑羽睫", "group": "face", "zIndex": 33, "pivot": eye_L["center"], "meshCols": 8, "meshRows": 4, **saved["eye_L_closed"]},

        {"id": "mouth_cavity", "name": "Mouth Cavity (Mask)", "nameZh": "口腔内壁（蒙版）", "group": "face", "zIndex": 34, "pivot": mouth_center, "meshCols": 8, "meshRows": 6, **saved["mouth_cavity"]},
        {"id": "mouth_tongue", "name": "Mouth Tongue", "nameZh": "舌头（蒙版裁剪）", "group": "face", "zIndex": 35, "pivot": mouth_center, "meshCols": 6, "meshRows": 4, "clipBy": "mouth_cavity", **saved["mouth_tongue"]},
        {"id": "mouth_teeth", "name": "Upper Teeth", "nameZh": "上排牙齿", "group": "face", "zIndex": 36, "pivot": mouth_center, "meshCols": 6, "meshRows": 2, "clipBy": "mouth_cavity", **saved["mouth_teeth"]},
        {"id": "mouth_lip_open", "name": "Open Smile Lip Line", "nameZh": "张口唇线（A/I/E）", "group": "face", "zIndex": 37, "pivot": mouth_center, "meshCols": 8, "meshRows": 6, **saved["mouth_lip_open"]},
        {"id": "mouth_pout", "name": "Rounded Pout O/U", "nameZh": "惊讶/圆唇（O/U）", "group": "face", "zIndex": 38, "pivot": mouth_center, "meshCols": 6, "meshRows": 6, **saved["mouth_pout"]},
        {"id": "mouth_closed", "name": "Hand-Drawn Serene Lips (4K HD)", "nameZh": "官设手绘静谧闭唇（4K）", "group": "face", "zIndex": 39, "pivot": mouth_center, "meshCols": 8, "meshRows": 4, **saved["mouth_closed"]},
        {"id": "mouth_puff_closed", "name": "Pursed Puff Closed Lips (B05)", "nameZh": "鼓腮抿紧小嘴（B05）", "group": "face", "zIndex": 40, "pivot": mouth_center, "meshCols": 8, "meshRows": 4, **saved["mouth_puff_closed"]},
        {"id": "mouth_grieved", "name": "Grieved Downturned Lips (B08)", "nameZh": "委屈微抿下弯唇（B08）", "group": "face", "zIndex": 41, "pivot": mouth_center, "meshCols": 8, "meshRows": 4, **saved["mouth_grieved"]},

        {"id": "brow_R", "name": "Right Slender Orange Brow", "nameZh": "右暖橘细眉", "group": "face", "zIndex": 42, "pivot": mid_c("brow_R"), "meshCols": 8, "meshRows": 2, **saved["brow_R"]},
        {"id": "brow_L", "name": "Left Slender Orange Brow", "nameZh": "左暖橘细眉", "group": "face", "zIndex": 43, "pivot": mid_c("brow_L"), "meshCols": 8, "meshRows": 2, **saved["brow_L"]},
        {"id": "hair_side_R", "name": "Right Sleek Front Side Lock", "nameZh": "右侧垂落胸前长鬓发", "group": "hair", "zIndex": 44, "pivot": top_c("hair_side_R"), "meshCols": 10, "meshRows": 16, **saved["hair_side_R"]},
        {"id": "hair_side_L", "name": "Left Sleek Front Side Lock", "nameZh": "左侧垂落胸前长鬓发", "group": "hair", "zIndex": 45, "pivot": top_c("hair_side_L"), "meshCols": 10, "meshRows": 16, **saved["hair_side_L"]},
        {"id": "hair_bangs", "name": "Canonical Cohesive Silky Bangs (4K HD)", "nameZh": "官设顺滑大簇刘海（4K 原生透明）", "group": "hair", "zIndex": 46, "pivot": top_c("hair_bangs"), "meshCols": 14, "meshRows": 12, **saved["hair_bangs"]},
        {"id": "flower_ornament_L", "name": "Chrysanthemum Bow & Gold Tassel (4K HD)", "nameZh": "橙菊花饰、黑金蝴蝶结与流苏", "group": "accessory", "zIndex": 47, "pivot": [592 / W, 86 / H], "meshCols": 6, "meshRows": 10, **saved["flower_ornament_L"]},
        {"id": "ahoge", "name": "Delicate Crown Hair Wisp (4K HD)", "nameZh": "头顶灵动发丝", "group": "hair", "zIndex": 48, "pivot": ahoge_pivot, "meshCols": 6, "meshRows": 6, **saved["ahoge"]},
    ]

    parts = []
    for rp in raw_parts:
        clean = {k: v for k, v in rp.items() if k != "rawBox"}
        clean["visible"] = True
        clean["opacity"] = 1
        parts.append(clean)

    manifest = {
        "modelName": "Claude娘 官设重构 4K 旗舰版 V9.5 (49-Part)",
        "version": "9.5.0-claude-canonical-gpt25",
        "canvasWidth": W,
        "canvasHeight": H,
        "headPivot": head_pivot,
        "neckPivot": neck_pivot,
        "eyeLCenter": eye_L["center"],
        "eyeRCenter": eye_R["center"],
        "mouthCenter": mouth_center,
        "parts": parts,
    }
    (OUT_MODEL_DIR / "rig.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUCCESS! Emitted {len(parts)} 4K V9.5 parts -> {OUT_MODEL_DIR / 'rig.json'}")

    # ================= AUDIT SUITE =================
    lookup = {p["id"]: p for p in parts}

    # 1) 16-cell Native Eye Parts Inspection Grid
    eye_names = [
        "eye_R_sclera", "eye_R_iris", "eye_R_highlight_main", "eye_R_highlight_sub",
        "eye_R_lashes_upper", "eye_R_lashes_lower", "eye_R_crease", "eye_R_closed",
        "eye_L_sclera", "eye_L_iris", "eye_L_highlight_main", "eye_L_highlight_sub",
        "eye_L_lashes_upper", "eye_L_lashes_lower", "eye_L_crease", "eye_L_closed",
    ]
    cell = 230
    grid = Image.new("RGBA", (cell * 4, cell * 4), (36, 30, 28, 255))
    draw = ImageDraw.Draw(grid)
    for idx, n in enumerate(eye_names):
        im = Image.open(OUT_PARTS_DIR / f"{n}.png").convert("RGBA")
        sc = min((cell - 20) / max(1, im.width), (cell - 36) / max(1, im.height))
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        big = im.resize((nw, nh), Image.Resampling.LANCZOS)
        gx, gy = (idx % 4) * cell, (idx // 4) * cell
        grid.alpha_composite(big, (gx + (cell - nw) // 2, gy + 26 + (cell - 30 - nh) // 2))
        draw.text((gx + 6, gy + 5), f"{n} ({im.width}x{im.height})", fill=(255, 228, 185, 255))
    grid.save(AUDIT_DIR / "eye_parts_grid_v90.png")

    # 2) Full-Body Assembly vs Canonical A01 Side-by-Side
    full_c = Image.new("RGBA", (W, H), (28, 22, 20, 255))
    full_arr = np.array(full_c, dtype=np.uint8)
    full_order = [
        "back_hair", "body_inner", "neck_shadow", "skirt_pleated", "arm_L", "arm_R",
        "bodice_overlay", "tassel_skirt", "tassel_chest",
        "ear_R", "ear_L", "face_base", "nose",
        "eye_R_sclera", "eye_L_sclera", "eye_R_iris", "eye_L_iris",
        "eye_R_highlight_sub", "eye_L_highlight_sub", "eye_R_highlight_main", "eye_L_highlight_main",
        "eye_R_lashes_lower", "eye_L_lashes_lower", "eye_R_lashes_upper", "eye_L_lashes_upper",
        "eye_R_crease", "eye_L_crease", "mouth_closed", "brow_R", "brow_L",
        "hair_side_R", "hair_side_L", "hair_bangs", "flower_ornament_L", "ahoge",
    ]
    sclera_full_masks = {}
    for s_id in ["eye_R_sclera", "eye_L_sclera"]:
        p = lookup[s_id]; b = p["bounds"]
        im = Image.open(OUT_PARTS_DIR / f"{s_id}.png").convert("RGBA").resize((max(1, int(round(b["w"]))), max(1, int(round(b["h"])))), Image.Resampling.LANCZOS)
        m_c = Image.new("L", (W, H), 0)
        m_c.paste(im.split()[3], (int(round(b["x"])), int(round(b["y"]))))
        sclera_full_masks[s_id] = np.array(m_c) > 82

    for pid in full_order:
        p = lookup[pid]; b = p["bounds"]
        rw, rh = max(1, int(round(b["w"]))), max(1, int(round(b["h"])))
        im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA").resize((rw, rh), Image.Resampling.LANCZOS)
        arr = np.array(im, dtype=np.uint8)
        px, py = int(round(b["x"])), int(round(b["y"]))
        cid = p.get("clipBy")
        if cid in sclera_full_masks:
            mask = sclera_full_masks[cid]
            y0c, y1c = max(0, py), min(H, py + rh)
            x0c, x1c = max(0, px), min(W, px + rw)
            if y1c > y0c and x1c > x0c:
                sub_m = mask[y0c:y1c, x0c:x1c]
                arr[y0c - py:y1c - py, x0c - px:x1c - px, 3] = np.where(sub_m, arr[y0c - py:y1c - py, x0c - px:x1c - px, 3], 0)
        alpha_composite(full_arr, arr, px, py, 1.0)

    a01_dark = Image.new("RGBA", (W, H), (28, 22, 20, 255))
    a01_dark.alpha_composite(a01_rgba_pil)
    full_rgb = Image.fromarray(full_arr, "RGBA").convert("RGB")
    ov_body = Image.blend(a01_dark.convert("RGB"), full_rgb, 0.50)
    cmp_body = Image.new("RGB", (W * 3, H))
    cmp_body.paste(a01_dark.convert("RGB"), (0, 0))
    cmp_body.paste(full_rgb, (W, 0))
    cmp_body.paste(ov_body, (W * 2, 0))
    cmp_body.resize((1536, 768), Image.Resampling.LANCZOS).save(AUDIT_DIR / "compare_fullbody_vs_A01.jpg", quality=93)

    # 3) 4K Head Assembly vs Canonical B02 Side-by-Side (plus Closed-Eye & Open-Mouth checks!)
    def render_hd_head(mode: str = "neutral") -> Image.Image:
        hc = Image.new("RGBA", (ROI_W, ROI_H), (28, 22, 20, 255))
        for pid in ["back_hair", "body_inner", "neck_shadow", "bodice_overlay", "tassel_chest"]:
            p = lookup[pid]; b = p["bounds"]
            im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA").resize(
                (max(1, int(round(b["w"] * HD_S))), max(1, int(round(b["h"] * HD_S)))), Image.Resampling.LANCZOS
            )
            hc.alpha_composite(im, (int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))))

        sc_masks = {}
        for s_id in ["eye_R_sclera", "eye_L_sclera"]:
            p = lookup[s_id]; b = p["bounds"]
            im = Image.open(OUT_PARTS_DIR / f"{s_id}.png").convert("RGBA")
            mc = Image.new("L", (ROI_W, ROI_H), 0)
            mc.paste(im.split()[3], (int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))))
            sc_masks[s_id] = np.array(mc) > 82

        if mode == "closed":
            order = ["ear_R", "ear_L", "face_base", "nose", "eye_R_closed", "eye_L_closed", "mouth_closed", "brow_R", "brow_L", "hair_side_R", "hair_side_L", "hair_bangs", "flower_ornament_L", "ahoge"]
        elif mode == "open_mouth":
            order = [
                "ear_R", "ear_L", "face_base", "nose",
                "eye_R_sclera", "eye_L_sclera", "eye_R_iris", "eye_L_iris",
                "eye_R_highlight_sub", "eye_L_highlight_sub", "eye_R_highlight_main", "eye_L_highlight_main",
                "eye_R_lashes_lower", "eye_L_lashes_lower", "eye_R_lashes_upper", "eye_L_lashes_upper",
                "eye_R_crease", "eye_L_crease", "mouth_cavity", "mouth_tongue", "mouth_teeth", "mouth_lip_open",
                "brow_R", "brow_L", "hair_side_R", "hair_side_L", "hair_bangs", "flower_ornament_L", "ahoge",
            ]
        else:
            order = [
                "ear_R", "ear_L", "face_base", "nose",
                "eye_R_sclera", "eye_L_sclera", "eye_R_iris", "eye_L_iris",
                "eye_R_highlight_sub", "eye_L_highlight_sub", "eye_R_highlight_main", "eye_L_highlight_main",
                "eye_R_lashes_lower", "eye_L_lashes_lower", "eye_R_lashes_upper", "eye_L_lashes_upper",
                "eye_R_crease", "eye_L_crease", "mouth_closed",
                "brow_R", "brow_L", "hair_side_R", "hair_side_L", "hair_bangs", "flower_ornament_L", "ahoge",
            ]
        ha = np.array(hc, dtype=np.uint8)
        for pid in order:
            p = lookup[pid]; b = p["bounds"]
            rw, rh = max(1, int(round(b["w"] * HD_S))), max(1, int(round(b["h"] * HD_S)))
            im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA")
            if im.size != (rw, rh):
                im = im.resize((rw, rh), Image.Resampling.LANCZOS)
            arr = np.array(im, dtype=np.uint8)
            px, py = int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))
            cid = p.get("clipBy")
            if cid in sc_masks:
                mask = sc_masks[cid]
                y0c, y1c = max(0, py), min(ROI_H, py + rh)
                x0c, x1c = max(0, px), min(ROI_W, px + rw)
                if y1c > y0c and x1c > x0c:
                    sub_m = mask[y0c:y1c, x0c:x1c]
                    arr[y0c - py:y1c - py, x0c - px:x1c - px, 3] = np.where(sub_m, arr[y0c - py:y1c - py, x0c - px:x1c - px, 3], 0)
            alpha_composite(ha, arr, px, py, 1.0)
        return Image.fromarray(ha, "RGBA")

    hd_neu = render_hd_head("neutral")
    hd_cl = render_hd_head("closed")
    hd_om = render_hd_head("open_mouth")

    # 4-panel comparison: Canonical B02 | V9 Neutral | V9 Closed Smile | V9 Open Smile!
    b02_ref = Image.open(HEAD_DIR / "b02_head_canon_1024.png").convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    sq_crop = (int((342 - ROI_X0) * HD_S), 0, int((682 - ROI_X0) * HD_S), int(340 * HD_S))
    p1 = hd_neu.crop(sq_crop).resize((512, 512), Image.Resampling.LANCZOS).convert("RGB")
    p2 = hd_cl.crop(sq_crop).resize((512, 512), Image.Resampling.LANCZOS).convert("RGB")
    p3 = hd_om.crop(sq_crop).resize((512, 512), Image.Resampling.LANCZOS).convert("RGB")

    quad = Image.new("RGB", (2048, 512))
    quad.paste(b02_ref, (0, 0))
    quad.paste(p1, (512, 0))
    quad.paste(p2, (1024, 0))
    quad.paste(p3, (1536, 0))
    quad.save(AUDIT_DIR / "compare_4k_head_quad_v90.jpg", quality=94)

    # Also save 3-panel ruler + 50% opacity overlay comparing Canonical B02 vs V9.3 4K Head!
    ov_h = Image.blend(b02_ref, p1, 0.50)
    trip_h = Image.new("RGB", (1536, 512))
    trip_h.paste(b02_ref, (0, 0))
    trip_h.paste(p1, (512, 0))
    trip_h.paste(ov_h, (1024, 0))
    dr_h = ImageDraw.Draw(trip_h)
    for y in range(0, 512, 32):
        dr_h.line([(0, y), (1536, y)], fill=(110, 190, 255), width=1)
    for x_off in (0, 512, 1024):
        dr_h.line([(x_off + 256, 0), (x_off + 256, 512)], fill=(255, 90, 90), width=1)
    trip_h.save(AUDIT_DIR / "overlay_head_vs_B02_ruler.jpg", quality=93)

    # Also render Surprised O-mouth check for audit!
    hd_pout = render_hd_head("neutral")
    # Quick composite of mouth_pout + starry onto neutral for expression audit!
    hd_surp = Image.new("RGBA", (ROI_W, ROI_H), (28, 22, 20, 255))
    for pid in ["back_hair", "body_inner", "neck_shadow", "bodice_overlay", "tassel_chest"]:
        p = lookup[pid]; b = p["bounds"]
        im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA").resize(
            (max(1, int(round(b["w"] * HD_S))), max(1, int(round(b["h"] * HD_S)))), Image.Resampling.LANCZOS
        )
        hd_surp.alpha_composite(im, (int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))))
    sc_masks_s = {}
    for s_id in ["eye_R_sclera", "eye_L_sclera"]:
        p = lookup[s_id]; b = p["bounds"]
        im = Image.open(OUT_PARTS_DIR / f"{s_id}.png").convert("RGBA")
        mc = Image.new("L", (ROI_W, ROI_H), 0)
        mc.paste(im.split()[3], (int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))))
        sc_masks_s[s_id] = np.array(mc) > 82
    ha_s = np.array(hd_surp, dtype=np.uint8)
    for pid in [
        "ear_R", "ear_L", "face_base", "nose",
        "eye_R_sclera", "eye_L_sclera", "eye_R_iris", "eye_L_iris",
        "eye_R_highlight_sub", "eye_L_highlight_sub", "eye_R_highlight_main", "eye_L_highlight_main",
        "eye_R_starry", "eye_L_starry",
        "eye_R_lashes_lower", "eye_L_lashes_lower", "eye_R_lashes_upper", "eye_L_lashes_upper",
        "eye_R_crease", "eye_L_crease", "mouth_pout",
        "brow_R", "brow_L", "hair_side_R", "hair_side_L", "hair_bangs", "flower_ornament_L", "ahoge",
    ]:
        p = lookup[pid]; b = p["bounds"]
        rw, rh = max(1, int(round(b["w"] * HD_S))), max(1, int(round(b["h"] * HD_S)))
        im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA")
        if im.size != (rw, rh):
            im = im.resize((rw, rh), Image.Resampling.LANCZOS)
        arr = np.array(im, dtype=np.uint8)
        px, py = int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))
        cid = p.get("clipBy")
        if cid in sc_masks_s:
            mask = sc_masks_s[cid]
            y0c, y1c = max(0, py), min(ROI_H, py + rh)
            x0c, x1c = max(0, px), min(ROI_W, px + rw)
            if y1c > y0c and x1c > x0c:
                sub_m = mask[y0c:y1c, x0c:x1c]
                arr[y0c - py:y1c - py, x0c - px:x1c - px, 3] = np.where(sub_m, arr[y0c - py:y1c - py, x0c - px:x1c - px, 3], 0)
        alpha_composite(ha_s, arr, px, py, 1.0)
    p4 = Image.fromarray(ha_s, "RGBA").crop(sq_crop).resize((512, 512), Image.Resampling.LANCZOS).convert("RGB")
    expr4 = Image.new("RGB", (2048, 512))
    expr4.paste(p1, (0, 0))
    expr4.paste(p2, (512, 0))
    expr4.paste(p3, (1024, 0))
    expr4.paste(p4, (1536, 0))
    expr4.save(AUDIT_DIR / "v93_4expr_strip.jpg", quality=93)

    # Ultra-close-up 400% face/eye inspection crop!
    eye_zoom = hd_neu.crop((
        int((425 - ROI_X0) * HD_S), int((105 - ROI_Y0) * HD_S),
        int((600 - ROI_X0) * HD_S), int((230 - ROI_Y0) * HD_S),
    ))
    eye_zoom.convert("RGB").save(AUDIT_DIR / "audit_eyes_400pct_v95.png")

    # V9.4 AUDIT 1: 400% Sleeve-Under-Capelet Seam Audit (both puffed sleeves, mirroring user's 332% defect check!)
    sleeve_crop = full_rgb.crop((260, 320, 764, 520)).resize((1512, 600), Image.Resampling.NEAREST)
    sleeve_crop.save(AUDIT_DIR / "sleeve_seam_400pct.png")

    # V9.5 AUDIT 1B: Arm-Free Corset-to-Skirt Waist Seam Audit (simulating extreme ParamArm=+1.0 wide arm swing!)
    no_arm = Image.new("RGBA", (W, H), (28, 22, 20, 255))
    na_arr = np.array(no_arm, dtype=np.uint8)
    for pid in ["back_hair", "body_inner", "skirt_pleated", "bodice_overlay", "tassel_skirt"]:
        p = lookup[pid]; b = p["bounds"]
        im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA").resize((max(1, int(round(b["w"]))), max(1, int(round(b["h"])))), Image.Resampling.LANCZOS)
        alpha_composite(na_arr, np.array(im, dtype=np.uint8), int(round(b["x"])), int(round(b["y"])), 1.0)
    Image.fromarray(na_arr, "RGBA").convert("RGB").crop((320, 420, 704, 660)).resize((1152, 720), Image.Resampling.NEAREST).save(AUDIT_DIR / "waist_skirt_no_arms_audit.png")

    # V9.4 AUDIT 2: 400% Back-Hair Outer Curl Edge Audit on Dark, White & Hot Magenta!
    bh_part = Image.open(OUT_PARTS_DIR / "back_hair.png").convert("RGBA")
    bh_crop = bh_part.crop((0, int(bh_part.height * 0.35), int(bh_part.width * 0.42), int(bh_part.height * 0.95)))
    bh_big = bh_crop.resize((bh_crop.width * 2, bh_crop.height * 2), Image.Resampling.LANCZOS)
    multi = Image.new("RGB", (bh_big.width * 3, bh_big.height))
    for i_bg, col in enumerate(((26, 22, 20), (252, 252, 252), (240, 28, 210))):
        tile = Image.new("RGBA", bh_big.size, (*col, 255))
        tile.alpha_composite(bh_big)
        multi.paste(tile.convert("RGB"), (i_bg * bh_big.width, 0))
    multi.save(AUDIT_DIR / "back_hair_400pct_multi_bg.png")

    # V9.5 AUDIT 3: New Expression Delta Preview Strip (B02 Neutral | B04 Shy Hatching | B05 Puff Closed | B08 Grieved + Moist!)
    def render_v95_delta(extra_parts: list[str], mouth_pid: str) -> Image.Image:
        c = Image.new("RGBA", (ROI_W, ROI_H), (28, 22, 20, 255))
        for pid in ["back_hair", "body_inner", "neck_shadow", "bodice_overlay", "tassel_chest"]:
            p = lookup[pid]; b = p["bounds"]
            im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA").resize(
                (max(1, int(round(b["w"] * HD_S))), max(1, int(round(b["h"] * HD_S)))), Image.Resampling.LANCZOS
            )
            c.alpha_composite(im, (int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))))
        sc_m = {}
        for s_id in ["eye_R_sclera", "eye_L_sclera"]:
            p = lookup[s_id]; b = p["bounds"]
            im = Image.open(OUT_PARTS_DIR / f"{s_id}.png").convert("RGBA")
            mc = Image.new("L", (ROI_W, ROI_H), 0)
            mc.paste(im.split()[3], (int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))))
            sc_m[s_id] = np.array(mc) > 82
        ha_d = np.array(c, dtype=np.uint8)
        order = (
            ["ear_R", "ear_L", "face_base"]
            + ([x for x in extra_parts if x == "face_blush_detail"])
            + ["nose", "eye_R_sclera", "eye_L_sclera", "eye_R_iris", "eye_L_iris",
               "eye_R_highlight_sub", "eye_L_highlight_sub", "eye_R_highlight_main", "eye_L_highlight_main"]
            + ([x for x in extra_parts if x.endswith("_moist")])
            + ["eye_R_lashes_lower", "eye_L_lashes_lower", "eye_R_lashes_upper", "eye_L_lashes_upper",
               "eye_R_crease", "eye_L_crease", mouth_pid,
               "brow_R", "brow_L", "hair_side_R", "hair_side_L", "hair_bangs", "flower_ornament_L", "ahoge"]
        )
        for pid in order:
            p = lookup[pid]; b = p["bounds"]
            rw, rh = max(1, int(round(b["w"] * HD_S))), max(1, int(round(b["h"] * HD_S)))
            im = Image.open(OUT_PARTS_DIR / f"{pid}.png").convert("RGBA")
            if im.size != (rw, rh):
                im = im.resize((rw, rh), Image.Resampling.LANCZOS)
            arr = np.array(im, dtype=np.uint8)
            px, py = int(round((b["x"] - ROI_X0) * HD_S)), int(round((b["y"] - ROI_Y0) * HD_S))
            cid = p.get("clipBy")
            if cid in sc_m:
                mask = sc_m[cid]
                y0c, y1c = max(0, py), min(ROI_H, py + rh)
                x0c, x1c = max(0, px), min(ROI_W, px + rw)
                if y1c > y0c and x1c > x0c:
                    sub_m = mask[y0c:y1c, x0c:x1c]
                    arr[y0c - py:y1c - py, x0c - px:x1c - px, 3] = np.where(sub_m, arr[y0c - py:y1c - py, x0c - px:x1c - px, 3], 0)
            alpha_composite(ha_d, arr, px, py, 1.0)
        return Image.fromarray(ha_d, "RGBA").crop((
            int((415 - ROI_X0) * HD_S), int((95 - ROI_Y0) * HD_S),
            int((610 - ROI_X0) * HD_S), int((240 - ROI_Y0) * HD_S),
        )).resize((520, 386), Image.Resampling.LANCZOS).convert("RGB")

    d_neu = render_v95_delta([], "mouth_closed")
    d_shy = render_v95_delta(["face_blush_detail"], "mouth_closed")
    d_puff = render_v95_delta([], "mouth_puff_closed")
    d_grv = render_v95_delta(["eye_R_moist", "eye_L_moist"], "mouth_grieved")
    d_strip = Image.new("RGB", (520 * 4, 386))
    for i_d, img_d in enumerate((d_neu, d_shy, d_puff, d_grv)):
        d_strip.paste(img_d, (i_d * 520, 0))
    d_strip.save(AUDIT_DIR / "v95_new_deltas_strip.jpg", quality=94)

    print(f"ALL AUDIT IMAGES SAVED -> {AUDIT_DIR}")


if __name__ == "__main__":
    main()
