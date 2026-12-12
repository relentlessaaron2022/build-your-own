# FAWN WEAVER — THE PRICE OF THE PROMISE
Relentless Times · Executive Producer: Relentless Aaron · 10:00 · 1920×1080

| Phase | Status | Where |
|---|---|---|
| 1 Research | Done | 01_research/ (claims_check, timeline, sources, documents/) |
| 2 Script + storyboard | v1 for review | 02_script/narration_v1_annotated.md (cited) · narration_v1_read.md (clean) · 03_storyboard/storyboard.md (98 beats) |
| 3 Visuals | Done (silent rough cut) | 05_animation/: rt.py (graphics engine), beats.py (all 98 beat specs), bl_scenes.py (Blender illustration stills → 04_images/generated/), assemble.py (cut) · 09_exports/rough_cut_v1_preview.mp4 |
| 4 Voice, sync, captions, render | Done | 06_audio/voice.py (Kokoro local voice → narration + timings), music.py (original score), mix.py (−14 LUFS) · 07_captions/fawn_weaver_en.srt · 09_exports/ |
| 5 Promo | Done | 10_promo/youtube.md (titles, description, chapters, upload checklist) · thumb_1–3.png |

Editorial rules: charges are allegations; every factual line cited; Investor-1 unnamed; her response included; no AI likeness of real people; legal review before release.

## Rebuild the visuals
```
cd 05_animation
blender -b -P bl_scenes.py -- all        # 23 illustration stills, ~50 min on 4 cores
python3 beats.py                         # all 98 beat clips -> clips/ (git-ignored, ~800 MB)
python3 assemble.py rough_cut_v1 --preview   # 720p preview cut -> 09_exports/
cd ../06_audio && python3 voice.py && python3 music.py && python3 mix.py   # voice, timings, captions, score, mix
cd ../05_animation && python3 beats.py && python3 assemble.py fawn_weaver_master --audio ../06_audio/mix_final.wav
```
Every Blender frame is a generic illustration tagged ILLUSTRATION on screen: no real people, logos or readable signage.

