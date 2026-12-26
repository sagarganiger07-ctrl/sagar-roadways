"""Draws 'Sagar Block', the condensed sign-painter lettering used on the buses,
the 3D name behind each bus and the website headings. Original, no licence needed."""
import math, os, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

OUT = os.path.join(os.path.dirname(__file__), "..", "site", "fonts")
W, H, T, B = 480, 1000, 178, 150      # width, height, stem, bar
R, r = 170, 34                        # outer / inner corner radius
KX, KY = max(R, T + r), max(R, B + r)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def corner(x, y, sx, sy):
    """Quarter bend whose outer corner sits at (x, y), opening toward sx, sy."""
    p = []
    for i in range(9):
        a = math.pi + i / 8 * math.pi / 2
        p.append((R + R * math.cos(a), R + R * math.sin(a)))
    p += [(KX, 0), (KX, B)]
    for i in range(5):
        a = -math.pi / 2 - i / 4 * math.pi / 2
        p.append((T + r + r * math.cos(a), B + r + r * math.sin(a)))
    p += [(T, KY), (0, KY)]
    return [(x + sx * a, y + sy * b) for a, b in p]


BL = lambda y=0, x=0: corner(x, y, 1, 1)
BR = lambda y=0, x=W: corner(x, y, -1, 1)
TL = lambda y=H, x=0: corner(x, y, 1, -1)
TR = lambda y=H, x=W: corner(x, y, -1, -1)
def bar(y, x0=KX, x1=W - KX): return rect(x0, y, x1, y + B)
def lst(y0, y1): return rect(0, y0, T, y1)
def rst(y0, y1): return rect(W - T, y0, W, y1)

M0, M1 = 425, 575                     # middle bar
def bowl(y0, y1):                     # right-hand bowl between y0 and y1
    return [bar(y0, 0), bar(y1 - B, 0), BR(y0), TR(y1), rst(y0 + KY - 1, y1 - KY + 1)]
def ring(y0, y1):
    return [BL(y0), BR(y0), TL(y1), TR(y1), bar(y0), bar(y1 - B), lst(y0 + KY - 1, y1 - KY + 1), rst(y0 + KY - 1, y1 - KY + 1)]
def diag(x0, y0, x1, y1, w): return [(x0, y0), (x0 + w, y0), (x1 + w, y1), (x1, y1)]

G = {
 'A': (W, [TL(), TR(), bar(H - B), lst(0, H - KY + 1), rst(0, H - KY + 1), rect(T, 270, W - T, 270 + B)]),
 'B': (W, [lst(0, H)] + bowl(0, M1) + bowl(M0, H)),
 'C': (W, [BL(), BR(), TL(), TR(), bar(0), bar(H - B), lst(KY - 1, H - KY + 1), rst(KY - 1, 350), rst(650, H - KY + 1)]),
 'D': (W, [lst(0, H)] + bowl(0, H)),
 'E': (430, [lst(0, H), rect(0, 0, 430, B), rect(0, M0, 390, M1), rect(0, H - B, 430, H)]),
 'F': (420, [lst(0, H), rect(0, M0, 380, M1), rect(0, H - B, 420, H)]),
 'G': (W, [BL(), BR(), TL(), TR(), bar(0), bar(H - B), lst(KY - 1, H - KY + 1), rst(KY - 1, 540), rst(680, H - KY + 1), rect(250, 540 - B + 10, W, 540)]),
 'H': (W, [lst(0, H), rst(0, H), rect(T, M0, W - T, M1)]),
 'I': (T, [lst(0, H)]),
 'J': (440, [corner(440, 0, -1, 1), BL(), bar(0, KX, 440 - KX), rect(440 - T, KY - 1, 440, H), lst(KY - 1, 340)]),
 'K': (500, [lst(0, H), diag(312, 0, 120, 560, 188), diag(120, 420, 300, H, 188)]),
 'L': (420, [lst(0, H), rect(0, 0, 420, B)]),
 'M': (680, [lst(0, H), rect(680 - T, 0, 680, H), diag(255, 180, 60, H, 170), diag(255, 180, 450, H, 170)]),
 'N': (510, [lst(0, H), rect(510 - T, 0, 510, H), diag(325, 0, 0, H, 185)]),
 'O': (W, ring(0, H)),
 'P': (W, [lst(0, H)] + bowl(400, H)),
 'Q': (W, ring(0, H) + [diag(380, -90, 250, 260, 150)]),
 'R': (W, [lst(0, H)] + bowl(410, H) + [diag(300, 0, 200, 480, 190)]),
 'S': (W, [BL(), BR(), bar(0), lst(KY - 1, 330), rst(KY - 1, M1 - KY + 1), TR(M1), bar(M0), BL(M0), lst(M0 + KY - 1, H - KY + 1), TL(), TR(), bar(H - B), rst(670, H - KY + 1)]),
 'T': (460, [rect(141, 0, 319, H), rect(0, H - B, 460, H)]),
 'U': (W, [BL(), BR(), bar(0), lst(KY - 1, H), rst(KY - 1, H)]),
 'V': (520, [diag(165, 0, 0, H, 190), diag(165, 0, 330, H, 190)]),
 'W': (760, [diag(130, 0, 0, H, 178), diag(130, 0, 291, 820, 178), diag(452, 0, 291, 820, 178), diag(452, 0, 582, H, 178)]),
 'X': (520, [diag(0, 0, 325, H, 195), diag(325, 0, 0, H, 195)]),
 'Y': (510, [rect(166, 0, 344, 460), diag(160, 380, 0, H, 190), diag(160, 380, 320, H, 190)]),
 'Z': (440, [rect(0, 0, 440, B), rect(0, H - B, 440, H), diag(0, B - 5, 245, H - B + 5, 195)]),
 '0': (W, ring(0, H)),
 '1': (320, [rect(142, 0, 320, H), [(0, 700), (150, 700), (320, H), (142, H)]]),
 '2': (W, [rect(0, 0, W, B), diag(0, B - 5, 290, 610, 190), rst(600, H - KY + 1), TR(), TL(), bar(H - B), lst(660, H - KY + 1)]),
 '3': (W, [BL(), bar(0), lst(KY - 1, 320), BR(), rst(KY - 1, M1 - KY + 1), TR(M1), bar(M0, 170), BR(M0), rst(M0 + KY - 1, H - KY + 1), TR(), TL(), bar(H - B), lst(680, H - KY + 1)]),
 '4': (520, [rect(290, 0, 468, H), rect(0, 210, 520, 210 + B), diag(0, 350, 230, H, 180)]),
 '5': (W, [BL(), bar(0), lst(KY - 1, 320), BR(), rst(KY - 1, 620 - KY + 1), TR(620), bar(620 - B, 0), lst(620 - B, H), rect(0, H - B, W - 20, H)]),
 '6': (W, ring(0, 610) + [lst(300, H - KY + 1), TL(), TR(), bar(H - B), rst(700, H - KY + 1)]),
 '7': (450, [rect(0, H - B, 450, H), diag(80, 0, 260, H - B + 5, 190)]),
 '8': (W, ring(0, M1) + ring(M0, H)),
 '9': (W, ring(390, H) + [rst(KY - 1, 700), BL(), BR(), bar(0), lst(KY - 1, 300)]),
 '.': (180, [rect(0, 0, 180, 170)]), ',': (180, [[(0, -120), (100, -120), (180, 0), (180, 170), (0, 170)]]),
 '-': (300, [rect(0, 390, 300, 540)]), ':': (180, [rect(0, 90, 180, 260), rect(0, 560, 180, 730)]),
 '/': (400, [diag(0, 0, 230, H, 170)]), "'": (150, [rect(0, 680, 150, H)]),
 '&': (560, ring(0, 540) + ring(480, H) + [diag(370, 0, 300, 420, 190)]),
 '+': (480, [rect(0, 390, 480, 530), rect(170, 220, 310, 700)]),
 '\u20b9': (500, [rect(0, H - 125, 500, H), rect(0, 660, 500, 780), rect(0, 430, 300, 555), TR(H, 440), rect(260, 640, 440, 830), corner(440, 430, -1, 1), diag(270, 0, 90, 440, 190)]),
}


def area(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def contours(ch):
    w, cs = G[ch]
    return w, [c if area(c) < 0 else c[::-1] for c in cs]   # clockwise = filled


def build():
    os.makedirs(OUT, exist_ok=True)
    SB = 32
    names, cmap, glyphs, adv = ['.notdef', 'space'], {32: 'space'}, {}, {}
    for n in names:
        glyphs[n] = TTGlyphPen(None).glyph()
    adv['.notdef'] = adv['space'] = (250, 0)
    for ch in G:
        n = 'u%04X' % ord(ch)
        pen = TTGlyphPen(None)
        w, cs = contours(ch)
        for c in cs:
            pen.moveTo((round(c[0][0] + SB), round(c[0][1])))
            for p in c[1:]:
                pen.lineTo((round(p[0] + SB), round(p[1])))
            pen.closePath()
        names.append(n); glyphs[n] = pen.glyph(); adv[n] = (w + 2 * SB, SB)
        cmap[ord(ch)] = n
        if ch.isalpha():
            cmap[ord(ch.lower())] = n
    fb = FontBuilder(1300, isTTF=True)
    fb.setupGlyphOrder(names); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs)
    # bounding-box lsb must match the outline
    gl = fb.font['glyf']
    fb.setupHorizontalMetrics({n: (adv[n][0], getattr(gl[n], 'xMin', 0) or 0) for n in names})
    fb.setupHorizontalHeader(ascent=1080, descent=-160)
    fb.setupNameTable({'familyName': 'Sagar Block', 'styleName': 'Regular'})
    fb.setupOS2(sTypoAscender=1080, sTypoDescender=-160, usWinAscent=1080, usWinDescent=160, sCapHeight=1000)
    fb.setupPost()
    fb.save(os.path.join(OUT, 'SagarBlock.ttf'))


if __name__ == '__main__':
    build()
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(OUT, 'SagarBlock.ttf'), 110)
    im = Image.new('RGB', (1500, 520), 'white'); d = ImageDraw.Draw(im)
    for i, t in enumerate(['SAGAR ROADWAYS VAYU BIJLI', 'NEELA AGNI RAJA CDFHKMPQTXZ', '0123456789 \u20b91,599 21:30 A&B', 'U7 5A BLR GOI']):
        d.text((20, 10 + i * 120), t, 'black', f)
    im.save(sys.argv[1])
