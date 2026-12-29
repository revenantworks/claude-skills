"""Scene timing from the real voice clips: reads voice/voice.json and scenes.js, writes vo.json and durs.json.

Run it in the episode folder after tts.py. Example: python mkvo.py
"""
import json, os, re, sys
if {'-h', '--help'} & set(sys.argv[1:]):
    print(__doc__); sys.exit(0)
for f in ('voice/voice.json', 'scenes.js'):
    if not os.path.exists(f):
        sys.exit(f'mkvo: {f} is missing here. Run python tts.py in the episode folder first.')
V = json.load(open('./voice/voice.json', encoding='utf-8'))
src = open('./scenes.js', encoding='utf-8').read()
ids = re.findall(r"""\{\s*"?id"?\s*:\s*['"]([^'"]+)['"]""", src)
mins = {'open': 15, 'next': 11}
if ids != [v['id'] for v in V]:
    sys.exit('mkvo: the voice was made for other scenes than scenes.js holds. Run node build.js, python render.py info and python tts.py again.')
vo, t0s, durs, t = [], [], [], 0.0
for sid, v in zip(ids, V):
    d = round(max(mins.get(sid, 12), 1.0 + v['len'] + 1.8), 1)
    vo.append({'dur': d, 'sent': v['sent']}); t0s.append(round(t, 3)); durs.append(d); t += d
json.dump(vo, open('./vo.json', 'w', encoding='utf-8'))
json.dump({'ids': ids, 't0': t0s, 'dur': durs, 'total': round(t, 3)}, open('./durs.json', 'w', encoding='utf-8'))
print('total', round(t, 1), 's')
