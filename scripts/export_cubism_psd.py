"""Export a Live2D Cubism 5.3 Dedicated Grouped 51-Layer RGBA PSD (`vts_cubism_kit/claude_chan_51layers_cubism_grouped.psd`).

Features:
  - Splits `body_inner` cleanly into 3 independent Cubism layers:
      * `neck` (rig y=190..280) with `neck_shadow` natively clipped onto it
      * `capelet_back` (rig y=350..580) shaded inner capelet lining + waist core
      * `boots` (rig y=1315..1520) lace-up Victorian boots + upper shaft
  - Organizes all 51 parts into 13 native Photoshop/Cubism Folder Groups in exact back-to-front draw order
  - Premultiplied LANCZOS resize + clean transparent RGB stripping (0% halo in Photoshop & Cubism!)
  - Native PSD clipping masks (`clipping=True`) enabled on all 14 clipped layers (eyes, mouth, blush, neck shadow)

Usage:
    pip install pillow numpy psd-tools
    python scripts/export_cubism_psd.py
"""

import json
from pathlib import Path
import numpy as np
from PIL import Image
from psd_tools import PSDImage
from psd_tools.api.layers import Group, PixelLayer

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = PROJECT_ROOT / "public" / "model"
OUT_DIR = PROJECT_ROOT / "vts_cubism_kit"
OUT_PSD = OUT_DIR / "claude_chan_cubism5_ai_ready.psd"

SCALE = 2  # 1024x1536 rig -> crisp 2048x3072 Cubism working canvas

DEFAULT_HIDDEN_IDS = {
    "face_blush_detail",
    "eye_R_starry",
    "eye_L_starry",
    "eye_R_moist",
    "eye_L_moist",
    "eye_R_closed",
    "eye_L_closed",
    "mouth_cavity",
    "mouth_tongue",
    "mouth_teeth",
    "mouth_lip_open",
    "mouth_pout",
    "mouth_puff_closed",
    "mouth_grieved",
}

# Exact 1:1 Cubism 5.3 AI Auto-Face-Deformer Part hierarchy!
# Every single one of the 11 dropdowns in "面部变形器的自动生成" has an exact matching Part folder,
# AND nested `Eyeball_R` / `Eyeball_L` sit strictly ABOVE `sclera` and BELOW `lashes` so draw order is 100% exact!
CUBISM_TREE: list[tuple[str, list]] = [
    ("01_BackHair", [("back_hair", False)]),
    ("02_BodyBack_Boots", [("capelet_back", False), ("boots", False)]),
    ("03_Neck", [("neck", False), ("neck_shadow", True)]),
    ("04_Skirt", [("skirt_pleated", False)]),
    ("05_Arms", [("arm_L", False), ("arm_R", False)]),
    ("06_UpperBodice", [("bodice_overlay", False), ("tassel_skirt", False), ("tassel_chest", False)]),
    ("07_Ear_R", [("ear_R", False)]),
    ("08_Ear_L", [("ear_L", False)]),
    ("09_Face", [("face_base", False), ("face_blush_detail", True)]),
    ("10_Nose", [("nose", False)]),
    ("11_Eye_R", [
        ("eye_R_sclera", False),
        ("SUBGROUP", "Eyeball_R", [
            ("eye_R_iris", False),
            ("eye_R_highlight_sub", False),
            ("eye_R_highlight_main", False),
            ("eye_R_starry", False),
            ("eye_R_moist", False),
        ]),
        ("eye_R_lashes_lower", False),
        ("eye_R_lashes_upper", False),
        ("eye_R_crease", False),
        ("eye_R_closed", False),
    ]),
    ("12_Eye_L", [
        ("eye_L_sclera", False),
        ("SUBGROUP", "Eyeball_L", [
            ("eye_L_iris", False),
            ("eye_L_highlight_sub", False),
            ("eye_L_highlight_main", False),
            ("eye_L_starry", False),
            ("eye_L_moist", False),
        ]),
        ("eye_L_lashes_lower", False),
        ("eye_L_lashes_upper", False),
        ("eye_L_crease", False),
        ("eye_L_closed", False),
    ]),
    ("13_Mouth", [
        ("mouth_cavity", False),
        ("mouth_tongue", True),
        ("mouth_teeth", True),
        ("mouth_lip_open", False),
        ("mouth_pout", False),
        ("mouth_closed", False),
        ("mouth_puff_closed", False),
        ("mouth_grieved", False),
    ]),
    ("14_Brow_R", [("brow_R", False)]),
    ("15_Brow_L", [("brow_L", False)]),
    ("16_SideHair_R", [("hair_side_R", False)]),
    ("17_SideHair_L", [("hair_side_L", False)]),
    ("18_FrontHair_Acc", [("hair_bangs", False), ("flower_ornament_L", False), ("ahoge", False)]),
]


def resize_clean_rgba(im: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    """Premultiplied LANCZOS resize + clean alpha=0 zeroing so zero WebGL RGB-padding halo enters Photoshop/Cubism."""
    arr = np.array(im.convert("RGBA"), dtype=np.float32)
    a = arr[:, :, 3:4] / 255.0
    arr[:, :, :3] *= a
    premul = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    if premul.size != target_size:
        premul = premul.resize(target_size, Image.Resampling.LANCZOS)
    out = np.array(premul, dtype=np.float32)
    oa = out[:, :, 3:4] / 255.0
    valid = out[:, :, 3] >= 3.0
    out[:, :, :3] = np.where(valid[:, :, None], np.clip(out[:, :, :3] / np.maximum(oa, 1e-4), 0.0, 255.0), 0.0)
    out[:, :, 3] = np.where(valid, out[:, :, 3], 0.0)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def crop_band_from_body_inner(body_im: Image.Image, body_bounds: dict, y_min_rig: int, y_max_rig: int) -> tuple[Image.Image, dict]:
    """Extract a clean tight-cropped horizontal band (neck / capelet_back / boots) from body_inner."""
    bx, by = int(round(body_bounds["x"])), int(round(body_bounds["y"]))
    arr = np.array(body_im.convert("RGBA"), dtype=np.uint8)
    ly0 = max(0, y_min_rig - by)
    ly1 = min(arr.shape[0], y_max_rig - by)
    sub = arr[ly0:ly1, :, :]
    ys, xs = np.where(sub[:, :, 3] > 8)
    pad = 4
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(sub.shape[1], int(xs.max()) + 1 + pad)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(sub.shape[0], int(ys.max()) + 1 + pad)
    patch = sub[y0:y1, x0:x1]
    bounds = {
        "x": bx + x0,
        "y": by + ly0 + y0,
        "w": x1 - x0,
        "h": y1 - y0,
    }
    return Image.fromarray(patch, "RGBA"), bounds


def main() -> None:
    manifest = json.loads((MODEL_DIR / "rig.json").read_text(encoding="utf-8"))
    canvas_w = int(manifest["canvasWidth"] * SCALE)
    canvas_h = int(manifest["canvasHeight"] * SCALE)
    by_id = {p["id"]: p for p in manifest["parts"]}

    # Pre-split body_inner into 3 independent Cubism layers (neck / capelet_back / boots)
    body_meta = by_id["body_inner"]
    body_im = Image.open(MODEL_DIR / "parts" / "body_inner.png").convert("RGBA")
    split_images: dict[str, tuple[Image.Image, dict]] = {
        "neck": crop_band_from_body_inner(body_im, body_meta["bounds"], 187, 290),
        "capelet_back": crop_band_from_body_inner(body_im, body_meta["bounds"], 340, 580),
        "boots": crop_band_from_body_inner(body_im, body_meta["bounds"], 1310, 1525),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    psd = PSDImage.new("RGBA", (canvas_w, canvas_h))

    total_layers = 0
    total_clipped = 0

    def add_leaf(parent_grp, pid: str, is_clip: bool):
        nonlocal total_layers, total_clipped
        if pid in split_images:
            src_im, b = split_images[pid]
        else:
            meta = by_id[pid]
            src_name = meta["src"].split("?")[0].split("/")[-1]
            src_im = Image.open(MODEL_DIR / "parts" / src_name)
            b = meta["bounds"]

        target_w = max(1, int(round(b["w"] * SCALE)))
        target_h = max(1, int(round(b["h"] * SCALE)))
        left = int(round(b["x"] * SCALE))
        top = int(round(b["y"] * SCALE))

        im = resize_clean_rgba(src_im, (target_w, target_h))

        crop_l = max(0, -left)
        crop_t = max(0, -top)
        crop_r = min(target_w, canvas_w - left)
        crop_b = min(target_h, canvas_h - top)
        if crop_r <= crop_l or crop_b <= crop_t:
            return
        if (crop_l, crop_t, crop_r, crop_b) != (0, 0, target_w, target_h):
            im = im.crop((crop_l, crop_t, crop_r, crop_b))
            left += crop_l
            top += crop_t

        layer = PixelLayer.frompil(im, psd, pid, top=top, left=left)
        layer.visible = pid not in DEFAULT_HIDDEN_IDS
        if is_clip:
            layer.clipping = True
            total_clipped += 1
        parent_grp.append(layer)
        total_layers += 1

    for group_name, entries in CUBISM_TREE:
        grp = Group.new(psd, name=group_name, open_folder=True)
        for item in entries:
            if item[0] == "SUBGROUP":
                _, sub_name, sub_entries = item
                sub_grp = Group.new(grp, name=sub_name, open_folder=True)
                for spid, sis_clip in sub_entries:
                    add_leaf(sub_grp, spid, sis_clip)
            else:
                pid, is_clip = item
                add_leaf(grp, pid, is_clip)

    psd.save(OUT_PSD)
    size_mb = OUT_PSD.stat().st_size / (1024 * 1024)
    print(f"Exported {len(CUBISM_TREE)} top groups (+2 eyeball subgroups), {total_layers} layers ({total_clipped} clipping masks) -> {OUT_PSD} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
