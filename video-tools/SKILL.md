---
name: video-tools
description: |
  All-in-one local video/audio toolkit (ffmpeg + yt-dlp + Whisper + auto-editor). No API keys needed.
  Use when: (1) Downloading video/audio/subtitles from YouTube or 1000+ sites,
  (2) Trimming, cutting, or concatenating clips, (3) Resizing/cropping video for social platforms,
  (4) Compressing video or converting formats (e.g. GIF to MP4), (5) Extracting or replacing audio,
  (6) Speed changes, overlays, or getting video info, (7) Transcribing a video or understanding
  what it contains via frame extraction, (8) Auto-editing: removing silences, dead air, or
  motionless sections without hand-picked timestamps (auto-editor), (9) Any general media
  transformation task.
---

# Video Tools

Local video workflow: **download → edit → process → understand**. All offline, no API keys.
User is non-technical (Windows 11, PowerShell) — explain each step in one plain line before running.

## Routing — read ONLY the file for the task

| Task | Read |
|---|---|
| Download from YouTube / other sites (video, audio, subtitles, metadata) | `references/download.md` |
| Everything ffmpeg: info, trim, join, resize, speed, audio, compress, convert, overlay, fades, thumbnails | `references/ffmpeg-recipes.md` |
| Auto-remove silences / dead air / still sections; export cut list to an editor | `references/auto-edit.md` |
| Transcribe / understand what a video contains | `references/understand.md` |

## Operating rules

1. **Never overwrite the source.** Most of this user's folders have no version control — a
   destroyed original is gone. Output to a new file: `<name>-<task>.<ext>` next to the input
   (e.g. `site-visit-trimmed.mp4`). Never point `-y` at the input path.
2. **Defaults first, questions last.** If the user gave a file and an intent, run with the
   defaults below — don't block on questions. Ask only when intent is ambiguous.
3. **Verify before reporting done:** output file exists and is non-zero; `ffprobe` duration
   matches expectation (trim length, concat sum, unchanged for compress); for size-targeted
   jobs check the resulting MB. Report output path + before→after size/duration.

| Job | Default |
|---|---|
| trim / cut | `-c copy` (instant); re-encode only if frame-exact matters |
| compress | CRF 23, preset medium; "for WhatsApp/email" → CRF 28 + `scale=1280:-2` |
| resize | fit + black bars (never stretch); platform table in recipes |
| download | best quality → mp4, video's own title as filename |
| transcribe | Whisper `base` |
| auto-edit | default threshold, `--margin 0.2sec`, always `--no-open --progress none` |

## This machine

- ffmpeg/ffprobe on PATH (`C:\Users\MIS Lakshman\Tools\ffmpeg\ffmpeg-8.1.2-full_build\bin`);
  stale shells: refresh `$env:Path` from registry — never reinstall.
- auto-editor: `C:\Users\MIS Lakshman\Tools\auto-editor\auto-editor.exe` (NOT on PATH, call full path).
- yt-dlp + openai-whisper via pip (install/update on demand). PowerShell syntax for shell commands.

## Desktop apps (when the USER edits by hand — don't launch for agent jobs)

- **LosslessCut** — instant lossless trimming GUI. `%LOCALAPPDATA%\Microsoft\WinGet\Packages\ch.LosslessCut_Microsoft.Winget.Source_8wekyb3d8bbwe\LosslessCut.exe`
- **Shotcut** — timeline editor; receives auto-editor cut lists (`--export shotcut`, see auto-edit.md). `%LOCALAPPDATA%\Programs\Shotcut\shotcut.exe`
- **Open Generative AI** — AI image/video generation GUI; local CPU image gen is keyless, cloud models need paid keys. `%LOCALAPPDATA%\Open Generative AI\Open Generative AI.exe`
- DaVinci Resolve deliberately not installed (Intel UHD graphics too weak).

## Failure modes

- ffmpeg "not recognized" → PATH refresh (above), don't reinstall.
- yt-dlp errors → `pip install -U yt-dlp` first, then retry.
- Whisper missing → `pip install openai-whisper` (large download, one-time).
- auto-editor cut too much/little → widen `--margin` / adjust dB threshold (auto-edit.md).
- Surface real errors briefly and plainly; never fabricate success.
