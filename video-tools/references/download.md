# Download from YouTube & 1000+ sites (yt-dlp)

No API keys. If `yt-dlp` is missing: `pip install yt-dlp`. If downloads error, FIRST try
updating (`pip install -U yt-dlp`) — sites change weekly and this fixes most failures.
ffmpeg must be visible (it merges the separate HD video+audio streams).

## Commands

```bash
# Best quality → mp4 (DEFAULT)
yt-dlp "URL" -o "%(title)s.%(ext)s" --merge-output-format mp4
# Cap resolution (720/1080/480) — saves bandwidth
yt-dlp "URL" -f "bestvideo[height<=720]+bestaudio/best[height<=720]" --merge-output-format mp4
# Audio only → mp3
yt-dlp "URL" -x --audio-format mp3 --audio-quality 0
# Subtitles with video / subtitles only
yt-dlp "URL" --write-subs --sub-langs en --merge-output-format mp4
yt-dlp "URL" --write-subs --sub-langs en --skip-download
# Metadata only (no download) / list available formats
yt-dlp "URL" --dump-json --no-download
yt-dlp "URL" -F
# Choose output folder
yt-dlp "URL" -o "./downloads/%(title)s.%(ext)s" --merge-output-format mp4
```

## Notes

- Always keep `--merge-output-format mp4` — otherwise results may be `.webm`/`.mkv`.
- Useful `-o` template vars: `%(title)s` `%(ext)s` `%(id)s` `%(uploader)s` `%(upload_date)s`.
- `--dump-json` includes title, duration, uploader, view_count, description, formats, subtitles.
- Respect ownership: download only content the user has rights to use.
