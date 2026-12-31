"""Render the film page to stills or to one MP4 per scene. Run it in the episode folder, after node build.js.

  python render.py info                    prints the timeline and writes timeline.json
  python render.py stills 12.5 80 141      frames/still_<seconds>.jpg   (THEME=dark for the dark theme)
  python render.py scenes 0 1 2            scenes/s01.mp4 ...           (scene numbers count from 0)

Exits 1 when a scene fails; a failed scene leaves no file behind. When every scene has its clip, scenes also writes
list.txt, the order for the join.
"""
import sys, os, json, base64, pathlib, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
D3 = os.path.join(HERE, 'node_modules/d3/dist/d3.min.js')


def page_url(folder, dark):
    return pathlib.Path(folder, 'index.html').resolve().as_uri() + ('#exportdark' if dark else '#export')


def write_list(folder, total):
    """Write list.txt for the join, from this film's scenes only. Returns the clips still missing; then there is no list."""
    clips = [f'scenes/s{i + 1:02d}.mp4' for i in range(total)]
    missing = [c for c in clips if not os.path.exists(os.path.join(folder, c))]
    path = os.path.join(folder, 'list.txt')
    if missing:
        if os.path.exists(path): os.remove(path)
    else:
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(''.join(f"file '{c}'\n" for c in clips))
    return missing


def open_page(p):
    b = p.chromium.launch(args=['--disable-gpu-vsync'])
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.on('pageerror', lambda e: print('PAGEERROR', e, flush=True))
    pg.on('console', lambda m: m.type == 'error' and print('CONSOLE', m.text, flush=True))
    pg.route('**/d3.min.js', lambda r: r.fulfill(path=D3, content_type='application/javascript'))
    pg.goto(page_url(HERE, os.environ.get('THEME') == 'dark'))
    pg.wait_for_function('window.__doc')
    pg.evaluate('window.__doc.ready')
    pg.evaluate('document.fonts.ready')
    return b, pg


GRAB = """async ([ts]) => { const c=document.getElementById('cv'); const out=[];
  for (const t of ts) { window.__doc.render(t); out.push(c.toDataURL('image/jpeg', 0.92).slice(23)); }
  return out; }"""


def encode(cmd, frames, tmp, out):
    """Feed the frames to the encoder; keep the file only when it ended well. True when it did.
    The clip of an earlier render goes first, or a failed scene would leave an old one for the join."""
    if os.path.exists(out): os.remove(out)
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for d in frames:
            ff.stdin.write(d)
        ff.stdin.close()
    except OSError:
        pass  # the encoder stopped early; its exit code below says so
    except BaseException:
        ff.kill(); ff.wait()
        try: ff.stdin.close()
        except OSError: pass
        if os.path.exists(tmp): os.remove(tmp)
        raise
    if ff.wait() == 0 and os.path.exists(tmp):
        os.replace(tmp, out); return True
    if os.path.exists(tmp): os.remove(tmp)
    return False


def check(argv):
    """Say what is wrong before a browser starts; returns the mode and its arguments."""
    if not argv or {'-h', '--help'} & set(argv):
        print(__doc__); sys.exit(0 if argv else 2)
    mode, args = argv[0], argv[1:]
    if mode not in ('info', 'stills', 'scenes'):
        sys.exit(f'render: unknown command {mode!r}. Use info, stills or scenes.')
    if mode != 'info' and not args:
        sys.exit(f'render: {mode} needs numbers, for example: python render.py {mode} 1 2')
    try:
        [float(a) if mode == 'stills' else int(a) for a in args]
    except ValueError as e:
        sys.exit(f'render: {e}')
    if not os.path.exists(os.path.join(HERE, 'index.html')):
        sys.exit('render: no index.html here. Run node build.js first.')
    if mode == 'scenes' and not shutil.which('ffmpeg'):
        sys.exit('render: ffmpeg is not on the PATH. Install it first.')
    return mode, args


def main():
    mode, args = check(sys.argv[1:])
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        sys.exit(f'render: {e}. Run pip install playwright==1.66.1, then playwright install chromium')
    failed = []
    with sync_playwright() as p:
        b, pg = open_page(p)
        info = pg.evaluate('({TOTAL: window.__doc.TOTAL, scenes: window.__doc.scenes, events: window.__doc.events})')
        if mode == 'info':
            json.dump(info, open(os.path.join(HERE, 'timeline.json'), 'w', encoding='utf-8'), indent=1)
            print(json.dumps({'total': info['TOTAL'], 'scenes': [[s['id'], s['t0'], s['dur']] for s in info['scenes']]}))
        elif mode == 'stills':
            os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
            for a in args:
                d = pg.evaluate(GRAB, [[float(a)]])[0]
                open(os.path.join(HERE, 'frames', f'still_{a}.jpg'), 'wb').write(base64.b64decode(d))
            errs = pg.evaluate('window.__errs||[]')
            print('ok', errs)
        elif mode == 'scenes':
            os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
            bad = [a for a in args if not 0 <= int(a) < len(info['scenes'])]
            if bad:
                sys.exit(f"render: no scene {', '.join(bad)}; this film has 0 to {len(info['scenes']) - 1}")
            for a in args:
                i = int(a); s = info['scenes'][i]
                n = round(s['dur'] * FPS)
                tmp = os.path.join(HERE, 'scenes', f's{i+1:02d}.tmp.mp4')
                out = os.path.join(HERE, 'scenes', f's{i+1:02d}.mp4')

                def frames(t0=s['t0'], n=n):
                    for k in range(0, n, 20):
                        for d in pg.evaluate(GRAB, [[t0 + (k + j) / FPS for j in range(min(20, n - k))]]):
                            yield base64.b64decode(d)
                cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp]
                if encode(cmd, frames(), tmp, out):
                    print('done', out, n, flush=True)
                else:
                    failed.append(i); print('FAILED', i, flush=True)
            missing = write_list(HERE, len(info['scenes']))
            print('no list.txt yet, still missing: ' + ' '.join(missing) if missing else 'list.txt written: every scene has its clip')
        b.close()
    if failed:
        sys.exit('render: failed scenes: ' + ' '.join(map(str, failed)))


if __name__ == '__main__':
    main()
