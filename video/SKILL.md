---
name: ghostcast
description: Make short narrated software-tutorial videos with no actor: code-drawn app UI (menus, dialogs, cursor, resizing), animated text cards, natural free voice (Kokoro fp32), rendered to MP4 with ffmpeg.
---

# Ghostcast

Actor-free tutorial videos (30–90 s, 1080p, 30 fps) built fully in code. Proven on "Row Height & Column Width" (51 s).

## Pipeline
1. **Script first.** One narration line per scene (5–7 scenes): title, problem, steps, shortcut, recap. Spell numbers as words ("twenty-eight"). Add commas where a breath belongs.
2. **Voice (free, Apache 2.0).** `pip install --break-system-packages kokoro-onnx soundfile`. Download from GitHub releases `thewh1teagle/kokoro-onnx` tag `model-files-v1.0`: `kokoro-v1.0.onnx` (full precision, ~325 MB) and `voices-v1.0.bin`. **Never use the int8 model: it sounds metallic/echoey.** Voice `af_heart`, `speed=0.94`. Run `scripts/tts.py` (edit lines). It writes `v{i}.wav` and durations.
3. **Scene lengths** = voice + ~1.5–4 s for on-screen actions. Voice starts 0.5 s into each scene.
4. **Draw scenes with PIL** (see `scripts/example_render.py`): a `draw_sheet(state)` that renders the app UI from a state dict (widths, heights, selection, menu, hover, dialog, callout, cursor, click ripple), plus one function per scene mapping time t to state with eased cursor paths (`path`), `seg`, `ease`, and click ripples. Title/recap cards: navy background, text slides up and fades in.
5. **Check before rendering:** `python3 render.py stills`, build a contact sheet, look at it, fix glyphs (Inter lacks ▾: draw triangles) and layout.
6. **Render:** each scene in parallel, piping raw RGB to `ffmpeg -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p` into `tmp_sN.mp4`, rename on success. Concat with the concat demuxer and `-c copy`.
7. **Audio:** pad each line into its scene, concat, then
   `aresample=48000:resampler=soxr,highpass=f=70,lowpass=f=10500,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3200:t=q:w=1.5:g=-1.5,deesser=i=0.4,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=7`.
   Mux with `-map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -movflags +faststart`. A voice change never needs a video re-render.

## Rules
- Use realistic, correct behaviour (real menu paths, real defaults, real number formats); compute results, don't fake them.
- Recreated UI is generic: no vendor logos or icons. Tell the user it is a drawn copy, not a screen recording.
- Use fictional data only.
- Scale UI from real units (e.g. Excel width px = (chars*7+5)*scale; row px = pt*4/3*scale) so text fits exactly as in the real app.
- Host finished videos on the user's own YouTube channel to reuse existing embed players.
