"""Three 1280x720 thumbnail concepts from the project's own illustration stills. No likeness of any real person."""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, '05_animation'))
from rt import F, INK, GOLD, RED
GEN = os.path.join(ROOT, '04_images', 'generated'); W, H = 1280, 720

def bg(name, dark=.55, shift=0):
    im = Image.open(os.path.join(GEN, name + '.png')).convert('RGB')
    sw, sh = im.size; s = min(sw / W, sh / H); cw, ch = W * s, H * s; x = (sw - cw) / 2 + shift * sw
    im = im.crop((int(x), int((sh - ch) / 2), int(x + cw), int((sh + ch) / 2))).resize((W, H), Image.LANCZOS)
    return ImageEnhance.Brightness(im).enhance(dark)

def grad(im, side='left', strength=230):
    g = Image.new('L', (W, 1));
    for x in range(W):
        f = 1 - x / W if side == 'left' else x / W
        g.putpixel((x, 0), int(strength * max(0, f * 1.4 - .25)))
    g = g.resize((W, H)); return Image.composite(Image.new('RGB', (W, H), (8, 9, 12)), im, g)

def tag(d, x, y, s, col=GOLD):
    f = F('semi', 26); tw = d.textlength(s, font=f)
    d.rectangle([x, y, x + tw + 28, y + 44], outline=col, width=3); d.text((x + 14, y + 22), s, font=f, fill=col, anchor='lm')

def brand(d): d.text((W - 36, H - 34), 'RELENTLESS TIMES', font=F('bold', 24), fill=INK, anchor='rs')

def t1():   # the gap
    im = grad(bg('rickhouse_gold', .5), 'left'); d = ImageDraw.Draw(im)
    d.text((70, 120), 'REPORTED', font=F('bold', 40), fill=INK); d.text((70, 160), '$77M', font=F('black', 190), fill=GOLD)
    d.text((70, 395), 'REAL?', font=F('bold', 40), fill=INK); d.text((70, 435), '$25M', font=F('black', 150), fill=RED)
    tag(d, 70, 640 - 30, 'PER THE INDICTMENT'); brand(d); return im

def t2():   # the story
    b = bg('bottle', .9); im = Image.new('RGB', (W, H), (2, 2, 3)); mk = Image.new('L', (W, H)); mk.putdata([min(255, int(x / 260 * 255)) for y in range(H) for x in range(W)]); im.paste(b, (380, 0), mk); d = ImageDraw.Draw(im)
    d.text((70, 170), 'THE STORY', font=F('black', 120), fill=INK); d.text((70, 300), 'WAS REAL.', font=F('black', 120), fill=INK)
    d.text((70, 450), 'THE NUMBERS?', font=F('black', 84), fill=GOLD)
    tag(d, 70, 600, 'UNCLE NEAREST · THE CASE'); brand(d); return im

def t3():   # the scales
    im = grad(bg('scales', .85), 'right', 210); d = ImageDraw.Draw(im)
    d.text((W - 70, 200), 'FAWN WEAVER', font=F('black', 96), fill=INK, anchor='ra')
    d.text((W - 70, 320), 'THE PRICE OF', font=F('bold', 62), fill=GOLD, anchor='ra'); d.text((W - 70, 395), 'THE PROMISE', font=F('bold', 62), fill=GOLD, anchor='ra')
    f = F('semi', 26); s = 'ALLEGATIONS · NOT A VERDICT'; tw = d.textlength(s, font=f)
    tag(d, W - 70 - tw - 28, 520, s); brand(d); return im

if __name__ == '__main__':
    for i, fn in enumerate((t1, t2, t3), 1):
        p = os.path.join(HERE, f'thumb_{i}.png'); fn().save(p); print(p)
