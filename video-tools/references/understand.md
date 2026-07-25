# Understand / transcribe a video (offline)

ffmpeg frame extraction + Whisper transcription via the bundled script. No API keys.

Script (this skill): `C:\Users\MIS Lakshman\.claude\skills\video-tools\scripts\understand_video.py`
Optional dep for transcription: `pip install openai-whisper` (one-time; offline afterwards).

## Commands

```powershell
$uv = "C:\Users\MIS Lakshman\.claude\skills\video-tools\scripts\understand_video.py"
python $uv video.mp4                       # scene detection + transcribe (DEFAULT)
python $uv video.mp4 --no-transcribe      # frames only
python $uv video.mp4 -m keyframe          # or -m interval; scene auto-falls-back to interval
python $uv video.mp4 --max-frames 10      # default 20
python $uv video.mp4 --whisper-model small # tiny/base(default)/small/medium/large
python $uv video.mp4 -q -o result.json    # quiet, JSON to file
```

## Output JSON (essentials)

```json
{
  "video": "video.mp4", "duration": 18.1, "resolution": {"width":1224,"height":1080},
  "mode": "scene",
  "frames": [{"path": "C:\\...\\video_frames\\frame_0001.jpg", "timestamp": 0.0, "timestamp_formatted": "00:00"}],
  "frame_count": 12,
  "transcript": [{"start": 0.0, "end": 2.5, "text": "Hello and welcome..."}],
  "text": "Full transcript as one string"
}
```

- Frames land in `{video_stem}_frames\` next to the video; paths are absolute — **Read the
  frame images** to see the video's content, combine with `text` for full understanding.
- `transcript`/`text` are `null` if `--no-transcribe` or Whisper isn't installed.
- Whisper `base` is the speed/quality sweet spot on this CPU-only PC; use `small` when the
  audio is unclear or accented, `tiny` for a fast rough pass.
