import json, re
V = json.load(open('./voice/voice.json', encoding='utf-8'))
src = open('./scenes.js', encoding='utf-8').read()
ids = re.findall(r"""\{\s*"?id"?\s*:\s*['"]([^'"]+)['"]""", src)
mins = {'open': 15, 'next': 11}
vo, t0s, durs, t = [], [], [], 0.0
for sid, v in zip(ids, V):
    assert sid == v['id'], (sid, v['id'])
    d = round(max(mins.get(sid, 12), 1.0 + v['len'] + 1.8), 1)
    vo.append({'dur': d, 'sent': v['sent']}); t0s.append(round(t, 3)); durs.append(d); t += d
json.dump(vo, open('./vo.json', 'w', encoding='utf-8'))
json.dump({'ids': ids, 't0': t0s, 'dur': durs, 'total': round(t, 3)}, open('./durs.json', 'w', encoding='utf-8'))
print('total', round(t, 1), 's')
