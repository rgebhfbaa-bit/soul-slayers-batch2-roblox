#!/usr/bin/env python3
"""Generate stylized Anime RPG PBR texture atlases (1024x1024) for all 24 Soul Slayers Batch 2 characters."""

import math
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = Path.home() / "SoulSlayers_Assets" / "Antigravity_Build_02"
TEX_DIR = BASE_DIR / "Textures"
SIZE = 1024


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def lerp_rgb(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_gradient_rect(draw, box, c_top, c_bot, steps=64):
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for i in range(steps):
        t0 = i / steps
        t1 = (i + 1) / steps
        yy0 = y0 + int(h * t0)
        yy1 = y0 + int(h * t1) + 1
        col = lerp_rgb(c_top, c_bot, (t0 + t1) * 0.5)
        draw.rectangle([x0, yy0, x1, min(yy1, y1)], fill=col)


def draw_fabric_folds(draw, box, base_rgb, dark_rgb, seed=1, count=12, vertical=True):
    rng = random.Random(seed)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for i in range(count):
        if vertical:
            px = x0 + int((i + 0.5) * w / count) + rng.randint(-6, 6)
            width = rng.randint(4, 14)
            col = lerp_rgb(base_rgb, dark_rgb, rng.uniform(0.35, 0.78))
            draw.polygon(
                [
                    (px - width, y0),
                    (px + width, y0),
                    (px + int(width * 0.4), y1),
                    (px - int(width * 0.4), y1),
                ],
                fill=col,
            )
            hi = lerp_rgb(base_rgb, (255, 255, 255), 0.14)
            draw.line([(px + width // 2, y0), (px + width // 4, y1)], fill=hi, width=2)
        else:
            py = y0 + int((i + 0.5) * h / count) + rng.randint(-5, 5)
            height = rng.randint(4, 12)
            col = lerp_rgb(base_rgb, dark_rgb, rng.uniform(0.35, 0.75))
            draw.rectangle([x0, py, x1, min(y1, py + height)], fill=col)


def draw_anime_hair_strands(draw, box, base_rgb, dark_rgb, hi_rgb, seed=2):
    rng = random.Random(seed)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    make_gradient_rect(draw, box, lerp_rgb(base_rgb, hi_rgb, 0.18), dark_rgb)
    for i in range(44):
        px = x0 + int(w * (i / 44.0)) + rng.randint(-4, 4)
        sw = rng.randint(3, 10)
        col = lerp_rgb(base_rgb, dark_rgb, rng.uniform(0.1, 0.75))
        draw.line([(px, y0), (px + rng.randint(-12, 12), y1)], fill=col, width=sw)
    # Iconic anime specular hair band
    band_y = y0 + int(h * 0.34)
    for i in range(28):
        px = x0 + int(w * (i / 28.0))
        bh = rng.randint(8, 22)
        draw.polygon(
            [
                (px, band_y + rng.randint(-6, 6)),
                (px + 12, band_y - 4),
                (px + 18, band_y + bh),
                (px + 4, band_y + bh + 3),
            ],
            fill=lerp_rgb(base_rgb, hi_rgb, rng.uniform(0.45, 0.8)),
        )


def draw_anime_face_zone(draw, box, skin_rgb, eye_rgb, scar=False, mask_color=None, seed=3, dark_eye=False):
    x0, y0, x1, y1 = box
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    w = x1 - x0
    h = y1 - y0
    skin_dark = lerp_rgb(skin_rgb, (90, 55, 45), 0.25)
    skin_hi = lerp_rgb(skin_rgb, (255, 240, 230), 0.22)
    make_gradient_rect(draw, box, skin_hi, skin_dark)
    # Subtle blush / jaw shading
    draw.ellipse([cx - w // 3, cy + h // 6, cx + w // 3, y1 - 8], outline=skin_dark, width=3)
    # Eyebrows & stylized eyes painted subtly for UV face zone
    ew = w // 6
    eh = h // 9
    for side in (-1, 1):
        ex = cx + side * (w // 5)
        ey = cy - h // 12
        # Eyebrow
        draw.line(
            [(ex - ew, ey - eh - 10), (ex + ew, ey - eh - (4 if side == -1 else 10))],
            fill=(28, 24, 28),
            width=6,
        )
        # Sclera
        draw.ellipse([ex - ew, ey - eh // 2, ex + ew, ey + eh // 2], fill=(242, 242, 246) if not dark_eye else (18, 18, 24))
        # Iris
        ir = eh // 2 - 2
        draw.ellipse([ex - ir, ey - ir, ex + ir, ey + ir], fill=eye_rgb)
        # Pupil
        pr = max(3, ir // 2)
        draw.ellipse([ex - pr, ey - pr, ex + pr, ey + pr], fill=(12, 10, 14))
        # Specular highlight dot
        draw.ellipse([ex - ir // 2, ey - ir // 2, ex - ir // 2 + 5, ey - ir // 2 + 5], fill=(255, 255, 255))
        # Upper lash
        draw.arc([ex - ew, ey - eh // 2, ex + ew, ey + eh // 2], 185, 355, fill=(14, 12, 16), width=5)
    # Nose & mouth
    draw.line([(cx, cy + 4), (cx - 4, cy + h // 10)], fill=skin_dark, width=3)
    draw.line([(cx - 18, cy + h // 5), (cx + 18, cy + h // 5)], fill=lerp_rgb(skin_dark, (60, 20, 25), 0.5), width=4)
    if scar:
        draw.line([(cx - w // 3, cy - h // 4), (cx + w // 10, cy + h // 4)], fill=(140, 58, 52), width=5)
        draw.line([(cx - w // 3 + 5, cy - h // 4), (cx + w // 10 + 5, cy + h // 4)], fill=(210, 130, 118), width=2)
    if mask_color:
        draw.rectangle([x0, y0, x1, y0 + h // 2], fill=hex_to_rgb(mask_color))


def generate_character_textures(spec: dict):
    char_id = spec["id"]
    category = spec["category"]
    pal = spec["palette"]
    seed = sum(ord(c) for c in char_id)

    out_dir = TEX_DIR / category / char_id
    out_dir.mkdir(parents=True, exist_ok=True)

    albedo = Image.new("RGB", (SIZE, SIZE), hex_to_rgb(pal["primary"]))
    rough = Image.new("L", (SIZE, SIZE), 165)
    metal = Image.new("L", (SIZE, SIZE), 18)
    emiss = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))

    da = ImageDraw.Draw(albedo)
    dr = ImageDraw.Draw(rough)
    dm = ImageDraw.Draw(metal)
    de = ImageDraw.Draw(emiss)

    # Quadrant / Zone Atlas Layout (matches anime_mesh_lib.py UV zone assignment)
    # Q1 (0..512, 0..512): Primary Outfit (fabric / coat / haori / armor)
    # Q2 (512..1024, 0..512): Secondary Outfit / Pants / Hakama / Cape
    # Q3 (0..512, 512..768): Skin & Face
    # Q4 (0..512, 768..1024): Hair
    # Q5 (512..1024, 512..768): Accent / Trim / Gold / Armor Metal
    # Q6 (512..1024, 768..1024): Weapon / Special / Emission Energy

    p_rgb = hex_to_rgb(pal["primary"])
    s_rgb = hex_to_rgb(pal["secondary"])
    a_rgb = hex_to_rgb(pal["accent"])
    sk_rgb = hex_to_rgb(pal["skin"])
    h_rgb = hex_to_rgb(pal["hair"])
    e_rgb = hex_to_rgb(pal["eye"])
    em_rgb = hex_to_rgb(pal.get("emission", "#000000"))
    w_rgb = hex_to_rgb(pal.get("weapon", "#B8C0CC"))

    # Q1: Primary Outfit
    p_dark = lerp_rgb(p_rgb, (10, 10, 14), 0.38)
    make_gradient_rect(da, (0, 0, 512, 512), lerp_rgb(p_rgb, (255, 255, 255), 0.08), p_dark)
    draw_fabric_folds(da, (0, 0, 512, 512), p_rgb, p_dark, seed=seed, count=14, vertical=True)
    # Trim border stripes along bottom & top
    da.rectangle([0, 466, 512, 488], fill=a_rgb)
    da.rectangle([0, 0, 512, 18], fill=a_rgb)
    dr.rectangle([0, 0, 512, 512], fill=178 if not pal.get("primary_armor") else 88)
    dm.rectangle([0, 0, 512, 512], fill=10 if not pal.get("primary_armor") else 165)

    # Q2: Secondary Outfit (Hakama / Trousers / Mantle)
    s_dark = lerp_rgb(s_rgb, (8, 8, 12), 0.42)
    make_gradient_rect(da, (512, 0, 1024, 512), lerp_rgb(s_rgb, (255, 255, 255), 0.06), s_dark)
    draw_fabric_folds(da, (512, 0, 1024, 512), s_rgb, s_dark, seed=seed + 17, count=18, vertical=True)
    da.rectangle([512, 470, 1024, 492], fill=lerp_rgb(a_rgb, s_dark, 0.2))
    dr.rectangle([512, 0, 1024, 512], fill=185)
    dm.rectangle([512, 0, 1024, 512], fill=15)

    # Q3: Pure smooth skin gradient (3D eyes, brows, nose, mouth are sculpted geometry)
    skin_dark = lerp_rgb(sk_rgb, (90, 55, 45), 0.24)
    skin_hi = lerp_rgb(sk_rgb, (255, 244, 236), 0.18)
    make_gradient_rect(da, (0, 512, 512, 768), skin_hi, skin_dark)
    if spec.get("has_scar", False):
        da.line([(160, 560), (260, 710)], fill=(150, 62, 56), width=4)
    dr.rectangle([0, 512, 512, 768], fill=168)
    dm.rectangle([0, 512, 512, 768], fill=0)

    # Q4: Hair
    h_dark = lerp_rgb(h_rgb, (8, 8, 12), 0.45)
    h_hi = lerp_rgb(h_rgb, (255, 250, 245), 0.36)
    draw_anime_hair_strands(da, (0, 768, 512, 1024), h_rgb, h_dark, h_hi, seed=seed + 47)
    dr.rectangle([0, 768, 512, 1024], fill=112)
    dm.rectangle([0, 768, 512, 1024], fill=8)

    # Q5: Accent / Armor Metal / Gold Trim
    a_dark = lerp_rgb(a_rgb, (16, 16, 20), 0.35)
    a_hi = lerp_rgb(a_rgb, (255, 255, 255), 0.28)
    make_gradient_rect(da, (512, 512, 1024, 768), a_hi, a_dark)
    for k in range(8):
        xx = 512 + k * 64
        da.line([(xx, 512), (xx, 768)], fill=a_dark, width=3)
    dr.rectangle([512, 512, 1024, 768], fill=72)
    dm.rectangle([512, 512, 1024, 768], fill=210)

    # Q6: Weapon & Energy Accents (restrained emission)
    w_dark = lerp_rgb(w_rgb, (18, 20, 26), 0.38)
    w_hi = lerp_rgb(w_rgb, (255, 255, 255), 0.35)
    make_gradient_rect(da, (512, 768, 1024, 1024), w_hi, w_dark)
    # Brushed steel streaks
    rng = random.Random(seed + 73)
    for i in range(60):
        yy = rng.randint(768, 1023)
        col = lerp_rgb(w_rgb, (255, 255, 255) if i % 2 == 0 else w_dark, 0.25)
        da.line([(512, yy), (1024, yy)], fill=col, width=1)
    dr.rectangle([512, 768, 1024, 1024], fill=58)
    dm.rectangle([512, 768, 1024, 1024], fill=232)

    # Emission map — strictly targeted & restrained
    if spec.get("emission_strength", 0.0) > 0.05 and any(c > 0 for c in em_rgb):
        # Soft emissive band in Q6 corner (for orbs, runes, edge glow, energy javelin)
        em_soft = tuple(int(c * 0.85) for c in em_rgb)
        de.rectangle([768, 768, 1024, 1024], fill=em_soft)
        emiss = emiss.filter(ImageFilter.GaussianBlur(radius=2))

    # Subtle overall softening to avoid harsh aliasing
    albedo = albedo.filter(ImageFilter.SMOOTH)

    paths = {
        "albedo": out_dir / f"{char_id}_albedo.png",
        "roughness": out_dir / f"{char_id}_roughness.png",
        "metallic": out_dir / f"{char_id}_metallic.png",
        "emission": out_dir / f"{char_id}_emission.png",
    }
    albedo.save(paths["albedo"])
    rough.save(paths["roughness"])
    metal.save(paths["metallic"])
    emiss.save(paths["emission"])
    return paths


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from character_specs import ALL_CHARACTERS

    print(f"Generating 1024x1024 textures for {len(ALL_CHARACTERS)} characters...")
    for i, spec in enumerate(ALL_CHARACTERS, 1):
        paths = generate_character_textures(spec)
        print(f"  [{i:02d}/{len(ALL_CHARACTERS)}] {spec['id']} -> {paths['albedo'].parent}")
    print("Done generating textures.")


if __name__ == "__main__":
    main()
