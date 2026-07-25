# FFmpeg Recipes — single source for all edit/convert/process tasks

One recipe per task. Commands are single-line-safe for PowerShell. `ffmpeg`/`ffprobe` are on PATH.
Never target the input file as output — write a new file (see SKILL.md operating rules).

## info

```bash
# Everything (JSON)
ffprobe -v quiet -print_format json -show_format -show_streams in.mp4
# Duration in seconds only
ffprobe -v error -show_entries format=duration -of csv=p=0 in.mp4
# Resolution only
ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 in.mp4
```

## trim

```bash
# DEFAULT — instant, lossless, cuts snap to keyframes (may be off by ~1s)
ffmpeg -y -ss 00:00:30 -to 00:01:45 -i in.mp4 -c copy out.mp4
# Frame-exact (re-encodes, slower) — use when the exact moment matters
ffmpeg -y -ss 00:00:30 -to 00:01:45 -i in.mp4 -c:v libx264 -c:a aac out.mp4
```

Timestamps: `HH:MM:SS`, `MM:SS`, or seconds (`90.5`). `-t 75` = duration instead of `-to`.
If a `-c copy` result starts frozen/black for a moment, redo with the re-encode form.

## concat (join clips)

```powershell
# 1. list file (PowerShell)
@("file 'clip1.mp4'","file 'clip2.mp4'","file 'clip3.mp4'") | Set-Content -Encoding ascii list.txt
# 2a. same codec/resolution → instant
ffmpeg -y -f concat -safe 0 -i list.txt -c copy out.mp4
# 2b. mixed sources → normalize by re-encoding
ffmpeg -y -f concat -safe 0 -i list.txt -c:v libx264 -c:a aac out.mp4
```

## resize / crop

```bash
# Fit inside WxH with black bars (never distorts) — swap 1080:1920 per platform table
ffmpeg -y -i in.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black" -c:a copy out.mp4
# Fill WxH by cropping edges instead of bars
ffmpeg -y -i in.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -c:a copy out.mp4
# Scale to width, auto height (no bars, keeps ratio)
ffmpeg -y -i in.mp4 -vf "scale=1280:-2" -c:a copy out.mp4
```

| Platform | WxH | | Platform | WxH |
|---|---|---|---|---|
| TikTok / Reels / Shorts | 1080x1920 | | Instagram feed | 1080x1350 |
| YouTube / X / LinkedIn | 1920x1080 | | Square | 1080x1080 |

## speed

`setpts = 1/speed`, `atempo = speed` (atempo range 0.5–2.0 → chain for more).

```bash
# 2x
ffmpeg -y -i in.mp4 -filter_complex "[0:v]setpts=0.5*PTS[v];[0:a]atempo=2.0[a]" -map "[v]" -map "[a]" out.mp4
# 0.5x slow motion
ffmpeg -y -i in.mp4 -filter_complex "[0:v]setpts=2.0*PTS[v];[0:a]atempo=0.5[a]" -map "[v]" -map "[a]" out.mp4
# 4x (chained audio)
ffmpeg -y -i in.mp4 -filter_complex "[0:v]setpts=0.25*PTS[v];[0:a]atempo=2.0,atempo=2.0[a]" -map "[v]" -map "[a]" out.mp4
# Timelapse 10x, drop audio
ffmpeg -y -i in.mp4 -filter:v "setpts=0.1*PTS" -an out.mp4
```

## audio

```bash
# Extract → mp3 (use pcm_s16le+.wav for lossless, aac+.m4a for AAC)
ffmpeg -y -i in.mp4 -vn -acodec libmp3lame -q:a 2 out.mp3
# Replace video's audio
ffmpeg -y -i in.mp4 -i music.mp3 -c:v copy -map 0:v:0 -map 1:a:0 -shortest out.mp4
# Remove audio
ffmpeg -y -i in.mp4 -c:v copy -an out.mp4
# Mix music UNDER existing audio (not replace)
ffmpeg -y -i in.mp4 -i music.mp3 -filter_complex "[0:a][1:a]amix=inputs=2:duration=first[a]" -map 0:v -map "[a]" -c:v copy out.mp4
# Volume (1.5 = +50%) / normalize loudness
ffmpeg -y -i in.mp3 -filter:a "volume=1.5" out.mp3
ffmpeg -y -i in.mp4 -af loudnorm -c:v copy out.mp4
# Audio format conversion (e.g. m4a→mp3)
ffmpeg -y -i in.m4a -codec:a libmp3lame -q:a 2 out.mp3
```

## compress

```bash
# DEFAULT
ffmpeg -y -i in.mp4 -c:v libx264 -crf 23 -preset medium -c:a aac -b:a 128k out.mp4
# Stronger (WhatsApp/email) — add resolution drop for more: -vf "scale=1280:-2"
ffmpeg -y -i in.mp4 -c:v libx264 -crf 28 -preset fast -c:a aac -b:a 96k out.mp4
```

CRF: 18 ≈ visually lossless · 23 default · 28 small/soft. Slower preset = smaller file, same quality.

**Exact target size:** `video_kbps = target_MB*8192/duration_s - 128(audio)` then
`ffmpeg -y -i in.mp4 -b:v {N}k -maxrate {N}k -bufsize {2N}k -c:a aac -b:a 128k out.mp4`

## convert

```bash
ffmpeg -y -i in.mov out.mp4                    # container swap — extension decides format
# Web/browser-safe MP4 (also fixes "won't play in browser" and odd-dimension errors)
ffmpeg -y -i in.gif -movflags faststart -pix_fmt yuv420p -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" out.mp4
# Video → GIF (palette = good quality)
ffmpeg -y -i in.mp4 -vf "fps=12,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" out.gif
# WebM
ffmpeg -y -i in.mp4 -c:v libvpx-vp9 -crf 30 -b:v 0 -c:a libopus out.webm
```

## overlay / watermark / compose

```bash
# Logo top-right, 10px inset (positions: 10:10 TL · W-w-10:10 TR · 10:H-h-10 BL · W-w-10:H-h-10 BR · (W-w)/2:(H-h)/2 center)
ffmpeg -y -i in.mp4 -i logo.png -filter_complex "overlay=W-w-10:10" -c:a copy out.mp4
# 50% transparent watermark
ffmpeg -y -i in.mp4 -i logo.png -filter_complex "[1:v]format=rgba,colorchannelmixer=aa=0.5[o];[0:v][o]overlay=W-w-10:10" -c:a copy out.mp4
# Show only between 5s and 15s
ffmpeg -y -i in.mp4 -i logo.png -filter_complex "overlay=10:10:enable='between(t,5,15)'" -c:a copy out.mp4
# Picture-in-picture (small video bottom-right)
ffmpeg -y -i main.mp4 -i small.mp4 -filter_complex "[1:v]scale=320:-1[p];[0:v][p]overlay=W-w-20:H-h-20" -c:a copy out.mp4
# Side-by-side
ffmpeg -y -i left.mp4 -i right.mp4 -filter_complex "[0:v][1:v]hstack=inputs=2[v]" -map "[v]" -c:v libx264 out.mp4
```

## fades · thumbnail

```bash
# Fade in 1s + fade out last 1s (st = duration-1)
ffmpeg -y -i in.mp4 -vf "fade=t=in:st=0:d=1,fade=t=out:st=9:d=1" -af "afade=t=in:st=0:d=1,afade=t=out:st=9:d=1" out.mp4
# Frame grab at 5s
ffmpeg -y -i in.mp4 -ss 00:00:05 -vframes 1 -q:v 2 thumb.jpg
```

## errors

| Symptom | Fix |
|---|---|
| height not divisible by 2 | add `-vf "scale=trunc(iw/2)*2:trunc(ih/2)*2"` |
| won't play in browser/phone | `-movflags faststart -pix_fmt yuv420p -c:v libx264` |
| audio desync after speed change | use the `filter_complex` speed forms above |
| trim starts frozen/black | re-encode form instead of `-c copy` |
| concat garbled | re-encode form 2b (sources differ) |
| output 0 bytes / "No such file" | check quoting of paths with spaces; read full stderr |
