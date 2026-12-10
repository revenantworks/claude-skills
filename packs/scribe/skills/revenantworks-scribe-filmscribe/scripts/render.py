"""Render the documentary page to stills or per-scene MP4 files.
Usage:
  python3 render.py stills t1 t2 ...        -> frames/still_<t>.jpg
  python3 render.py scenes i j ...          -> scenes/sNN.mp4 (scene indexes, 0-based)
  python3 render.py info                    -> prints the timeline as JSON
"""
import sys, os, json, base64, subprocess
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
D3 = os.path.join(HERE, 'node_modules/d3/dist/d3.min.js')


def open_page(p):
    b = p.chromium.launch(args=['--disable-gpu-vsync'])
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.on('pageerror', lambda e: print('PAGEERROR', e, flush=True))
    pg.on('console', lambda m: m.type == 'error' and print('CONSOLE', m.text, flush=True))
    pg.route('**/d3.min.js', lambda r: r.fulfill(path=D3, content_type='application/javascript'))
    pg.goto('file://' + os.path.join(HERE, 'index.html') + ('#exportdark' if os.environ.get('THEME') == 'dark' else '#export'))
    pg.wait_for_function('window.__doc')
    pg.evaluate('window.__doc.ready')
    pg.evaluate('document.fonts.ready')
    return b, pg


GRAB = """async ([ts]) => { const c=document.getElementById('cv'); const out=[];
  for (const t of ts) { window.__doc.render(t); out.push(c.toDataURL('image/jpeg', 0.92).slice(23)); }
  return out; }"""


def main():
    mode, args = sys.argv[1], sys.argv[2:]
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
            for a in args:
                i = int(a); s = info['scenes'][i]
                n = round(s['dur'] * FPS)
                t0 = s['t0']
                tmp = os.path.join(HERE, 'scenes', f's{i+1:02d}.tmp.mp4')
                out = os.path.join(HERE, 'scenes', f's{i+1:02d}.mp4')
                ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
                k = 0
                while k < n:
                    ts = [t0 + (k + j) / FPS for j in range(min(20, n - k))]
                    for d in pg.evaluate(GRAB, [ts]):
                        ff.stdin.write(base64.b64decode(d))
                    k += len(ts)
                ff.stdin.close()
                if ff.wait() == 0:
                    os.replace(tmp, out); print('done', out, n, flush=True)
                else:
                    print('FAILED', i, flush=True)
        b.close()


if __name__ == '__main__':
    main()
