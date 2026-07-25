#!/usr/bin/env python3
"""
Montage Motion — reference -> optimized still -> moving clip.

Pipeline: capture a still from any reference (local photo, image URL, web page,
or YouTube), optimize its look (Prism recipes, via Pillow), then add cinematic
Ken Burns motion (ffmpeg zoompan). Several clips can be stitched into a montage.

Fully offline: needs only ffmpeg + Python + Pillow. (Edge is used for web-page
screenshots; a YouTube frame-at-timestamp additionally needs `pip install yt-dlp`.)
"""
import argparse, os, sys, re, subprocess, shutil, tempfile, urllib.request

FFMPEG  = shutil.which("ffmpeg")  or r"C:\Users\MIS Lakshman\Tools\ffmpeg\ffmpeg-8.1.2-full_build\bin\ffmpeg.exe"
FFPROBE = shutil.which("ffprobe") or r"C:\Users\MIS Lakshman\Tools\ffmpeg\ffmpeg-8.1.2-full_build\bin\ffprobe.exe"

# ----- Prism-matched optimize presets (mapped to Pillow operations) -----
PRESETS = {
    'none':     {},
    'auto':     {'autocontrast': True, 'contrast': 1.06, 'color': 1.15, 'sharp': 1.4},
    'vivid':    {'contrast': 1.16, 'color': 1.35, 'sharp': 1.2},
    'punch':    {'contrast': 1.22, 'color': 1.20, 'sharp': 1.5},
    'portrait': {'contrast': 1.06, 'color': 1.20, 'sharp': 1.25, 'warmth': 0.06},
    'warm':     {'warmth': 0.12, 'color': 1.10, 'contrast': 1.05},
    'cool':     {'warmth': -0.12, 'color': 1.05, 'contrast': 1.05},
    'bw':       {'color': 0.0, 'contrast': 1.20, 'sharp': 1.2},
    'fade':     {'contrast': 0.85, 'color': 0.90, 'brightness': 1.05},
}

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write((p.stderr or "")[-2500:] + "\n")
        raise SystemExit("command failed: " + os.path.basename(str(cmd[0])))
    return p

# ================= CAPTURE =================
def yt_id(url):
    m = re.search(r'(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})', url)
    return m.group(1) if m else None

def download(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=45) as r, open(dest, 'wb') as f:
        f.write(r.read())

def edge_path():
    for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if os.path.exists(p):
            return p
    return shutil.which("msedge") or shutil.which("chrome")

def capture(ref, out, width=1280, height=720, yt_time=None):
    from PIL import Image
    # local file
    if os.path.exists(ref):
        Image.open(ref).convert("RGB").save(out)
        return out
    is_yt = ("youtube.com" in ref or "youtu.be" in ref)
    vid = yt_id(ref) if is_yt else None
    if vid:
        if yt_time:  # specific frame -> needs yt-dlp
            try:
                import yt_dlp  # noqa: F401
            except ImportError:
                raise SystemExit("Frame-at-timestamp needs yt-dlp (pip install yt-dlp). "
                                 "Leave off --yt-time to use the thumbnail instead.")
            tmpv = out + ".src.mp4"
            run([sys.executable, "-m", "yt_dlp", "-f", "mp4/best", "-o", tmpv, ref])
            run([FFMPEG, "-y", "-ss", yt_time, "-i", tmpv, "-frames:v", "1", out])
            os.remove(tmpv)
            return out
        # thumbnail (zero dependency)
        for q in ("maxresdefault", "sddefault", "hqdefault"):
            try:
                download(f"https://img.youtube.com/vi/{vid}/{q}.jpg", out)
                if Image.open(out).size[0] >= 480:
                    return out
            except Exception:
                continue
        return out
    # remote image OR web page
    if ref.startswith("http"):
        low = ref.lower().split("?")[0]
        if any(low.endswith(e) for e in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")):
            download(ref, out)
            Image.open(out).convert("RGB").save(out)
            return out
        edge = edge_path()
        if not edge:
            raise SystemExit("No Edge/Chrome found for web-page screenshots.")
        run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars",
             f"--window-size={width},{height}", f"--screenshot={os.path.abspath(out)}", ref])
        if not os.path.exists(out):
            raise SystemExit("Headless screenshot produced no file.")
        Image.open(out).convert("RGB").save(out)
        return out
    raise SystemExit("Don't know how to capture reference: " + ref)

# ================= OPTIMIZE =================
def optimize(inp, out, preset='auto', fit=None, extra=None):
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    img = Image.open(inp).convert("RGB")
    p = dict(PRESETS.get(preset, {}))
    if extra:
        p.update(extra)
    if p.get('autocontrast'):
        img = ImageOps.autocontrast(img, cutoff=1)
    w = p.get('warmth', 0)
    if w:
        r, g, b = img.split()
        r = r.point(lambda v: int(min(255, v * (1 + w))))
        b = b.point(lambda v: int(max(0, v * (1 - w))))
        img = Image.merge("RGB", (r, g, b))
    if 'brightness' in p: img = ImageEnhance.Brightness(img).enhance(p['brightness'])
    if 'contrast'   in p: img = ImageEnhance.Contrast(img).enhance(p['contrast'])
    if 'color'      in p: img = ImageEnhance.Color(img).enhance(p['color'])
    s = p.get('sharp', 1)
    if s and s != 1:
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=int((s - 1) * 140), threshold=2))
    if fit:
        img = ImageOps.fit(img, fit, method=Image.LANCZOS, centering=(0.5, 0.5))
    img.save(out, quality=95)
    return out

# ================= MOTION (Ken Burns) =================
def kenburns(inp, out, dur=5.0, W=1080, H=1920, move='zoomin', fps=30):
    tot = max(2, int(round(dur * fps)))
    U = 2                                  # pre-upscale for smooth (non-jittery) zoom
    iw, ih = W * U, H * U
    last = tot - 1
    zin  = f"1+0.15*on/{last}"
    zout = f"1.15-0.15*on/{last}"
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    moves = {
        'zoomin':  (zin,  cx, cy),
        'zoomout': (zout, cx, cy),
        'left':    ("1.12", f"(iw-iw/zoom)*(1-on/{last})", "(ih-ih/zoom)/2"),
        'right':   ("1.12", f"(iw-iw/zoom)*on/{last}",     "(ih-ih/zoom)/2"),
        'up':      ("1.12", "(iw-iw/zoom)/2", f"(ih-ih/zoom)*(1-on/{last})"),
        'down':    ("1.12", "(iw-iw/zoom)/2", f"(ih-ih/zoom)*on/{last}"),
    }
    z, x, y = moves.get(move, moves['zoomin'])
    vf = (f"scale={iw}:{ih},"
          f"zoompan=z='{z}':x='{x}':y='{y}':d={tot}:s={W}x{H}:fps={fps},"
          f"format=yuv420p")
    run([FFMPEG, "-y", "-loop", "1", "-i", inp, "-vf", vf, "-t", str(dur), "-r", str(fps),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out])
    return out

# ================= MONTAGE =================
def _probe_dur(path):
    p = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(p.stdout.strip())
    except ValueError:
        return 0.0

def montage(clips, out, music=None, fps=30, xfade=0.0, transition="fade"):
    # crossfaded montage (+ fade in/out) when xfade>0 and 2+ clips
    if xfade and len(clips) >= 2:
        durs = [_probe_dur(c) for c in clips]
        inputs = []
        for c in clips:
            inputs += ["-i", c]
        parts, prev, acc = [], "0:v", durs[0]
        off = durs[0] - xfade
        for i in range(1, len(clips)):
            lbl = "vx%d" % i
            parts.append("[%s][%d:v]xfade=transition=%s:duration=%s:offset=%.3f[%s]"
                         % (prev, i, transition, xfade, off, lbl))
            prev = lbl
            acc += durs[i] - xfade
            off = acc - xfade
        total = acc
        parts.append("[%s]fade=t=in:st=0:d=0.4,fade=t=out:st=%.3f:d=0.5,format=yuv420p[vout]"
                     % (prev, max(0, total - 0.5)))
        fc = ";".join(parts)
        cmd = [FFMPEG, "-y"] + inputs
        if music:
            cmd += ["-i", music]
        cmd += ["-filter_complex", fc, "-map", "[vout]"]
        if music:
            cmd += ["-map", "%d:a" % len(clips), "-shortest", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-r", str(fps), "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", out]
        run(cmd)
        return out
    # hard-cut concat
    lst = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False)
    for c in clips:
        lst.write("file '%s'\n" % os.path.abspath(c).replace("'", r"'\''"))
    lst.close()
    cmd = [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst.name]
    if music:
        cmd += ["-i", music, "-shortest", "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(fps), out]
    run(cmd)
    os.remove(lst.name)
    return out

# ================= ONE-SHOT =================
def auto(ref, out, preset='auto', move='zoomin', dur=5.0, res='1080x1920', fps=30, yt_time=None, keep=False):
    W, H = (int(v) for v in res.lower().split('x'))
    tmp = tempfile.mkdtemp(prefix='motion_')
    still, opt = os.path.join(tmp, 'still.png'), os.path.join(tmp, 'opt.png')
    capture(ref, still, width=W, height=H, yt_time=yt_time)
    optimize(still, opt, preset=preset, fit=(W, H))
    kenburns(opt, out, dur=dur, W=W, H=H, move=move, fps=fps)
    if keep:
        print("intermediates kept in:", tmp)
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    return out

# ================= CLI =================
def main():
    ap = argparse.ArgumentParser(description="Montage Motion: reference -> optimized still -> moving clip")
    sub = ap.add_subparsers(dest='cmd', required=True)

    a = sub.add_parser('auto', help='one-shot: capture -> optimize -> motion')
    a.add_argument('ref'); a.add_argument('-o', '--out', required=True)
    a.add_argument('--preset', default='auto', choices=list(PRESETS))
    a.add_argument('--move', default='zoomin', choices=['zoomin','zoomout','left','right','up','down'])
    a.add_argument('--dur', type=float, default=5.0)
    a.add_argument('--res', default='1080x1920'); a.add_argument('--fps', type=int, default=30)
    a.add_argument('--yt-time', default=None); a.add_argument('--keep', action='store_true')

    c = sub.add_parser('capture', help='reference -> still image')
    c.add_argument('ref'); c.add_argument('-o', '--out', required=True)
    c.add_argument('--width', type=int, default=1280); c.add_argument('--height', type=int, default=720)
    c.add_argument('--yt-time', default=None)

    o = sub.add_parser('optimize', help='still -> optimized still')
    o.add_argument('inp'); o.add_argument('-o', '--out', required=True)
    o.add_argument('--preset', default='auto', choices=list(PRESETS))
    o.add_argument('--fit', default=None, help='WxH cover-crop, e.g. 1080x1920')

    k = sub.add_parser('kenburns', help='still -> motion clip')
    k.add_argument('inp'); k.add_argument('-o', '--out', required=True)
    k.add_argument('--dur', type=float, default=5.0); k.add_argument('--res', default='1080x1920')
    k.add_argument('--move', default='zoomin', choices=['zoomin','zoomout','left','right','up','down'])
    k.add_argument('--fps', type=int, default=30)

    m = sub.add_parser('montage', help='clips -> one video')
    m.add_argument('clips', nargs='+'); m.add_argument('-o', '--out', required=True)
    m.add_argument('--music', default=None); m.add_argument('--fps', type=int, default=30)
    m.add_argument('--xfade', type=float, default=0.0, help='crossfade seconds between clips')
    m.add_argument('--transition', default='fade', help='xfade transition (fade, wipeleft, slideup, circleopen, …)')

    args = ap.parse_args()
    if args.cmd == 'auto':
        auto(args.ref, args.out, args.preset, args.move, args.dur, args.res, args.fps, args.yt_time, args.keep)
    elif args.cmd == 'capture':
        capture(args.ref, args.out, args.width, args.height, args.yt_time)
    elif args.cmd == 'optimize':
        fit = tuple(int(v) for v in args.fit.lower().split('x')) if args.fit else None
        optimize(args.inp, args.out, args.preset, fit=fit)
    elif args.cmd == 'kenburns':
        W, H = (int(v) for v in args.res.lower().split('x'))
        kenburns(args.inp, args.out, args.dur, W, H, args.move, args.fps)
    elif args.cmd == 'montage':
        montage(args.clips, args.out, args.music, args.fps, args.xfade, args.transition)
    print("OK ->", args.out)

if __name__ == "__main__":
    main()
