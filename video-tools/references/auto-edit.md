# Auto-Edit (auto-editor)

Automatically cut a video by ANALYSIS instead of hand-picked timestamps: remove silent
sections, keep only parts with motion, speed up dead air, or hand the cut list to an editor.
Use ffmpeg (edit.md) when the user gives explicit times; use this when the user says
"remove the silences / boring parts / tighten it up".

## Install on this machine

Binary already installed (v31.1.2, 2026-07-06), ffmpeg bundled inside — no other deps:

```
C:\Users\MIS Lakshman\Tools\auto-editor\auto-editor.exe
```

Not on PATH — always call with the full path. To update: download the latest
`auto-editor-windows-x86_64.exe` from https://github.com/WyattBlue/auto-editor/releases
and replace the exe (pip install is no longer supported upstream).

## Agent tips (important)

- Always pass `--no-open` (otherwise it launches the result in a media player) and
  `--progress none` (otherwise progress bars flood the tool output).
- Default output name is `<input>_ALTERED.<ext>`; prefer explicit `-o out.mp4`.

## Recipes

```powershell
$ae = "C:\Users\MIS Lakshman\Tools\auto-editor\auto-editor.exe"

# Remove silence (default: audio threshold 4% of max volume)
& $ae input.mp4 -o output.mp4 --no-open --progress none

# Gentler cut: keep 0.3s before and 1.5s after each loud section (less choppy)
& $ae input.mp4 --margin 0.3s,1.5sec -o output.mp4 --no-open --progress none

# Custom loudness threshold (dB is most intuitive; -19dB keeps quieter speech)
& $ae input.mp4 --edit audio:-19dB -o output.mp4 --no-open --progress none

# Cut by MOTION instead of sound (screen recordings, CCTV, timelapse source)
& $ae input.mp4 --edit motion:threshold=0.02 -o output.mp4 --no-open --progress none

# Keep section if it has sound OR motion
& $ae input.mp4 --edit "(or audio:0.03 motion:0.06)" -o output.mp4 --no-open --progress none

# Don't delete quiet parts — play them at 4x instead (lecture/tutorial tightening)
& $ae input.mp4 --edit audio:-12dB --when silent speed:4 -o output.mp4 --no-open --progress none
```

## Export a cut list to an editor instead of rendering

`--export premiere | resolve | final-cut-pro | shotcut | kdenlive | clip-sequence`

**On this machine use Shotcut** — installed (v26.6.25, 2026-07-06, via winget) at
`C:\Users\MIS Lakshman\AppData\Local\Programs\Shotcut\shotcut.exe`. DaVinci Resolve was
deliberately NOT installed: this PC has Intel UHD integrated graphics, too weak for Resolve.

```powershell
# Make a reviewable Shotcut project with the cuts applied non-destructively
& $ae input.mp4 --export shotcut -o cuts.mlt --no-open --progress none

# Then open it for the user to review/adjust:
& "C:\Users\MIS Lakshman\AppData\Local\Programs\Shotcut\shotcut.exe" cuts.mlt
```

Useful when a human wants to review the cuts before committing; the .mlt file references
the original video, so it's tiny and nothing is re-encoded until the user exports.

## Verify results

Compare durations before/after with ffprobe (see edit.md). Typical silence removal on
narrated footage trims 5–15%; if it removed too much, widen `--margin` or lower the
dB threshold; if too little, raise the threshold.
