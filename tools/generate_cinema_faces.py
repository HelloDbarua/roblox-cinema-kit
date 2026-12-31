"""Generate the bespoke @Ferds_world-inspired 2D anime/cartoon face decal pack (assets/generated/faces_cinema/).

Draws crisp supersampled (2048 -> 512 px) transparent RGBA PNG decals sized cleanly to Roblox R6 head UVs:
thick black-ink double-ringed eyes with specular highlights, soft cheek blushes, expressive eyebrows,
anime sweatdrops, diagonal blush lines, forehead anger veins, vertical stress lines, spiral dizzy eyes,
X-X knockout eyes, deadpan dot eyes, shaded villain grins, and blinking closed eyes.

Run: python tools/generate_cinema_faces.py
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "generated", "faces_cinema")
S = 2048          # supersampled canvas -> downsampled 4x to 512x512 for razor-clean anti-aliased ink
FINAL = 512
INK = (18, 18, 22, 255)
WHITE = (255, 255, 255, 255)
BLUSH = (244, 152, 154, 130)
BLUSH_DEEP = (238, 112, 126, 175)
TONGUE = (224, 98, 110, 255)
TEAR = (126, 212, 246, 230)
SWEAT = (130, 215, 250, 240)
VEIN = (220, 56, 62, 255)
SHADOW_TOP = (16, 20, 34, 155)


def new_canvas():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def _circle(d, cx, cy, r, fill=None, outline=None, width=0):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=width)


def _blush_cheeks(img, strong=False, lines=False):
    ov = new_canvas()
    d = ImageDraw.Draw(ov)
    col = BLUSH_DEEP if strong else BLUSH
    for cx in (int(S * 0.27), int(S * 0.73)):
        cy = int(S * 0.61)
        d.ellipse((cx - 115, cy - 52, cx + 115, cy + 52), fill=col)
    ov = ov.filter(ImageFilter.GaussianBlur(24))
    img.alpha_composite(ov)
    if lines:
        d2 = ImageDraw.Draw(img)
        for cx in (int(S * 0.27), int(S * 0.73)):
            cy = int(S * 0.61)
            for dx in (-48, 0, 48):
                d2.line((cx + dx - 16, cy + 32, cx + dx + 18, cy - 32), fill=(228, 86, 102, 220), width=14)


def _anime_eye_ring(d, cx, cy, r=155, pupil_r=78, off=(0, 0), shine=True, ring_w=30):
    """Signature @Ferds_world double-ringed expressive cartoon eye (like Ruby/Leo wide eyes)."""
    _circle(d, cx, cy, r, fill=WHITE, outline=INK, width=ring_w)
    px, py = cx + off[0], cy + off[1]
    _circle(d, px, py, pupil_r, fill=INK)
    if shine:
        _circle(d, px - pupil_r * 0.34, py - pupil_r * 0.34, max(14, pupil_r * 0.30), fill=WHITE)
        _circle(d, px + pupil_r * 0.28, py + pupil_r * 0.30, max(8, pupil_r * 0.14), fill=WHITE)


def _half_lid_eye(d, cx, cy, rx=145, ry=105, off=(0, 12), lid_y=-24, side=1, smirk=True):
    """Signature Leo smug/half-lidded eye (V3 00:19): bold top eyelid + rounded bottom iris."""
    # Draw white sclera + pupil clipped under straight/angled upper lid
    box = (cx - rx, cy - ry, cx + rx, cy + ry)
    d.pieslice(box, start=0, end=180, fill=WHITE, outline=INK, width=26)
    # Upper flat-ish half
    top_y = cy + lid_y
    d.rectangle((cx - rx + 6, top_y, cx + rx - 6, cy + 4), fill=WHITE)
    # Pupil sitting right under the top lid
    px, py = cx + off[0], top_y + 44 + off[1] * 0.4
    _circle(d, px, py, 54, fill=INK)
    _circle(d, px - 18, py - 14, 16, fill=WHITE)
    # Crisp bottom arc & thick top eyelid bar
    d.arc(box, start=0, end=180, fill=INK, width=28)
    tilt = 14 * side if smirk else 0
    d.line((cx - rx - 14, top_y - tilt, cx + rx + 14, top_y + tilt), fill=INK, width=34)


def _brow(d, cx, cy, w=135, angle_deg=0, thick=28, curve=0):
    a = math.radians(angle_deg)
    dx, dy = math.cos(a) * w, math.sin(a) * w
    if abs(curve) < 1:
        d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=INK, width=thick)
        _circle(d, cx - dx, cy - dy, thick // 2, fill=INK)
        _circle(d, cx + dx, cy + dy, thick // 2, fill=INK)
    else:
        pts = []
        for i in range(17):
            u = i / 16.0
            t = (u - 0.5) * 2
            bx = cx + t * dx
            by = cy + t * dy - curve * (1 - t * t)
            pts.append((bx, by))
        d.line(pts, fill=INK, width=thick, joint="curve")
        for p in (pts[0], pts[-1]):
            _circle(d, p[0], p[1], thick // 2, fill=INK)


def _smile(d, cx, cy, rx=130, ry=85, width=30, start=18, end=162):
    d.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=start, end=end, fill=INK, width=width)


def _frown(d, cx, cy, rx=120, ry=72, width=30):
    d.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=200, end=340, fill=INK, width=width)


def _sweatdrop(d, x, y, sc=1.0):
    pts = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        r_x = 46 * sc * (1.0 - 0.35 * math.sin(a))
        px = x + math.cos(a) * r_x * (0.65 if math.sin(a) < 0 else 1.0)
        py = y + math.sin(a) * 85 * sc
        pts.append((px, py))
    # Teardrop polygon
    drop = [(x, y - 92 * sc), (x + 48 * sc, y + 18 * sc), (x + 44 * sc, y + 58 * sc),
            (x, y + 84 * sc), (x - 44 * sc, y + 58 * sc), (x - 48 * sc, y + 18 * sc)]
    d.polygon(drop, fill=SWEAT, outline=INK)
    d.line(drop + [drop[0]], fill=INK, width=int(14 * sc), joint="curve")
    _circle(d, x - 14 * sc, y + 26 * sc, 13 * sc, fill=WHITE)


def _anger_vein(d, cx, cy, r=52):
    w = 18
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pts = [(cx + sx * r, cy + sy * 16), (cx + sx * 20, cy + sy * 20), (cx + sx * 16, cy + sy * r)]
        d.line(pts, fill=VEIN, width=w, joint="curve")


def _stress_lines(d, cx, cy):
    """Anime vertical panic hatch lines between eyes (V1 11:39, V2 07:34)."""
    for dx in (-44, -22, 0, 22, 44):
        h = 56 if abs(dx) < 30 else 38
        d.line((cx + dx, cy - h, cx + dx, cy + h), fill=(30, 30, 40, 210), width=9)


def _face_shadow_top(img):
    """Dramatic anime shadow gradient across forehead/eyes for villain reveals (V1 Zero 10:44)."""
    sh = new_canvas()
    d = ImageDraw.Draw(sh)
    for y in range(int(S * 0.10), int(S * 0.56)):
        u = (y - S * 0.10) / (S * 0.46)
        alpha = int(175 * (1 - u) ** 1.4)
        d.line((0, y, S, y), fill=(12, 16, 30, alpha))
    img.alpha_composite(sh)


def make_all():
    os.makedirs(OUT, exist_ok=True)
    LX, RX = int(S * 0.34), int(S * 0.66)
    EY = int(S * 0.46)
    MY = int(S * 0.72)
    CX = S // 2

    def save(name, img):
        # Match Roblox R6 head face-decal UV coverage (eyes spanning ~18%-82% width, matching assets/generated/faces/)
        pad_x, pad_top, pad_bot = int(S * 0.16), int(S * 0.14), int(S * 0.88)
        cropped = img.crop((pad_x, pad_top, S - pad_x, pad_bot))
        out = cropped.resize((FINAL, FINAL), Image.Resampling.LANCZOS)
        out.save(os.path.join(OUT, name + ".png"))

    # 1. neutral (clean classic Ferds friendly eyes)
    im = new_canvas(); _blush_cheeks(im)
    d = ImageDraw.Draw(im)
    _anime_eye_ring(d, LX, EY, r=125, pupil_r=64)
    _anime_eye_ring(d, RX, EY, r=125, pupil_r=64)
    _brow(d, LX, EY - 170, 95, -5, 22, curve=12)
    _brow(d, RX, EY - 170, 95, 5, 22, curve=12)
    _smile(d, CX, MY - 35, 95, 58, 28)
    save("neutral", im)

    # 2. happy / joy
    for nm, open_m in (("happy", False), ("joy", True), ("grin", True)):
        im = new_canvas(); _blush_cheeks(im, strong=open_m)
        d = ImageDraw.Draw(im)
        if nm == "joy":
            # ^ ^ warm closed-eye arcs (V1/V2/V3)
            for ex in (LX, RX):
                d.arc((ex - 115, EY - 85, ex + 115, EY + 105), start=200, end=340, fill=INK, width=32)
        else:
            _anime_eye_ring(d, LX, EY, r=138, pupil_r=72)
            _anime_eye_ring(d, RX, EY, r=138, pupil_r=72)
        _brow(d, LX, EY - 185, 95, -10, 22, curve=18)
        _brow(d, RX, EY - 185, 95, 10, 22, curve=18)
        if open_m:
            d.pieslice((CX - 150, MY - 110, CX + 150, MY + 115), start=0, end=180, fill=INK, outline=INK, width=22)
            d.pieslice((CX - 100, MY - 30, CX + 100, MY + 105), start=0, end=180, fill=TONGUE)
            if nm == "grin":
                d.rectangle((CX - 125, MY - 6, CX + 125, MY + 36), fill=WHITE)
                d.line((CX - 148, MY - 4, CX + 148, MY - 4), fill=INK, width=24)
        else:
            _smile(d, CX, MY - 45, 118, 72, 30)
        save(nm, im)

    # 3. smug (Leo half-lidded signature smirk, V3 00:19)
    im = new_canvas()
    d = ImageDraw.Draw(im)
    _half_lid_eye(d, LX, EY, rx=142, ry=98, off=(18, 6), lid_y=-18, side=-1)
    _half_lid_eye(d, RX, EY, rx=142, ry=98, off=(18, 6), lid_y=-18, side=1)
    _brow(d, LX, EY - 150, 105, 8, 24)
    _brow(d, RX, EY - 168, 105, -10, 24, curve=12)
    d.arc((CX - 125, MY - 95, CX + 135, MY + 55), start=18, end=142, fill=INK, width=32)
    save("smug", im)

    # 4. smirk_side (Ruby final stinger side-eye smirk, V1 13:41)
    im = new_canvas(); _blush_cheeks(im)
    d = ImageDraw.Draw(im)
    _half_lid_eye(d, LX, EY, rx=138, ry=96, off=(42, 4), lid_y=-12, side=0, smirk=False)
    _half_lid_eye(d, RX, EY, rx=138, ry=96, off=(42, 4), lid_y=-12, side=0, smirk=False)
    _brow(d, LX, EY - 150, 95, 2, 22)
    _brow(d, RX, EY - 150, 95, -2, 22)
    _smile(d, CX + 10, MY - 42, 82, 52, 28, start=10, end=165)
    save("smirk_side", im)

    # 5. manic_stare (Ruby eerie quiet wide-eyed stare, V1 00:36)
    im = new_canvas(); _blush_cheeks(im)
    d = ImageDraw.Draw(im)
    _anime_eye_ring(d, LX, EY, r=168, pupil_r=88, ring_w=32)
    _anime_eye_ring(d, RX, EY, r=168, pupil_r=88, ring_w=32)
    _brow(d, LX, EY - 205, 118, 0, 26)
    _brow(d, RX, EY - 205, 118, 0, 26)
    d.ellipse((CX - 54, MY - 24, CX + 54, MY + 26), fill=INK)
    save("manic_stare", im)

    # 6. shock & panic_blush (pinpoint pupils + stress lines + open O mouth, V1 11:39 / V3 00:20)
    for nm, do_blush in (("shock", False), ("panic_blush", True), ("terror", False)):
        im = new_canvas()
        if do_blush:
            _blush_cheeks(im, strong=True, lines=True)
        d = ImageDraw.Draw(im)
        pr = 20 if nm == "terror" else 28
        _anime_eye_ring(d, LX, EY, r=158, pupil_r=pr, shine=False, ring_w=30)
        _anime_eye_ring(d, RX, EY, r=158, pupil_r=pr, shine=False, ring_w=30)
        _stress_lines(d, CX, EY - 30)
        _brow(d, LX, EY - 205, 100, -24, 24, curve=18)
        _brow(d, RX, EY - 205, 100, 24, 24, curve=18)
        mh = 105 if nm == "terror" else 76
        mw = 72 if nm == "terror" else 56
        d.ellipse((CX - mw, MY - mh, CX + mw, MY + mh), fill=INK)
        d.pieslice((CX - mw + 14, MY - 15, CX + mw - 14, MY + mh - 10), start=0, end=180, fill=TONGUE)
        if nm == "terror":
            _sweatdrop(d, int(S * 0.84), int(S * 0.28), sc=1.0)
        save(nm, im)

    # 7. angry & furious / furious_vein
    for nm, vein in (("angry", False), ("furious", True), ("furious_vein", True)):
        im = new_canvas()
        d = ImageDraw.Draw(im)
        _anime_eye_ring(d, LX, EY + 14, r=132, pupil_r=52, off=(0, -8), shine=True, ring_w=28)
        _anime_eye_ring(d, RX, EY + 14, r=132, pupil_r=52, off=(0, -8), shine=True, ring_w=28)
        # Sharp angled angry brow slabs cutting over top of eyes
        _brow(d, LX + 18, EY - 135, 138, 24, 34)
        _brow(d, RX - 18, EY - 135, 138, -24, 34)
        if vein:
            _anger_vein(d, int(S * 0.80), int(S * 0.24), r=56)
            # Gritted teeth rectangle
            d.rounded_rectangle((CX - 138, MY - 56, CX + 138, MY + 56), radius=28, fill=WHITE, outline=INK, width=26)
            d.line((CX - 132, MY, CX + 132, MY), fill=INK, width=16)
            for gx in (-70, 0, 70):
                d.line((CX + gx, MY - 52, CX + gx, MY + 52), fill=INK, width=14)
        else:
            _frown(d, CX, MY + 30, 118, 62, 30)
        save(nm, im)

    # 8. scream (stretched rectangular anime shout)
    im = new_canvas()
    d = ImageDraw.Draw(im)
    for ex, sgn in ((LX, 1), (RX, -1)):
        # > < clenched anime eyes
        d.line((ex - 95, EY - 68, ex + 85 * sgn, EY), fill=INK, width=34)
        d.line((ex - 95, EY + 68, ex + 85 * sgn, EY), fill=INK, width=34) if sgn == 1 else None
    # Fix right eye < cleanly
    im = new_canvas()
    d = ImageDraw.Draw(im)
    d.line(((LX - 85, EY - 68), (LX + 75, EY), (LX - 85, EY + 68)), fill=INK, width=34, joint="curve")
    d.line(((RX + 85, EY - 68), (RX - 75, EY), (RX + 85, EY + 68)), fill=INK, width=34, joint="curve")
    d.rounded_rectangle((CX - 170, MY - 115, CX + 170, MY + 120), radius=46, fill=INK, outline=INK, width=20)
    d.rounded_rectangle((CX - 142, MY - 92, CX + 142, MY - 32), radius=14, fill=WHITE)
    d.pieslice((CX - 120, MY - 10, CX + 120, MY + 110), start=0, end=180, fill=TONGUE)
    save("scream", im)

    # 9. pain (clenched > < eyes + gritted teeth, V3 00:12 Leo ducking feathers)
    im = new_canvas()
    d = ImageDraw.Draw(im)
    d.line(((LX - 82, EY - 56), (LX + 72, EY), (LX - 82, EY + 56)), fill=INK, width=30, joint="curve")
    d.line(((RX + 82, EY - 56), (RX - 72, EY), (RX + 82, EY + 56)), fill=INK, width=30, joint="curve")
    d.rounded_rectangle((CX - 126, MY - 48, CX + 126, MY + 48), radius=26, fill=WHITE, outline=INK, width=24)
    d.line((CX - 120, MY, CX + 120, MY), fill=INK, width=14)
    for gx in (-60, 0, 60):
        d.line((CX + gx, MY - 44, CX + gx, MY + 44), fill=INK, width=12)
    save("pain", im)

    # 10. cry / sob / teary / sad
    for nm, heavy in (("sad", False), ("teary", False), ("cry", True), ("sob", True)):
        im = new_canvas(); _blush_cheeks(im, strong=heavy)
        d = ImageDraw.Draw(im)
        _anime_eye_ring(d, LX, EY, r=142, pupil_r=76, off=(0, 10))
        _anime_eye_ring(d, RX, EY, r=142, pupil_r=76, off=(0, 10))
        _brow(d, LX, EY - 178, 105, -24, 24)
        _brow(d, RX, EY - 178, 105, 24, 24)
        if nm in ("teary", "cry", "sob"):
            for ex in (LX, RX):
                _circle(d, ex - 45, EY + 105, 36, fill=TEAR)
                if heavy:
                    d.rounded_rectangle((ex - 55, EY + 115, ex + 55, MY + 130), radius=34, fill=TEAR)
        if nm == "sob":
            d.ellipse((CX - 110, MY - 70, CX + 110, MY + 85), fill=INK)
            d.pieslice((CX - 82, MY - 10, CX + 82, MY + 80), start=0, end=180, fill=TONGUE)
        else:
            _frown(d, CX, MY + 36, 105, 58, 28)
        save(nm, im)

    # 11. worried & sweat
    for nm in ("worried", "sweat"):
        im = new_canvas()
        d = ImageDraw.Draw(im)
        _anime_eye_ring(d, LX, EY, r=132, pupil_r=54, off=(10, 6))
        _anime_eye_ring(d, RX, EY, r=132, pupil_r=54, off=(10, 6))
        _brow(d, LX, EY - 176, 102, -22, 24)
        _brow(d, RX, EY - 176, 102, 22, 24)
        # Wavy anxious mouth
        pts = [(CX - 110 + i * 22, MY + (18 if i % 2 else -18)) for i in range(11)]
        d.line(pts, fill=INK, width=26, joint="curve")
        _sweatdrop(d, int(S * 0.83), int(S * 0.30), sc=0.95)
        save(nm, im)

    # 12. evil / shadow_villain (V1 Zero 10:44 shadowed anime villain grin)
    for nm in ("evil", "shadow_villain"):
        im = new_canvas()
        if nm == "shadow_villain":
            _face_shadow_top(im)
        d = ImageDraw.Draw(im)
        _half_lid_eye(d, LX, EY, rx=142, ry=92, off=(0, 8), lid_y=-14, side=1)
        _half_lid_eye(d, RX, EY, rx=142, ry=92, off=(0, 8), lid_y=-14, side=-1)
        _brow(d, LX + 10, EY - 125, 130, 22, 30)
        _brow(d, RX - 10, EY - 125, 130, -22, 30)
        # Wide sinister teeth grin
        d.pieslice((CX - 185, MY - 125, CX + 185, MY + 115), start=5, end=175, fill=WHITE, outline=INK, width=26)
        for gx in (-100, -50, 0, 50, 100):
            d.line((CX + gx, MY - 8, CX + gx, MY + 92), fill=INK, width=12)
        d.line((CX - 185, MY - 8, CX + 185, MY - 8), fill=INK, width=26)
        save(nm, im)

    # 13. deadpan (V2 Kim Jong-un 'I meant to do that' •_•)
    im = new_canvas()
    d = ImageDraw.Draw(im)
    _circle(d, LX + 35, EY + 10, 42, fill=INK)
    _circle(d, RX - 35, EY + 10, 42, fill=INK)
    d.line((CX - 88, MY, CX + 88, MY), fill=INK, width=26)
    save("deadpan", im)
    save("blank", im)

    # 14. dizzy (spiral eyes, V1 12:02 / V3 02:56)
    im = new_canvas()
    d = ImageDraw.Draw(im)
    for ex in (LX, RX):
        pts = []
        for k in range(110):
            a = k * 0.22
            r = 12 + k * 1.42
            pts.append((ex + math.cos(a) * r, EY + math.sin(a) * r))
        d.line(pts, fill=INK, width=22, joint="curve")
    pts = [(CX - 105 + i * 21, MY + (22 if i % 2 else -22)) for i in range(11)]
    d.line(pts, fill=INK, width=26, joint="curve")
    save("dizzy", im)

    # 15. knockout_xx (V1 Butcher run over by Mom X X)
    im = new_canvas()
    d = ImageDraw.Draw(im)
    for ex in (LX, RX):
        d.line((ex - 92, EY - 92, ex + 92, EY + 92), fill=INK, width=32)
        d.line((ex + 92, EY - 92, ex - 92, EY + 92), fill=INK, width=32)
    d.ellipse((CX - 55, MY - 38, CX + 55, MY + 42), fill=INK)
    save("knockout_xx", im)

    # 16. talk (expressive open-oval speaking decal)
    im = new_canvas(); _blush_cheeks(im)
    d = ImageDraw.Draw(im)
    _anime_eye_ring(d, LX, EY, r=132, pupil_r=66)
    _anime_eye_ring(d, RX, EY, r=132, pupil_r=66)
    _brow(d, LX, EY - 176, 98, -6, 22, curve=12)
    _brow(d, RX, EY - 176, 98, 6, 22, curve=12)
    d.ellipse((CX - 84, MY - 56, CX + 84, MY + 66), fill=INK)
    d.pieslice((CX - 62, MY - 4, CX + 62, MY + 58), start=0, end=180, fill=TONGUE)
    save("talk", im)

    # 17. sleep / blink (closed peaceful eyes — also used for 3-frame blinks!)
    for nm, mouth_o in (("sleep", True), ("blink", False), ("closed_smile", False)):
        im = new_canvas()
        if nm != "sleep":
            _blush_cheeks(im)
        d = ImageDraw.Draw(im)
        for ex in (LX, RX):
            if nm == "closed_smile":
                d.arc((ex - 105, EY - 70, ex + 105, EY + 90), start=200, end=340, fill=INK, width=30)
            else:
                d.arc((ex - 108, EY - 45, ex + 108, EY + 70), start=15, end=165, fill=INK, width=30)
        if mouth_o:
            d.ellipse((CX - 42, MY - 32, CX + 42, MY + 36), fill=INK)
        else:
            _smile(d, CX, MY - 40, 92, 54, 28)
        save(nm, im)

    # 18. sus / blushing / love / peek (keep full compatibility with story-kit face names)
    im = new_canvas()
    d = ImageDraw.Draw(im)
    _half_lid_eye(d, LX, EY, rx=135, ry=88, off=(40, 2), lid_y=-16, side=0, smirk=False)
    _half_lid_eye(d, RX, EY, rx=135, ry=88, off=(40, 2), lid_y=-16, side=0, smirk=False)
    _brow(d, LX, EY - 140, 108, 6, 26)
    _brow(d, RX, EY - 155, 108, -14, 26)
    d.line((CX - 82, MY + 6, CX + 82, MY - 10), fill=INK, width=28)
    save("sus", im)

    im = new_canvas(); _blush_cheeks(im, strong=True, lines=True)
    d = ImageDraw.Draw(im)
    _anime_eye_ring(d, LX, EY, r=138, pupil_r=72)
    _anime_eye_ring(d, RX, EY, r=138, pupil_r=72)
    _smile(d, CX, MY - 36, 95, 55, 28)
    save("blushing", im)
    save("love", im)
    save("peek", im)

    print("Generated %d cinema faces -> %s" % (len(os.listdir(OUT)), OUT))


if __name__ == "__main__":
    make_all()
