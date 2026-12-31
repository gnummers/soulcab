"""Draws the Soulcab brand and the in-game pictures that carry it. Original work for Soulcab; no Wuber art is used.

    python3 brand/soulcab/make_soulcab_art.py <out folder> [addon Media folder]

Needs Pillow and Google Chrome or Chromium (named by CHROME, else google-chrome), which renders the SVG. The lettering is Bungee
(SIL Open Font License, fonts/Bungee-OFL.txt); the small wordmark is Inter. With a Media folder the .tga files are written there too.
"""
import base64, math, os, random, subprocess, sys, tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
AMBER, AMBER_LIGHT, AMBER_DARK, INK, NIGHT = "#FFB81C", "#FFE08A", "#C97A0A", "#140B26", "#1D1038"


def font(name, path):
    with open(path, "rb") as f:
        return "@font-face{font-family:%s;src:url(data:font/x;base64,%s)}" % (name, base64.b64encode(f.read()).decode())


def defs():
    return f"""<defs>
<radialGradient id="disc" cx=".5" cy=".46" r=".56"><stop offset="0" stop-color="#5B2BB5"/><stop offset=".55" stop-color="#2C1560"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<linearGradient id="rim" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{AMBER_LIGHT}"/><stop offset=".5" stop-color="{AMBER}"/><stop offset="1" stop-color="{AMBER_DARK}"/></linearGradient>
<linearGradient id="lit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF6D6"/><stop offset=".55" stop-color="#FFD766"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>
<radialGradient id="aura"><stop offset="0" stop-color="#C58BFF" stop-opacity=".95"/><stop offset=".5" stop-color="#8A3FFC" stop-opacity=".45"/><stop offset="1" stop-color="#8A3FFC" stop-opacity="0"/></radialGradient>
<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="16"/></filter>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>
</defs>"""


def pt(r, a):
    return "%.2f %.2f" % (r * math.sin(a), -r * math.cos(a))


def checkers(r0, r1, n):
    """two rows of taxi checks round a ring"""
    out, mid, step = [], (r0 + r1) / 2, 2 * math.pi / n
    for i in range(n):
        lo, hi = ((r0, mid) if i % 2 else (mid, r1))
        a, b = i * step, (i + 1) * step
        out.append(f'<path fill="{INK}" d="M{pt(lo,a)}L{pt(hi,a)}A{hi} {hi} 0 0 1 {pt(hi,b)}L{pt(lo,b)}A{lo} {lo} 0 0 0 {pt(lo,a)}Z"/>')
    return "".join(out)


def shard():
    """the soul shard: a cut crystal about 92 wide and 236 tall, centred on 0,0"""
    f = [("0,-120 -34,-66 -10,-52", "#EBD2FF"), ("0,-120 -10,-52 24,-60", "#C48BFF"), ("0,-120 24,-60 46,-74", "#8F4BE8"),
         ("-34,-66 -10,-52 -16,58 -46,40", "#B06BFF"), ("-10,-52 24,-60 20,62 -16,58", "#8A3FFC"), ("24,-60 46,-74 44,34 20,62", "#5A1FC0"),
         ("-46,40 -16,58 -2,120", "#7A35E0"), ("-16,58 20,62 -2,120", "#5A1FC0"), ("20,62 44,34 -2,120", "#3A0F8C")]
    g = "".join(f'<polygon points="{p}" fill="{c}" stroke="{c}" stroke-width="1"/>' for p, c in f)
    return ('<polygon points="0,-120 46,-74 44,34 -2,120 -46,40 -34,-66" fill="none" stroke="#1A0838" stroke-width="16" stroke-linejoin="round"/>' + g +
            '<polygon points="-30,-58 -16,-50 -21,40 -38,30" fill="#fff" opacity=".38"/><polygon points="-3,-108 -28,-66 -14,-59" fill="#fff" opacity=".55"/>')


def medal():
    """the mark: a soul shard in a taxi-check ring, radius 200"""
    return (f'<circle r="200" fill="{INK}"/><circle r="194" fill="url(#rim)"/><g>{checkers(152,186,32)}</g>'
            f'<circle r="148" fill="{INK}"/><circle r="142" fill="url(#disc)"/>'
            '<circle r="128" fill="url(#aura)"/><g transform="rotate(14)">' + shard() + '</g>'
            '<path d="M88 -84l6 -20 6 20 20 6 -20 6 -6 20 -6 -20 -20 -6Z" fill="#fff"/><path d="M-98 62l4 -13 4 13 13 4 -13 4 -4 13 -4 -13 -13 -4Z" fill="#F0DCFF"/>')


def sign(word, small, w, size, h=118, space=9, tiny=30):
    """a lit cab roof light with the name on it, centred on 0,0"""
    a, b = w / 2, w / 2 - 22
    box = f"M{-b} {-h/2}H{b}Q{b+10} {-h/2} {b+12} {-h/2+10}L{a} {h/2-8}Q{a} {h/2} {a-8} {h/2}H{-a+8}Q{-a} {h/2} {-a} {h/2-8}L{-b-12} {-h/2+10}Q{-b-10} {-h/2} {-b} {-h/2}Z"
    out = (f'<path d="{box}" fill="{AMBER}" filter="url(#blur)" opacity=".8"/><path d="{box}" fill="url(#lit)" stroke="{INK}" stroke-width="12" stroke-linejoin="round" paint-order="stroke"/>'
           f'<text text-anchor="middle" y="{size*.36:.1f}" font-family="Bungee" font-size="{size}" fill="{INK}">{word}</text>')
    if small:
        y = h / 2 + 6
        out += (f'<rect x="{-w*.36}" y="{y}" width="{w*.72}" height="44" rx="6" fill="{INK}"/>'
                f'<text text-anchor="middle" y="{y+22+tiny*.36:.1f}" dx="{space/2}" font-family="Bungee" font-size="{tiny}" letter-spacing="{space}" fill="{AMBER}">{small}</text>')
    return out


def night(w, h, seed, road):
    """the night road behind the logo"""
    r = random.Random(seed)
    s = f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0B0718"/><stop offset=".62" stop-color="#321A66"/><stop offset="1" stop-color="#5B2BB5"/></linearGradient><rect width="{w}" height="{h}" fill="url(#sky)"/>'
    for _ in range(int(w * h / 5000)):
        s += f'<circle cx="{r.random()*w:.0f}" cy="{r.random()*h*.6:.0f}" r="{r.choice([.8,1,1.3,2])}" fill="#fff" opacity="{r.uniform(.25,.9):.2f}"/>'
    hz = h * road
    for k, (c, up) in enumerate((("#2A1657", .26), ("#1C0E3D", .15))):
        x, d = -20, f"M-20 {hz+4}"
        while x < w + 60:
            x += r.uniform(.045, .09) * w
            d += f"L{x:.0f} {hz - r.uniform(.25,1)*up*h:.0f}"
        s += f'<path d="{d}L{w+80} {hz+4}Z" fill="{c}"/>'
    s += f'<rect y="{hz}" width="{w}" height="{h-hz}" fill="#0F0820"/><path d="M{w/2-14} {hz}H{w/2+14}L{w*.86} {h}H{w*.14}Z" fill="#221540"/>'
    y, n = hz + 6, 5
    while y < h:
        q = lambda v: 1.2 + (v - hz) / (h - hz) * 11
        s += f'<path d="M{w/2-q(y):.1f} {y}H{w/2+q(y):.1f}L{w/2+q(y+n):.1f} {y+n}H{w/2-q(y+n):.1f}Z" fill="{AMBER}"/>'
        y, n = y + n * 1.9, n * 1.5
    return s


FONTS = None


def render(name, w, h, body, out, scale=1):
    global FONTS
    if FONTS is None:
        inter = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
        ttf = next((p for p in (os.path.join(HERE, "../../Soulcab/Media/fonts/Inter-Bold.ttf"), os.path.join(HERE, "../../Wuber/Media/fonts/Inter-Bold.ttf"), inter) if os.path.isfile(p)))
        FONTS = "<style>*{margin:0}" + font("Bungee", os.path.join(HERE, "fonts/Bungee.woff2")) + font("InterBold", ttf) + "</style>"
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="display:block">{defs()}{body}</svg>'
    with tempfile.TemporaryDirectory() as t:
        page = os.path.join(t, "p.html")
        with open(page, "w", encoding="utf-8") as f:
            f.write("<!doctype html><meta charset=utf-8>" + FONTS + svg)
        shot = os.path.join(t, "s.png")
        k = 2 * scale
        subprocess.run([os.environ.get("CHROME", "google-chrome"), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--default-background-color=00000000", f"--force-device-scale-factor={k}", f"--window-size={max(w,500)},{max(h,400)}",
                        "--virtual-time-budget=2000", f"--screenshot={shot}", "file://" + page], check=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        im = Image.open(shot).convert("RGBA").crop((0, 0, int(w * k), int(h * k)))
    if out:
        im.resize((int(w * scale), int(h * scale)), Image.LANCZOS).save(os.path.join(out, name + ".png"))
    return im


def at(x, y, s, body):
    return f'<g transform="translate({x} {y}) scale({s})">{body}</g>'


def rounded(w, h, r, body):
    return f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{r}"/></clipPath><g clip-path="url(#card)">{body}</g>'


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    mark = render("soulcab-icon-512", 512, 512, at(256, 256, 1.27, medal()), out)
    square = night(512, 512, 4, .62) + at(256, 196, .86, medal()) + at(256, 400, .98, sign("SOULCAB", "SUMMONS", 440, 84))
    logo = render("soulcab-square-512", 512, 512, square, out)
    logo.resize((400, 400), Image.LANCZOS).convert("RGB").save(os.path.join(out, "soulcab-curseforge-400.png"))
    head = night(1024, 512, 9, .66) + at(512, 184, .82, medal()) + at(512, 400, 1.05, sign("SOULCAB", "SUMMONS", 440, 84))
    header = render("soulcab-wide-1024", 1024, 512, head, out)
    render("soulcab-banner-1280x400", 1280, 400, night(1280, 400, 21, .72) + at(300, 196, .82, medal()) + at(800, 180, 1.5, sign("SOULCAB", "SUMMONS + FOOD + WATER", 440, 84, space=1, tiny=18)), out)
    word = render("soulcab-wordmark", 1024, 256, '<text x="2" y="200" font-family="InterBold" font-size="200" textLength="704" lengthAdjust="spacingAndGlyphs" fill="#fff">Soulcab</text>', out)
    eats = render("soulcab-eats-sign", 512, 256, at(256, 108, .98, sign("SOULCAB", "EATS", 440, 84, space=16)), out)
    badge = render("badge", 512, 512, rounded(512, 512, 72, square), None)
    if len(sys.argv) > 2:
        media = sys.argv[2]
        for name, im, size, rle in (("crest", mark, (128, 128), False), ("icon", mark, (64, 64), True), ("badge", badge, (512, 512), True),
                                    ("header", header, (1024, 512), True), ("wordmark", word, (256, 64), True), ("eats_sign", eats, (256, 128), False)):
            im = im.resize(size, Image.LANCZOS)
            path = os.path.join(media, name + ".tga")
            if rle:
                im.save(path, compression="tga_rle")
            else:  # the plain form the tests ask for: an 18-byte header and the pixels, bottom row first, nothing after them
                with open(path, "wb") as f:
                    f.write(bytes([0, 0, 2] + [0] * 9) + size[0].to_bytes(2, "little") + size[1].to_bytes(2, "little") + bytes([32, 8]))
                    f.write(im.transpose(Image.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA"))


main()
