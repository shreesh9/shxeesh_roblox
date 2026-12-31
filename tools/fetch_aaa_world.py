"""Download & cache free CC0 PBR .gltf 3D assets from Poly Haven into assets/aaa_glb/<asset_id>/.

All models are 100% CC0 (copyright-free, zero API key required) and include full PBR
albedo, normal, and roughness maps for Blender 5.x EEVEE/Cycles rendering.

Usage:
    python tools/fetch_aaa_world.py [--res 1k]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "aaa_glb")
HDR = {"User-Agent": "shxeesh-world-builder/1.0"}

# Curated AAA asset pack covering Castle, Town Facades, Streets, Luxury Interiors & Nature
AAA_ASSETS = [
    # ---- Buildings, Castle & Street Infrastructure ----
    "modular_fort_01",
    "large_castle_door",
    "large_iron_gate",
    "modular_urban_apartments_facade",
    "modular_factory_facade",
    "modular_fire_escape",
    "modular_chainlink_fence",
    "street_lamp_01",
    "street_lamp_02",
    "fire_hydrant",
    "stone_fire_pit",
    # ---- Nature & Trees ----
    "fir_tree_01",
    "island_tree_01",
    "fern_02",
    "potted_plant_01",
    "potted_plant_02",
    "planter_box_01",
    # ---- Town Cafe, Props & Hero Furnishings ----
    "CoffeeCart_01",
    "CashRegister_01",
    "CoffeeTable_01",
    "WoodenTable_02",
    "WoodenChair_01",
    "SchoolChair_01",
    "Sofa_01",
    "ArmChair_01",
    "modern_arm_chair_01",
    "dining_table",
    "metal_office_desk",
    # ---- Luxury Interior, Chandeliers & Story Tech ----
    "GothicBed_01",
    "ClassicNightstand_01",
    "GothicCabinet_01",
    "ClassicConsole_01",
    "Chandelier_01",
    "chinese_chandelier",
    "desk_lamp_arm_01",
    "Lantern_01",
    "classic_laptop",
    "Television_01",
    "boombox",
    "fancy_picture_frame_01",
    "antique_ceramic_vase_01",
    "book_encyclopedia_set_01",
]


def _get_json(url):
    req = urllib.request.Request(url, headers=HDR)
    return json.loads(urllib.request.urlopen(req, timeout=25).read())


def _download_file(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    req = urllib.request.Request(url, headers=HDR)
    data = urllib.request.urlopen(req, timeout=45).read()
    with open(dst, "wb") as f:
        f.write(data)


def fetch_one(asset_id, res="1k"):
    dst_dir = os.path.join(OUT_DIR, asset_id)
    gltf_path = os.path.join(dst_dir, f"{asset_id}.gltf")
    if os.path.exists(gltf_path) and os.path.exists(os.path.join(dst_dir, ".complete")):
        return asset_id, "cached"
    try:
        files = _get_json(f"https://api.polyhaven.com/files/{asset_id}")
        g = files.get("gltf", {})
        pick = g.get(res) or next(iter(g.values()), None)
        if not pick or "gltf" not in pick:
            return asset_id, "no_gltf"
        main_url = pick["gltf"]["url"]
        _download_file(main_url, gltf_path)
        for rel_path, info in (pick["gltf"].get("include") or {}).items():
            rel_clean = rel_path.replace("/", os.sep)
            _download_file(info["url"], os.path.join(dst_dir, rel_clean))
        with open(os.path.join(dst_dir, ".complete"), "w") as f:
            f.write(res)
        return asset_id, "downloaded"
    except Exception as e:
        return asset_id, f"err:{e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default="1k")
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        results = list(ex.map(lambda a: fetch_one(a, args.res), AAA_ASSETS))
    ok = [r for r in results if r[1] in ("cached", "downloaded")]
    bad = [r for r in results if r[1] not in ("cached", "downloaded")]
    print(f"AAA_GLB_READY {len(ok)}/{len(AAA_ASSETS)} ok; failed={bad}")


if __name__ == "__main__":
    main()
