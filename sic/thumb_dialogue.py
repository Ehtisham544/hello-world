# Thumbnail for long dialogue videos: frame from the video + big text.
# Usage: python3 thumb_dialogue.py video.mp4 spec.json out.jpg   (spec "thumb": {tag, big, line1, line2})
# Left text area is blurred so the video's card/subtitle doesn't clash with the big text.
import sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont
vid, specp, out = sys.argv[1:4]; th = json.load(open(specp)).get("thumb", {})
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(th.get("at", 3)), "-i", vid, "-frames:v", "1", "/tmp/_th.png"], check=True)
im = Image.open("/tmp/_th.png").convert("RGBA").resize((1280, 720)); from PIL import ImageFilter; im.paste(im.crop((0, 0, 800, 720)).filter(ImageFilter.GaussianBlur(18)), (0, 0))
sh = Image.new("RGBA", (1280, 720)); sd = ImageDraw.Draw(sh)
for x in range(0, 820): sd.line((x, 0, x, 720), fill=(6, 10, 24, int(235 * max(0, 1 - x / 820) ** 0.6)))
im.alpha_composite(sh); d = ImageDraw.Draw(im)
def F(s): return ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf", s)
def fit(t, s, w):
    while s > 30 and d.textlength(t, font=F(s)) > w: s -= 4
    return F(s)
tag = th.get("tag", "FULLY FUNDED"); tw = d.textlength(tag, font=F(42))
d.rounded_rectangle((40, 40, 40 + tw + 70, 112), radius=36, fill=(214, 52, 40)); d.text((75, 76), tag, font=F(42), fill="white", anchor="lm")
y = 150
for key, col, s in (("big", (255, 200, 70), 150), ("line1", (255, 255, 255), 100), ("line2", (255, 255, 255), 100)):
    t = th.get(key, "")
    if t:
        f = fit(t, s, 760); d.text((40, y), t, font=f, fill=col, stroke_width=7, stroke_fill=(5, 8, 22)); y += int(f.size * 1.18)
im.convert("RGB").save(out, quality=90); print("thumb", out)
