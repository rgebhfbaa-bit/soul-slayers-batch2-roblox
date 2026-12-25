#!/usr/bin/env python3
"""Update manifest.json, index.html (with embedded Roblox R6 preview images),
and create SoulSlayers_RobloxR6_Batch2.zip after building all 24 Roblox R6 models.
"""

import base64
import io
import json
import re
import zipfile
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent.parent
BUILD_LOG = BASE_DIR / "Reports" / "build_log_roblox_all.json"
MANIFEST_OUT = REPO_DIR / "manifest.json"
INDEX_IN = REPO_DIR / "index.html"
INDEX_OUT = REPO_DIR / "index.html"
ZIP_OUT = REPO_DIR / "SoulSlayers_RobloxR6_Batch2.zip"


def human_size(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    return f"{num_bytes / 1024:.0f} KB"


def img_to_data_uri(img_path: Path, max_dim: int = 440, quality: int = 86) -> str:
    im = Image.open(img_path).convert("RGB")
    im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def main():
    build_results = json.loads(BUILD_LOG.read_text(encoding="utf-8"))
    by_id = {r["id"]: r for r in build_results}

    # Update manifest.json
    manifest_src = BASE_DIR / "manifest.json"
    if manifest_src.exists():
        manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
    else:
        manifest = {"assets": []}

    manifest["style"] = "Roblox R6 Stylized (SmoothPlastic + 2D Anime Faces)"
    manifest["package"] = "SoulSlayers_RobloxR6_Batch2.zip"
    if isinstance(manifest.get("assets"), list):
        for a in manifest["assets"]:
            r = by_id.get(a.get("id"))
            if r:
                a["body_triangles"] = r["body_triangles"]
                a["weapon_triangles"] = r["weapon_triangles"]
                a["total_with_weapon"] = r["total_with_weapon"]
                a["materials"] = r["materials"]
                a["style"] = "Roblox R6 Stylized"
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    manifest_src.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Update index.html MODELS array with fresh Roblox R6 previews and stats
    html = INDEX_IN.read_text(encoding="utf-8")
    m = re.search(r"const MODELS = (\[.*?\]);", html, flags=re.S)
    if not m:
        raise RuntimeError("Could not find 'const MODELS = [...];' in index.html")

    models = json.loads(m.group(1))
    for item in models:
        cid = item["id"]
        r = by_id.get(cid)
        if not r:
            continue
        cat = r["category"]
        prev_p = BASE_DIR / "Previews" / f"{cid}.png"
        blend_p = BASE_DIR / cat / f"{cid}.blend"
        fbx_p = BASE_DIR / cat / f"{cid}.fbx"
        glb_p = BASE_DIR / cat / f"{cid}.glb"

        item["bodyTris"] = r["body_triangles"]
        item["weaponTris"] = r["weapon_triangles"]
        item["totalTris"] = r["total_with_weapon"]
        item["mats"] = r["materials"]
        item["img"] = img_to_data_uri(prev_p)
        item["style"] = "Roblox R6"

        if "files" in item and isinstance(item["files"], dict):
            for k, p in (("blend", blend_p), ("fbx", fbx_p), ("glb", glb_p), ("preview", prev_p)):
                if k in item["files"] and isinstance(item["files"][k], dict) and p.exists():
                    item["files"][k]["size"] = human_size(p.stat().st_size)
                    item["files"][k]["bytes"] = p.stat().st_size
                elif k in item["files"] and p.exists():
                    item["files"][k] = human_size(p.stat().st_size)

    new_models_js = "const MODELS = " + json.dumps(models, ensure_ascii=False) + ";"
    html = html[: m.start()] + new_models_js + html[m.end() :]

    # Update Arabic header badges & description cleanly to reflect Roblox R6 style
    html = html.replace("R6 Ready • 24/24 Blender QC", "Roblox R6 Style • 24/24 Ready")
    html = html.replace(
        "معرض معاينة مجسمات الدفعة الثانية",
        "معرض معاينة مجسمات روبلوكس R6 — الدفعة الثانية",
    )
    html = html.replace(
        "Soul Slayers • Batch 2",
        "Soul Slayers • Roblox R6 Batch 2",
    )
    html = html.replace(
        "ملف HTML مستقل يعمل بدون إنترنت — يحتوي على صور المعاينة المدمجة، أعداد المضلعات، أجزاء R6، الـ Motor6D، وBlender Actions لجميع الـ 24 نموذجاً.",
        "نسخة ستايل روبلوكس (R6 SmoothPlastic + وجوه أنمي 2D نظيفة) لجميع الـ 24 نموذجاً مع أعداد المضلعات الخفيفة، أجزاء R6، وصلات Motor6D، وملفات FBX/GLB/BLEND الجاهزة لـ Roblox Studio.",
    )
    html = html.replace("فحص Blender", "ستايل روبلوكس")

    # Add a clean download button bar for the Roblox R6 zip right under the notice
    if "SoulSlayers_RobloxR6_Batch2.zip" not in html:
        html = html.replace(
            "~/SoulSlayers_Assets/Antigravity_Build_02/",
            '<a href="SoulSlayers_RobloxR6_Batch2.zip" download class="px-3 py-1.5 rounded-lg font-semibold text-white bg-indigo-600 hover:bg-indigo-500 no-underline">⬇ تحميل حزمة روبلوكس ZIP</a>',
        )

    INDEX_OUT.write_text(html, encoding="utf-8")
    (BASE_DIR / "preview.html").write_text(html, encoding="utf-8")

    # Package clean ZIP (Bosses, StoryNPCs, Weapons, Textures, Previews, Reports, Scripts, manifest.json, preview.html, README.md)
    skip_dirs = {"__pycache__"}
    skip_exts = {".blend1"}
    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(BASE_DIR.rglob("*")):
            if not p.is_file():
                continue
            if any(part in skip_dirs for part in p.parts):
                continue
            if p.suffix in skip_exts:
                continue
            arc = Path("Antigravity_Build_02") / p.relative_to(BASE_DIR)
            zf.write(p, arcname=str(arc))

    print(f"Updated index.html ({human_size(INDEX_OUT.stat().st_size)})")
    print(f"Updated manifest.json")
    print(f"Created {ZIP_OUT.name} ({human_size(ZIP_OUT.stat().st_size)})")


if __name__ == "__main__":
    main()
