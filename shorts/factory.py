"""RELENTLESS SHORTS FACTORY: spec (JSON) -> 1080x1920 vertical short with voice, word-synced captions, graphics, score.
  python3 factory.py specs/<name>.json [--voice am_michael] [--speed 1.08]
Spec: {"name", "series", "music": {"root": 38, "bpm": 92}, "scenes": [{"say": "...", "vis": {"type": ..., ...}, "tag": "ALLEGED"}]}
Visual types: text, number, vs, doc, still, quote, msg, list, end. Output: out/<name>.mp4 (+ .srt)
Free and local: Kokoro-82M voice (Apache-2.0) via kokoro-onnx, PIL graphics, ffmpeg. No paid services."""
import json, math, os, re, subprocess, sys, html
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MODELS = os.path.join(REPO, 'productions', 'fawn-weaver-price-of-the-promise', '06_audio', 'models')
W, H, FPS, SR = 1080, 1920, 30, 24000
INK, DIM, GOLD, RED, STEEL, BG, PAPER = (244, 240, 232), (160, 158, 152), (226, 176, 80), (222, 84, 60), (120, 160, 200), (9, 10, 13), (236, 231, 220)
FD = '/usr/share/fonts/opentype/inter/'
FONTS = {'black': FD + 'InterDisplay-Black.otf', 'xbold': FD + 'InterDisplay-ExtraBold.otf', 'bold': FD + 'Inter-Bold.otf',
         'semi': FD + 'Inter-SemiBold.otf', 'med': FD + 'Inter-Medium.otf', 'serif': '/usr/share/fonts/X11/Type1/c0648bt_.pfb',
         'mono': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf'}
COL = {'ink': INK, 'gold': GOLD, 'red': RED, 'steel': STEEL, 'dim': DIM}

@lru_cache(None)
def F(n, s): return ImageFont.truetype(FONTS[n], s)
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):  # overshoot pop
    x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def seg(t, a, b): return eo((t - a) / max(b - a, 1e-6))
def lerp(a, b, x): return a + (b - a) * x

# ---------------------------------------------------------------- base canvas
def _base():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W * .5) / (W * .8)) ** 2 + ((y - H * .42) / (H * .7)) ** 2); v = np.clip(1.08 - r * .6, 0, 1)
    return Image.fromarray(np.stack([13 * v + 4, 14 * v + 5, 19 * v + 7], -1).astype(np.uint8), 'RGB')
BASE = _base()
_rng = np.random.default_rng(3)
GRAIN = [Image.fromarray(_rng.normal(128, 20, (H // 2, W // 2)).clip(0, 255).astype(np.uint8), 'L').resize((W, H)) for _ in range(5)]

def wrap(d, s, f, width):
    out = []
    for para in s.split('\n'):
        line = ''
        for w in para.split(' '):
            t = (line + ' ' + w).strip()
            if d.textlength(t, font=f) > width and line: out.append(line); line = w
            else: line = t
        out.append(line)
    return out

def txt(d, xy, s, f, fill, a=1., anchor='la', stroke=0, spacing=8, align='left'):
    if a <= 0: return
    d.multiline_text(xy, s, font=f, fill=fill + (int(255 * clamp(a)),), anchor=anchor, spacing=spacing, align=align,
                     stroke_width=stroke, stroke_fill=(0, 0, 0, int(220 * clamp(a))))

def fit(d, s, font, size, width, lo=40):
    while size > lo and max(d.textlength(l, font=F(font, size)) for l in s.split('\n')) > width: size -= 4
    return F(font, size)

# ---------------------------------------------------------------- visuals (each draws on an RGBA layer, upper ~62% of frame)
CY = 780   # visual centre line; captions live around y=1330

def v_text(L, d, t, dur, v):
    """lines: [[text, color, size]] popping in one by one"""
    lines = v['lines']; n = len(lines); gap = v.get('gap', 28)
    sizes = [fit(d, ln[0], 'black', ln[2] if len(ln) > 2 else 120, W - 120).size for ln in lines]
    tot = sum(sizes) + gap * (n - 1); y = v.get('y', CY) - tot / 2
    per = v.get('per', min(.45, dur * .5 / max(n, 1)))
    for i, ln in enumerate(lines):
        p = back((t - i * per) / .32); a = clamp((t - i * per) / .15)
        f = F('black', sizes[i])
        if a > 0:
            s = 0.6 + 0.4 * p
            if abs(s - 1) < .01: txt(d, (W / 2, y + sizes[i] / 2), ln[0], f, COL[ln[1]], a, 'mm', stroke=2)
            else:   # scale via a temp layer
                tw = int(d.textlength(ln[0], font=f)) + 40; th = sizes[i] + 40
                tmp = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp)
                txt(td, (tw / 2, th / 2), ln[0], f, COL[ln[1]], a, 'mm', stroke=2)
                tmp = tmp.resize((max(1, int(tw * s)), max(1, int(th * s))), Image.BICUBIC)
                L.alpha_composite(tmp, (int(W / 2 - tmp.width / 2), int(y + sizes[i] / 2 - tmp.height / 2)))
        y += sizes[i] + gap
    if v.get('sub'): txt(d, (W / 2, y + 40), '\n'.join(wrap(d, v['sub'], F('semi', 40), W - 140)), F('semi', 40), DIM, seg(t, n * per, n * per + .4), 'ma', align='center')

def money(x, dec=0):
    a = abs(x)
    if a >= 1e9: return f'${x / 1e9:.2f}'.rstrip('0').rstrip('.') + 'B'
    if a >= 1e6: return f'${x / 1e6:.2f}'.rstrip('0').rstrip('.') + 'M'
    if a >= 1e5: return f'${x / 1e3:,.0f}K'
    return f'${x:,.{dec}f}'

def fmtv(v, x):
    k = v.get('fmt', 'money')
    if k == 'money': return money(x, v.get('dec', 0))
    if k == 'pct': return f'{x:.0f}%'
    return f"{x:,.{v.get('dec', 0)}f}{v.get('suffix', '')}"

def v_number(L, d, t, dur, v):
    x = v['value'] * eo(t / min(1.6, dur * .6))
    txt(d, (W / 2, CY - 230), v.get('kicker', '').upper(), F('bold', 46), GOLD, seg(t, 0, .3), 'mm')
    f = fit(d, fmtv(v, v['value']), 'black', 260, W - 100)
    txt(d, (W / 2, CY), fmtv(v, x), f, COL[v.get('color', 'ink')], seg(t, 0, .2), 'mm', stroke=3)
    if v.get('label'): txt(d, (W / 2, CY + 190), '\n'.join(wrap(d, v['label'], F('semi', 48), W - 160)), F('semi', 48), INK, seg(t, .5, .9), 'ma', align='center')
    if v.get('stamp') and t > 1.4:
        a = seg(t, 1.4, 1.6); f2 = F('black', 64); s = v['stamp'].upper(); tw = d.textlength(s, font=f2)
        d.rounded_rectangle([W / 2 - tw / 2 - 30, CY + 330, W / 2 + tw / 2 + 30, CY + 430], 12, outline=RED + (int(255 * a),), width=7)
        txt(d, (W / 2, CY + 380), s, f2, RED, a, 'mm')

def v_vs(L, d, t, dur, v):
    """two stacked bars: [[label, value, color], [label, value, color]], optional gap label"""
    items = v['items']; mx = max(i[1] for i in items); x0, maxw = 90, W - 180
    txt(d, (W / 2, 330), v.get('title', '').upper(), F('bold', 46), GOLD, seg(t, 0, .3), 'mm')
    for k, (lab, val, c) in enumerate(items):
        y = 470 + k * 360; p = eo((t - .2 - k * .6) / 1.0); w = maxw * val / mx * p
        txt(d, (x0, y + 10), lab, F('bold', 46), INK, seg(t, .1 + k * .6, .4 + k * .6))
        d.rounded_rectangle([x0, y + 70, x0 + maxw * val / mx, y + 190], 14, outline=COL[c] + (70,), width=3)
        if w > 4: d.rounded_rectangle([x0, y + 70, x0 + w, y + 190], 14, fill=COL[c] + (240,))
        txt(d, (W - x0, y + 210), money(val * p) if v.get('fmt', 'money') == 'money' else f'{val * p:,.0f}', F('black', 120), COL[c], seg(t, .2 + k * .6, .5 + k * .6), 'ra', stroke=2)
    if v.get('gap'):
        a = seg(t, 1.6, 2.0); txt(d, (W / 2, 1268), v['gap'], F('black', 96), RED, a, 'mm', stroke=2)

_doc_cache = {}
def _docidx(path):
    if path not in _doc_cache:
        pages = []
        for p in open(path).read().split('<page ')[1:]:
            ws = [(*(float(m.group(i)) * 150 / 72 for i in range(1, 5)), html.unescape(m.group(5)))
                  for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', p)]
            pages.append(ws)
        _doc_cache[path] = pages
    return _doc_cache[path]

def _find(pages, page, phrase):
    nm = lambda w: re.sub(r'[^a-z0-9$%]', '', w.lower())
    ws = pages[page - 1]; tg = [nm(x) for x in phrase.split() if nm(x)]; tk = [(i, nm(w[4])) for i, w in enumerate(ws) if nm(w[4])]
    for k in range(len(tk) - len(tg) + 1):
        if all(tk[k + j][1] == tg[j] for j in range(len(tg))): return [ws[tk[k + j][0]][:4] for j in range(len(tg))]
    raise ValueError(f'phrase not found p{page}: {phrase}')

@lru_cache(8)
def _page(png): return Image.open(png).convert('RGB')

def v_doc(L, d, t, dur, v):
    """real court-document page: push in on the phrase, amber highlight sweeps across it"""
    pg = _page(v['png']); boxes = _find(_docidx(v['bbox']), v['page'], v['phrase'])
    cx = sum((b[0] + b[2]) / 2 for b in boxes) / len(boxes); cy = sum((b[1] + b[3]) / 2 for b in boxes) / len(boxes)
    z0, z1 = W * .98 / pg.width, W * 1.55 / pg.width; z = lerp(z0, z1, ease(t / max(dur, .1)))
    vw, vh = W * .94 / z, 900 / z
    ccx = lerp(pg.width / 2, cx, ease(t / dur * 1.3)); ccx = clamp(ccx, vw / 2, pg.width - vw / 2); ccy = clamp(cy, vh / 2, pg.height - vh / 2)
    box = (ccx - vw / 2, ccy - vh / 2, ccx + vw / 2, ccy + vh / 2)
    crop = pg.transform((int(W * .94), 900), Image.EXTENT, box, Image.BICUBIC).convert('RGBA')
    hl = Image.new('RGBA', crop.size, (0, 0, 0, 0)); hd = ImageDraw.Draw(hl)
    prog = seg(t, .5, .5 + min(1.4, dur * .45)); tot = sum(b[2] - b[0] for b in boxes); acc = 0
    for b in boxes:
        w = b[2] - b[0]; f = clamp((prog * tot - acc) / w); acc += w
        if f <= 0: continue
        sx = lambda X: (X - box[0]) / vw * crop.width; sy = lambda Y: (Y - box[1]) / vh * crop.height
        hd.rectangle([sx(b[0]) - 3, sy(b[1]) - 4, sx(b[0] + w * f) + 3, sy(b[3]) + 4], fill=(240, 180, 60, 120))
    crop = Image.alpha_composite(crop, hl)
    y0 = CY - 450; L.alpha_composite(crop, (int(W * .03), y0))
    d.rectangle([W * .03, y0, W * .97, y0 + 900], outline=GOLD + (120,), width=2)
    lab = v.get('label', '').upper()
    if lab:
        f = F('bold', 32); tw = d.textlength(lab, font=f)
        d.rectangle([W * .03, y0 - 60, W * .03 + tw + 36, y0 - 6], fill=(20, 20, 24, 230)); txt(d, (W * .03 + 18, y0 - 33), lab, f, GOLD, 1, 'lm')

@lru_cache(8)
def _still(png):
    im = Image.open(png).convert('RGB'); sw, sh = im.size
    cw = sh * W / H
    if cw > sw: cw = sw
    return im, cw

def v_still(L, d, t, dur, v):
    im, cw = _still(v['png']); sw, sh = im.size; u = ease(t / max(dur, .1))
    z = lerp(*v.get('z', (1.0, 1.08)), u); w_ = cw / z; h_ = w_ * H / W
    cx = sw * v.get('cx', .5) + v.get('pan', 0) * sw * (u - .5); cy = sh / 2
    fr = im.transform((W, H), Image.EXTENT, (cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2), Image.BICUBIC)
    fr = ImageEnhance.Brightness(fr).enhance(v.get('dim', .8)).convert('RGBA')
    L.alpha_composite(fr)
    if v.get('lines'): v_text(L, d, t, dur, dict(v, y=v.get('y', 520)))
    if v.get('label'): txt(d, (60, 1700), v['label'].upper(), F('bold', 28), GOLD, .9)

def v_quote(L, d, t, dur, v):
    f = F('serif', v.get('size', 78)); lines = wrap(d, v['text'], f, W - 200); lh = f.size * 1.3
    y = CY - len(lines) * lh / 2; txt(d, (70, y - 120), '“', F('serif', 240), GOLD, seg(t, 0, .4) * .9)
    words = [w for l in lines for w in l.split(' ')]; k = 0; span = min(dur * .6, len(words) * .1)
    for i, l in enumerate(lines):
        x = 100
        for w in l.split(' '):
            a = seg(t, .1 + k / len(words) * span, .4 + k / len(words) * span); txt(d, (x, y + i * lh), w, f, INK, a)
            x += d.textlength(w + ' ', font=f); k += 1
    if v.get('attr'): txt(d, (100, y + len(lines) * lh + 40), '\n'.join(wrap(d, v['attr'], F('semi', 38), W - 200)), F('semi', 38), GOLD, seg(t, span, span + .5))

def v_msg(L, d, t, dur, v):
    """text-message / email reconstruction (labelled)"""
    f = F('semi', v.get('size', 78)); lines = wrap(d, v['text'], f, W - 300); bh = len(lines) * (f.size + 18) + 80; y0 = CY - bh / 2
    p = back(t / .35); x1 = W - 90; x0 = x1 - (max(d.textlength(l, font=f) for l in lines) + 80)
    if t > 0:
        d.rounded_rectangle([x0, y0 + (1 - p) * 60, x1, y0 + bh + (1 - p) * 60], 44, fill=(40, 120, 230, int(255 * clamp(t / .2))))
        txt(d, (x0 + 40, y0 + 35 + (1 - p) * 60), '\n'.join(lines), f, (255, 255, 255), clamp(t / .2), spacing=16)
    txt(d, (W / 2, y0 - 70), v.get('head', 'TEXT MESSAGE, 2020'), F('bold', 34), DIM, .9, 'mm')
    txt(d, (W / 2, y0 + bh + 70), 'RECONSTRUCTION · WORDING FROM THE INDICTMENT', F('bold', 28), GOLD, .9, 'mm')

def v_list(L, d, t, dur, v):
    items = v['items']; txt(d, (W / 2, 330), v.get('title', '').upper(), F('bold', 46), GOLD, seg(t, 0, .3), 'mm')
    per = min(.6, dur * .7 / len(items))
    for i, it in enumerate(items):
        y = 470 + i * 190; a = seg(t, .2 + i * per, .5 + i * per); x = 90 + (1 - a) * 60
        d.rounded_rectangle([x, y, x + 110, y + 110], 20, fill=GOLD + (int(240 * a),))
        txt(d, (x + 55, y + 55), str(i + 1), F('black', 64), BG, a, 'mm')
        txt(d, (x + 150, y + 55), it, fit(d, it, 'bold', 60, W - 330), INK, a, 'lm')

def v_end(L, d, t, dur, v):
    txt(d, (W / 2, 560), v.get('kicker', 'FULL DOCUMENTARY'), F('bold', 44), GOLD, seg(t, 0, .3), 'mm')
    f = fit(d, v.get('title', 'RELENTLESS TIMES'), 'black', 120, W - 100)
    txt(d, (W / 2, 700), v.get('title', 'RELENTLESS TIMES'), f, INK, seg(t, .1, .4), 'mm', stroke=2)
    if v.get('sub'): txt(d, (W / 2, 830), '\n'.join(wrap(d, v['sub'], F('semi', 44), W - 160)), F('semi', 44), DIM, seg(t, .3, .7), 'ma', align='center')
    if v.get('fine'): txt(d, (W / 2, 1640), '\n'.join(wrap(d, v['fine'], F('med', 30), W - 160)), F('med', 30), DIM, seg(t, .4, .8), 'ma', align='center')

VIS = {'text': v_text, 'number': v_number, 'vs': v_vs, 'doc': v_doc, 'still': v_still, 'quote': v_quote, 'msg': v_msg, 'list': v_list, 'end': v_end}

# ---------------------------------------------------------------- captions: 1-3 word groups, active word in gold
def cap_groups(words, maxc=16):
    out, cur = [], []
    for w in words:
        if cur and (len(' '.join(x[0] for x in cur + [w])) > maxc or cur[-1][0][-1] in '.,?!:;'): out.append(cur); cur = []
        cur.append(w)
    if cur: out.append(cur)
    return out

def draw_caps(L, d, t, groups):
    for g in groups:
        if g[0][1] <= t < g[-1][2] + .02:
            line = ' '.join(w[0] for w in g).upper(); f = fit(d, line, 'black', 104, W - 120)
            p = back((t - g[0][1]) / .18); s = .85 + .15 * p
            tw = d.textlength(line, font=f); x = W / 2 - tw / 2; y = 1420
            tmp = Image.new('RGBA', (int(tw) + 60, f.size + 60), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp); xx = 30
            for w in g:
                ws = w[0].upper() + ' '; act = w[1] <= t < w[2] + .05
                td.text((xx, 30), ws, font=f, fill=(GOLD if act else INK) + (255,), stroke_width=7, stroke_fill=(0, 0, 0, 255))
                xx += td.textlength(ws, font=f)
            if abs(s - 1) > .01: tmp = tmp.resize((int(tmp.width * s), int(tmp.height * s)), Image.BICUBIC)
            L.alpha_composite(tmp, (int(W / 2 - tmp.width / 2), int(y - tmp.height / 2)))
            return

# ---------------------------------------------------------------- frame assembly
def frame(spec, sc_i, t, tl):
    sc = spec['scenes'][sc_i]; st, en = tl['scenes'][sc_i]; dur = en - st
    img = BASE.copy().convert('RGBA'); L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    VIS[sc['vis']['type']](L, d, t - st, dur, sc['vis'])
    img = Image.alpha_composite(img, L)
    O = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(O)
    od.rectangle([0, 0, W, 150], fill=(0, 0, 0, 90))
    txt(od, (60, 92), 'RELENTLESS TIMES', F('black', 36), INK, .95, 'ls')
    if spec.get('series'): txt(od, (W - 60, 92), spec['series'].upper(), F('bold', 28), GOLD, .9, 'rs')
    pr = t / tl['total']; od.rectangle([0, 146, W * pr, 152], fill=GOLD + (230,))   # progress bar keeps people watching
    if sc.get('tag'):
        f = F('bold', 30); s = sc['tag'].upper(); tw = d.textlength(s, font=f)
        od.rectangle([W - 96 - tw, 180, W - 60, 234], outline=GOLD + (220,), width=3); txt(od, (W - 78, 207), s, f, GOLD, 1, 'rm')
    if sc['vis']['type'] != 'end': draw_caps(O, od, t, tl['groups'])
    img = Image.alpha_composite(img, O).convert('RGB')
    return Image.blend(img, Image.merge('RGB', (GRAIN[int(t * 12) % 5],) * 3), .035)

def render_range(args):
    spec, tl, a, b, out = args
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(a, b):
        t = i / FPS; si = next(k for k, (s, e) in enumerate(tl['scenes']) if t < e or k == len(tl['scenes']) - 1)
        p.stdin.write(frame(spec, si, t, tl).tobytes())
    p.stdin.close(); p.wait(); return out

# ---------------------------------------------------------------- voice + timeline
SAY_EXTRA = {}
def speakable(s, table):
    for a, b in table: s = s.replace(a, b)
    return s.replace('“', '"').replace('”', '"').replace('’', "'")

def build_audio(spec, voice, speed, work):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(MODELS, 'kokoro-v1.0.onnx'), os.path.join(MODELS, 'voices-v1.0.bin'))
    table = [tuple(x) for x in spec.get('say_as', [])]
    chunks, scenes, words, t = [], [], [], 0.0
    for sc in spec['scenes']:
        st = t
        for sent in [s for s in re.split(r'(?<=[.!?])\s+', sc.get('say', '').strip()) if s]:
            a, sr = k.create(speakable(sent, table), voice=voice, speed=speed, lang='en-us'); a = a.astype(np.float32)
            idx = np.where(np.abs(a) > .006)[0]; a = a[max(0, idx[0] - 120): idx[-1] + 360] if len(idx) else a
            d = len(a) / SR; ws = sent.split(); wt = [len(re.sub(r'[^\w$%]', '', w)) + 2.2 for w in ws]; tot = sum(wt); c = t
            for w, x in zip(ws, wt): words.append((w, c, c + d * x / tot)); c += d * x / tot
            chunks += [a, np.zeros(int(.16 * SR), np.float32)]; t += d + .16
        hold = sc.get('hold', .25 if sc.get('say') else 1.8)
        chunks.append(np.zeros(int(hold * SR), np.float32)); t += hold
        scenes.append((st, t))
    voice_wav = os.path.join(work, 'voice.wav'); sf.write(voice_wav, np.concatenate(chunks), SR)
    return voice_wav, dict(scenes=scenes, total=t, words=words, groups=cap_groups(words))

def score(spec, total, work):
    """original bed: low drone in the spec's key + soft pulse; hit on the hook"""
    sr = 48000; n = int((total + .5) * sr); t = np.arange(n) / sr; m = spec.get('music', {}); root = m.get('root', 38); bpm = m.get('bpm', 92)
    hz = lambda x: 440 * 2 ** ((x - 69) / 12); y = np.zeros(n)
    for k, iv in enumerate((0, 7, 12, 15, 19)):
        f = hz(root + iv); y += np.sin(2 * np.pi * f * t + k) * (.18 if k == 0 else .07) * (1 + .3 * np.sin(2 * np.pi * (.07 + .02 * k) * t))
    beat = 60 / bpm
    for bt in np.arange(0, total, beat):
        i = int(bt * sr); L = min(int(.35 * sr), n - i); tl = np.arange(L) / sr
        y[i:i + L] += np.sin(2 * np.pi * (60 - 18 * tl) * tl) * np.exp(-tl * 11) * .45
        if int(round(bt / beat)) % 2 == 1:   # off-beat tick
            nz = np.random.default_rng(int(bt * 100)).normal(0, 1, min(int(.04 * sr), n - i)) * np.exp(-np.arange(min(int(.04 * sr), n - i)) / sr * 90) * .05
            y[i:i + len(nz)] += nz
    L = min(int(2.5 * sr), n); tl = np.arange(L) / sr; y[:L] += np.sin(2 * np.pi * (55 - 20 * tl / 2.5) * tl) * np.exp(-tl * 1.6) * .7
    fade = np.ones(n); fo = int(1.5 * sr); fade[-fo:] = np.linspace(1, 0, fo); y *= fade; y /= np.abs(y).max() * 1.1
    p = os.path.join(work, 'music.wav'); sf.write(p, np.stack([y, y], 1).astype(np.float32), sr); return p

def mix(voice_wav, music_wav, out):
    fc = ('[0:a]aresample=48000,highpass=f=80,equalizer=f=3200:t=q:w=1:g=2.5,acompressor=threshold=-22dB:ratio=3:attack=6:release=150:makeup=4dB,apad,asplit=2[v][sc];'
          '[1:a]volume=-6dB[m0];[m0][sc]sidechaincompress=threshold=0.02:ratio=8:attack=40:release=500[m];'
          '[v][m]amix=inputs=2:weights=1 0.6:normalize=0:duration=shortest,loudnorm=I=-14:TP=-1.5:LRA=9[x]')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', voice_wav, '-i', music_wav, '-filter_complex', fc, '-map', '[x]', '-ar', '48000', out], check=True)

def srt(tl, out):
    ts = lambda x: f'{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round(x % 1 * 1000)) % 1000:03d}'
    with open(out, 'w') as f:
        for i, g in enumerate(tl['groups'], 1): f.write(f"{i}\n{ts(g[0][1])} --> {ts(g[-1][2])}\n{' '.join(w[0] for w in g)}\n\n")

if __name__ == '__main__':
    spec_path = sys.argv[1]; spec = json.load(open(spec_path)); name = spec['name']
    arg = lambda k, dflt: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else dflt
    base = os.path.dirname(os.path.abspath(spec_path))
    for sc in spec['scenes']:   # resolve relative asset paths against the repo
        for key in ('png', 'bbox'):
            if key in sc['vis'] and not os.path.isabs(sc['vis'][key]): sc['vis'][key] = os.path.join(REPO, sc['vis'][key])
    work = os.path.join(HERE, 'work', name); os.makedirs(work, exist_ok=True); os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    voice_wav, tl = build_audio(spec, arg('--voice', spec.get('voice', 'am_michael')), float(arg('--speed', spec.get('speed', 1.08))), work)
    n = int(tl['total'] * FPS); parts = 3; step = math.ceil(n / parts)
    jobs = [(spec, tl, i * step, min(n, (i + 1) * step), os.path.join(work, f'part{i}.mp4')) for i in range(parts)]
    with ProcessPoolExecutor(parts) as ex: outs = list(ex.map(render_range, jobs))
    with open(os.path.join(work, 'parts.txt'), 'w') as f: f.write(''.join(f"file '{o}'\n" for o in outs))
    music = score(spec, tl['total'], work); amix = os.path.join(work, 'mix.wav'); mix(voice_wav, music, amix)
    out = os.path.join(HERE, 'out', name + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(work, 'parts.txt'), '-i', amix,
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    srt(tl, os.path.join(HERE, 'out', name + '.srt'))
    print(out, f"{tl['total']:.1f}s")
