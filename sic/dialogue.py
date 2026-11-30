"""SIC dialogue-style Short: a student and 'Lumi' (lantern-robot guide) talk; animated info cards explain the scholarship.
Usage: python3 dialogue.py spec.json out.mp4
"""
import json, math, os, sys, subprocess
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.signal import resample_poly

SPEC = json.load(open(sys.argv[1])); OUT = sys.argv[2]
W, H, FPS, SR = 1080, 1920, 30, 48000
HERE = os.path.dirname(os.path.abspath(__file__))
FD = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(FD + n, s)
def SERIF(s):
    f = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf", s)
    try: f.set_variation_by_name("Bold")
    except Exception: pass
    return f
EMOF = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
TEAL = (14, 38, 46); TEAL2 = (22, 58, 68); LINE = (60, 120, 130); CREAM = (244, 232, 205)
GOLD = (255, 200, 70); RED = (214, 52, 40); GREEN = (60, 200, 140); WHITE = (255, 255, 255); INK = (20, 24, 32)
VOICES = {"S": ("am_puck", 1.05), "L": ("bf_emma", 1.05)}
GAP = 0.25

# ---------------- voice ----------------
from kokoro_onnx import Kokoro
K = Kokoro(os.path.join(HERE, "kokoro.onnx"), os.path.join(HERE, "voices.bin"))
LINES = SPEC["lines"]; clips = []
for ln in LINES:
    v, sp = VOICES[ln["who"]]
    a, sr = K.create(ln["say"], voice=v, speed=sp, lang="en-us")
    clips.append(resample_poly(a, SR // 1000, sr // 1000))
starts, t = [], 0.6
for c in clips:
    starts.append(t); t += len(c) / SR + GAP
END_T = t; TOTAL = END_T + 3.2; NF = int(TOTAL * FPS)
# amplitude envelope per frame for mouth animation
amp = np.zeros(NF + 2); who_at = [None] * (NF + 2)
for i, c in enumerate(clips):
    f0 = int(starts[i] * FPS)
    for k in range(int(len(c) / SR * FPS)):
        seg = c[int(k * SR / FPS): int((k + 1) * SR / FPS)]
        if f0 + k < len(amp):
            amp[f0 + k] = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0; who_at[f0 + k] = LINES[i]["who"]
amp = amp / (amp.max() + 1e-9)

# ---------------- audio mix ----------------
N = int(TOTAL * SR); voice = np.zeros(N)
for i, c in enumerate(clips):
    j = int(starts[i] * SR); voice[j:j + len(c)] += c[:max(0, N - j)]
tt = np.arange(N) / SR; music = np.zeros(N); bpm = 88; beat = 60 / bpm; bar = 4 * beat
chords = [[220, 277.2, 329.6], [185, 220, 277.2], [246.9, 293.7, 370], [196, 246.9, 293.7]]
for k in range(int(TOTAL / bar) + 1):
    ch = chords[k % 4]; i0 = int(k * bar * SR); n = min(N - i0, int(bar * SR))
    if n <= 0: break
    x = np.arange(n) / SR; env = np.minimum(1, x / 0.4) * np.minimum(1, (bar - x) / 0.4)
    music[i0:i0 + n] += sum(np.sin(2 * np.pi * f * x) * 0.1 + 0.03 * np.sin(2 * np.pi * 2 * f * x) for f in ch) * env
    for b4 in range(8):  # soft plucks
        j = int((k * bar + b4 * beat / 2) * SR); m = int(0.25 * SR); xx = np.arange(m) / SR
        if j + m < N: music[j:j + m] += 0.12 * np.sin(2 * np.pi * ch[b4 % 3] * 2 * xx) * np.exp(-xx * 12)
music /= np.abs(music).max()
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same"); duck = 1 - 0.6 * np.clip(venv / 0.04, 0, 1)
mix = voice + music * 0.13 * duck
mix[-int(SR * 1.0):] *= np.linspace(1, 0, int(SR * 1.0)); mix /= max(1, np.abs(mix).max() / 0.95)
sf.write("/tmp/dlg_mix.wav", np.stack([mix, mix], 1), SR)

# ---------------- helpers ----------------
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def eback(x):
    x = min(max(x, 0), 1); c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
_ec = {}
def emoji(e, size):
    if (e, size) not in _ec:
        im = Image.new("RGBA", (200, 150)); ImageDraw.Draw(im).text((10, 5), e, font=EMOF, embedded_color=True)
        im = im.crop(im.getbbox()); r = size / max(im.size)
        _ec[(e, size)] = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    return _ec[(e, size)]
def spaced(d, xy, text, font, fill, spacing=6, anchor_center=True):
    w = sum(d.textlength(c, font=font) for c in text) + spacing * (len(text) - 1)
    x, y = xy; x = x - w / 2 if anchor_center else x
    for c in text: d.text((x, y), c, font=font, fill=fill); x += d.textlength(c, font=font) + spacing

# ---------------- static scene (night street in China) ----------------
rng = np.random.default_rng(8)
def scene_base():
    im = Image.new("RGB", (W, H), (10, 12, 30)); d = ImageDraw.Draw(im)
    for y in range(0, H):  # sky gradient
        k = y / H; d.line((0, y, W, y), fill=(int(10 + 30 * k), int(12 + 14 * k), int(34 + 20 * k)))
    im = im.convert("RGBA"); d = ImageDraw.Draw(im)
    wins = []
    x = -20
    while x < W:  # traditional-style buildings with curved roofs
        w = int(rng.integers(150, 240)); top = int(rng.integers(820, 1060)); col = tuple(int(c) for c in rng.integers(40, 70, 3))
        d.rectangle((x, top, x + w, 1560), fill=(col[0] + 20, col[1], col[2]))
        d.polygon([(x - 25, top), (x + w + 25, top), (x + w - 10, top - 45), (x + 10, top - 45)], fill=(28, 22, 30))
        d.line((x - 25, top, x - 40, top - 18), fill=(28, 22, 30), width=8); d.line((x + w + 25, top, x + w + 40, top - 18), fill=(28, 22, 30), width=8)
        for yy in range(top + 40, 1500, 95):
            for xx in range(x + 25, x + w - 50, 70):
                wins.append((xx, yy, rng.random()))
        x += w + int(rng.integers(5, 25))
    d.rectangle((0, 1560, W, H), fill=(26, 24, 34))  # street
    for k in range(0, W, 120): d.rectangle((k, 1700, k + 60, 1708), fill=(60, 56, 70))
    # bench
    d.rounded_rectangle((150, 1520, 700, 1550), radius=8, fill=(92, 58, 38)); d.rounded_rectangle((150, 1430, 700, 1460), radius=8, fill=(92, 58, 38))
    for lx in (180, 660): d.rectangle((lx, 1550, lx + 18, 1640), fill=(40, 30, 28))
    # posters on wall
    d.rectangle((40, 1250, 150, 1390), fill=CREAM); d.text((52, 1262), "PhD\nSCHOLAR\nSHIP", font=F("Inter-Black.otf", 22), fill=RED)
    return im, wins
SCENE, WINS = scene_base()
LANT = [(120, 980), (520, 900), (960, 1000)]

def draw_scene(t):
    im = SCENE.copy(); d = ImageDraw.Draw(im)
    for (x, y, p) in WINS:
        on = math.sin(t * 0.6 + p * 50) > -0.5
        d.rectangle((x, y, x + 34, y + 48), fill=(255, 196, 110, 230) if on else (70, 55, 50, 255))
    g = Image.new("RGBA", (W, H)); gd = ImageDraw.Draw(g)
    for (x, y) in LANT:
        yy = y + 6 * math.sin(t * 1.5 + x); gd.ellipse((x - 80, yy - 80, x + 80, yy + 80), fill=(255, 90, 40, 90))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(30))); d = ImageDraw.Draw(im)
    for (x, y) in LANT:
        yy = y + 6 * math.sin(t * 1.5 + x)
        d.line((x, y - 140, x, yy - 40), fill=(40, 30, 30), width=3)
        d.ellipse((x - 34, yy - 42, x + 34, yy + 42), fill=(220, 40, 30)); d.rectangle((x - 20, yy - 50, x + 20, yy - 40), fill=GOLD); d.rectangle((x - 20, yy + 40, x + 20, yy + 48), fill=GOLD)
    return im

# ---------------- characters ----------------
def draw_student(im, t, fi):
    d = ImageDraw.Draw(im); talking = who_at[fi] == "S"; a = amp[fi] if talking else 0
    bob = 3 * math.sin(t * 2); cx, cy = 400, 1200 + bob
    SK = (176, 122, 88); HAIR = (30, 24, 22); SW = (34, 100, 110); PANTS = (40, 44, 60)
    # legs
    d.rounded_rectangle((330, 1500, 390, 1700), radius=24, fill=PANTS); d.rounded_rectangle((410, 1500, 470, 1700), radius=24, fill=PANTS)
    d.rounded_rectangle((316, 1690, 396, 1730), radius=18, fill=(240, 240, 240)); d.rounded_rectangle((404, 1690, 484, 1730), radius=18, fill=(240, 240, 240))
    # torso
    d.rounded_rectangle((300, cy + 70, 500, 1520), radius=60, fill=SW)
    d.line((400, cy + 110, 400, 1500), fill=(28, 86, 96), width=4)
    # laptop
    d.rounded_rectangle((330, 1440, 500, 1470), radius=6, fill=(170, 175, 185)); d.polygon([(350, 1440), (480, 1440), (470, 1360), (360, 1360)], fill=(60, 64, 76))
    # arms (right arm gestures while talking)
    d.line((320, cy + 110, 300, 1360, 360, 1440), fill=SW, width=46, joint="curve")
    ang = (0.6 + 0.35 * math.sin(t * 6)) if talking else 0.0
    ex, ey = 480 + 40 * math.sin(ang), 1330 - 90 * math.sin(ang)
    d.line((480, cy + 110, 500, 1300, ex, ey if talking else 1440), fill=SW, width=46, joint="curve")
    d.ellipse((ex - 24, (ey if talking else 1440) - 24, ex + 24, (ey if talking else 1440) + 24), fill=SK)
    d.ellipse((336, 1416, 384, 1464), fill=SK)
    # head
    d.rounded_rectangle((385, cy + 40, 415, cy + 80), radius=8, fill=SK)
    d.ellipse((cx - 70, cy - 80, cx + 70, cy + 70), fill=SK)
    d.chord((cx - 74, cy - 92, cx + 74, cy + 40), 180, 360, fill=HAIR)  # hair / beanie
    d.chord((cx - 62, cy - 10, cx + 62, cy + 76), 0, 180, fill=(52, 38, 32))  # beard
    blink = (fi % 110) < 4
    for ex2 in (cx - 26, cx + 26):
        if blink: d.line((ex2 - 9, cy - 6, ex2 + 9, cy - 6), fill=INK, width=4)
        else: d.ellipse((ex2 - 7, cy - 14, ex2 + 7, cy), fill=INK)
        d.line((ex2 - 14, cy - 30, ex2 + 12, cy - 33), fill=HAIR, width=6)
    mo = 4 + 18 * a
    d.ellipse((cx - 16, cy + 22, cx + 16, cy + 22 + mo), fill=(70, 30, 30))

def draw_lumi(im, t, fi):
    talking = who_at[fi] == "L"; a = amp[fi] if talking else 0
    cx, cy = 800, 1180 + 18 * math.sin(t * 1.6)
    g = Image.new("RGBA", (W, H)); ImageDraw.Draw(g).ellipse((cx - 190, cy - 190, cx + 190, cy + 190), fill=(255, 80, 30, 70 + int(60 * a)))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(40))); d = ImageDraw.Draw(im)
    # tassel
    sw = 18 * math.sin(t * 2.2)
    d.line((cx, cy + 150, cx + sw, cy + 230), fill=GOLD, width=6)
    for k in range(-2, 3): d.line((cx + sw + k * 6, cy + 230, cx + sw * 1.2 + k * 7, cy + 290), fill=GOLD, width=4)
    # lantern body
    d.ellipse((cx - 150, cy - 135, cx + 150, cy + 135), fill=(214, 44, 32))
    for k in (-100, -50, 50, 100):
        d.arc((cx - abs(k) - 20, cy - 135, cx + abs(k) + 20, cy + 135), 90 if k < 0 else 270, 270 if k < 0 else 90, fill=(170, 28, 22), width=5)
    d.rounded_rectangle((cx - 70, cy - 160, cx + 70, cy - 125), radius=10, fill=GOLD)
    d.rounded_rectangle((cx - 70, cy + 125, cx + 70, cy + 160), radius=10, fill=GOLD)
    d.line((cx, cy - 160, cx, cy - 230), fill=GOLD, width=5)
    # face screen
    d.rounded_rectangle((cx - 95, cy - 70, cx + 95, cy + 70), radius=46, fill=(16, 18, 26))
    blink = ((fi + 40) % 130) < 4
    for ex in (cx - 40, cx + 40):
        if blink: d.line((ex - 16, cy - 12, ex + 16, cy - 12), fill=(255, 220, 140), width=6)
        else: d.rounded_rectangle((ex - 14, cy - 34, ex + 14, cy + 6), radius=10, fill=(255, 220, 140))
    if talking:
        for k in range(5):
            h = 6 + 34 * a * (0.6 + 0.4 * math.sin(fi * 0.9 + k * 1.7))
            x = cx - 40 + k * 20; d.rounded_rectangle((x - 5, cy + 30 - h / 2, x + 5, cy + 30 + h / 2), radius=4, fill=(255, 220, 140))
    else:
        d.line((cx - 18, cy + 30, cx + 18, cy + 30), fill=(255, 220, 140), width=5)

# ---------------- cards ----------------
PX0, PY0, PX1, PY1 = 70, 150, 1010, 800
def panel(d, title, n_steps=4, active=0):
    d.rounded_rectangle((PX0, PY0, PX1, PY1), radius=34, fill=TEAL + (240,), outline=LINE, width=4)
    for k in range(n_steps):  # progress dots
        x = PX0 + 120 + k * ((PX1 - PX0 - 240) / max(1, n_steps - 1))
        d.ellipse((x - 9, PY0 + 26, x + 9, PY0 + 44), fill=GOLD if k <= active else (50, 80, 90))
    d.line((PX0 + 120, PY0 + 35, PX1 - 120, PY0 + 35), fill=(50, 80, 90), width=3)
    spaced(d, ((PX0 + PX1) / 2, PY0 + 62), title, F("Inter-Black.otf", 44), CREAM, spacing=10)

def card(im, c, p, step, nsteps):
    L = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(L)
    ty = c["type"]
    if ty == "title":
        cx, cy = 540, 470; r = 270
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=TEAL + (245,), outline=GOLD, width=8)
        spaced(d, (cx, cy - 135), c["kicker"], F("Inter-Black.otf", 26 if len(c["kicker"]) > 12 else 30), CREAM, 5)
        bf = F("Inter-Black.otf", 150 if len(c["big"]) <= 3 else 112 if len(c["big"]) <= 5 else 90)
        d.text((cx, cy + 10), c["big"], font=bf, fill=GOLD, anchor="mm")
        if p > 0.4:
            s = eback((p - 0.4) / 0.4); st = Image.new("RGBA", (520, 120)); sd = ImageDraw.Draw(st)
            sd.rounded_rectangle((10, 10, 510, 110), radius=24, fill=RED); sd.text((260, 60), c["stamp"], font=F("Inter-Black.otf", 54), fill=WHITE, anchor="mm")
            st = st.resize((max(1, int(520 * s)), max(1, int(120 * s)))).rotate(-6, expand=True, resample=Image.BICUBIC)
            L.alpha_composite(st, (int(cx - st.width / 2), int(cy + 170 - st.height / 2)))
    elif ty == "checklist":
        panel(d, c["title"], nsteps, step)
        items = c["items"]; pend = c.get("pending")
        for k, it in enumerate(items):
            y = PY0 + 150 + k * 140; show = ease((p * (len(items) + 1) - k) / 1.0) if not pend else 1
            d.rounded_rectangle((PX0 + 50, y, PX1 - 50, y + 110), radius=20, fill=TEAL2 + (255,), outline=LINE, width=2)
            d.text((PX0 + 90, y + 55), it, font=F("Inter-Bold.otf", 46), fill=CREAM, anchor="lm")
            bx = PX1 - 130; d.rounded_rectangle((bx, y + 25, bx + 60, y + 85), radius=12, outline=LINE, width=3)
            if not pend and show > 0.5:
                d.rounded_rectangle((bx, y + 25, bx + 60, y + 85), radius=12, fill=GREEN)
                d.line((bx + 14, y + 56, bx + 27, y + 70, bx + 48, y + 40), fill=WHITE, width=7, joint="curve")
    elif ty == "payslip":
        panel(d, c["title"], nsteps, step)
        d.rounded_rectangle((PX0 + 60, PY0 + 130, PX1 - 60, PY1 - 40), radius=22, fill=CREAM + (255,))
        d.text((PX0 + 100, PY0 + 165), "PAYSLIP · CSC STIPEND", font=F("Inter-Black.otf", 34), fill=RED)
        d.line((PX0 + 100, PY0 + 215, PX1 - 100, PY0 + 215), fill=(200, 180, 150), width=3)
        for k, (lab, val) in enumerate(c["rows"]):
            y = PY0 + 250 + k * 110
            d.text((PX0 + 100, y), lab, font=F("Inter-Bold.otf", 48), fill=INK)
            v = int(val * ease((p * 3 - k * 0.6) / 1.0)) if c.get("reveal") else 0
            txt = f"¥{v:,}" if c.get("reveal") else "¥ ?"
            d.text((PX1 - 100, y), txt, font=F("Inter-Black.otf", 58), fill=(30, 130, 80) if c.get("reveal") else (150, 140, 120), anchor="ra")
    elif ty == "steps":
        panel(d, c["title"], nsteps, step)
        for k, it in enumerate(c["items"]):
            y = PY0 + 150 + k * 170; show = ease((p * (len(c["items"]) + 1) - k)) if not c.get("pending") else 0.35
            d.rounded_rectangle((PX0 + 50, y, PX1 - 50, y + 140), radius=22, fill=TEAL2 + (255,), outline=GOLD if show > 0.9 else LINE, width=3)
            d.ellipse((PX0 + 80, y + 30, PX0 + 160, y + 110), outline=GOLD, width=6)
            d.text((PX0 + 120, y + 70), str(k + 1), font=F("Inter-Black.otf", 46), fill=GOLD, anchor="mm")
            d.text((PX0 + 190, y + 70), it, font=F("Inter-Bold.otf", 44), fill=CREAM if show > 0.5 else (110, 140, 150), anchor="lm")
    elif ty == "warning":
        panel(d, c["title"], nsteps, step)
        s = eback(p / 0.3)
        d.text((540, 430), c["big"], font=F("Inter-Black.otf", int(280 * max(0.3, s))), fill=GOLD, anchor="mm")
        d.text((540, 640), c["text"], font=F("Inter-Bold.otf", 50), fill=CREAM, anchor="mm")
    im.alpha_composite(L)

def subtitle(im, text, p):
    d = ImageDraw.Draw(im); f = SERIF(56)
    words = text.split(); lines = []; cur = ""
    for w_ in words:
        if d.textlength((cur + " " + w_).strip(), font=f) > 940: lines.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    lines.append(cur)
    y = 840
    for l in lines:
        d.text((W / 2, y), l, font=f, fill=CREAM, anchor="ma", stroke_width=5, stroke_fill=(8, 10, 20)); y += 70

# ---------------- render ----------------
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                         "-i", "/tmp/dlg_mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast",
                         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT + ".tmp.mp4"], stdin=subprocess.PIPE)
nsteps = len(LINES)
TEST = os.environ.get('TEST')
frames = [int(float(x) * FPS) for x in TEST.split(',')] if TEST else range(NF)
for fi in frames:
    t = fi / FPS
    im = draw_scene(t)
    draw_student(im, t, fi); draw_lumi(im, t, fi)
    if t < END_T:
        li = max([i for i, s in enumerate(starts) if s <= t] or [0]); ln = LINES[li]
        dur = len(clips[li]) / SR; p = (t - starts[li]) / max(dur, 0.1)
        card(im, ln["card"], p, li, nsteps)
        subtitle(im, ln["sub"], p)
        # brand
        ImageDraw.Draw(im).text((W / 2, 95), "SCHOLARSHIPS IN CHINA", font=F("Inter-Black.otf", 34), fill=GOLD, anchor="mm")
    else:
        e = ease((t - END_T) / 0.6)
        im.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 16, int(215 * e))))
        d = ImageDraw.Draw(im); en = SPEC["end"]; col = tuple(int(c * e) for c in CREAM)
        d.text((W / 2, 820), en["line1"], font=SERIF(66), fill=col, anchor="mm")
        d.text((W / 2, 905), en["line2"], font=SERIF(66), fill=col, anchor="mm")
        d.text((W / 2, 1030), en["line3"], font=F("Inter-Bold.otf", 40), fill=tuple(int(c * e) for c in GOLD), anchor="mm")
    if TEST: im.convert('RGB').save(f'/tmp/dl_{fi}.png'); continue
    proc.stdin.write(im.convert("RGB").tobytes())
if TEST: proc.kill(); sys.exit()
proc.stdin.close(); proc.wait()
os.replace(OUT + ".tmp.mp4", OUT); print("done", OUT, round(TOTAL, 1), "s")
