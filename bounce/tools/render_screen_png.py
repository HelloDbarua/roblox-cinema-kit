"""Standalone host-Python 2D diegetic screen PNG renderer (called by bounce/render/cinema_fx.py).

Avoids requiring Pillow inside Blender's bundled Python environment.
Usage: python bounce/tools/render_screen_png.py <spec_json_path> <out_png_path>
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def render(spec, out_path):
    W, H = spec.get("px", [1024, 576])
    bg = spec.get("bg", "#090d16")
    accent = spec.get("accent", "#3b82f6")
    title = spec.get("title", "")
    big = spec.get("big", "")
    banner = spec.get("banner", "")
    lines = spec.get("lines") or []
    kind = spec.get("screen_kind", "darkweb")

    img = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(img)

    winf = os.environ.get("WINDIR", r"C:\Windows") + r"\Fonts"
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    font_cands = [
        os.path.join(root, "assets", "fonts", "Montserrat-800.ttf"),
        os.path.join(winf, "arialbd.ttf"),
        os.path.join(winf, "seguisb.ttf"),
    ]
    fpath = next((p for p in font_cands if os.path.exists(p)), None)

    def fnt(sz):
        return ImageFont.truetype(fpath, max(12, int(sz))) if fpath else ImageFont.load_default()

    if kind == "darkweb":
        if title:
            d.text((W * 0.5, H * 0.16), title, font=fnt(H * 0.13), fill="#ffffff", anchor="mm")
        if big:
            d.text((W * 0.5, H * 0.48), str(big), font=fnt(H * 0.38), fill=accent, anchor="mm")
        if banner:
            d.rectangle((0, int(H * 0.74), W, int(H * 0.94)), fill=accent)
            d.text((W * 0.5, H * 0.84), banner, font=fnt(H * 0.095), fill="#ffffff", anchor="mm")
    elif kind == "timer":
        d.rectangle((16, 16, W - 16, H - 16), outline=accent, width=6)
        d.text((W * 0.5, H * 0.50), str(big or "0:30"), font=fnt(H * 0.55), fill=accent, anchor="mm")
        if title:
            d.text((W * 0.5, H * 0.15), title, font=fnt(H * 0.12), fill="#f87171", anchor="mm")
    elif kind == "radar":
        cx, cy = W // 2, int(H * 0.52)
        for r in (int(min(W, H) * 0.16), int(min(W, H) * 0.30), int(min(W, H) * 0.42)):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline="#ef4444", width=5)
        d.line((cx - W * 0.4, cy, cx + W * 0.4, cy), fill="#334155", width=3)
        d.line((cx, cy - H * 0.38, cx, cy + H * 0.38), fill="#334155", width=3)
        d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill="#ef4444")
        d.text((W * 0.5, H * 0.11), title or "HE IS HERE", font=fnt(H * 0.11), fill="#f87171", anchor="mm")
        if banner:
            d.text((W * 0.5, H * 0.90), banner, font=fnt(H * 0.08), fill="#e2e8f0", anchor="mm")
    elif kind == "chat":
        d.rectangle((0, 0, W, int(H * 0.12)), fill="#111827")
        d.text((28, H * 0.06), title or "#squad-chat", font=fnt(H * 0.065), fill="#94a3b8", anchor="lm")
        cols = ("#f59e0b", "#38bdf8", "#a78bfa", "#34d399")
        for idx, ln in enumerate(lines[:9] or ["leo: clutch win", "darius: no way", "todd: wait what?", "priya: gg"]):
            y = int(H * (0.20 + idx * 0.085))
            d.ellipse((24, y - 16, 56, y + 16), fill=cols[idx % len(cols)])
            d.text((76, y), ln, font=fnt(H * 0.052), fill="#e2e8f0", anchor="lm")
    elif kind == "call":
        d.text((W * 0.5, H * 0.16), title or "9:00", font=fnt(H * 0.08), fill="#94a3b8", anchor="mm")
        d.text((W * 0.5, H * 0.30), big or "Ruby", font=fnt(H * 0.14), fill="#ffffff", anchor="mm")
        d.text((W * 0.5, H * 0.42), banner or "Incoming Call...", font=fnt(H * 0.065), fill="#cbd5e1", anchor="mm")
        r = int(min(W, H) * 0.11)
        d.ellipse((W * 0.28 - r, H * 0.78 - r, W * 0.28 + r, H * 0.78 + r), fill="#ef4444")
        d.ellipse((W * 0.72 - r, H * 0.78 - r, W * 0.72 + r, H * 0.78 + r), fill="#22c55e")
    else:
        if title:
            d.text((W * 0.5, H * 0.28), title, font=fnt(H * 0.15), fill="#ffffff", anchor="mm")
        if big:
            d.text((W * 0.5, H * 0.62), str(big), font=fnt(H * 0.22), fill=accent, anchor="mm")

    if spec.get("led_grid"):
        step = max(6, W // 128)
        for x in range(0, W, step):
            d.line((x, 0, x, H), fill=(0, 0, 0, 90), width=1)
        for y in range(0, H, step):
            d.line((0, y, W, y), fill=(0, 0, 0, 90), width=1)

    img.convert("RGB").save(out_path)
    return out_path


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1], encoding="utf8"))
    render(spec, sys.argv[2])
