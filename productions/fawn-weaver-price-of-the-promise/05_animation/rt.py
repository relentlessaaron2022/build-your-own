"""Relentless Times motion-graphics engine. 1920x1080, 24 fps.
Each template is a class: T(dur, **kw); .frame(t) -> RGB PIL image.
render(tpl, out_mp4) pipes frames to ffmpeg (x264, crf 14)."""
import math, os, re, subprocess, html
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

W, H, FPS = 1920, 1080, 24
INK, DIM, GOLD, RED, BG = (242, 238, 230), (150, 148, 142), (212, 164, 74), (200, 78, 56), (10, 11, 14)
PAPER, STEEL = (236, 231, 220), (120, 150, 185)
FD = '/usr/share/fonts/opentype/inter/'
FONTS = {
    'black': FD + 'InterDisplay-Black.otf', 'xbold': FD + 'InterDisplay-ExtraBold.otf', 'bold': FD + 'Inter-Bold.otf',
    'semi': FD + 'Inter-SemiBold.otf', 'med': FD + 'Inter-Medium.otf', 'reg': FD + 'Inter-Regular.otf', 'light': FD + 'InterDisplay-Light.otf',
    'serif': '/usr/share/fonts/X11/Type1/c0648bt_.pfb', 'serifi': '/usr/share/fonts/X11/Type1/c0649bt_.pfb',
    'mono': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf', 'monob': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf',
}
@lru_cache(None)
def F(name, size): return ImageFont.truetype(FONTS[name], size)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def seg(t, a, b): return eo((t - a) / max(b - a, 1e-6))
def lerp(a, b, x): return a + (b - a) * x

# ---------- background: deep gradient, vignette, film grain ----------
def _base():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W * .5) / (W * .62)) ** 2 + ((y - H * .45) / (H * .75)) ** 2)
    v = np.clip(1.05 - r * .55, 0, 1)
    g = np.stack([14 * v + 4, 15 * v + 5, 19 * v + 7], -1)
    return Image.fromarray(g.astype(np.uint8), 'RGB')
BASE = _base()
_rng = np.random.default_rng(7)
GRAIN = [Image.fromarray((_rng.normal(128, 22, (H // 2, W // 2))).clip(0, 255).astype(np.uint8), 'L').resize((W, H)) for _ in range(6)]

def canvas(t):
    return BASE.copy().convert('RGBA')

def grain(img, t, amt=0.05):
    g = GRAIN[int(t * 12) % 6]
    gray = Image.merge('RGB', (g, g, g))
    return Image.blend(img.convert('RGB'), gray, amt) if amt else img.convert('RGB')

def layer(): L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); return L, ImageDraw.Draw(L)

def T(d, xy, s, font, fill=INK, a=1.0, anchor='la', spacing=10, track=0, align='left'):
    if a <= 0: return
    col = fill + (int(255 * clamp(a)),)
    if track:
        x, y = xy
        tw = sum(d.textlength(c, font=font) + track for c in s) - track
        if anchor[0] == 'm': x -= tw / 2
        elif anchor[0] == 'r': x -= tw
        for c in s:
            d.text((x, y), c, font=font, fill=col, anchor='l' + anchor[1]); x += d.textlength(c, font=font) + track
    else:
        d.multiline_text(xy, s, font=font, fill=col, anchor=anchor, spacing=spacing, align=align)

def wrap(d, s, font, width):
    if '\n' in s: return [ln for para in s.split('\n') for ln in wrap(d, para, font, width)]
    out, line = [], ''
    for w in s.split(' '):
        tst = (line + ' ' + w).strip()
        if d.textlength(tst, font=font) > width and line: out.append(line); line = w
        else: line = tst
    out.append(line); return out

def finish(img, t, chapter=None, tag=None, ga=0.045, fade_in=0.35, fade_out=0.0, dur=None):
    L, d = layer()
    # brand bug, bottom right
    T(d, (W - 64, H - 58), 'RELENTLESS TIMES', F('semi', 20), INK, 0.55, anchor='rs', track=4)
    d.rectangle([W - 64 - 28, H - 50, W - 64, H - 47], fill=GOLD + (150,))
    if chapter: T(d, (64, 58), chapter.upper(), F('semi', 18), DIM, 0.8, anchor='ls', track=3)
    if tag:  # allegation / attribution tag, bottom left
        f = F('semi', 20); tw = d.textlength(tag.upper(), font=f) + 3 * len(tag)
        d.rectangle([64, H - 86, 64 + tw + 28, H - 48], outline=GOLD + (170,), width=2)
        T(d, (78, H - 67), tag.upper(), f, GOLD, 0.95, anchor='lm', track=3)
    img = Image.alpha_composite(img.convert('RGBA'), L)
    out = grain(img, t, ga)
    k = 1.0
    if fade_in: k = min(k, clamp(t / fade_in))
    if fade_out and dur: k = min(k, clamp((dur - t) / fade_out))
    if k < 1: out = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), out, k)
    return out

class Tpl:
    chapter = None; tag = None; fade_out = 0.0; speedup = True
    def __init__(self, dur, chapter=None, tag=None, **kw):
        self.dur, self.chapter, self.tag, self.kw = dur, chapter, tag, kw; self.setup(**kw)
    def setup(self, **kw): pass
    def frame(self, t):
        k = max(1.0, 3.0 / max(self.dur, .5)) if self.speedup else 1.0   # short beats: play the build faster so every reveal lands
        img = self.draw(t * k)
        return finish(img, t, self.chapter, self.tag, fade_out=self.fade_out, dur=self.dur)

# ---------- templates ----------
class Title(Tpl):
    """lines: [(text, style)], style in kicker|title|sub|tiny"""
    def setup(self, lines, y=None): self.lines = lines; self.y = y
    def draw(self, t):
        img = canvas(t); L, d = layer()
        sty = {'kicker': (F('semi', 30), GOLD, 8, 64), 'title': (F('black', 150), INK, 2, 170), 'title2': (F('black', 104), INK, 1, 124),
               'sub': (F('light', 54), INK, 1, 80), 'tiny': (F('semi', 24), DIM, 5, 50), 'date': (F('semi', 44), INK, 6, 70)}
        hs = sum(sty[s][3] for _, s in self.lines); y = self.y or (H - hs) / 2
        for i, (s, st) in enumerate(self.lines):
            f, c, tr, lh = sty[st]; a = seg(t, 0.25 + i * 0.35, 1.0 + i * 0.35)
            T(d, (W / 2, y + lh / 2 + (1 - a) * 18), s, f, c, a, anchor='mm', track=tr); y += lh
        return Image.alpha_composite(img, L)

class Chapter(Tpl):
    def setup(self, n, name): self.n, self.name = n, name
    def draw(self, t):
        img = canvas(t); L, d = layer()
        a1, a2, a3 = seg(t, .1, .7), seg(t, .35, 1.1), seg(t, .2, 1.4)
        T(d, (W / 2, H / 2 - 92), f'CHAPTER {self.n}', F('semi', 30), GOLD, a1, anchor='mm', track=10)
        w = 220 * a3; d.rectangle([W / 2 - w, H / 2 - 52, W / 2 + w, H / 2 - 49], fill=GOLD + (200,))
        T(d, (W / 2, H / 2 + 30 + (1 - a2) * 16), self.name.upper(), F('black', 132), INK, a2, anchor='mm', track=3)
        return Image.alpha_composite(img, L)

class Quote(Tpl):
    def setup(self, text, attr='', size=66, width=1360, serif=True): self.text, self.attr, self.size, self.width, self.serif = text, attr, size, width, serif
    def draw(self, t):
        img = canvas(t); L, d = layer()
        f = F('serif' if self.serif else 'med', self.size); lines = wrap(d, self.text, f, self.width)
        lh = self.size * 1.38; y0 = H / 2 - len(lines) * lh / 2 - 30; x0 = (W - self.width) / 2
        T(d, (x0 - 120, y0 - 50), '“', F('serif', 200), GOLD, seg(t, 0, .6) * .9)
        words = [(i, w) for i, ln in enumerate(lines) for w in ln.split(' ')]
        span = max(1.0, min(self.dur * .55, len(words) * .12)); k = 0
        for i, ln in enumerate(lines):
            x = x0
            for w in ln.split(' '):
                a = seg(t, .3 + k / len(words) * span, .3 + k / len(words) * span + .5)
                T(d, (x, y0 + i * lh), w, f, INK, a); x += d.textlength(w + ' ', font=f); k += 1
        if self.attr:
            ya = y0 + len(lines) * lh + 34; aa = seg(t, .4 + span, 1.0 + span)
            d.rectangle([x0, ya, x0 + 60 * aa, ya + 3], fill=GOLD + (220,))
            T(d, (x0, ya + 24), self.attr, F('semi', 30), DIM, aa)
        return Image.alpha_composite(img, L)

class Kinetic(Tpl):
    """lines: list of (text, color_key); sub: small attribution line"""
    def setup(self, lines, sub=None, size=128, stagger=.45):
        self.lines, self.sub, self.size, self.stagger = lines, sub, size, stagger
    def draw(self, t):
        img = canvas(t); L, d = layer()
        cols = {'ink': INK, 'gold': GOLD, 'red': RED, 'dim': DIM, 'steel': STEEL}
        f = F('black', self.size); lh = self.size * 1.12; y0 = H / 2 - len(self.lines) * lh / 2 + lh / 2 - (30 if self.sub else 0)
        for i, (s, c) in enumerate(self.lines):
            a = seg(t, .2 + i * self.stagger, .75 + i * self.stagger)
            tw = d.textlength(s, font=f) + 2 * len(s)
            M = Image.new('L', (W, H), 0); ImageDraw.Draw(M).rectangle([W / 2 - tw / 2 - 10, 0, W / 2 - tw / 2 - 10 + (tw + 20) * a, H], fill=255)
            L2, d2 = layer(); T(d2, (W / 2, y0 + i * lh), s, f, cols[c], 1, anchor='mm', track=2)
            L.paste(L2, (0, 0), Image.composite(L2, Image.new('RGBA', (W, H)), M).split()[3])
        if self.sub:
            T(d, (W / 2, y0 + len(self.lines) * lh + 10), self.sub.upper(), F('semi', 26), GOLD, seg(t, .5 + len(self.lines) * self.stagger, 1.2 + len(self.lines) * self.stagger), anchor='mm', track=5)
        return Image.alpha_composite(img, L)

def money(v, dec=0):
    if v >= 1e9: return f'${v / 1e9:.{dec}f}B'
    if v >= 1e6: return f'${v / 1e6:,.{dec}f}M'
    return f'${v:,.0f}'

class Counter(Tpl):
    def setup(self, value, fmt='money', dec=0, label='', note='', stamp=None, start=0, run=(0.3, 2.0), color=INK, prefix='', suffix=''):
        self.__dict__.update(value=value, fmt=fmt, dec=dec, label=label, note=note, stamp=stamp, start=start, run=run, color=color, prefix=prefix, suffix=suffix)
    def txt(self, v):
        if self.fmt == 'money': return money(v, self.dec)
        if self.fmt == 'int': return f'{self.prefix}{int(round(v)):,}{self.suffix}'
        return f'{self.prefix}{v:,.{self.dec}f}{self.suffix}'
    def draw(self, t):
        img = canvas(t); L, d = layer()
        x = seg(t, *self.run); v = lerp(self.start, self.value, x)
        T(d, (W / 2, H / 2 - 150), self.label.upper(), F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        T(d, (W / 2, H / 2), self.txt(v), F('black', 230), self.color, seg(t, .1, .5), anchor='mm', track=2)
        if self.note: T(d, (W / 2, H / 2 + 150), self.note, F('med', 36), DIM, seg(t, self.run[1], self.run[1] + .6), anchor='mm', align='center')
        if self.stamp:
            a = seg(t, self.run[1] + .3, self.run[1] + .6); f = F('black', 54)
            s = self.stamp.upper(); tw = d.textlength(s, font=f) + 3 * len(s)
            S = Image.new('RGBA', (int(tw + 80), 120), (0, 0, 0, 0)); ds = ImageDraw.Draw(S)
            ds.rectangle([6, 6, tw + 74, 114], outline=RED + (int(230 * a),), width=7)
            T(ds, (S.width / 2, 60), s, f, RED, a, anchor='mm', track=3)
            S = S.rotate(-6, expand=True, resample=Image.BICUBIC); sc = 1.25 - .25 * a
            S = S.resize((int(S.width * sc), int(S.height * sc)))
            L.alpha_composite(S, (int(W / 2 - S.width / 2), int(H / 2 + 175 - S.height / 2)))
        return Image.alpha_composite(img, L)

class Bars(Tpl):
    """items: [(label, value, colorkey, caption)] horizontal bars; gap: text for bracket between first two"""
    def setup(self, items, title='', note='', gap=None, fmt='money', maxv=None):
        self.items, self.title, self.note, self.gap, self.fmt = items, title, note, gap, fmt; self.maxv = maxv or max(i[1] for i in items)
    def draw(self, t):
        img = canvas(t); L, d = layer(); cols = {'ink': INK, 'gold': GOLD, 'red': RED, 'steel': STEEL, 'dim': DIM}
        T(d, (200, 190), self.title.upper(), F('semi', 32), GOLD, seg(t, 0, .6), track=8)
        n = len(self.items); bh = 120; gapy = 130; y0 = H / 2 - (n * bh + (n - 1) * gapy) / 2 + 30; x0, maxw = 200, 980
        for i, (lab, v, c, cap) in enumerate(self.items):
            y = y0 + i * (bh + gapy); a = seg(t, .4 + i * .5, 1.8 + i * .5); w = maxw * v / self.maxv * a
            T(d, (x0, y - 40), lab, F('semi', 34), INK, seg(t, .2 + i * .5, .8 + i * .5))
            d.rectangle([x0, y, x0 + maxw * v / self.maxv, y + bh], outline=cols[c] + (60,), width=2)
            d.rectangle([x0, y, x0 + w, y + bh], fill=cols[c] + (235,))
            T(d, (x0 + w + 28, y + bh / 2), money(v * a) if self.fmt == 'money' else f'{v * a:,.0f}', F('black', 84), INK, seg(t, .4 + i * .5, .9 + i * .5), anchor='lm')
            if cap: T(d, (x0, y + bh + 14), cap, F('med', 26), DIM, seg(t, 1.6 + i * .5, 2.2 + i * .5))
        if self.gap:
            a = seg(t, 2.4, 3.0); T(d, (W - 160, H / 2 + 30), self.gap, F('black', 64), RED, a, anchor='rm', align='right')
        if self.note: T(d, (200, H - 170), self.note, F('med', 28), DIM, seg(t, 2.6, 3.2))
        return Image.alpha_composite(img, L)

# ---------- documents ----------
class DocIndex:
    def __init__(self, bbox_html, dpi=150):
        self.s = dpi / 72.0; self.pages = []
        for p in open(bbox_html).read().split('<page ')[1:]:
            ws = []
            for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', p):
                x0, y0, x1, y1 = (float(m.group(i)) * self.s for i in range(1, 5)); ws.append((x0, y0, x1, y1, html.unescape(m.group(5))))
            self.pages.append(ws)
    @staticmethod
    def norm(w): return re.sub(r'[^a-z0-9$%]', '', w.lower())
    def find(self, page, phrase):
        ws = self.pages[page - 1]; target = [self.norm(x) for x in phrase.split() if self.norm(x)]
        toks = [(i, self.norm(w[4])) for i, w in enumerate(ws) if self.norm(w[4])]
        for k in range(len(toks) - len(target) + 1):
            if all(toks[k + j][1] == target[j] for j in range(len(target))):
                return [ws[toks[k + j][0]][:4] for j in range(len(target))]
        raise ValueError(f'phrase not found p{page}: {phrase}')

class Doc(Tpl):
    """Court record page with a slow push toward highlighted phrases. page_png: rendered page, idx: DocIndex,
    page: page number in idx, phrases: list of exact phrases, label: on-screen source line"""
    def setup(self, page_png, idx, page, phrases, label, zoom=1.9):
        self.pg = Image.open(page_png).convert('RGB'); self.label = label; self.zoom = zoom
        self.boxes = [idx.find(page, ph) for ph in phrases]
        allb = [b for bs in self.boxes for b in bs]
        self.c = ((min(b[0] for b in allb) + max(b[2] for b in allb)) / 2, (min(b[1] for b in allb) + max(b[3] for b in allb)) / 2)
        # paper: slightly warm tone, mild contrast
        a = np.asarray(self.pg).astype(np.float32) / 255
        a = (a * np.array([.96, .94, .89]) + np.array([.02, .02, .015])).clip(0, 1)
        self.paper = Image.fromarray((a * 255).astype(np.uint8))
    def draw(self, t):
        img = canvas(t)
        pw, ph = self.paper.size
        z0 = H * .92 / ph; z1 = z0 * self.zoom; z = lerp(z0, z1, ease(t / self.dur * 1.05))
        # highlight layer in page coordinates
        P = self.paper.copy().convert('RGBA'); HL = Image.new('RGBA', P.size, (0, 0, 0, 0)); dh = ImageDraw.Draw(HL)
        total = sum(len(b) for b in self.boxes); k = 0; t0, t1 = self.dur * .28, self.dur * .62
        for bs in self.boxes:
            for (x0, y0, x1, y1) in bs:
                a = clamp((t - t0) / (t1 - t0) * total - k); k += 1
                if a > 0: dh.rectangle([x0 - 3, y0 - 2, x0 - 3 + (x1 - x0 + 6) * a, y1 + 3], fill=(240, 196, 80, 120))
        P = Image.alpha_composite(P, HL)
        # dim everything except highlighted lines as zoom proceeds
        sw, sh = int(pw * z), int(ph * z); S = P.resize((sw, sh), Image.LANCZOS)
        cx = lerp(pw / 2, self.c[0], ease(t / self.dur * 1.05)) * z; cy = lerp(ph / 2, self.c[1], ease(t / self.dur * 1.05)) * z
        ox, oy = int(W / 2 - cx), int(H / 2 - cy)
        sh_ = Image.new('RGBA', (sw + 80, sh + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh_).rectangle([40, 40, sw + 40, sh + 40], fill=(0, 0, 0, 170))
        sh_ = sh_.filter(ImageFilter.GaussianBlur(24)); img.alpha_composite(sh_, (ox - 40 + 12, oy - 40 + 18)) if ox > -2000 else None
        img.paste(S, (ox, oy))
        L, d = layer()
        # source label plate
        f = F('semi', 24); s = self.label.upper(); tw = d.textlength(s, font=f) + 3 * len(s)
        d.rectangle([64, 96, 64 + tw + 40, 146], fill=(8, 9, 12, 215)); T(d, (84, 121), s, f, GOLD, seg(t, .2, .8), anchor='lm', track=3)
        return Image.alpha_composite(img, L)

# ---------- diagrams ----------
def box(d, x, y, w, h, title, sub='', a=1, col=INK, fill=(20, 22, 28), title_size=40):
    if a <= 0: return
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], 16, fill=fill + (int(235 * a),), outline=col + (int(200 * a),), width=3)
    T(d, (x, y - (16 if sub else 0)), title, F('bold', title_size), col, a, anchor='mm', align='center')
    if sub: T(d, (x, y + 30), sub, F('med', 24), DIM, a, anchor='mm', align='center')

class Flow(Tpl):
    """nodes: {key: (x, y, title, sub, colorkey)}; edges: [(a, b, label, t_start)]; token: text moving along each edge;
    container: optional (x0,y0,x1,y1,label,t) rectangle that appears and encloses nodes"""
    def setup(self, nodes, edges, title='', note='', token=None, container=None, node_times=None, w=380, h=150):
        self.nodes, self.edges, self.title, self.note, self.token, self.container = nodes, edges, title, note, token, container
        self.node_times = node_times or {}; self.w, self.h = w, h
    def draw(self, t):
        img = canvas(t); L, d = layer(); cols = {'ink': INK, 'gold': GOLD, 'red': RED, 'steel': STEEL, 'dim': DIM}
        if self.title: T(d, (W / 2, 150), self.title.upper(), F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        if self.container:
            x0, y0, x1, y1, lab, tc = self.container; a = seg(t, tc, tc + .8)
            if a > 0:
                d.rounded_rectangle([x0, y0, x1, y1], 24, outline=RED + (int(220 * a),), width=4)
                T(d, (x0 + 24, y0 - 44), lab.upper(), F('semi', 28), RED, a, track=5)
        for a_, b_, lab, ts in self.edges:
            ax, ay = self.nodes[a_][:2]; bx, by = self.nodes[b_][:2]; p = seg(t, ts, ts + 1.2)
            if p <= 0: continue
            dx, dy = bx - ax, by - ay; ln = math.hypot(dx, dy); ux, uy = dx / ln, dy / ln
            off = (self.w / 2 + 14) if abs(ux) > abs(uy) * 1.4 else (self.h / 2 + 14)
            sx, sy = ax + ux * off, ay + uy * off; ex, ey = bx - ux * off, by - uy * off
            cx_, cy_ = lerp(sx, ex, p), lerp(sy, ey, p)
            d.line([sx, sy, cx_, cy_], fill=GOLD + (230,), width=5)
            if p > .97:
                d.polygon([(ex, ey), (ex - ux * 26 - uy * 14, ey - uy * 26 + ux * 14), (ex - ux * 26 + uy * 14, ey - uy * 26 - ux * 14)], fill=GOLD + (240,))
            if lab: T(d, ((sx + ex) / 2 + uy * 54, (sy + ey) / 2 - ux * 54), lab, F('semi', 28), INK, seg(t, ts + .5, ts + 1.1), anchor='mm', align='center')
            if self.token and 0 < p < 1:
                f = F('black', 40); tw = d.textlength(self.token, font=f)
                d.rounded_rectangle([cx_ - tw / 2 - 18, cy_ - 30, cx_ + tw / 2 + 18, cy_ + 30], 30, fill=GOLD + (255,))
                T(d, (cx_, cy_), self.token, f, BG, 1, anchor='mm')
        for k, (x, y, tt, sub, c) in self.nodes.items():
            ts = self.node_times.get(k, 0.2); box(d, x, y, self.w, self.h, tt, sub, seg(t, ts, ts + .6), cols[c])
        if self.note: T(d, (W / 2, H - 150), self.note, F('med', 30), DIM, seg(t, 1.5, 2.2), anchor='mm', align='center')
        return Image.alpha_composite(img, L)

class Timeline(Tpl):
    """events: [(date, text, style)] style: 'n' normal, 'mark' divider, 'hot' highlighted"""
    def setup(self, events, title='', note='', per=.45, start=.4):
        self.events, self.title, self.note, self.per, self.start = events, title, note, per, start
    def draw(self, t):
        img = canvas(t); L, d = layer()
        T(d, (W / 2, 170), self.title.upper(), F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        n = len(self.events); x0, x1, y = 170, W - 170, H / 2 + 10
        d.line([x0, y, lerp(x0, x1, seg(t, .1, .1 + n * self.per)), y], fill=DIM + (180,), width=3)
        for i, (dt, tx, st) in enumerate(self.events):
            x = lerp(x0, x1, (i + .5) / n); a = seg(t, self.start + i * self.per, self.start + i * self.per + .5)
            col = RED if st == 'hot' else (GOLD if st == 'mark' else INK)
            if st == 'mark':
                d.line([x, y - 170, x, y + 170], fill=GOLD + (int(220 * a),), width=3)
            r = 13 if st != 'n' else 10
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(255 * a),))
            up = i % 2 == 0
            T(d, (x, y - 40 if up else y + 40), dt, F('bold', 30), col, a, anchor='md' if up else 'ma')
            f = F('med', 24); lines = wrap(d, tx, f, 300); txt = '\n'.join(lines)
            if up: T(d, (x, y - 88), txt, f, INK if st != 'n' else DIM, a, anchor='md', align='center', spacing=6)
            else: T(d, (x, y + 88), txt, f, INK if st != 'n' else DIM, a, anchor='ma', align='center', spacing=6)
        if self.note: T(d, (W / 2, H - 150), self.note, F('med', 28), DIM, seg(t, self.start + n * self.per, self.start + n * self.per + .6), anchor='mm', align='center')
        return Image.alpha_composite(img, L)

class Tiles(Tpl):
    """n tiles fill one by one; total counter; mode 'fill' or 'outline'"""
    def setup(self, n, total=None, label='', sub='', note='', cols=7, mode='fill', tile_text=''):
        self.__dict__.update(n=n, total=total, label=label, sub=sub, note=note, cols=cols, mode=mode, tile_text=tile_text)
    def draw(self, t):
        img = canvas(t); L, d = layer()
        T(d, (W / 2, 150), self.label.upper(), F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        rows = math.ceil(self.n / self.cols); tw, th, g = 150, 92, 18
        gx = W / 2 - (self.cols * tw + (self.cols - 1) * g) / 2; gy = 250
        run = self.dur * .6
        for i in range(self.n):
            r, c = divmod(i, self.cols); x, y = gx + c * (tw + g), gy + r * (th + g)
            a = seg(t, .5 + i / self.n * run, .5 + i / self.n * run + .25)
            d.rectangle([x, y, x + tw, y + th], outline=GOLD + (120,), width=2)
            if self.mode == 'fill' and a > 0:
                d.rectangle([x, y, x + tw, y + th], fill=GOLD + (int(225 * a),))
                if self.tile_text: T(d, (x + tw / 2, y + th / 2), self.tile_text, F('semi', 19), BG, a, anchor='mm')
            elif self.mode == 'outline':
                T(d, (x + tw / 2, y + th / 2), self.tile_text, F('semi', 20), DIM, seg(t, .5 + i / self.n * run, .9 + i / self.n * run), anchor='mm')
        yb = gy + rows * (th + g) + 50
        if self.total is not None:
            frac = clamp((t - .5) / run) if self.mode == 'fill' else seg(t, .5, .5 + run)
            T(d, (W / 2, yb + 60), money(self.total * frac), F('black', 110), INK, seg(t, .3, .8), anchor='mm')
        if self.sub: T(d, (W / 2, yb + 150), self.sub, F('med', 32), DIM, seg(t, .5 + run, 1.1 + run), anchor='mm', align='center')
        if self.note: T(d, (W / 2, H - 140), self.note, F('med', 28), GOLD, seg(t, .8 + run, 1.4 + run), anchor='mm', align='center')
        return Image.alpha_composite(img, L)

class Route(Tpl):
    """two places joined by an arc; places: [(name, sub)]"""
    def setup(self, a, b, label='', note=''): self.a, self.b, self.label, self.note = a, b, label, note
    def draw(self, t):
        img = canvas(t); L, d = layer()
        ax, bx, y = 420, W - 420, H / 2 + 80
        for (nm, sub), x, ts in ((self.a, ax, .2), (self.b, bx, 1.0)):
            a = seg(t, ts, ts + .6); d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=GOLD + (int(255 * a),))
            d.ellipse([x - 34 * a, y - 34 * a, x + 34 * a, y + 34 * a], outline=GOLD + (int(120 * a),), width=2)
            T(d, (x, y + 60), nm, F('bold', 46), INK, a, anchor='mt'); T(d, (x, y + 120), sub, F('med', 28), DIM, a, anchor='mt')
        p = seg(t, .5, 1.8); pts = []
        for i in range(61):
            u = i / 60 * p; pts.append((lerp(ax, bx, u), y - math.sin(u * math.pi) * 260))
        if len(pts) > 1: d.line(pts, fill=GOLD + (220,), width=4)
        if self.label: T(d, (W / 2, y - 330), self.label, F('semi', 34), INK, seg(t, 1.2, 1.8), anchor='mm')
        if self.note: T(d, (W / 2, H - 150), self.note, F('med', 28), DIM, seg(t, 1.6, 2.2), anchor='mm')
        return Image.alpha_composite(img, L)

class Message(Tpl):
    """reconstructed email/text from quoted court record"""
    def setup(self, kind, header, body, label='RECONSTRUCTION — WORDING FROM THE INDICTMENT'):
        self.kind, self.header, self.body, self.label = kind, header, body, label
    def draw(self, t):
        img = canvas(t); L, d = layer()
        a = seg(t, .1, .7); w, h = 1180, 520; x0, y0 = W / 2 - w / 2, H / 2 - h / 2 + 20 + (1 - a) * 20
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 22, fill=(24, 26, 32, int(245 * a)), outline=(60, 62, 70, int(255 * a)), width=2)
        T(d, (x0 + 50, y0 + 46), self.header, F('mono', 26), DIM, a)
        d.line([x0 + 50, y0 + 100, x0 + w - 50, y0 + 100], fill=(60, 62, 70, int(255 * a)), width=2)
        f = F('serif', 52) if self.kind == 'email' else F('med', 48)
        lines = wrap(d, self.body, f, w - 120); n = sum(len(l) for l in lines); shown = int(n * seg(t, .8, .8 + min(2.6, self.dur * .5))); k = 0
        if self.kind == 'text':  # chat bubble
            bh = len(lines) * 68 + 50; d.rounded_rectangle([x0 + 60, y0 + 150, x0 + w - 180, y0 + 150 + bh], 30, fill=(48, 110, 210, int(255 * a)))
        for i, ln in enumerate(lines):
            s = ln[:max(0, shown - k)]; k += len(ln)
            T(d, (x0 + 90 if self.kind == 'text' else x0 + 60, y0 + 170 + i * 68), s, f, INK, a)
        T(d, (W / 2, y0 + h + 54), self.label, F('semi', 22), GOLD, seg(t, .6, 1.2), anchor='mm', track=4)
        return Image.alpha_composite(img, L)

class Columns(Tpl):
    """cols: [(heading, body, colorkey)]"""
    def setup(self, cols, title='', size=64): self.cols, self.title, self.size = cols, title, size
    def draw(self, t):
        img = canvas(t); L, d = layer(); ck = {'ink': INK, 'gold': GOLD, 'red': RED, 'steel': STEEL, 'dim': DIM}
        if self.title: T(d, (W / 2, 190), self.title.upper(), F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        n = len(self.cols); cw = (W - 260) / n
        for i, (hd, body, c) in enumerate(self.cols):
            x = 130 + cw * (i + .5); a = seg(t, .3 + i * .5, .9 + i * .5)
            if i: d.line([130 + cw * i, H / 2 - 160, 130 + cw * i, H / 2 + 160], fill=DIM + (int(90 * a),), width=2)
            T(d, (x, H / 2 - 30 + (1 - a) * 14), hd, F('black', self.size), ck[c], a, anchor='mm', track=2)
            if body: T(d, (x, H / 2 + 60), '\n'.join(wrap(d, body, F('med', 30), cw - 80)), F('med', 30), DIM, a, anchor='ma', align='center', spacing=8)
        return Image.alpha_composite(img, L)

class Calendar(Tpl):
    """July 1-2 slide back across the Q2/Q3 line"""
    def setup(self, note=''): self.note = note
    def draw(self, t):
        img = canvas(t); L, d = layer()
        T(d, (W / 2, 170), 'SECOND QUARTER, 2020', F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        line_x = W / 2 + 120; y = H / 2
        d.line([line_x, y - 220, line_x, y + 220], fill=GOLD + (220,), width=4)
        T(d, (line_x - 40, y - 250), 'Q2  ·  ENDS JUNE 30', F('semi', 28), INK, 1, anchor='rs'); T(d, (line_x + 40, y - 250), 'Q3', F('semi', 28), DIM, 1, anchor='ls')
        days = ['6/26', '6/27', '6/28', '6/29', '6/30']
        for i, s in enumerate(days):
            x = line_x - 40 - (len(days) - i) * 150
            d.rectangle([x, y - 60, x + 130, y + 60], outline=INK + (150,), width=2); T(d, (x + 65, y), s, F('bold', 34), INK, 1, anchor='mm')
        p = seg(t, 1.2, 2.6)
        T(d, (line_x - 40, y + 260), 'MOVED INTO Q2', F('semi', 26), RED, seg(t, 2.4, 3.0), anchor='rm', track=4)
        for j, s in enumerate(['7/1', '7/2']):
            x = lerp(line_x + 40 + j * 150, line_x - 40 - (2 - j) * 150, p); yy = y + 150
            col = RED if p > .5 else DIM
            d.rectangle([x, yy - 60, x + 130, yy + 60], fill=col + (int(60 + 150 * p),), outline=col + (255,), width=3)
            T(d, (x + 65, yy), s, F('bold', 34), INK, 1, anchor='mm')
        if self.note: T(d, (W / 2, H - 150), self.note, F('med', 30), DIM, seg(t, 2.6, 3.2), anchor='mm')
        return Image.alpha_composite(img, L)

class Pie(Tpl):
    def setup(self, label='', note=''): self.label, self.note = label, note
    def draw(self, t):
        img = canvas(t); L, d = layer()
        T(d, (W / 2, 170), self.label.upper(), F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        r = 250; cx, cy = W / 2, H / 2 + 20; p = 1 - seg(t, 1.0, self.dur * .75)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=DIM + (160,), width=3)
        if p > 0.002: d.pieslice([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * p, fill=GOLD + (230,))
        T(d, (cx, cy + r + 70), f'{p * 100:.0f}%', F('black', 70), INK, seg(t, .3, .8), anchor='mm')
        if self.note: T(d, (W / 2, H - 120), self.note, F('med', 28), DIM, seg(t, self.dur * .6, self.dur * .6 + .6), anchor='mm')
        return Image.alpha_composite(img, L)

class Quarters(Tpl):
    """n bars rising, each tagged"""
    def setup(self, n=10, label='', note='', tag='+100%'): self.n, self.label, self.note, self.tagtxt = n, label, note, tag
    def draw(self, t):
        img = canvas(t); L, d = layer()
        T(d, (W / 2, 170), self.label.upper(), F('semi', 32), GOLD, seg(t, 0, .6), anchor='mm', track=8)
        bw, g = 110, 40; x0 = W / 2 - (self.n * bw + (self.n - 1) * g) / 2; base = H - 260
        for i in range(self.n):
            a = seg(t, .4 + i * .22, .9 + i * .22); hh = 60 * (1.32 ** i) * a; x = x0 + i * (bw + g)
            d.rectangle([x, base - hh, x + bw, base], fill=GOLD + (220,))
            T(d, (x + bw / 2, base - hh - 16), self.tagtxt, F('semi', 22), INK, a, anchor='ms')
            T(d, (x + bw / 2, base + 22), f'Q{i + 1}', F('med', 22), DIM, a, anchor='mt')
        if self.note: T(d, (W / 2, H - 140), self.note, F('med', 28), DIM, seg(t, 2.8, 3.4), anchor='mm')
        return Image.alpha_composite(img, L)

class EndCard(Tpl):
    def setup(self, sources): self.sources = sources
    def draw(self, t):
        img = canvas(t); L, d = layer(); a = seg(t, .2, 1.0)
        T(d, (W / 2, 300), 'RELENTLESS TIMES', F('black', 110), INK, a, anchor='mm', track=6)
        d.rectangle([W / 2 - 90, 372, W / 2 + 90, 377], fill=GOLD + (int(230 * a),))
        T(d, (W / 2, 430), 'EXECUTIVE PRODUCER  RELENTLESS AARON', F('semi', 30), GOLD, a, anchor='mm', track=5)
        T(d, (W / 2, 560), 'SOURCES', F('semi', 24), DIM, seg(t, .8, 1.4), anchor='mm', track=6)
        T(d, (W / 2, 610), '\n'.join(self.sources), F('med', 24), DIM, seg(t, .9, 1.6), anchor='ma', align='center', spacing=12)
        T(d, (W / 2, H - 130), 'The charges are allegations. The defendants are presumed innocent unless and until proven guilty.', F('med', 24), INK, seg(t, 1.2, 1.8), anchor='mm')
        return Image.alpha_composite(img, L)

class Still(Tpl):
    speedup = False
    """Illustration still(s) with a slow push. keys: [(t, png)] — each new png crossfades in over xf seconds.
    z: (start, end) zoom; pan: (dx, dy) drift as a fraction of the frame; grade: darken factor."""
    def setup(self, keys, z=(1.0, 1.07), pan=(0, 0), xf=.6, grade=1.0, rel=False):
        if rel: keys = [(t * self.dur, p) for t, p in keys]   # key times as fractions of the beat
        self.keys, self.z, self.pan, self.xf, self.grade = keys, z, pan, xf, grade
        self.ims = {}
        for _, p in keys:
            if p not in self.ims: self.ims[p] = Image.open(p).convert('RGB')
    def _view(self, im, t):
        u = ease(t / max(self.dur + .5, 1e-6)); z = lerp(self.z[0], self.z[1], u)
        sw, sh = im.size; s = (sw / z) / W
        cx = sw / 2 + self.pan[0] * sw * (u - .5); cy = sh / 2 + self.pan[1] * sh * (u - .5)
        return im.transform((W, H), Image.AFFINE, (s, 0, cx - W * s / 2, 0, s, cy - H * s / 2), Image.BICUBIC)
    def draw(self, t):
        cur = None
        for i, (tk, p) in enumerate(self.keys):
            if t < tk: break
            fr = self._view(self.ims[p], t)
            a = 1.0 if (cur is None or self.xf <= 0) else clamp((t - tk) / self.xf)
            cur = fr if cur is None else Image.blend(cur, fr, a)
        if self.grade != 1.0: cur = Image.eval(cur, lambda v: int(v * self.grade))
        return cur.convert('RGBA')

def render(tpl, out, extra=0.5):
    n = int(round((tpl.dur + extra) * FPS))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(tpl.frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    return out
