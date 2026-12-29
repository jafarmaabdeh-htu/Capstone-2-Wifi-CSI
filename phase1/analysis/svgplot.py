"""A very small SVG plotter (numpy only): axes with ticks, lines, points, horizontal bands, legend.
PNG: macOS `qlmanage -t -s 1400 -o DIR file.svg` renders an SVG to DIR/file.svg.png."""
import math
from html import escape

PALETTE = {  # one colour per board (orange as vermillion, white drawn grey, yellow as gold); a room takes its door board's colour
    "TX1": "#D55E00", "TX2": "#7F7F7F", "TX3": "#E6B800", "RX": "#CC79A7",
    "Room C": "#D55E00", "Room B": "#7F7F7F", "Room A": "#E6B800", "Hallway": "#0072B2", "Entrance": "#CC79A7",
    "none": "#DDDDDD", "still": "#009E73", "empty": "#56B4E9", "walking": "#882255"}


def _ticks(lo, hi, n=5, log=False):
    if log:
        out, e = [], math.floor(math.log10(lo))
        while 10 ** e <= hi * 1.0001:
            for m in (1, 2, 5):
                v = m * 10 ** e
                if lo <= v <= hi:
                    out.append(v)
            e += 1
        return out or [lo, hi]
    span = hi - lo or 1.0
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    v = math.ceil(lo / step) * step
    out = []
    while v <= hi + 1e-9 * span:
        out.append(round(v, 10)); v += step
    return out


def _fmt(v):
    return f"{v:g}" if abs(v) >= 0.01 or v == 0 else f"{v:.1e}"


class Fig:
    def __init__(self, w=760, h=460, title="", xlabel="", ylabel="", xlim=None, ylim=None, logx=False, logy=False):
        self.w, self.h, self.title, self.xlabel, self.ylabel = w, h, title, xlabel, ylabel
        self.xlim, self.ylim, self.logx, self.logy = xlim, ylim, logx, logy
        self.items, self.legend = [], []
        self.m = dict(l=70, r=170, t=40, b=55)
        self.yticks = True      # False: no y tick labels (lane plots label their own rows)
        self.xticks = True      # False: no x tick labels (bar charts label their own groups)

    def _sx(self, x):
        lo, hi = self.xlim
        f = (math.log10(x) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) if self.logx else (x - lo) / (hi - lo)
        return self.m["l"] + f * (self.w - self.m["l"] - self.m["r"])

    def _sy(self, y):
        lo, hi = self.ylim
        f = (math.log10(y) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) if self.logy else (y - lo) / (hi - lo)
        return self.h - self.m["b"] - f * (self.h - self.m["t"] - self.m["b"])

    def line(self, xs, ys, color="#333", width=2, dash=None, label=None):
        self.items.append(("line", list(xs), list(ys), color, width, dash))
        if label: self.legend.append((label, color, "line"))

    def points(self, xs, ys, color="#333", r=4, label=None, hollow=False):
        self.items.append(("pts", list(xs), list(ys), color, r, hollow))
        if label: self.legend.append((label, color, "pt_hollow" if hollow else "pt"))

    def band(self, x0, x1, y0, y1, color, label=None):
        self.items.append(("band", x0, x1, y0, y1, color))
        if label and label not in [l for l, _, _ in self.legend]: self.legend.append((label, color, "band"))

    def text(self, x, y, s, size=11, color="#333", anchor="start"):
        self.items.append(("text", x, y, s, size, color, anchor))

    def _auto(self):
        xs = [v for it in self.items if it[0] in ("line", "pts") for v in it[1]]
        ys = [v for it in self.items if it[0] in ("line", "pts") for v in it[2]]
        if self.xlim is None and xs:
            lo, hi = min(xs), max(xs); pad = 0 if self.logx else 0.05 * (hi - lo or 1)
            self.xlim = (lo / 1.3, hi * 1.3) if self.logx else (lo - pad, hi + pad)
        if self.ylim is None and ys:
            lo, hi = min(ys), max(ys); pad = 0 if self.logy else 0.08 * (hi - lo or 1)
            self.ylim = (lo / 1.5, hi * 1.5) if self.logy else (lo - pad, hi + pad)

    def svg(self):
        self._auto()
        W, H, m = self.w, self.h, self.m
        dw = min(W, 760); dh = round(H * dw / W)                   # displayed size; macOS's renderer crops wider figures
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{dw}" height="{dh}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
             f'<rect width="{W}" height="{H}" fill="white"/>',
             f'<text x="{W / 2 - m["r"] / 2 + m["l"] / 2}" y="24" text-anchor="middle" font-size="15" font-weight="bold">{escape(self.title)}</text>']
        x0, x1, y0, y1 = m["l"], W - m["r"], m["t"], H - m["b"]
        for v in (_ticks(*self.xlim, log=self.logx) if self.xticks else []):
            X = self._sx(v)
            o.append(f'<line x1="{X:.1f}" y1="{y0}" x2="{X:.1f}" y2="{y1}" stroke="#eee"/><text x="{X:.1f}" y="{y1 + 17}" text-anchor="middle" font-size="11">{_fmt(v)}</text>')
        for v in (_ticks(*self.ylim, log=self.logy) if self.yticks else []):
            Y = self._sy(v)
            o.append(f'<line x1="{x0}" y1="{Y:.1f}" x2="{x1}" y2="{Y:.1f}" stroke="#eee"/><text x="{x0 - 6}" y="{Y + 4:.1f}" text-anchor="end" font-size="11">{_fmt(v)}</text>')
        o.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="#999"/>')
        o.append(f'<text x="{(x0 + x1) / 2}" y="{H - 14}" text-anchor="middle" font-size="12">{escape(self.xlabel)}</text>')
        o.append(f'<text transform="translate(16,{(y0 + y1) / 2}) rotate(-90)" text-anchor="middle" font-size="12">{escape(self.ylabel)}</text>')
        clip = lambda X, Y: x0 - 1 <= X <= x1 + 1 and y0 - 1 <= Y <= y1 + 1
        for it in self.items:
            if it[0] == "band":
                _, a, b, c, d, col = it
                X0, X1 = sorted((self._sx(a), self._sx(b))); Y0, Y1 = sorted((self._sy(c), self._sy(d)))
                o.append(f'<rect x="{X0:.1f}" y="{Y0:.1f}" width="{max(X1 - X0, 0.5):.1f}" height="{Y1 - Y0:.1f}" fill="{col}" opacity="0.85"/>')
            elif it[0] == "line":
                _, xs, ys, col, wd, dash = it
                pts = " ".join(f"{self._sx(x):.1f},{self._sy(y):.1f}" for x, y in zip(xs, ys) if not (math.isnan(x) or math.isnan(y)))
                o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{wd}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
            elif it[0] == "pts":
                _, xs, ys, col, r, hollow = it
                for x, y in zip(xs, ys):
                    if math.isnan(x) or math.isnan(y): continue
                    X, Y = self._sx(x), self._sy(y)
                    if clip(X, Y):
                        o.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="{r}" ' + (f'fill="white" stroke="{col}" stroke-width="2"/>' if hollow else f'fill="{col}" opacity="0.85"/>'))
            elif it[0] == "text":
                _, x, y, s, size, col, anchor = it
                o.append(f'<text x="{self._sx(x):.1f}" y="{self._sy(y):.1f}" font-size="{size}" fill="{col}" text-anchor="{anchor}">{escape(s)}</text>')
        for i, (lab, col, kind) in enumerate(self.legend):
            Y = y0 + 12 + 20 * i; X = x1 + 14
            mark = (f'<line x1="{X}" y1="{Y}" x2="{X + 18}" y2="{Y}" stroke="{col}" stroke-width="3"/>' if kind == "line"
                    else f'<rect x="{X + 3}" y="{Y - 6}" width="12" height="12" fill="{col}"/>' if kind == "band"
                    else f'<circle cx="{X + 9}" cy="{Y}" r="5" fill="white" stroke="{col}" stroke-width="2"/>' if kind == "pt_hollow"
                    else f'<circle cx="{X + 9}" cy="{Y}" r="5" fill="{col}"/>')
            o.append(mark + f'<text x="{X + 24}" y="{Y + 4}" font-size="11">{escape(lab)}</text>')
        o.append("</svg>")
        return "\n".join(o)

    def save(self, path):
        with open(path, "w") as f:
            f.write(self.svg())


def to_png(svg_path, px=1520):
    """Render an SVG to PNG next to it with macOS's built-in renderer (qlmanage, square thumbnail), cropped with sips."""
    import re
    import subprocess
    from pathlib import Path
    svg_path = Path(svg_path)
    m = re.search(r'width="(\d+)" height="(\d+)"', svg_path.read_text()[:400])
    w, h = int(m[1]), int(m[2])
    subprocess.run(["qlmanage", "-t", "-s", str(px), "-o", str(svg_path.parent), str(svg_path)], capture_output=True, timeout=120)
    tmp = svg_path.with_name(svg_path.name + ".png")
    if not tmp.exists():
        return None
    out = svg_path.with_suffix(".png")
    if w >= h:                                   # the renderer puts the figure at the top-left of the square
        ch = round(px * h / w); args = [str(ch), str(px), "--cropOffset", "1", "1"]   # sips treats 0 as "not set" (centre crop)
    else:
        cw = round(px * w / h); args = [str(px), str(cw), "--cropOffset", "1", "1"]
    subprocess.run(["sips", "--cropToHeightWidth", *args[:2], *args[2:], str(tmp), "--out", str(out)], capture_output=True, timeout=60)
    tmp.unlink(missing_ok=True)
    return out
