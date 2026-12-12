"""Voice + music -> 06_audio/mix_final.wav at -14 LUFS integrated, -1.5 dBTP (YouTube delivery), two-pass loudnorm.
Voice: high-pass 80 Hz, a little presence, gentle compression. Music: ducked by the voice (sidechain), sits well under it."""
import json, os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
V, M = os.path.join(HERE, 'narration.wav'), os.path.join(HERE, 'music_bed.wav')
pre = os.path.join(HERE, 'mix_pre.wav'); out = os.path.join(HERE, 'mix_final.wav')
FC = ('[0:a]aresample=48000,highpass=f=80,equalizer=f=220:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.0:g=2.5,'
      'acompressor=threshold=-22dB:ratio=2.5:attack=8:release=180:makeup=3dB,apad,asplit=2[v][sc];'
      '[1:a]volume=-3dB[m0];[m0][sc]sidechaincompress=threshold=0.02:ratio=8:attack=60:release=900:makeup=1[m];'
      '[v][m]amix=inputs=2:weights=1 0.55:normalize=0:duration=longest[x]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', V, '-i', M, '-filter_complex', FC, '-map', '[x]', '-t',
                str(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', M]))),
                '-ar', '48000', '-c:a', 'pcm_s24le', pre], check=True)
TARGET = 'I=-14:TP=-1.5:LRA=11'
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', pre, '-af', f'loudnorm={TARGET}:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr).group(0))
af = (f"loudnorm={TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
      f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', pre, '-af', af, '-ar', '48000', '-c:a', 'pcm_s24le', out], check=True)
os.remove(pre); print(out, 'measured in', m['input_i'], 'LUFS')
