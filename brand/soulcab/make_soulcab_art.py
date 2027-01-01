"""Draws the Soulcab brand and the in-game pictures that carry it. Original work for Soulcab; no Wuber art is used.

    python3 brand/soulcab/make_soulcab_art.py <out folder> [addon Media folder] [--new-year 2027]

--new-year draws the same pictures with a party hat, fireworks and a greeting: brand/soulcab/new-year-2027/ and Soulcab/Media/newyear/.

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


PARTY = ("#FFD766", "#FF7AC6", "#5FE3D0", "#C58BFF", "#FFF6D6")


def firework(x, y, size, colour, seed):
    """one burst: rays that thin out towards the middle, with a spark at each end"""
    r, s, n = random.Random(seed), "", 16
    for i in range(n):
        a, far = (i + r.uniform(-.15, .15)) * 2 * math.pi / n, size * r.uniform(.82, 1) * (1 if i % 2 else .68)
        ca, sa = math.cos(a), math.sin(a)
        s += (f'<path d="M{far*.3*ca:.1f} {far*.3*sa:.1f}L{far*.9*ca-far*.018*sa:.1f} {far*.9*sa+far*.018*ca:.1f}L{far*.9*ca+far*.018*sa:.1f} {far*.9*sa-far*.018*ca:.1f}Z" fill="{colour}"/>'
              f'<circle cx="{far*ca:.1f}" cy="{far*sa:.1f}" r="{size*.034:.1f}" fill="#FFF6D6"/>')
    return (f'<g transform="translate({x} {y})"><circle r="{size*.8}" fill="{colour}" opacity=".3" filter="url(#blur)"/>{s}'
            f'<circle r="{size*.07:.1f}" fill="#FFF6D6"/></g>')


def confetti(w, h, n, seed):
    r, s = random.Random(seed), ""
    for _ in range(n):
        x, y, c = r.random() * w, r.random() * h, r.choice(PARTY)
        s += f'<rect x="-4" y="-2.5" width="8" height="5" rx="1" fill="{c}" opacity="{r.uniform(.6,1):.2f}" transform="translate({x:.0f} {y:.0f}) rotate({r.randrange(180)}) scale({r.uniform(.8,1.5):.2f})"/>'
    return s


def hat():
    """a striped party hat for the top of the medal: its brim is centred on 0,0 and its tip is 150 up"""
    cone = "M-66 0L0 -146L66 0Q0 26 -66 0Z"
    stripes = "".join(f'<path d="M-90 {y}L90 {y-52}V{y-26}L-90 {y+26}Z" fill="{c}"/>' for y, c in ((-96, "#FF7AC6"), (-44, "#5FE3D0"), (8, "#FF7AC6")))
    pom = "".join(f'<circle cx="{16*math.cos(k*math.pi/4):.1f}" cy="{-148+16*math.sin(k*math.pi/4):.1f}" r="10" fill="{AMBER_LIGHT}"/>' for k in range(8))
    return (f'<path d="{cone}" fill="{INK}" stroke="{INK}" stroke-width="18" stroke-linejoin="round"/><circle cy="-148" r="33" fill="{INK}"/>'
            f'<clipPath id="cone"><path d="{cone}"/></clipPath><path d="{cone}" fill="#7A35E0"/><g clip-path="url(#cone)">{stripes}<path d="M0 -146L66 0V40H18Z" fill="{INK}" opacity=".22"/></g>'
            f'{pom}<circle cy="-148" r="14" fill="#FFF6D6"/>')


def partymedal():
    """the mark in its party hat: 200 to each side and below the middle, about 345 above it"""
    return medal() + '<g transform="rotate(-14) translate(0 -172)">' + hat() + "</g>"


def sign(word, small, w, size, h=118, space=9, tiny=30, plate=.72):
    """a lit cab roof light with the name on it, centred on 0,0"""
    a, b = w / 2, w / 2 - 22
    box = f"M{-b} {-h/2}H{b}Q{b+10} {-h/2} {b+12} {-h/2+10}L{a} {h/2-8}Q{a} {h/2} {a-8} {h/2}H{-a+8}Q{-a} {h/2} {-a} {h/2-8}L{-b-12} {-h/2+10}Q{-b-10} {-h/2} {-b} {-h/2}Z"
    out = (f'<path d="{box}" fill="{AMBER}" filter="url(#blur)" opacity=".8"/><path d="{box}" fill="url(#lit)" stroke="{INK}" stroke-width="12" stroke-linejoin="round" paint-order="stroke"/>'
           f'<text text-anchor="middle" y="{size*.36:.1f}" font-family="Bungee" font-size="{size}" fill="{INK}">{word}</text>')
    if small:
        y = h / 2 + 6
        out += (f'<rect x="{-w*plate/2}" y="{y}" width="{w*plate}" height="44" rx="6" fill="{INK}"/>'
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


def normal(out):
    """the everyday artwork; returns the pictures the addon uses"""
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
    return mark, badge, header, word, eats


def new_year(out, year):
    """the same set for New Year; the wordmark stays as it is"""
    hello = "HAPPY NEW YEAR " + year
    greet = lambda: sign("SOULCAB", hello, 440, 84, space=1, tiny=25, plate=.86)
    mark = render("soulcab-icon-512", 512, 512, at(256, 322, .92, partymedal()), out)
    sky = firework(84, 96, 84, PARTY[1], 1) + firework(436, 84, 78, PARTY[2], 2) + firework(452, 236, 54, PARTY[0], 3) + firework(58, 250, 52, PARTY[3], 4)
    square = night(512, 512, 4, .62) + sky + confetti(512, 340, 46, 5) + at(256, 246, .67, partymedal()) + at(256, 400, .98, greet())
    logo = render("soulcab-square-512", 512, 512, square, out)
    logo.resize((400, 400), Image.LANCZOS).convert("RGB").save(os.path.join(out, "soulcab-curseforge-400.png"))
    sky = (firework(170, 130, 118, PARTY[1], 6) + firework(850, 120, 112, PARTY[2], 7) + firework(330, 236, 62, PARTY[3], 8) + firework(716, 250, 58, PARTY[0], 9)
           + firework(60, 290, 58, PARTY[0], 10) + firework(966, 288, 62, PARTY[1], 11))
    head = night(1024, 512, 9, .66) + sky + confetti(1024, 350, 80, 12) + at(512, 246, .67, partymedal()) + at(512, 400, 1.05, greet())
    header = render("soulcab-wide-1024", 1024, 512, head, out)
    sky = firework(92, 96, 84, PARTY[1], 13) + firework(1204, 92, 82, PARTY[2], 14) + firework(506, 64, 50, PARTY[3], 15) + firework(1206, 262, 50, PARTY[0], 16) + firework(64, 262, 48, PARTY[2], 17)
    render("soulcab-banner-1280x400", 1280, 400, night(1280, 400, 21, .72) + sky + confetti(1280, 290, 80, 18) + at(300, 250, .69, partymedal()) + at(800, 180, 1.5, greet()), out)
    eats = render("soulcab-eats-sign", 512, 256, at(256, 128, .9, sign("SOULCAB", "EATS", 440, 84, space=16)) + at(92, 84, .4, '<g transform="rotate(-16)">' + hat() + "</g>"), out)
    badge = render("badge", 512, 512, rounded(512, 512, 72, square), None)
    # for the website: its link preview, and the hat alone, to lay over soulcab-icon-512 (same width, its top edge 194 above the icon's)
    sky = (firework(190, 150, 130, PARTY[1], 6) + firework(1010, 150, 130, PARTY[2], 7) + firework(376, 300, 66, PARTY[3], 8) + firework(834, 306, 62, PARTY[0], 9)
           + firework(76, 356, 62, PARTY[0], 10) + firework(1130, 356, 64, PARTY[1], 11))
    render("soulcab-og", 1200, 630, night(1200, 630, 9, .66) + sky + confetti(1200, 430, 90, 12) + at(600, 300, .82, partymedal()) + at(600, 496, 1.25, greet()), out)
    render("soulcab-hat", 512, 280, at(256, 450, 1.27, '<g transform="rotate(-14) translate(0 -172)">' + hat() + "</g>"), out)
    return mark, badge, header, None, eats


def main():
    args = sys.argv[1:]
    year = args.pop(args.index("--new-year") + 1) if "--new-year" in args else None
    if year:
        args.remove("--new-year")
    out = args[0]
    os.makedirs(out, exist_ok=True)
    mark, badge, header, word, eats = new_year(out, year) if year else normal(out)
    if len(args) > 1:
        media = args[1]
        os.makedirs(media, exist_ok=True)
        for name, im, size, rle in (("crest", mark, (128, 128), False), ("icon", mark, (64, 64), True), ("badge", badge, (512, 512), True),
                                    ("header", header, (1024, 512), True), ("wordmark", word, (256, 64), True), ("eats_sign", eats, (256, 128), False)):
            if im is None:
                continue
            im = im.resize(size, Image.LANCZOS)
            path = os.path.join(media, name + ".tga")
            if rle:
                im.save(path, compression="tga_rle")
            else:  # the plain form the tests ask for: an 18-byte header and the pixels, bottom row first, nothing after them
                with open(path, "wb") as f:
                    f.write(bytes([0, 0, 2] + [0] * 9) + size[0].to_bytes(2, "little") + size[1].to_bytes(2, "little") + bytes([32, 8]))
                    f.write(im.transpose(Image.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA"))


main()
