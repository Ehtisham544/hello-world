"""SIC dialogue-format videos: a student and Lumi (the channel's lantern-robot guide) talk; animated info cards explain.
Works for Shorts (portrait 1080x1920) and long videos (landscape 1920x1080, with chapters).

  python3 dialogue.py prep  spec.json WORKDIR        -> TTS + audio mix + timeline (WORKDIR/timeline.json, WORKDIR/mix.wav)
  python3 dialogue.py render spec.json WORKDIR i n   -> renders part i of n to WORKDIR/part_i.mp4
  python3 dialogue.py frames spec.json WORKDIR t1,t2 -> PNG check frames to WORKDIR/check_<t>.png
Use make_dialogue.sh, which runs all steps.

Spec keys: format "short"|"long", student "m"|"f", scene "night"|"dusk", header, lines[{who S|L, say, sub, card{...}}], end{line1,line2,line3}
"""
import json, math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

MODE, SPECP, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
SPEC = json.load(open(SPECP)); os.makedirs(WORK, exist_ok=True)
LONG = SPEC.get("format", "short") == "long"
W, H = (1920, 1080) if LONG else (1080, 1920)
FPS, SR = 30, 48000
HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = SPEC.get("student", "m"); SCENE_KIND = SPEC.get("scene", "night")
VOICES = {"S": ("af_sky" if STUDENT == "f" else "am_puck", 1.05), "L": ("bf_emma", 1.05)}
GAP = 0.25 if not LONG else 0.35
LINES = SPEC["lines"]

# ======================= PREP: voice, audio, timeline =======================
if MODE == "prep":
    import soundfile as sf
    from scipy.signal import resample_poly
    from kokoro_onnx import Kokoro
    K = Kokoro(os.path.join(HERE, "kokoro.onnx"), os.path.join(HERE, "voices.bin"))
    clips = []
    for ln in LINES:
        v, sp = VOICES[ln["who"]]
        a, sr = K.create(ln["say"], voice=v, speed=sp, lang="en-us")
        clips.append(resample_poly(a, SR // 1000, sr // 1000))
    starts, t = [], 0.6
    for i, c in enumerate(clips):
        if LONG and LINES[i]["card"]["type"] == "chapter": t += 0.5
        starts.append(t); t += len(c) / SR + GAP
    END_T = t; TOTAL = END_T + 3.2; NF = int(TOTAL * FPS)
    amp = np.zeros(NF + 2); who = [""] * (NF + 2)
    for i, c in enumerate(clips):
        f0 = int(starts[i] * FPS)
        for k in range(int(len(c) / SR * FPS)):
            seg = c[int(k * SR / FPS): int((k + 1) * SR / FPS)]
            if f0 + k < len(amp) and len(seg):
                amp[f0 + k] = float(np.sqrt(np.mean(seg ** 2))); who[f0 + k] = LINES[i]["who"]
    amp = amp / (amp.max() + 1e-9)
    N = int(TOTAL * SR); voice = np.zeros(N)
    for i, c in enumerate(clips):
        j = int(starts[i] * SR); voice[j:j + len(c)] += c[:max(0, N - j)]
    music = np.zeros(N); bpm = 88; beat = 60 / bpm; bar = 4 * beat
    chords = [[220, 277.2, 329.6], [185, 220, 277.2], [246.9, 293.7, 370], [196, 246.9, 293.7]]
    for k in range(int(TOTAL / bar) + 1):
        ch = chords[k % 4]; i0 = int(k * bar * SR); n = min(N - i0, int(bar * SR))
        if n <= 0: break
        x = np.arange(n) / SR; env = np.minimum(1, x / 0.4) * np.minimum(1, (bar - x) / 0.4)
        music[i0:i0 + n] += sum(np.sin(2 * np.pi * f * x) * 0.1 + 0.03 * np.sin(2 * np.pi * 2 * f * x) for f in ch) * env
        for b8 in range(8):
            j = int((k * bar + b8 * beat / 2) * SR); m = int(0.25 * SR); xx = np.arange(m) / SR
            if j + m < N: music[j:j + m] += 0.12 * np.sin(2 * np.pi * ch[b8 % 3] * 2 * xx) * np.exp(-xx * 12)
    music /= np.abs(music).max()
    venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same"); duck = 1 - 0.6 * np.clip(venv / 0.04, 0, 1)
    mix = voice + music * (0.10 if LONG else 0.13) * duck
    mix[-SR:] *= np.linspace(1, 0, SR); mix /= max(1, np.abs(mix).max() / 0.95)
    sf.write(os.path.join(WORK, "mix.wav"), np.stack([mix, mix], 1), SR)
    json.dump({"starts": starts, "durs": [len(c) / SR for c in clips], "END_T": END_T, "TOTAL": TOTAL, "NF": NF,
               "amp": amp.tolist(), "who": who}, open(os.path.join(WORK, "timeline.json"), "w"))
    if LONG:  # chapter timestamps for the description
        with open(os.path.join(WORK, "chapters.txt"), "w") as f:
            f.write("0:00 Intro\n")
            for i, ln in enumerate(LINES):
                if ln["card"]["type"] == "chapter":
                    s = int(starts[i]); f.write(f"{s // 60}:{s % 60:02d} {ln['card']['title']}\n")
    print("prep done", round(TOTAL, 1), "s"); sys.exit()

# ======================= RENDER =======================
TL = json.load(open(os.path.join(WORK, "timeline.json")))
starts, durs, END_T, TOTAL, NF = TL["starts"], TL["durs"], TL["END_T"], TL["TOTAL"], TL["NF"]
amp, who_at = TL["amp"], TL["who"]
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def F(n, s):
    if (n, s) not in _fc: _fc[(n, s)] = ImageFont.truetype(FD + n, s)
    return _fc[(n, s)]
def SERIF(s):
    if ("serif", s) not in _fc:
        f = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf", s)
        try: f.set_variation_by_name("Bold")
        except Exception: pass
        _fc[("serif", s)] = f
    return _fc[("serif", s)]
TEAL = (14, 38, 46); TEAL2 = (22, 58, 68); LINE = (60, 120, 130); CREAM = (244, 232, 205)
GOLD = (255, 200, 70); RED = (214, 52, 40); GREEN = (60, 200, 140); WHITE = (255, 255, 255); INK = (20, 24, 32)

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def eback(x):
    x = min(max(x, 0), 1); c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def spaced(d, xy, text, font, fill, spacing=6):
    w = sum(d.textlength(c, font=font) for c in text) + spacing * (len(text) - 1)
    x, y = xy; x -= w / 2
    for c in text: d.text((x, y), c, font=font, fill=fill); x += d.textlength(c, font=font) + spacing
def glow_sprite(r, col, a, blur):
    s = int(r * 2 + blur * 4); g = Image.new("RGBA", (s, s)); ImageDraw.Draw(g).ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill=col + (a,))
    return g.filter(ImageFilter.GaussianBlur(blur))

# ---------- scene ----------
rng = np.random.default_rng(8)
SKY = {"night": ((10, 12, 34), (40, 26, 54)), "dusk": ((40, 30, 80), (200, 90, 70))}[SCENE_KIND if SCENE_KIND in ("night", "dusk") else "night"]
GROUND_Y = H - 360 if not LONG else H - 150
def scene_base():
    a = np.linspace(0, 1, H)[:, None, None]
    g = (np.array(SKY[0]) * (1 - a) + np.array(SKY[1]) * a).astype(np.uint8)
    im = Image.fromarray(np.repeat(g, W, 1), "RGB").convert("RGBA"); d = ImageDraw.Draw(im)
    if SCENE_KIND == "dusk":
        sx, sy = (840, 900) if not LONG else (1500, 230)
        d.ellipse((sx - 80, sy - 80, sx + 80, sy + 80), fill=(255, 190, 120))
    wins = []; x = -20
    tmin, tmax = (H - 1100, H - 860) if not LONG else (int(H * 0.18), int(H * 0.40))
    while x < W:
        w = int(rng.integers(150, 240)); top = int(rng.integers(tmin, tmax)); col = tuple(int(c) for c in rng.integers(40, 70, 3))
        d.rectangle((x, top, x + w, GROUND_Y), fill=(col[0] + 20, col[1], col[2]))
        d.polygon([(x - 25, top), (x + w + 25, top), (x + w - 10, top - 45), (x + 10, top - 45)], fill=(28, 22, 30))
        d.line((x - 25, top, x - 40, top - 18), fill=(28, 22, 30), width=8); d.line((x + w + 25, top, x + w + 40, top - 18), fill=(28, 22, 30), width=8)
        for yy in range(top + 40, GROUND_Y - 60, 95):
            for xx in range(x + 25, x + w - 50, 70): wins.append((xx, yy, rng.random()))
        x += w + int(rng.integers(5, 25))
    d.rectangle((0, GROUND_Y, W, H), fill=(26, 24, 34))
    for k in range(0, W, 120): d.rectangle((k, GROUND_Y + 120, k + 60, GROUND_Y + 128), fill=(60, 56, 70))
    return im, wins
SCENE, WINS = scene_base()
LANT = [(120, H - 940), (520, H - 1020), (960, H - 920)] if not LONG else [(140, 160), (1780, 150), (700, 120), (1250, 130)]
LGLOW = glow_sprite(80, (255, 90, 40), 90, 30)
def draw_scene(t):
    im = SCENE.copy(); d = ImageDraw.Draw(im)
    for (x, y, p) in WINS:
        on = math.sin(t * 0.6 + p * 50) > -0.5
        d.rectangle((x, y, x + 34, y + 48), fill=(255, 196, 110, 230) if on else (70, 55, 50, 255))
    for (x, y) in LANT:
        yy = y + 6 * math.sin(t * 1.5 + x)
        im.alpha_composite(LGLOW, (int(x - LGLOW.width / 2), int(yy - LGLOW.height / 2)))
    d = ImageDraw.Draw(im)
    for (x, y) in LANT:
        yy = y + 6 * math.sin(t * 1.5 + x)
        d.line((x, 0 if LONG else y - 140, x, yy - 40), fill=(40, 30, 30), width=3)
        d.ellipse((x - 34, yy - 42, x + 34, yy + 42), fill=(220, 40, 30)); d.rectangle((x - 20, yy - 50, x + 20, yy - 40), fill=GOLD); d.rectangle((x - 20, yy + 40, x + 20, yy + 48), fill=GOLD)
    return im

# ---------- characters (drawn in a 940x880 'stage', then placed) ----------
STW, STH = 940, 880
OX, OY = 120, 880   # stage origin in original portrait coordinates
LUMI_GLOW = [glow_sprite(190, (255, 80, 30), 70 + 12 * k, 40) for k in range(6)]
def P(x, y): return (x - OX, y - OY)
def draw_characters(t, fi):
    st = Image.new("RGBA", (STW, STH)); d = ImageDraw.Draw(st)
    # bench
    d.rounded_rectangle((*P(150, 1520), *P(700, 1550)), radius=8, fill=(92, 58, 38)); d.rounded_rectangle((*P(150, 1430), *P(700, 1460)), radius=8, fill=(92, 58, 38))
    for lx in (180, 660): d.rectangle((*P(lx, 1550), *P(lx + 18, 1640)), fill=(40, 30, 28))
    # ---- student ----
    talking = who_at[fi] == "S"; a = amp[fi] if talking else 0
    bob = 3 * math.sin(t * 2); cx, cy = 400, 1200 + bob
    if STUDENT == "f": SK, HAIR, SW = (205, 150, 115), (40, 26, 20), (180, 70, 90)
    else: SK, HAIR, SW = (176, 122, 88), (30, 24, 22), (34, 100, 110)
    PANTS = (40, 44, 60)
    d.rounded_rectangle((*P(330, 1500), *P(390, 1700)), radius=24, fill=PANTS); d.rounded_rectangle((*P(410, 1500), *P(470, 1700)), radius=24, fill=PANTS)
    d.rounded_rectangle((*P(316, 1690), *P(396, 1730)), radius=18, fill=(240, 240, 240)); d.rounded_rectangle((*P(404, 1690), *P(484, 1730)), radius=18, fill=(240, 240, 240))
    if STUDENT == "f":  # long hair behind
        d.rounded_rectangle((*P(cx - 82, cy - 70), *P(cx + 82, cy + 150)), radius=60, fill=HAIR)
    d.rounded_rectangle((*P(300, cy + 70), *P(500, 1520)), radius=60, fill=SW)
    d.line((*P(400, cy + 110), *P(400, 1500)), fill=tuple(max(0, c - 20) for c in SW), width=4)
    d.rounded_rectangle((*P(330, 1440), *P(500, 1470)), radius=6, fill=(170, 175, 185))
    d.polygon([P(350, 1440), P(480, 1440), P(470, 1360), P(360, 1360)], fill=(60, 64, 76))
    d.line((*P(320, cy + 110), *P(300, 1360), *P(360, 1440)), fill=SW, width=46, joint="curve")
    ang = (0.6 + 0.35 * math.sin(t * 6)) if talking else 0.0
    ex, ey = 480 + 40 * math.sin(ang), (1330 - 90 * math.sin(ang)) if talking else 1440
    d.line((*P(480, cy + 110), *P(500, 1300), *P(ex, ey)), fill=SW, width=46, joint="curve")
    d.ellipse((*P(ex - 24, ey - 24), *P(ex + 24, ey + 24)), fill=SK); d.ellipse((*P(336, 1416), *P(384, 1464)), fill=SK)
    d.rounded_rectangle((*P(385, cy + 40), *P(415, cy + 80)), radius=8, fill=SK)
    d.ellipse((*P(cx - 70, cy - 80), *P(cx + 70, cy + 70)), fill=SK)
    if STUDENT == "f":
        d.chord((*P(cx - 76, cy - 92), *P(cx + 76, cy + 20)), 180, 360, fill=HAIR)
        d.ellipse((*P(cx + 40, cy - 110), *P(cx + 90, cy - 60)), fill=HAIR)  # bun
    else:
        d.chord((*P(cx - 74, cy - 92), *P(cx + 74, cy + 40)), 180, 360, fill=HAIR)
        d.chord((*P(cx - 62, cy - 10), *P(cx + 62, cy + 76)), 0, 180, fill=(52, 38, 32))
    blink = (fi % 110) < 4
    for ex2 in (cx - 26, cx + 26):
        if blink: d.line((*P(ex2 - 9, cy - 6), *P(ex2 + 9, cy - 6)), fill=INK, width=4)
        else: d.ellipse((*P(ex2 - 7, cy - 14), *P(ex2 + 7, cy)), fill=INK)
        d.line((*P(ex2 - 14, cy - 30), *P(ex2 + 12, cy - 33)), fill=HAIR, width=6)
    mo = 4 + 18 * a
    d.ellipse((*P(cx - 16, cy + 22), *P(cx + 16, cy + 22 + mo)), fill=(110, 40, 40) if STUDENT == "f" else (70, 30, 30))
    # ---- Lumi ----
    talking = who_at[fi] == "L"; a = amp[fi] if talking else 0
    cx, cy = 800, 1180 + 18 * math.sin(t * 1.6)
    gl = LUMI_GLOW[min(5, int(a * 6))]; st.alpha_composite(gl, (int(cx - OX - gl.width / 2), int(cy - OY - gl.height / 2)))
    d = ImageDraw.Draw(st)
    sw = 18 * math.sin(t * 2.2)
    d.line((*P(cx, cy + 150), *P(cx + sw, cy + 230)), fill=GOLD, width=6)
    for k in range(-2, 3): d.line((*P(cx + sw + k * 6, cy + 230), *P(cx + sw * 1.2 + k * 7, cy + 290)), fill=GOLD, width=4)
    d.ellipse((*P(cx - 150, cy - 135), *P(cx + 150, cy + 135)), fill=(214, 44, 32))
    for k in (-100, -50, 50, 100):
        d.arc((*P(cx - abs(k) - 20, cy - 135), *P(cx + abs(k) + 20, cy + 135)), 90 if k < 0 else 270, 270 if k < 0 else 90, fill=(170, 28, 22), width=5)
    d.rounded_rectangle((*P(cx - 70, cy - 160), *P(cx + 70, cy - 125)), radius=10, fill=GOLD)
    d.rounded_rectangle((*P(cx - 70, cy + 125), *P(cx + 70, cy + 160)), radius=10, fill=GOLD)
    d.line((*P(cx, cy - 160), *P(cx, cy - 230)), fill=GOLD, width=5)
    d.rounded_rectangle((*P(cx - 95, cy - 70), *P(cx + 95, cy + 70)), radius=46, fill=(16, 18, 26))
    blink = ((fi + 40) % 130) < 4
    for ex in (cx - 40, cx + 40):
        if blink: d.line((*P(ex - 16, cy - 12), *P(ex + 16, cy - 12)), fill=(255, 220, 140), width=6)
        else: d.rounded_rectangle((*P(ex - 14, cy - 34), *P(ex + 14, cy + 6)), radius=10, fill=(255, 220, 140))
    if talking:
        for k in range(5):
            h = 6 + 34 * a * (0.6 + 0.4 * math.sin(fi * 0.9 + k * 1.7)); x = cx - 40 + k * 20
            d.rounded_rectangle((*P(x - 5, cy + 30 - h / 2), *P(x + 5, cy + 30 + h / 2)), radius=4, fill=(255, 220, 140))
    else:
        d.line((*P(cx - 18, cy + 30), *P(cx + 18, cy + 30)), fill=(255, 220, 140), width=5)
    return st
def place_stage(im, st):
    if not LONG: im.alpha_composite(st, (OX, OY))
    else:
        k = 0.78; s2 = st.resize((int(STW * k), int(STH * k)), Image.BILINEAR)
        im.alpha_composite(s2, (W - s2.width - 30, H - s2.height + 10))

# ---------- cards (drawn in 1080x860 card space) ----------
CW, CH = 1080, 860
PX0, PY0, PX1, PY1 = 70, 150, 1010, 800
def panel(d, title, n_steps, active):
    d.rounded_rectangle((PX0, PY0, PX1, PY1), radius=34, fill=TEAL + (240,), outline=LINE, width=4)
    n = min(n_steps, 12)
    for k in range(n):
        x = PX0 + 120 + k * ((PX1 - PX0 - 240) / max(1, n - 1))
        d.ellipse((x - 9, PY0 + 26, x + 9, PY0 + 44), fill=GOLD if k <= active * n / max(1, n_steps) else (50, 80, 90))
    d.line((PX0 + 120, PY0 + 35, PX1 - 120, PY0 + 35), fill=(50, 80, 90), width=3)
    spaced(d, ((PX0 + PX1) / 2, PY0 + 62), title, F("Inter-Black.otf", 44), CREAM, spacing=10)
def fit(d, text, name, size, maxw):
    while size > 22 and d.textlength(text, font=F(name, size)) > maxw: size -= 2
    return F(name, size)
def card_layer(c, p, step, nsteps):
    L = Image.new("RGBA", (CW, CH)); d = ImageDraw.Draw(L); ty = c["type"]
    if ty in ("title", "chapter"):
        cx, cy = 540, 470; r = 270
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=TEAL + (245,), outline=GOLD, width=8)
        kick = c.get("kicker") or f"CHAPTER {c.get('num', '')}"
        spaced(d, (cx, cy - 135), kick, F("Inter-Black.otf", 26 if len(kick) > 12 else 30), CREAM, 5)
        big = c.get("big") if ty == "title" else c["title"]
        if ty == "title":
            bf = F("Inter-Black.otf", 150 if len(big) <= 3 else 112 if len(big) <= 5 else 90)
            d.text((cx, cy + 10), big, font=bf, fill=GOLD, anchor="mm")
        else:
            words = big.split(); lines = []; cur = ""
            for w_ in words:
                if d.textlength((cur + " " + w_).strip(), font=F("Inter-Black.otf", 58)) > 430: lines.append(cur); cur = w_
                else: cur = (cur + " " + w_).strip()
            lines.append(cur); y = cy + 10 - (len(lines) - 1) * 34
            for l in lines: d.text((cx, y), l, font=F("Inter-Black.otf", 58), fill=GOLD, anchor="mm"); y += 68
        stamp = c.get("stamp")
        if stamp and p > 0.4:
            s = eback((p - 0.4) / 0.4); stp = Image.new("RGBA", (520, 120)); sd = ImageDraw.Draw(stp)
            sd.rounded_rectangle((10, 10, 510, 110), radius=24, fill=RED); sd.text((260, 60), stamp, font=fit(sd, stamp, "Inter-Black.otf", 54, 470), fill=WHITE, anchor="mm")
            stp = stp.resize((max(1, int(520 * s)), max(1, int(120 * s)))).rotate(-6, expand=True, resample=Image.BICUBIC)
            L.alpha_composite(stp, (int(cx - stp.width / 2), int(cy + 170 - stp.height / 2)))
    elif ty == "checklist":
        panel(d, c["title"], nsteps, step); items = c["items"]; pend = c.get("pending")
        hgt = min(140, int(560 / max(1, len(items))))
        for k, it in enumerate(items):
            y = PY0 + 150 + k * hgt; show = ease((p * (len(items) + 1) - k) / 1.0)
            d.rounded_rectangle((PX0 + 50, y, PX1 - 50, y + hgt - 30), radius=20, fill=TEAL2 + (255,), outline=LINE, width=2)
            d.text((PX0 + 90, y + (hgt - 30) / 2), it, font=fit(d, it, "Inter-Bold.otf", 46, 680), fill=CREAM, anchor="lm")
            bx = PX1 - 130; by = y + (hgt - 30) / 2 - 30
            d.rounded_rectangle((bx, by, bx + 60, by + 60), radius=12, outline=LINE, width=3)
            if not pend and show > 0.5:
                d.rounded_rectangle((bx, by, bx + 60, by + 60), radius=12, fill=GREEN)
                d.line((bx + 14, by + 31, bx + 27, by + 45, bx + 48, by + 15), fill=WHITE, width=7, joint="curve")
    elif ty == "payslip":
        panel(d, c["title"], nsteps, step)
        d.rounded_rectangle((PX0 + 60, PY0 + 130, PX1 - 60, PY1 - 40), radius=22, fill=CREAM + (255,))
        d.text((PX0 + 100, PY0 + 165), c.get("label", "PAYSLIP · STIPEND"), font=F("Inter-Black.otf", 34), fill=RED)
        d.line((PX0 + 100, PY0 + 215, PX1 - 100, PY0 + 215), fill=(200, 180, 150), width=3)
        for k, (lab, val) in enumerate(c["rows"]):
            y = PY0 + 250 + k * 110
            d.text((PX0 + 100, y), lab, font=fit(d, lab, "Inter-Bold.otf", 48, 440), fill=INK)
            if c.get("reveal"):
                v = int(val * ease((p * 3 - k * 0.6) / 1.0)); txt = f"{c.get('cur', '¥')}{v:,}"
            else: txt = f"{c.get('cur', '¥')} ?"
            d.text((PX1 - 100, y), txt, font=F("Inter-Black.otf", 58), fill=(30, 130, 80) if c.get("reveal") else (150, 140, 120), anchor="ra")
    elif ty == "steps":
        panel(d, c["title"], nsteps, step); items = c["items"]
        hgt = min(170, int(600 / max(1, len(items))))
        for k, it in enumerate(items):
            y = PY0 + 150 + k * hgt; show = ease((p * (len(items) + 1) - k)) if not c.get("pending") else 0.35
            d.rounded_rectangle((PX0 + 50, y, PX1 - 50, y + hgt - 30), radius=22, fill=TEAL2 + (255,), outline=GOLD if show > 0.9 else LINE, width=3)
            cy2 = y + (hgt - 30) / 2
            d.ellipse((PX0 + 80, cy2 - 40, PX0 + 160, cy2 + 40), outline=GOLD, width=6)
            d.text((PX0 + 120, cy2), str(k + 1), font=F("Inter-Black.otf", 46), fill=GOLD, anchor="mm")
            d.text((PX0 + 190, cy2), it, font=fit(d, it, "Inter-Bold.otf", 44, 660), fill=CREAM if show > 0.5 else (110, 140, 150), anchor="lm")
    elif ty == "warning":
        panel(d, c["title"], nsteps, step); s = eback(p / 0.3)
        d.text((540, 430), c["big"], font=F("Inter-Black.otf", int(280 * max(0.3, s))), fill=GOLD, anchor="mm")
        d.text((540, 640), c["text"], font=fit(d, c["text"], "Inter-Bold.otf", 50, 860), fill=CREAM, anchor="mm")
    return L
def place_card(im, L):
    if not LONG: im.alpha_composite(L, (0, 0))
    else: im.alpha_composite(L.crop((0, 110, CW, CH)), (140, 20))

def subtitle(im, text):
    d = ImageDraw.Draw(im); f = SERIF(56 if not LONG else 50); maxw = 940 if not LONG else 1000
    words = text.split(); lines = []; cur = ""
    for w_ in words:
        if d.textlength((cur + " " + w_).strip(), font=f) > maxw: lines.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    lines.append(cur)
    x, y = (W / 2, 840) if not LONG else (680, 730)
    for l in lines:
        d.text((x, y), l, font=f, fill=CREAM, anchor="ma", stroke_width=5, stroke_fill=(8, 10, 20)); y += 66

def frame(fi):
    t = fi / FPS
    im = draw_scene(t)
    place_stage(im, draw_characters(t, fi))
    d = ImageDraw.Draw(im)
    if t < END_T:
        li = max([i for i, s in enumerate(starts) if s <= t] or [0]); ln = LINES[li]
        p = (t - starts[li]) / max(durs[li], 0.1)
        place_card(im, card_layer(ln["card"], p, li, len(LINES)))
        subtitle(im, ln["sub"])
        if not LONG: d.text((W / 2, 95), "SCHOLARSHIPS IN CHINA", font=F("Inter-Black.otf", 34), fill=GOLD, anchor="mm")
        else:
            d.text((1460, 40), "SCHOLARSHIPS IN CHINA", font=F("Inter-Black.otf", 30), fill=GOLD)
            d.rectangle((0, H - 8, W, H), fill=(255, 255, 255, 40)); d.rectangle((0, H - 8, int(W * t / TOTAL), H), fill=GOLD)
    else:
        e = ease((t - END_T) / 0.6)
        im.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 16, int(215 * e)))); d = ImageDraw.Draw(im)
        en = SPEC["end"]; col = tuple(int(c * e) for c in CREAM); cy = H / 2 - 80
        d.text((W / 2, cy), en["line1"], font=SERIF(66), fill=col, anchor="mm")
        d.text((W / 2, cy + 85), en["line2"], font=SERIF(66), fill=col, anchor="mm")
        d.text((W / 2, cy + 210), en["line3"], font=F("Inter-Bold.otf", 40), fill=tuple(int(c * e) for c in GOLD), anchor="mm")
    return im.convert("RGB")

if MODE == "frames":
    for s in sys.argv[4].split(","):
        frame(int(float(s) * FPS)).save(os.path.join(WORK, f"check_{s}.png"))
    sys.exit()
if MODE == "render":
    i, n = int(sys.argv[4]), int(sys.argv[5]); a, b = NF * i // n, NF * (i + 1) // n
    out = os.path.join(WORK, f"part_{i}.mp4")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-crf", "23" if LONG else "21", "-preset", "veryfast", "-pix_fmt", "yuv420p", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for fi in range(a, b): pr.stdin.write(frame(fi).tobytes())
    pr.stdin.close(); pr.wait(); os.replace(out + ".tmp.mp4", out); print("part", i, "done")
