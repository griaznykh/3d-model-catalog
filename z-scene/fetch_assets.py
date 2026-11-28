#!/usr/bin/env python3
"""Download the CC0 Poly Haven assets used by the desk scene into scene/assets/.

Usage: python3 scene/fetch_assets.py
Idempotent: files already present are skipped.
"""
import json, os, sys, time, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
API = "https://api.polyhaven.com/files/"
UA = {"User-Agent": "desk-scene-fetcher/1.0"}

TEXTURES = {  # id: resolution
    "oak_veneer_01": "4k",      # desk top (close-up, in focus)
    "white_maple_veneer": "4k", # lighter desk top
    "plastered_wall": "2k",     # walls (out of focus)
    "laminate_floor_02": "2k",  # floor
}
TEX_MAPS = ["Diffuse", "Rough", "nor_gl"]
HDRIS = {"lythwood_room": "2k"}
MODELS = {  # id: resolution
    "desk_lamp_arm_01": "2k",
    "potted_plant_02": "2k",
    "pachira_aquatica_01": "1k",
    "office_notepads": "2k",
    "stationery_supplies": "2k",
    "ceramic_vase_01": "2k",
    "decorative_book_set_01": "1k",
    "book_encyclopedia_set_01": "1k",
    "standing_picture_frame_01": "1k",
    "round_spectacles": "2k",
    "gamepad": "2k",
    "modern_wooden_cabinet": "1k",
}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def download(url, dst, tries=5):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return
    for i in range(tries):
        try:
            return _download(url, dst)
        except OSError as e:
            print("    retry", i + 1, e)
            time.sleep(2 + 3 * i)
    raise RuntimeError("failed: " + url)


def _download(url, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    print("  ↓", os.path.relpath(dst, ROOT))
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(dst + ".part", "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    os.replace(dst + ".part", dst)


def main():
    for tid, res in TEXTURES.items():
        print("texture", tid)
        files = get_json(API + tid)
        for m in TEX_MAPS:
            info = files[m][res]
            fmt = "jpg" if "jpg" in info else "png"
            download(info[fmt]["url"], os.path.join(ROOT, "textures", tid, f"{tid}_{m}.{fmt}"))
    for hid, res in HDRIS.items():
        print("hdri", hid)
        files = get_json(API + hid)
        download(files["hdri"][res]["hdr"]["url"], os.path.join(ROOT, "hdri", f"{hid}.hdr"))
    for mid, res in MODELS.items():
        print("model", mid)
        files = get_json(API + mid)
        g = files["blend"][res]["blend"]  # native .blend: always present, Cycles-ready materials
        base = os.path.join(ROOT, "models", mid)
        download(g["url"], os.path.join(base, f"{mid}.blend"))
        for rel, inc in g.get("include", {}).items():
            download(inc["url"], os.path.join(base, rel))
    print("done")


if __name__ == "__main__":
    sys.exit(main())
