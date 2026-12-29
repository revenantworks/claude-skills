"""Write out/<title>.srt and out/<title> narration.txt from timeline.json.

Run it in the episode folder after the timing step, so the times are the real ones. Without a title the folder's
name is used. Example: python gen_files.py "The Battle of Hastings"
"""
import json, os, re, sys
if {'-h', '--help'} & set(sys.argv[1:]):
    print(__doc__); sys.exit(0)
HERE = os.path.dirname(os.path.abspath(__file__))
TITLE = sys.argv[1].strip() if len(sys.argv) > 1 and sys.argv[1].strip() else os.path.basename(HERE)
NAME = ' '.join(re.sub(r'[<>:"/\\|?*\x00-\x1f\'‘’‚‛]', '', TITLE).split()).strip('. ') or 'film'  # safe as a file name
if not os.path.exists(os.path.join(HERE, 'timeline.json')):
    sys.exit('gen_files: no timeline.json here. Run node build.js, then python render.py info.')
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
tl = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))

def ts(t, sep=','):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}'

srt, n = [], 0
for s in tl['scenes']:
    for c in s['caps']:
        n += 1
        srt.append(f"{n}\n{ts(c['t0'])} --> {ts(c['t1'])}\n{c['txt']}\n")
open(os.path.join(OUT, NAME + '.srt'), 'w', encoding='utf-8').write('\n'.join(srt))

lines = [TITLE, 'Narration script. One clip per scene. Name each clip sNN.wav to match.', '']
for i, s in enumerate(tl['scenes']):
    lines += [f"=== s{i+1:02d} | starts {ts(s['t0'] + 1, '.')[3:-4]} | scene length {s['dur']:.1f} s | {s['title']}", s['narr'], '']
open(os.path.join(OUT, NAME + ' narration.txt'), 'w', encoding='utf-8').write('\n'.join(lines))

print('ok', n, 'captions')
