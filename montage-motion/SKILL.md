---
name: montage-motion
description: >-
  Turn any reference into a moving video clip: capture a still (from a local
  photo, an image URL, a web page, or a YouTube link), optimize its look with
  Prism-style recipes, then add cinematic Ken Burns motion (slow pan / zoom) and
  optionally stitch several clips into a montage with music. Use whenever the
  user wants to animate a still photo, turn images or screenshots into video,
  make a Reel / Short / slideshow with motion, add pan-and-zoom to a picture,
  grab a frame or thumbnail from YouTube and animate it, or build a montage from
  references. Fully offline (ffmpeg + Python + Pillow); has an optional upgrade
  path to true AI-generative motion via muapi Seedance / OpenMontage.
---

# Montage Motion

**reference → optimized still → moving clip → montage.** A bridge between
[[prism-photo-editor]] (make a still look great) and [[openmontage-app]] (turn
stills into video). The engine is `motion.py` in this skill folder; it wraps
ffmpeg's `zoompan` (Ken Burns) and Pillow (the same optimize recipes as Prism).

> The user is non-technical — run the commands for them, show the output path, and
> describe the result in plain words. **You (Claude) run `motion.py`; the user never types it.**

- **Engine:** `C:\Users\MIS Lakshman\.claude\skills\montage-motion\motion.py`
- **Run with:** `python "…\motion.py" <subcommand> …`
- **Needs (all verified present):** ffmpeg 8.1 (`C:\Users\MIS Lakshman\Tools\ffmpeg\…\bin`),
  Python 3.14, Pillow 12. `motion.py` auto-detects ffmpeg on PATH, else uses that folder.

## What it can capture (all reference types)
- **Local photo / file** — used directly (invoices, product shots, site photos).
- **Image URL** — downloaded.
- **Web page** — headless **Edge** screenshot (`--window-size` sets the shot size).
- **YouTube** — the video **thumbnail** by default (zero dependency, via `img.youtube.com`).
  A specific **frame at a timestamp** (`--yt-time 00:01:23`) additionally needs `pip install yt-dlp`.

## The one-shot command (use this most)
```
python "…\motion.py" auto <REFERENCE> -o out.mp4 [options]
```
Captures → optimizes → adds motion in one go. Options:
- `--preset` look: `auto` (default), `vivid`, `punch`, `portrait`, `warm`, `cool`, `bw`, `fade`, `none`
- `--move`  motion: `zoomin` (default), `zoomout`, `left`, `right`, `up`, `down`
- `--dur`   seconds (default 5) · `--res` `1080x1920` (Reel/Short, default), `1920x1080` (YouTube), `1080x1080` (square) · `--fps` (default 30)
- `--yt-time HH:MM:SS` grab a YouTube frame (needs yt-dlp) · `--keep` keep the intermediate still/optimized files

**Examples**
```
# A site photo → 6s cinematic vertical clip, punchy look, slow zoom-in
python "…\motion.py" auto "C:\path\site.jpg" -o reel.mp4 --preset punch --move zoomin --dur 6

# A YouTube link → optimized vertical Reel clip
python "…\motion.py" auto "https://youtu.be/VIDEOID" -o yt.mp4 --preset vivid --res 1080x1920

# A web page → screenshot → animated 16:9 clip
python "…\motion.py" auto "https://example.com" -o web.mp4 --res 1920x1080 --move up
```

## Building a montage (several clips → one video)
Make a clip per reference with `auto` (keep the same `--res`/`--fps`), then:
```
python "…\motion.py" montage clipA.mp4 clipB.mp4 clipC.mp4 -o final.mp4 [--music track.mp3]
```
Music is trimmed to the video length. (v1 uses hard cuts; crossfades = next upgrade.)

## Step-by-step (when you want control)
```
python "…\motion.py" capture  <ref>  -o still.png  [--width 1280 --height 720] [--yt-time …]
python "…\motion.py" optimize still.png -o opt.png --preset vivid --fit 1080x1920
python "…\motion.py" kenburns opt.png -o clip.mp4 --dur 5 --res 1080x1920 --move right
```
This is where the user's description drives the look — pick the `--preset` and `--move`
that match what they asked for (e.g. "make it pop and slowly zoom into the logo" → `--preset punch --move zoomin`).

## Motion tiers (free now, AI later)
- **Ken Burns (built, free, offline):** pan + zoom on the still. Cinematic, no keys, instant.
- **AI-generative motion (optional upgrade the user wants long-term):** feed the *optimized still*
  (from the `optimize`/`capture` step, or `auto --keep`) into an image-to-video model for real motion:
  - **muapi Seedance** skill (`muapi-seedance-2`) — image-to-video, needs a paid muapi key.
  - **[[openmontage-app]]** render engines — for local compositing/animation.
  So the pipeline stays the same; only the final "add motion" step swaps Ken Burns → AI.

## Safety / honesty
- Downloading a YouTube frame or web image is fine for personal/reference use, but that footage
  is **someone else's copyright** — if the montage will be *published*, tell the user to use their
  own clips or clearly-licensed sources. Say this before producing a published montage.
- Nothing is uploaded except fetching the reference URL the user provided.

## Extending
`motion.py` is small and self-contained: `capture()`, `optimize()` (Pillow, `PRESETS` map —
keep in sync with Prism's presets), `kenburns()` (ffmpeg `zoompan` move expressions),
`montage()`, `auto()`. Verified end-to-end (local + YouTube → valid MP4s at the right
res/duration). To add crossfades, extend `montage()` with ffmpeg `xfade`.
