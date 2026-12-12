"""Narration -> per-sentence audio with exact timings, then picture timing and captions from those timings.
  python3 voice.py [--voice am_michael] [--speed 0.95]
Writes 06_audio/narration.wav, 06_audio/sentences.json, 03_storyboard/storyboard_timed.csv, 07_captions/fawn_weaver_en.srt
Voice: Kokoro-82M (Apache-2.0), run locally through kokoro-onnx. Models live in 06_audio/models (git-ignored):
  github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/{kokoro-v1.0.onnx,voices-v1.0.bin}"""
import csv, json, os, re, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ARG = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
VOICE = ARG('--voice', 'am_michael'); SPEED = float(ARG('--speed', '1.02'))
SR = 24000
PRE_ROLL = 3.2          # beat 1: title card before the first word
CARD = 2.6              # chapter cards: silent
GAP_SENT, GAP_PARA, GAP_CH = .26, .62, .8
TAIL = 1.2              # after the last word, before the end card hold

# --- pronunciation table: every number and symbol in the read copy, written as it should be said ---
SAY = [
    ('7/1 and 7/2 into Q2', 'seven one and seven two into Q two'),
    ('100% increase', 'one hundred percent increase'), ('10th', 'tenth'),
    ('23.4 million', 'twenty-three point four million'), ('250,000', 'two hundred fifty thousand'),
    ('108 million', 'one hundred eight million'), ('100 million', 'one hundred million'),
    ('81 million', 'eighty-one million'), ('77 million', 'seventy-seven million'), ('67 million', 'sixty-seven million'),
    ('55 million', 'fifty-five million'), ('37 million', 'thirty-seven million'), ('35 million', 'thirty-five million'),
    ('25 million', 'twenty-five million'), ('19 million', 'nineteen million'), ('16 million', 'sixteen million'),
    ('January 30', 'January thirtieth'), ('November 30', 'November thirtieth'),
    ('mid-2024', 'mid twenty twenty-four'),
    ('2016', 'twenty sixteen'), ('2018', 'twenty eighteen'), ('2020', 'twenty twenty'), ('2021', 'twenty twenty-one'),
    ('2022', 'twenty twenty-two'), ('2023', 'twenty twenty-three'), ('2024', 'twenty twenty-four'),
    ('2025', 'twenty twenty-five'), ('2026', 'twenty twenty-six'),
    ('U.S.', 'U S'), ('Fort Worth', 'Fort Worth'), ('Eatonton', 'Eatonton'),
    ('LLC', 'L L C'), ('New Year\'s Eve', 'New Year\'s Eve'),
]
def speakable(s):
    for a, b in SAY: s = s.replace(a, b)
    s = s.replace('“', '"').replace('”', '"').replace('’', "'")
    assert not re.search(r'\d', s), f'unspoken digit left in: {s}'
    return s

def load_script():
    txt = open(os.path.join(ROOT, '02_script', 'narration_v1_read.md')).read()
    chapters = []
    for block in re.split(r'^## ', txt, flags=re.M)[1:]:
        name, body = block.split('\n', 1)
        paras = [p.strip() for p in body.strip().split('\n\n') if p.strip()]
        sents = [[s for s in re.split(r'(?<=[.!?])["”]?\s+(?=[A-Z"“])', p) if s] for p in paras]
        # re.split eats a closing quote after the period; put it back
        fixed = []
        for p, ss in zip(paras, sents):
            out, pos = [], 0
            for s in ss:
                i = p.index(s, pos); j = i + len(s)
                while j < len(p) and p[j] in '"”': j += 1
                out.append(p[i:j]); pos = j
            fixed.append(out)
        chapters.append((name.strip(), fixed))
    return chapters

def trim(a, thr=.006):
    idx = np.where(np.abs(a) > thr)[0]
    return a[max(0, idx[0] - 240): idx[-1] + 480] if len(idx) else a

def synth(chapters):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(HERE, 'models', 'kokoro-v1.0.onnx'), os.path.join(HERE, 'models', 'voices-v1.0.bin'))
    audio, recs, t = [np.zeros(int(PRE_ROLL * SR), np.float32)], [], PRE_ROLL
    for ci, (ch, paras) in enumerate(chapters):
        if ci > 0:
            audio.append(np.zeros(int(CARD * SR), np.float32)); recs.append(dict(chapter=ch, card=True, start=t, end=t + CARD)); t += CARD
        for pi, para in enumerate(paras):
            for si, s in enumerate(para):
                a, sr = k.create(speakable(s), voice=VOICE, speed=SPEED, lang='en-us'); assert sr == SR
                a = trim(a.astype(np.float32)); d = len(a) / SR
                recs.append(dict(chapter=ch, para=pi, text=s, start=t, end=t + d)); audio.append(a); t += d
                last = (pi == len(paras) - 1 and si == len(para) - 1)
                gap = GAP_CH if last else (GAP_PARA if si == len(para) - 1 else GAP_SENT)
                if ci == len(chapters) - 1 and last: gap = TAIL
                audio.append(np.zeros(int(gap * SR), np.float32)); t += gap
            print(f'{ch[:28]:28s} para {pi + 1}/{len(paras)}  t={t:6.1f}s', flush=True)
    return np.concatenate(audio), recs, t

# --- picture timing: each beat starts when its cue words are spoken ---
def norm(s): return re.sub(r' +', ' ', re.sub(r'[^a-z0-9 ]', '', re.sub(r'\s+', ' ', s.lower().replace('-', ' ').replace('…', ' ')))).strip()

def time_beats(recs, total):
    rows = list(csv.DictReader(open(os.path.join(ROOT, '03_storyboard', 'storyboard.csv'))))
    starts = {}
    for ch in dict.fromkeys(r['chapter'] for r in rows):
        beats = [r for r in rows if r['chapter'] == ch]
        sents = [x for x in recs if x['chapter'] == ch and not x.get('card')]
        card = next((x for x in recs if x['chapter'] == ch and x.get('card')), None)
        # chapter text with a char -> time map
        text, tmap = '', []
        for x in sents:
            n = norm(x['text']) + ' '; d = x['end'] - x['start']
            for i in range(len(n)): tmap.append(x['start'] + d * i / len(n))
            text += n
        pos = 0
        for bi, r in enumerate(beats):
            b = int(r['beat']); cue = r['narration cue']
            if cue.startswith('('):                       # card / music beats
                starts[b] = card['start'] if card else 0.0; continue
            if bi == 0 or (bi == 1 and beats[0]['narration cue'].startswith('(')):
                starts[b] = sents[0]['start'] - (.15 if card else 0); pos = 0
                if b == 2: starts[b] = PRE_ROLL - .2
                continue
            words = norm(cue).split(); hit = -1
            for n in (len(words), 4, 3, 2):
                if n > len(words): continue
                hit = text.find(' '.join(words[:n]), pos)
                if hit >= 0: break
            if hit < 0: sys.exit(f'beat {b}: cue not found in narration: {cue!r}')
            starts[b] = tmap[hit] - .12; pos = hit + 1
    order = [int(r['beat']) for r in rows]
    out = []
    for i, r in enumerate(rows):
        b = int(r['beat']); s = starts[b]; e = starts[order[i + 1]] if i + 1 < len(order) else total
        r = dict(r); r['start'] = f'{s:.2f}'; r['secs'] = f'{e - s:.2f}'; out.append(r)
    with open(os.path.join(ROOT, '03_storyboard', 'storyboard_timed.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    return out

# --- captions: sentence chunks of at most two 42-character lines, timed by character share ---
def ts(t): h, m = divmod(int(t), 3600); m, s = divmod(m, 60); return f'{h:02d}:{m:02d}:{s:02d},{int(round((t % 1) * 1000)) % 1000:03d}'

def two_lines(c, maxl=42):
    if len(c) <= maxl: return c
    w = c.split(); best = None
    for i in range(1, len(w)):
        a, b = ' '.join(w[:i]), ' '.join(w[i:])
        sc = max(len(a), len(b)) - (4 if a.endswith((',', ';', ':', '.')) else 0)
        if best is None or sc < best[0]: best = (sc, a + '\n' + b, max(len(a), len(b)))
    return best[1] if best[2] <= maxl else None

def chunks(s, maxl=42):
    """split a sentence into n balanced caption cues, each fitting two lines of maxl, breaking at punctuation where possible"""
    w = s.split()
    for n in range(1, 12):
        target = len(s) / n; out, cur = [], []
        for i, x in enumerate(w):
            cur.append(x); ln = len(' '.join(cur)); left = n - len(out) - 1
            if left and (ln >= target * 1.12 or (ln >= target * .7 and x.endswith((',', ';', ':', '.')))):
                out.append(' '.join(cur)); cur = []
        if cur: out.append(' '.join(cur))
        if all(two_lines(c, maxl) for c in out) and min(len(c.split()) for c in out) >= 2 or (n > 1 and all(two_lines(c, maxl) for c in out) and len(w) < 4):
            return [two_lines(c, maxl) for c in out]
    return [two_lines(c, 60) or c for c in out]

def captions(recs):
    cues = []
    for x in recs:
        if x.get('card'): continue
        cs = chunks(x['text']); tot = sum(len(c) for c in cs); t = x['start']
        for c in cs:
            d = (x['end'] - x['start']) * len(c) / tot; cues.append((t, t + d, c)); t += d
    os.makedirs(os.path.join(ROOT, '07_captions'), exist_ok=True)
    with open(os.path.join(ROOT, '07_captions', 'fawn_weaver_en.srt'), 'w') as f:
        for i, (a, b, c) in enumerate(cues, 1):
            b = max(b, a + 1.0)
            if i < len(cues): b = min(b, cues[i][0] - .04)
            f.write(f'{i}\n{ts(a)} --> {ts(b)}\n{c}\n\n')
    return len(cues)

if __name__ == '__main__':
    ch = load_script()
    if '--dry' in sys.argv:
        for name, paras in ch:
            for p in paras:
                for s in p: speakable(s)
        print('text ok:', sum(len(s.split()) for _, ps in ch for p in ps for s in p), 'words'); sys.exit()
    a, recs, total = synth(ch)
    sf.write(os.path.join(HERE, 'narration.wav'), a, SR, subtype='PCM_24')
    json.dump(dict(voice=VOICE, speed=SPEED, total=total, sentences=recs), open(os.path.join(HERE, 'sentences.json'), 'w'), indent=1)
    rows = time_beats(recs, total); n = captions(recs)
    secs = [float(r['secs']) for r in rows]
    print(f'narration+cards {total:.1f}s ({total / 60:.2f} min) · beats min {min(secs):.2f}s max {max(secs):.2f}s · {n} captions')
