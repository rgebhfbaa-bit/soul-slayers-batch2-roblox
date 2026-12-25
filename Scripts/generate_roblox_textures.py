#!/usr/bin/env python3
"""Generate clean, smooth Roblox R6 stylized textures (1024x1024 atlas + crisp 512x512 2D anime face)
for all 24 Soul Slayers Batch 2 characters.

Zero ribbed noise, smooth plastic Roblox aesthetic, expressive 2D anime faces.
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
TEX_DIR = BASE_DIR / "Textures"
SIZE = 1024


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def lerp_rgb(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def smooth_grad(draw, box, c_top, c_bot, steps=48):
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for i in range(steps):
        t0 = i / steps
        t1 = (i + 1) / steps
        yy0 = y0 + int(h * t0)
        yy1 = min(y1, y0 + int(h * t1) + 1)
        col = lerp_rgb(c_top, c_bot, (t0 + t1) * 0.5)
        draw.rectangle([x0, yy0, x1, yy1], fill=col)


def draw_roblox_anime_face(spec: dict, size: int = 512) -> Image.Image:
    """Draw a crisp, expressive classic Roblox anime face (like Blox Fruits / Type Soul / Peroxide)."""
    pal = spec["palette"]
    skin_rgb = hex_to_rgb(pal["skin"])
    eye_rgb = hex_to_rgb(pal["eye"])
    hair_rgb = hex_to_rgb(pal["hair"])
    dark_sclera = spec.get("dark_sclera", False)
    has_scar = spec.get("has_scar", False)
    has_eyepatch = spec.get("has_eyepatch", False)
    has_mustache = spec.get("has_mustache", False)
    has_beard = spec.get("has_beard", False)
    has_jaw_mask = spec.get("has_jaw_mask", False)
    char_id = spec["id"]

    # Render at 2x for crisp anti-aliased lines
    S = size * 2
    img = Image.new("RGB", (S, S), skin_rgb)
    d = ImageDraw.Draw(img)

    # Very soft skin vertical gradient (classic clean Roblox face tone)
    skin_top = lerp_rgb(skin_rgb, (255, 246, 240), 0.12)
    skin_bot = lerp_rgb(skin_rgb, (165, 115, 95), 0.12)
    smooth_grad(d, (0, 0, S, S), skin_top, skin_bot, steps=64)

    cx = S // 2
    cy = int(S * 0.54)
    line_col = (22, 20, 26)
    brow_col = lerp_rgb(hair_rgb, (16, 14, 18), 0.45)

    # Subtle cheeks tint (only for friendly NPCs, not bosses)
    if spec["category"] != "Bosses" and sum(skin_rgb) > 360 and not dark_sclera:
        blush = lerp_rgb(skin_rgb, (235, 130, 130), 0.16)
        for side in (-1, 1):
            bx = cx + side * int(S * 0.23)
            by = cy + int(S * 0.08)
            d.ellipse([bx - 38, by - 14, bx + 38, by + 14], fill=blush)

    # Determine expression vibe
    is_boss = spec["category"] == "Bosses"
    fierce = is_boss or "Zaraki" in char_id or "Grimmjow" in char_id or "Yhwach" in char_id
    calm = any(k in char_id for k in ("Byakuya", "Urahara", "Archivist", "Aizen", "Ulquiorra"))

    # Eyes
    ew = int(S * 0.105)
    eh = int(S * 0.072) if (fierce or calm) else int(S * 0.088)
    eye_dx = int(S * 0.168)
    eye_y = cy - int(S * 0.04)

    for side in (-1, 1):
        # Skip right eye (viewer's left = side -1) if Kenpachi eyepatch covers it
        if has_eyepatch and side == -1:
            continue
        ex = cx + side * eye_dx

        # Sclera shape (clean stylized anime almond)
        sclera_col = (20, 20, 26) if dark_sclera else (248, 250, 252)
        top_lift = int(eh * (0.28 if fierce else 0.12))
        pts = [
            (ex - ew, eye_y - int(eh * (0.55 if side == 1 else 0.15)) if fierce else eye_y - int(eh * 0.35)),
            (ex, eye_y - eh - top_lift * 0),
            (ex + ew, eye_y - int(eh * (0.15 if side == 1 else 0.55)) if fierce else eye_y - int(eh * 0.35)),
            (ex + int(ew * 0.85), eye_y + int(eh * 0.72)),
            (ex, eye_y + eh),
            (ex - int(ew * 0.85), eye_y + int(eh * 0.72)),
        ]
        d.polygon(pts, fill=sclera_col, outline=line_col)

        # Iris (large, crisp, expressive Roblox anime eye)
        ir_x = int(eh * 0.68)
        ir_y = int(eh * 0.86)
        eye_dark = lerp_rgb(eye_rgb, (10, 10, 16), 0.45)
        eye_hi = lerp_rgb(eye_rgb, (255, 255, 255), 0.42)
        d.ellipse([ex - ir_x, eye_y - ir_y + 4, ex + ir_x, eye_y + ir_y + 4], fill=eye_rgb)
        # Inner bright crescent at bottom of iris
        d.pieslice([ex - ir_x + 8, eye_y - ir_y + 12, ex + ir_x - 8, eye_y + ir_y], 20, 160, fill=eye_hi)
        # Dark top iris rim
        d.arc([ex - ir_x, eye_y - ir_y + 4, ex + ir_x, eye_y + ir_y + 4], 190, 350, fill=eye_dark, width=10)
        # Pupil
        pr = max(8, int(ir_x * 0.46))
        d.ellipse([ex - pr, eye_y - pr + 4, ex + pr, eye_y + pr + 4], fill=(12, 10, 16))
        # Crisp glossy anime highlights
        hx = ex - int(ir_x * 0.38)
        hy = eye_y - int(ir_y * 0.32)
        d.ellipse([hx - 14, hy - 14, hx + 14, hy + 14], fill=(255, 255, 255))
        d.ellipse([ex + int(ir_x * 0.25) - 6, eye_y + int(ir_y * 0.22) - 6,
                   ex + int(ir_x * 0.25) + 6, eye_y + int(ir_y * 0.22) + 6], fill=(255, 255, 255))

        # Thick iconic upper lash line
        d.line([
            (ex - ew - 8, eye_y - int(eh * (0.42 if side == 1 else 0.72)) if fierce else eye_y - int(eh * 0.4)),
            (ex, eye_y - eh - 2),
            (ex + ew + 8, eye_y - int(eh * (0.72 if side == 1 else 0.42)) if fierce else eye_y - int(eh * 0.4)),
        ], fill=line_col, width=16)

        # Clean Eyebrow
        brow_y = eye_y - eh - int(S * 0.048)
        inner_drop = int(S * 0.026) if fierce else int(S * 0.008)
        outer_lift = int(S * 0.012) if fierce else 0
        if side == -1:
            d.line([(ex - ew - 8, brow_y - outer_lift), (ex + ew, brow_y + inner_drop)], fill=brow_col, width=16)
        else:
            d.line([(ex - ew, brow_y + inner_drop), (ex + ew + 8, brow_y - outer_lift)], fill=brow_col, width=16)

    # Kenpachi scar (clean bold diagonal line)
    if has_scar:
        d.line([(cx - int(S * 0.24), eye_y - int(S * 0.14)), (cx - int(S * 0.11), cy + int(S * 0.12))],
               fill=(138, 56, 50), width=14)
        d.line([(cx - int(S * 0.24) + 5, eye_y - int(S * 0.14)), (cx - int(S * 0.11) + 5, cy + int(S * 0.12))],
               fill=(206, 130, 120), width=5)

    # Kenpachi eyepatch (clean Roblox matte black strap + patch)
    if has_eyepatch:
        ex = cx - eye_dx
        d.line([(0, eye_y - int(S * 0.06)), (S, eye_y - int(S * 0.20))], fill=(18, 18, 22), width=28)
        d.ellipse([ex - ew - 18, eye_y - eh - 22, ex + ew + 18, eye_y + eh + 24], fill=(22, 22, 28), outline=(42, 42, 50), width=8)

    # Ulquiorra green tear streaks
    if "Ulquiorra" in char_id:
        for side in (-1, 1):
            ex = cx + side * eye_dx
            d.line([(ex, eye_y + eh), (ex, cy + int(S * 0.25))], fill=(38, 138, 92), width=16)

    # Classic minimal Roblox mouth (no creepy 3D nose!)
    mouth_y = cy + int(S * 0.14)
    if "Grimmjow" in char_id or "Zaraki" in char_id:
        # Confident Roblox anime smirk / grin
        d.arc([cx - 72, mouth_y - 42, cx + 78, mouth_y + 28], 10, 162, fill=line_col, width=12)
    elif "Aizen" in char_id or "Urahara" in char_id:
        # Smooth calm smirk
        d.arc([cx - 60, mouth_y - 34, cx + 64, mouth_y + 20], 18, 155, fill=line_col, width=10)
    elif is_boss:
        # Serious sharp mouth
        d.line([(cx - 52, mouth_y + 4), (cx + 52, mouth_y - 2)], fill=line_col, width=11)
    else:
        # Friendly subtle smile
        d.arc([cx - 52, mouth_y - 30, cx + 52, mouth_y + 18], 15, 165, fill=line_col, width=10)

    # Mustache & beard (Yhwach)
    if has_mustache:
        m_col = lerp_rgb(hair_rgb, (14, 12, 18), 0.25)
        d.polygon([
            (cx, mouth_y - 34),
            (cx - 108, mouth_y + 8),
            (cx - 82, mouth_y + 26),
            (cx, mouth_y - 6),
            (cx + 82, mouth_y + 26),
            (cx + 108, mouth_y + 8),
        ], fill=m_col)
    if has_beard:
        m_col = lerp_rgb(hair_rgb, (14, 12, 18), 0.25)
        d.polygon([
            (cx - 104, mouth_y + 38),
            (cx + 104, mouth_y + 38),
            (cx + 76, S - 40),
            (cx, S - 10),
            (cx - 76, S - 40),
        ], fill=m_col)

    # Grimmjow jaw mask (clean stylized white bone jaw piece)
    if has_jaw_mask:
        mask_col = (242, 245, 250)
        d.polygon([
            (cx + 26, mouth_y - 6),
            (cx + 210, mouth_y - 32),
            (cx + 230, mouth_y + 34),
            (cx + 120, mouth_y + 52),
            (cx + 42, mouth_y + 24),
        ], fill=mask_col, outline=line_col)
        for t in range(3):
            tx = cx + 70 + t * 44
            d.line([(tx, mouth_y - 14), (tx - 6, mouth_y + 36)], fill=(180, 186, 198), width=6)

    # Slight extra smooth downsample
    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_character_textures(spec: dict):
    char_id = spec["id"]
    category = spec["category"]
    pal = spec["palette"]

    out_dir = TEX_DIR / category / char_id
    out_dir.mkdir(parents=True, exist_ok=True)

    p_rgb = hex_to_rgb(pal["primary"])
    s_rgb = hex_to_rgb(pal["secondary"])
    a_rgb = hex_to_rgb(pal["accent"])
    sk_rgb = hex_to_rgb(pal["skin"])
    h_rgb = hex_to_rgb(pal["hair"])
    em_rgb = hex_to_rgb(pal.get("emission", "#000000"))
    w_rgb = hex_to_rgb(pal.get("weapon", "#C8D0DC"))

    albedo = Image.new("RGB", (SIZE, SIZE), p_rgb)
    rough = Image.new("L", (SIZE, SIZE), 158)   # Smooth Roblox Plastic (~0.62)
    metal = Image.new("L", (SIZE, SIZE), 0)
    emiss = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))

    da = ImageDraw.Draw(albedo)
    dr = ImageDraw.Draw(rough)
    dm = ImageDraw.Draw(metal)
    de = ImageDraw.Draw(emiss)

    # CLEAN ROBLOX ATLAS LAYOUT (matches UV_ZONES in roblox_mesh_lib.py)
    # Top-left    (0..512,   0..512)   -> primary outfit (smooth gradient + subtle clean hem stripe)
    # Top-right   (512..1024,0..512)   -> secondary outfit / pants / haori / cape
    # Mid-left    (0..512,   512..768) -> smooth clean skin
    # Bot-left    (0..512,   768..1024)-> smooth clean hair (with subtle anime gloss band)
    # Mid-right   (512..1024,512..768) -> accent / trim / belt / armor metal
    # Bot-right   (512..768, 768..1024)-> weapon metal/blade
    # Bot-far-r   (768..1024,768..1024)-> emissive energy / orb / glow accent

    # Q1: Primary Outfit (smooth clean plastic — NO ribbed stripes!)
    p_hi = lerp_rgb(p_rgb, (255, 255, 255), 0.10)
    p_lo = lerp_rgb(p_rgb, (16, 18, 24), 0.18)
    smooth_grad(da, (0, 0, 512, 512), p_hi, p_lo)
    da.rectangle([0, 476, 512, 496], fill=a_rgb)
    dr.rectangle([0, 0, 512, 512], fill=152 if not pal.get("primary_armor") else 108)
    dm.rectangle([0, 0, 512, 512], fill=0 if not pal.get("primary_armor") else 95)

    # Q2: Secondary Outfit (smooth clean hakama / coat / haori)
    s_hi = lerp_rgb(s_rgb, (255, 255, 255), 0.08)
    s_lo = lerp_rgb(s_rgb, (16, 18, 24), 0.16)
    smooth_grad(da, (512, 0, 1024, 512), s_hi, s_lo)
    da.rectangle([512, 476, 1024, 496], fill=lerp_rgb(a_rgb, s_lo, 0.25))
    dr.rectangle([512, 0, 1024, 512], fill=162)
    dm.rectangle([512, 0, 1024, 512], fill=0)

    # Q3: Clean Skin
    sk_hi = lerp_rgb(sk_rgb, (255, 246, 240), 0.10)
    sk_lo = lerp_rgb(sk_rgb, (150, 105, 88), 0.12)
    smooth_grad(da, (0, 512, 512, 768), sk_hi, sk_lo)
    dr.rectangle([0, 512, 512, 768], fill=160)
    dm.rectangle([0, 512, 512, 768], fill=0)

    # Q4: Clean Stylized Hair (smooth gradient + soft Roblox anime sheen band)
    h_hi = lerp_rgb(h_rgb, (255, 252, 248), 0.24)
    h_lo = lerp_rgb(h_rgb, (12, 12, 16), 0.28)
    smooth_grad(da, (0, 768, 512, 1024), h_hi, h_lo)
    da.rectangle([0, 845, 512, 875], fill=lerp_rgb(h_rgb, (255, 255, 255), 0.22))
    albedo = albedo.filter(ImageFilter.SMOOTH_MORE)
    da = ImageDraw.Draw(albedo)
    dr.rectangle([0, 768, 512, 1024], fill=128)
    dm.rectangle([0, 768, 512, 1024], fill=0)

    # Q5: Accent / Trim / Gold / Armor
    a_hi = lerp_rgb(a_rgb, (255, 255, 255), 0.22)
    a_lo = lerp_rgb(a_rgb, (18, 18, 22), 0.22)
    smooth_grad(da, (512, 512, 1024, 768), a_hi, a_lo)
    dr.rectangle([512, 512, 1024, 768], fill=92)
    dm.rectangle([512, 512, 1024, 768], fill=145)

    # Q6a: Weapon Blade
    w_hi = lerp_rgb(w_rgb, (255, 255, 255), 0.30)
    w_lo = lerp_rgb(w_rgb, (24, 28, 36), 0.24)
    smooth_grad(da, (512, 768, 768, 1024), w_hi, w_lo)
    dr.rectangle([512, 768, 768, 1024], fill=72)
    dm.rectangle([512, 768, 768, 1024], fill=185)

    # Q6b: Energy / Glow Accent
    em_bright = lerp_rgb(em_rgb, (255, 255, 255), 0.16)
    smooth_grad(da, (768, 768, 1024, 1024), em_bright, em_rgb)
    dr.rectangle([768, 768, 1024, 1024], fill=55)
    dm.rectangle([768, 768, 1024, 1024], fill=10)
    if spec.get("emission_strength", 0.0) > 0.05 and any(c > 0 for c in em_rgb):
        de.rectangle([768, 768, 1024, 1024], fill=em_rgb)

    paths = {
        "albedo": out_dir / f"{char_id}_albedo.png",
        "roughness": out_dir / f"{char_id}_roughness.png",
        "metallic": out_dir / f"{char_id}_metallic.png",
        "emission": out_dir / f"{char_id}_emission.png",
        "face": out_dir / f"{char_id}_face.png",
    }
    albedo.save(paths["albedo"])
    rough.save(paths["roughness"])
    metal.save(paths["metallic"])
    emiss.save(paths["emission"])

    face_img = draw_roblox_anime_face(spec, size=512)
    face_img.save(paths["face"])
    return paths


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(SCRIPT_DIR))
    from character_specs import ALL_CHARACTERS

    for s in ALL_CHARACTERS:
        generate_character_textures(s)
    print(f"Generated clean Roblox R6 textures + faces for {len(ALL_CHARACTERS)} characters.")
