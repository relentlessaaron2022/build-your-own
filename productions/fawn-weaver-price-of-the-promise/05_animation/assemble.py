"""Joins clips/bNNN.mp4 in storyboard order, each trimmed to its storyboard length -> 09_exports/<name>.mp4
python3 assemble.py [name] [--audio narration.wav]"""
import csv, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
name = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else 'rough_cut_v1'
audio = sys.argv[sys.argv.index('--audio') + 1] if '--audio' in sys.argv else None
SB = 'storyboard_timed.csv' if os.path.exists(os.path.join(ROOT, '03_storyboard', 'storyboard_timed.csv')) else 'storyboard.csv'
rows = list(csv.DictReader(open(os.path.join(ROOT, '03_storyboard', SB))))
lst = os.path.join(HERE, 'clips', 'concat.txt'); missing = []
with open(lst, 'w') as f:
    for r in rows:
        b = int(r['beat']); p = os.path.join(HERE, 'clips', f'b{b:03d}.mp4')
        if not os.path.exists(p): missing.append(b); continue
        dur = float(r['secs']) + (6.0 if b == len(rows) else 0)
        f.write(f"file '{p}'\noutpoint {dur:.3f}\n")
if missing: sys.exit(f'missing clips: {missing}')
out = os.path.join(ROOT, '09_exports', name + '.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True)
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst]
if audio: cmd += ['-i', audio, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-shortest']
cmd += ['-c:v', 'libx264', '-preset', 'medium', *(['-vf', 'scale=1280:720', '-crf', '27'] if '--preview' in sys.argv else ['-crf', '19', '-preset', 'slow']), '-pix_fmt', 'yuv420p', '-r', '24', '-movflags', '+faststart', out]
subprocess.run(cmd, check=True); print(out)
