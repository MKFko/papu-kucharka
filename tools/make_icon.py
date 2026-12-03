"""Papu app icon: steaming bowl of noodles with chopsticks on a paprika background."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter

S = 2048  # supersampled canvas
OUT = sys.argv[1] if len(sys.argv) > 1 else "site"

def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def background():
    top, bot = (232, 98, 42), (178, 52, 10)
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        d.line([(0, y), (S, y)], fill=lerp(top, bot, y / S))
    return img

def thick_curve(d, pts, w, fill):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        d.line([(x1, y1), (x2, y2)], fill=fill, width=w)
    for x, y in pts:
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)

def draw(scale=1.0):
    img = background()
    # everything is drawn relative to center, scaled so maskable icons keep a safe zone
    cx, cy = S / 2, S / 2
    k = scale
    def P(x, y): return (cx + x * k, cy + y * k)

    # soft shadow under bowl
    sh = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(sh)
    x0, y0 = P(-560, 520); x1, y1 = P(560, 640)
    sd.ellipse([x0, y0, x1, y1], fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(40))
    img.paste((120, 30, 0), (0, 0), sh)

    d = ImageDraw.Draw(img)
    cream = (255, 241, 228)
    white = (255, 255, 255)
    noodle = (255, 205, 120)
    red = (150, 38, 6)

    # steam: three wavy lines
    for i, ox in enumerate((-230, 0, 230)):
        pts = []
        for j in range(60):
            t = j / 59
            y = -60 - t * 520
            x = ox + math.sin(t * math.pi * 2 + i) * 55
            pts.append(P(x, y + (40 if i != 1 else 0)))
        thick_curve(d, pts, int(64 * k), cream)

    # chopsticks (behind bowl front, over steam)
    for a, b in (((150, -620), (720, -60)), ((330, -660), (820, -20))):
        thick_curve(d, [P(*a), P(*b)], int(56 * k), (92, 52, 30))

    # noodle mound peeking above the rim
    x0, y0 = P(-580, -170); x1, y1 = P(580, 260)
    d.ellipse([x0, y0, x1, y1], fill=noodle)
    for ox in (-380, -190, 0, 190, 380):
        top = -150 + abs(ox) * 0.28
        pts = [P(ox + math.sin(j / 5 + ox) * 34, top + j * 9) for j in range(28)]
        thick_curve(d, pts, int(26 * k), (232, 160, 70))
    # a few green onion bits
    for gx, gy in ((-260, -60), (-60, -110), (150, -80), (330, -30), (40, -20)):
        x0, y0 = P(gx - 28, gy - 18); x1, y1 = P(gx + 28, gy + 18)
        d.ellipse([x0, y0, x1, y1], fill=(92, 160, 70))

    # bowl body: lower half-ellipse
    x0, y0 = P(-640, -380); x1, y1 = P(640, 620)
    d.pieslice([x0, y0, x1, y1], 0, 180, fill=white)
    # bowl stripe
    x0, y0 = P(-560, -300); x1, y1 = P(560, 520)
    d.arc([x0, y0, x1, y1], 18, 162, fill=red, width=int(46 * k))
    # rim
    x0, y0 = P(-660, 70); x1, y1 = P(660, 150)
    d.rounded_rectangle([x0, y0, x1, y1], radius=40 * k, fill=white)
    # foot
    x0, y0 = P(-220, 600); x1, y1 = P(220, 660)
    d.rounded_rectangle([x0, y0, x1, y1], radius=24 * k, fill=(245, 230, 220))
    return img

os.makedirs(OUT, exist_ok=True)
full = draw(scale=1.0)      # any-purpose icons
mask = draw(scale=0.78)     # maskable: content inside the 80% safe zone
full.resize((512, 512), Image.LANCZOS).save(f"{OUT}/icon-512.png")
full.resize((192, 192), Image.LANCZOS).save(f"{OUT}/icon-192.png")
full.resize((180, 180), Image.LANCZOS).save(f"{OUT}/apple-touch-icon.png")
mask.resize((512, 512), Image.LANCZOS).save(f"{OUT}/icon-maskable-512.png")
full.resize((64, 64), Image.LANCZOS).save(f"{OUT}/favicon.png")
print("icons written to", OUT)
