"""Read a pixel font stored as a TrueType file and return each glyph as a
pixel grid. Only what a bitmap-style TTF needs: cmap format 4, loca/glyf
simple glyphs made of straight segments, hmtx advances."""
import struct
from math import gcd
from functools import reduce


class PixelFont:
    def __init__(self, path):
        d = self.d = open(path, "rb").read()
        n = struct.unpack(">H", d[4:6])[0]
        self.t = {}
        for i in range(n):
            tag, _, off, ln = struct.unpack(">4sIII", d[12 + 16 * i:28 + 16 * i])
            self.t[tag.decode("latin-1")] = (off, ln)
        self.upm = struct.unpack(">H", self._tab("head")[18:20])[0]
        self.loc_fmt = struct.unpack(">h", self._tab("head")[50:52])[0]
        self.nglyphs = struct.unpack(">H", self._tab("maxp")[4:6])[0]
        self.nhm = struct.unpack(">H", self._tab("hhea")[34:36])[0]
        self.cmap = self._cmap()
        self.outlines = {}
        for ch, gid in self.cmap.items():
            self.outlines[ch] = (self._contours(gid), self._advance(gid))
        coords = [abs(v) for cs, adv in self.outlines.values() for c in cs for p in c for v in p]
        coords += [adv for _, adv in self.outlines.values()]
        self.px = reduce(gcd, [c for c in coords if c]) if coords else 1

    def _tab(self, name):
        off, ln = self.t[name]
        return self.d[off:off + ln]

    def _cmap(self):
        c = self._tab("cmap")
        n = struct.unpack(">H", c[2:4])[0]
        for i in range(n):
            pid, eid, off = struct.unpack(">HHI", c[4 + 8 * i:12 + 8 * i])
            if struct.unpack(">H", c[off:off + 2])[0] == 4 and (pid, eid) in ((3, 1), (0, 3), (0, 4), (3, 0)):
                return self._fmt4(c[off:])
        raise ValueError("no cmap format 4")

    @staticmethod
    def _fmt4(s):
        segx2 = struct.unpack(">H", s[6:8])[0]
        seg = segx2 // 2
        ends = struct.unpack(f">{seg}H", s[14:14 + segx2])
        starts = struct.unpack(f">{seg}H", s[16 + segx2:16 + 2 * segx2])
        deltas = struct.unpack(f">{seg}h", s[16 + 2 * segx2:16 + 3 * segx2])
        ro_off = 16 + 3 * segx2
        ros = struct.unpack(f">{seg}H", s[ro_off:ro_off + segx2])
        out = {}
        for i in range(seg):
            for code in range(starts[i], ends[i] + 1):
                if code == 0xFFFF:
                    continue
                if ros[i] == 0:
                    gid = (code + deltas[i]) & 0xFFFF
                else:
                    p = ro_off + 2 * i + ros[i] + 2 * (code - starts[i])
                    gid = struct.unpack(">H", s[p:p + 2])[0]
                    if gid:
                        gid = (gid + deltas[i]) & 0xFFFF
                if gid and 32 <= code < 0x2500:
                    out[chr(code)] = gid
        return out

    def _advance(self, gid):
        h = self._tab("hmtx")
        i = min(gid, self.nhm - 1)
        return struct.unpack(">H", h[4 * i:4 * i + 2])[0]

    def _contours(self, gid):
        loca = self._tab("loca")
        if self.loc_fmt == 0:
            a, b = (2 * v for v in struct.unpack(">HH", loca[2 * gid:2 * gid + 4]))
        else:
            a, b = struct.unpack(">II", loca[4 * gid:4 * gid + 8])
        if a == b:
            return []
        g = self._tab("glyf")[a:b]
        nc = struct.unpack(">h", g[0:2])[0]
        if nc < 0:
            raise ValueError("composite glyphs not supported")
        ends = struct.unpack(f">{nc}H", g[10:10 + 2 * nc])
        npts = ends[-1] + 1
        p = 10 + 2 * nc
        ilen = struct.unpack(">H", g[p:p + 2])[0]
        p += 2 + ilen
        flags = []
        while len(flags) < npts:
            f = g[p]; p += 1
            flags.append(f)
            if f & 8:
                r = g[p]; p += 1
                flags.extend([f] * r)
        flags = flags[:npts]

        def read(short_bit, same_bit):
            nonlocal p
            vals, v = [], 0
            for f in flags:
                if f & short_bit:
                    dv = g[p]; p += 1
                    v += dv if f & same_bit else -dv
                elif not f & same_bit:
                    v += struct.unpack(">h", g[p:p + 2])[0]; p += 2
                vals.append(v)
            return vals

        xs = read(2, 16)
        ys = read(4, 32)
        out, s = [], 0
        for e in ends:
            out.append(list(zip(xs[s:e + 1], ys[s:e + 1])))
            s = e + 1
        return out

    def glyph(self, ch):
        """(pixels set of (col, row_from_top_of_cap), advance_px).
        Row 0 is the pixel just below y = cap; y is measured in pixels."""
        contours, adv = self.outlines[ch]
        px = self.px
        pts = [(x // px, y // px) for c in contours for x, y in c]
        pix = set()
        if pts:
            minx = min(x for x, _ in pts); maxx = max(x for x, _ in pts)
            miny = min(y for _, y in pts); maxy = max(y for _, y in pts)
            polys = [[(x / px, y / px) for x, y in c] for c in contours]
            for cx in range(minx, maxx):
                for cy in range(miny, maxy):
                    if self._inside(cx + 0.5, cy + 0.5, polys):
                        pix.add((cx, cy))
        return pix, adv // px

    @staticmethod
    def _inside(x, y, polys):
        wind = 0
        for poly in polys:
            n = len(poly)
            for i in range(n):
                x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
                if y1 <= y < y2 and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                    wind += 1
                elif y2 <= y < y1 and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                    wind -= 1
        return wind != 0


if __name__ == "__main__":
    import sys
    f = PixelFont(sys.argv[1])
    print("upm", f.upm, "pixel unit", f.px, "glyphs", len(f.cmap))
    for ch in sys.argv[2]:
        pix, adv = f.glyph(ch)
        if not pix:
            print(repr(ch), "adv", adv, "(empty)"); continue
        ys = [y for _, y in pix]; xs = [x for x, _ in pix]
        print(repr(ch), "adv", adv, "x", min(xs), max(xs), "y", min(ys), max(ys))
        for y in range(max(ys), min(ys) - 1, -1):
            print("   ", "".join("#" if (x, y) in pix else "." for x in range(min(0, min(xs)), max(xs) + 1)), y)
