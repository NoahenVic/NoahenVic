"""Render Minecraft-style item tooltips as crisp pixel SVGs.

Original 5x7 pixel font (drawn for this profile, not Mojang's), Minecraft
tooltip geometry (background, gradient border, 10px lines, title gap,
1px drop shadow at 1/4 brightness) and the vanilla formatting colours.
Usage: python tools/tooltip.py assets/items [pixel-font.ttf]
Without a font file it uses the built-in 5x7 font. With a TTF pixel font
(for example the free "Minecraft" font by Craftron Gaming on DaFont) only
the drawn pixels go into the SVGs, never the font file itself.
"""
import sys
from pathlib import Path

# (first_row, rows). Rows 0-6 sit above the baseline, rows 7-8 are descender.
G = {
 'A': (0, [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"]),
 'B': (0, ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."]),
 'C': (0, [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."]),
 'D': (0, ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."]),
 'E': (0, ["#####", "#....", "#....", "####.", "#....", "#....", "#####"]),
 'F': (0, ["#####", "#....", "#....", "####.", "#....", "#....", "#...."]),
 'G': (0, [".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."]),
 'H': (0, ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"]),
 'I': (0, ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"]),
 'J': (0, ["....#", "....#", "....#", "....#", "....#", "#...#", ".###."]),
 'K': (0, ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"]),
 'L': (0, ["#....", "#....", "#....", "#....", "#....", "#....", "#####"]),
 'M': (0, ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"]),
 'N': (0, ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"]),
 'O': (0, [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."]),
 'P': (0, ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."]),
 'Q': (0, [".###.", "#...#", "#...#", "#...#", "#...#", "#..#.", ".##.#"]),
 'R': (0, ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"]),
 'S': (0, [".####", "#....", "#....", ".###.", "....#", "....#", "####."]),
 'T': (0, ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."]),
 'U': (0, ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."]),
 'V': (0, ["#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."]),
 'W': (0, ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"]),
 'X': (0, ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"]),
 'Y': (0, ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."]),
 'Z': (0, ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"]),
 'a': (2, [".###.", "....#", ".####", "#...#", ".####"]),
 'b': (0, ["#....", "#....", "#.##.", "##..#", "#...#", "#...#", "####."]),
 'c': (2, [".###.", "#....", "#....", "#....", ".###."]),
 'd': (0, ["....#", "....#", ".##.#", "#..##", "#...#", "#...#", ".####"]),
 'e': (2, [".###.", "#...#", "#####", "#....", ".###."]),
 'f': (0, ["..##", ".#..", "####", ".#..", ".#..", ".#..", ".#.."]),
 'g': (2, [".####", "#...#", "#...#", "#...#", ".####", "....#", "####."]),
 'h': (0, ["#....", "#....", "#.##.", "##..#", "#...#", "#...#", "#...#"]),
 'i': (0, ["#", ".", "#", "#", "#", "#", "#"]),
 'j': (0, ["...#", "....", "...#", "...#", "...#", "...#", "...#", "#..#", ".##."]),
 'k': (0, ["#...", "#...", "#..#", "#.#.", "##..", "#.#.", "#..#"]),
 'l': (0, ["#.", "#.", "#.", "#.", "#.", "#.", ".#"]),
 'm': (2, ["##.#.", "#.#.#", "#.#.#", "#...#", "#...#"]),
 'n': (2, ["####.", "#...#", "#...#", "#...#", "#...#"]),
 'o': (2, [".###.", "#...#", "#...#", "#...#", ".###."]),
 'p': (2, ["#.##.", "##..#", "#...#", "#...#", "####.", "#....", "#...."]),
 'q': (2, [".##.#", "#..##", "#...#", "#...#", ".####", "....#", "....#"]),
 'r': (2, ["#.##.", "##..#", "#....", "#....", "#...."]),
 's': (2, [".####", "#....", ".###.", "....#", "####."]),
 't': (0, [".#.", ".#.", "###", ".#.", ".#.", ".#.", "..#"]),
 'u': (2, ["#...#", "#...#", "#...#", "#...#", ".####"]),
 'v': (2, ["#...#", "#...#", "#...#", ".#.#.", "..#.."]),
 'w': (2, ["#...#", "#...#", "#.#.#", "#.#.#", ".#.#."]),
 'x': (2, ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"]),
 'y': (2, ["#...#", "#...#", "#...#", "#...#", ".####", "....#", "####."]),
 'z': (2, ["#####", "...#.", "..#..", ".#...", "#####"]),
 '0': (0, [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."]),
 '1': (0, ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"]),
 '2': (0, [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"]),
 '3': (0, [".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."]),
 '4': (0, ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."]),
 '5': (0, ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."]),
 '6': (0, ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."]),
 '7': (0, ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."]),
 '8': (0, [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."]),
 '9': (0, [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."]),
 ',': (5, ["#", "#", "#"]),
 '.': (6, ["#"]),
 ':': (2, ["#", ".", ".", ".", "#"]),
 '(': (0, ["..#", ".#.", "#..", "#..", "#..", ".#.", "..#"]),
 ')': (0, ["#..", ".#.", "..#", "..#", "..#", ".#.", "#.."]),
 '-': (4, ["####"]),
 '+': (2, ["..#..", "..#..", "#####", "..#..", "..#.."]),
 '/': (0, ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."]),
 '!': (0, ["#", "#", "#", "#", "#", ".", "#"]),
 "'": (0, ["#", "#"]),
 '?': (0, [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."]),
}
SPACE = 3


class BuiltinFont:
    """The original 5x7 font above. K = font units per Minecraft pixel."""
    K = 1
    CAP = 7

    def advance(self, ch):
        return SPACE + 1 if ch == ' ' else len(G[ch][1][0]) + 1

    def pixels(self, ch):
        if ch == ' ':
            return []
        top, rows = G[ch]
        return [(c, top + r) for r, row in enumerate(rows) for c, px in enumerate(row) if px == '#']


class TTFFont:
    """A pixel font stored as a TrueType file (e.g. the Minecraft font).
    Only the drawn pixels end up in the SVG, never the font file."""
    K = 2

    def __init__(self, path):
        from ttfpixels import PixelFont
        self.f = PixelFont(path)
        self.CAP = max(y for y in (yy for _, yy in self.f.glyph('H')[0])) + 1
        self.cache = {}

    def _g(self, ch):
        if ch not in self.cache:
            self.cache[ch] = self.f.glyph(ch)
        return self.cache[ch]

    def advance(self, ch):
        return self._g(ch)[1]

    def pixels(self, ch):
        return [(x, self.CAP - 1 - y) for x, y in self._g(ch)[0]]


FONT = BuiltinFont()

# Vanilla formatting colours (section-sign codes).
C = {'0': "000000", '1': "0000AA", '2': "00AA00", '3': "00AAAA", '4': "AA0000",
     '5': "AA00AA", '6': "FFAA00", '7': "AAAAAA", '8': "555555", '9': "5555FF",
     'a': "55FF55", 'b': "55FFFF", 'c': "FF5555", 'd': "FF55FF", 'e': "FFFF55",
     'f': "FFFFFF"}


def shadow(hexcol):
    return "".join(f"{int(hexcol[i:i+2], 16) // 4:02X}" for i in (0, 2, 4))


def parse(line):
    """'&6&lNoah &8x' -> [(text, colour, bold)]"""
    out, col, bold, i, buf = [], "AAAAAA", False, 0, ""
    while i < len(line):
        if line[i] == '&' and i + 1 < len(line):
            if buf:
                out.append((buf, col, bold)); buf = ""
            code = line[i + 1]
            if code == 'l':
                bold = True
            elif code == 'r':
                col, bold = "AAAAAA", False
            else:
                col, bold = C[code], False
            i += 2
            continue
        buf += line[i]; i += 1
    if buf:
        out.append((buf, col, bold))
    return out


def line_width(segs):
    """Width from the first column to the last lit pixel."""
    xs = [x for x, _, _ in glyph_pixels(segs, 0, 0)]
    return max(xs) + 1 if xs else 0


def glyph_pixels(segs, x0, y0):
    """Yield (x, y, colour) for every lit pixel of one line."""
    x = x0
    for text, col, bold in segs:
        for ch in text:
            for c, r in FONT.pixels(ch):
                yield x + c, y0 + r, col
                if bold:
                    yield x + c + FONT.K, y0 + r, col
            x += FONT.advance(ch) + (FONT.K if bold and ch != ' ' else 0)


def runs(pixels):
    """Merge horizontal runs of the same colour into rects."""
    by = {}
    for x, y, col in pixels:
        by.setdefault((y, col), set()).add(x)
    for (y, col), xs in by.items():
        xs = sorted(xs)
        start = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == prev + 1:
                prev = x
                continue
            yield start, y, prev - start + 1, col
            if x is not None:
                start = prev = x


def tooltip(lines, title, desc, min_width=0, scale=3):
    """Geometry is Minecraft's, in Minecraft pixels times K font units."""
    K = FONT.K
    segs = [parse(l) for l in lines]
    w = max(min_width, max(line_width(s) for s in segs))
    h = 8 * K + (len(lines) - 1) * 10 * K + (2 * K if len(lines) > 1 else 0)
    # Text origin; the tooltip extends 4px left/up and 4px right/down.
    ox, oy = 4 * K, 4 * K
    W, H = w + 8 * K, h + 8 * K
    r = []

    def rect(x, y, rw, rh, fill, op=None):
        o = f' fill-opacity="{op}"' if op is not None else ""
        r.append(f'<rect x="{x}" y="{y}" width="{rw}" height="{rh}" fill="#{fill}"{o}/>')

    bg, bop = "100010", "0.94"
    rect(ox - 3 * K, oy - 4 * K, w + 6 * K, K, bg, bop)          # top strip
    rect(ox - 3 * K, oy + h + 3 * K, w + 6 * K, K, bg, bop)      # bottom strip
    rect(ox - 3 * K, oy - 3 * K, w + 6 * K, h + 6 * K, bg, bop)  # body
    rect(ox - 4 * K, oy - 3 * K, K, h + 6 * K, bg, bop)          # left strip
    rect(ox + w + 3 * K, oy - 3 * K, K, h + 6 * K, bg, bop)      # right strip
    # Border: 1px, purple, fading darker towards the bottom.
    for bx in (ox - 3 * K, ox + w + 2 * K):
        r.append(f'<rect x="{bx}" y="{oy - 2 * K}" width="{K}" height="{h + 4 * K}" fill="url(#b)"/>')
    rect(ox - 3 * K, oy - 3 * K, w + 6 * K, K, "5000FF", "0.31")
    rect(ox - 3 * K, oy + h + 2 * K, w + 6 * K, K, "28007F", "0.31")

    pix = []
    for i, s in enumerate(segs):
        y = oy + i * 10 * K + (2 * K if i > 0 else 0)
        pix.extend(glyph_pixels(s, ox, y))
    shadow_px = [(x + K, y + K, shadow(c)) for x, y, c in pix]
    for layer in (shadow_px, pix):
        paths = {}
        for x, y, rw, col in runs(layer):
            paths.setdefault(col, []).append(f"M{x} {y}h{rw}v1h-{rw}z")
        for col, d in paths.items():
            r.append(f'<path fill="#{col}" d="{"".join(d)}"/>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * scale // K}" height="{H * scale // K}" '
        f'viewBox="0 0 {W} {H}" shape-rendering="crispEdges" role="img" aria-labelledby="t d">'
        f'<title id="t">{title}</title><desc id="d">{desc}</desc>'
        '<defs><linearGradient id="b" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#5000FF" stop-opacity="0.31"/>'
        '<stop offset="1" stop-color="#28007F" stop-opacity="0.31"/>'
        '</linearGradient></defs>' + "".join(r) + '</svg>\n'
    )


def plain(lines):
    import re
    return " ".join(re.sub(r"&.", "", l).strip() for l in lines if re.sub(r"&.", "", l).strip())


CARDS = {
    "noah": [
        "&6&lNoah &8(NoaxH)",
        "&7Makes Minecraft plugins, websites",
        "&7and strange experiments.",
        "",
        "&7Java V",
        "&7JavaScript IV",
        "&7Python III",
        "&7Luau II",
        "",
        "&7When on GitHub:",
        "&2 126,000 lines open-sourced",
        "&8github:noahenvic",
    ],
    "shotzokcore": [
        "&dShotzokCore",
        "&7The plugin that ran ShotSurvival.",
        "&7Menus, cash, homes, a Discord bot",
        "&7and about 30 other parts.",
        "",
        "&9Free and open source (GPL-3.0)",
        "&8github:shotsurvival/shotzokcore",
    ],
    "base985161": [
        "&bBASE985161",
        "&7Turns any file into text, using",
        "&7985,161 different symbols.",
        "&7Works in Python and JavaScript.",
        "",
        "&9Fully reversible",
        "&8github:noahenvic/base985161",
    ],
    "base262144": [
        "&eBASE262144",
        "&7The same idea with 262,144",
        "&7symbols. Each one holds 18 bits.",
        "&7Looks like an alien alphabet.",
        "",
        "&9Comes with a draft spec",
        "&8github:noahenvic/base262144",
    ],
    "rc-cup": [
        "&fRC Cup Template",
        "&7A website template for RC Cup",
        "&7teams. All text lives in JSON,",
        "&7so you never touch the HTML.",
        "",
        "&9Dutch and English",
        "&8github:noahenvic/rc-cup-template",
    ],
}

if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.path.insert(0, str(Path(__file__).parent))
        FONT = TTFFont(sys.argv[2])
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    project_width = max(line_width(parse(l)) for k, ls in CARDS.items() if k != "noah" for l in ls)
    for name, lines in CARDS.items():
        title = "Noah (NoaxH)" if name == "noah" else plain(lines[:1])
        svg = tooltip(lines, title, plain(lines), 0 if name == "noah" else project_width)
        (out / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(name, len(svg), "bytes")
