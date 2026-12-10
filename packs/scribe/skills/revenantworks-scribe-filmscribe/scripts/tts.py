"""Voice each scene sentence by sentence; write sNN.wav and voice.json with sentence timings."""
import re, json, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

VOICE = sys.argv[1] if len(sys.argv) > 1 else 'af_heart'
ONLY = set(filter(None, __import__('os').environ.get('ONLY', '').split(',')))  # re-voice only these scene ids
SPEED = 1.0
SR = 24000
scenes = json.load(open('./timeline.json'))['scenes']

NAMES = [
 ("Amerigo Vespucci","əmˈɛɹɪɡoʊ vɛspˈuːtʃi"),("Pedro Menéndez","pˈeɪdɹoʊ mənˈɛndɛz"),
 ("Pánfilo de Narváez","pˈɑːnfiloʊ deɪ nɑːɹvˈɑːɛs"),("Álvar Núñez Cabeza de Vaca","ˈɑːlvɑːɹ nˈuːnjɛs kəbˈeɪsə deɪ vˈɑːkə"),
 ("García López de Cárdenas","ɡɑːɹsˈiːə lˈoʊpɛz deɪ kˈɑːɹdənɑːs"),("Juan Rodríguez Cabrillo","hwˈɑːn ɹɑːdɹˈiːɡɛz kəbɹˈiːoʊ"),
 ("Pedro Menéndez de Avilés","pˈeɪdɹoʊ mənˈɛndɛz deɪ ˌɑːviːlˈeɪs"),("Juan Ponce de León","hwˈɑːn pˌɔːnseɪ deɪ leɪˈoʊn"),
 ("Francisco Vázquez de Coronado","fɹænsˈɪskoʊ vˈɑːskɛz deɪ kˌɔːɹənˈɑːdoʊ"),("Giovanni da Verrazzano","dʒoʊvˈɑːni də vˌɛɹətsˈɑːnoʊ"),
 ("Juan de Oñate","hwˈɑːn deɪ oʊnjˈɑːteɪ"),("Ponce de León","pˌɔːnseɪ deɪ leɪˈoʊn"),("Hernando de Soto","hɛɹnˈændoʊ deɪ sˈoʊɾoʊ"),
 ("De Soto","deɪ sˈoʊɾoʊ"),("Leif Erikson","lˈiːf ˈɛɹɪksən"),("L'Anse aux Meadows","lˈɑːns oʊ mˈɛdoʊz"),
 ("Haudenosaunee","hˌoʊdənoʊʃˈoʊni"),("Tsenacommacah","sˌɛnəkˈɑːməkə"),("Guanahani","ɡwˌɑːnəhˈɑːni"),("Lucayan","luːkˈaɪən"),
 ("Estevanico","ɛstˌɛvənˈiːkoʊ"),("Narváez","nɑːɹvˈɑːɛs"),("Tascalusa","tˌæskəlˈuːsə"),("Mabila","məbˈiːlə"),
 ("Cofitachequi","kˌoʊfiːtətʃˈɛki"),("Apalachee","ˌæpəlˈætʃi"),("Coosa","kˈuːsə"),("Cíbola","sˈiːbələ"),("Hawikuh","hˈɑːwɪkuː"),
 ("Tiguex","tˈiːɡwɛʃ"),("Quivira","kiːvˈɪɹə"),("Coronado","kˌɔːɹənˈɑːdoʊ"),("Cabrillo","kəbɹˈiːoʊ"),("Menéndez","mənˈɛndɛz"),
 ("Jean Ribault","ʒˈɑːn ɹiːbˈoʊ"),("Matanzas","mətˈænzəs"),("Oñate","oʊnjˈɑːteɪ"),("Ohkay Owingeh","ˈoʊkeɪ oʊwˈɪŋɡeɪ"),
 ("Acoma","ˈækəmə"),("Croatoan","kɹˌoʊətˈoʊən"),("Cahokia","kəhˈoʊkiə"),("Calusa","kəlˈuːsə"),("Cabot","kˈæbət"),
 ("Helluland","hˈɛlʊlænd"),("Powhatan","pˌaʊəhˈætən"),("Zuni","zˈuːni"),("Hopi","hˈoʊpi"),("Wichita","wˈɪtʃɪtɔː"),
 ("Huguenots","hjˈuːɡənɑːts"),("Secotan","sˈiːkətæn"),("Chumash","tʃˈuːmæʃ"),("Beringia","bɚɹˈɪndʒiə"),("Pueblo","pwˈɛbloʊ"),
]
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORD = {1:'first',2:'second',3:'third',5:'fifth',8:'eighth',9:'ninth',12:'twelfth'}
def two(n):
    if n < 20: return ONES[n]
    return TENS[n // 10] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
def year(n):
    if n == 1000: return 'one thousand'
    if n < 1000: return ONES[n // 100] + ' ' + two(n % 100)
    a, b = divmod(n, 100)
    if b == 0: return two(a) + ' hundred'
    if b < 10: return two(a) + ' oh ' + ONES[b]
    return two(a) + ' ' + two(b)
def ordinal(n):
    if n in ORD: return ORD[n]
    if n < 20: return ONES[n] + 'th'
    t, o = divmod(n, 10)
    if o == 0: return TENS[t][:-1] + 'ieth'
    return TENS[t] + ' ' + (ORD.get(o) or ONES[o] + 'th')
MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December'
def speakable(s):
    s = re.sub(rf'\b({MONTHS}) (\d{{1,2}}),? (\d{{4}})', lambda m: f'{m[1]} {ordinal(int(m[2]))}, {year(int(m[3]))}', s)
    s = re.sub(rf'\b({MONTHS}) (\d{{1,2}})\b', lambda m: f'{m[1]} {ordinal(int(m[2]))}', s)
    s = re.sub(r'\b(\d{3,4})\b', lambda m: year(int(m[1])), s)
    return s

k = Kokoro('./voice/kokoro-v1.0.onnx', './voice/voices-v1.0.bin')
import os
prev = {v['id']: v for v in json.load(open('./voice/voice.json'))} if ONLY and os.path.exists('./voice/voice.json') else {}
out = []
for i, s in enumerate(scenes):
    if ONLY and s['id'] not in ONLY and s['id'] in prev:
        out.append(prev[s['id']]); continue
    sent = [x.strip() for x in re.findall(r'[^.!?:]+[.!?:]+', s['narr'])]
    parts, times, t = [], [], 0.0
    for x in sent:
        p = k.tokenizer.phonemize(speakable(x), 'en-us')
        for nm, ipa in sorted(NAMES, key=lambda q: -len(q[0])):
            if nm in x:
                auto = k.tokenizer.phonemize(nm, 'en-us').strip(' .')
                ipa = ipa.replace('ˌ', '').replace(' deɪ ', ' də ').replace('hwˈɑːn', 'wˈɑːn')
                alt = auto[:-1] + 'ɚ'
                if auto in p: p = p.replace(auto, ipa)
                elif alt in p: p = p.replace(alt, ipa[:-1] + 'ɚ')
                else: print('  name not swapped:', nm, '|', auto, '|', p, flush=True)
        a, sr = k.create(p, voice=VOICE, speed=SPEED, lang='en-us', is_phonemes=True)
        a = np.asarray(a, dtype=np.float32)
        # trim leading/trailing near-silence
        nz = np.where(np.abs(a) > 0.01)[0]
        if len(nz): a = a[max(0, nz[0] - 600): nz[-1] + 1200]
        times.append([round(t, 3), round(t + len(a) / SR, 3), x])
        gap = 0.28 if x.endswith(':') else 0.45
        parts += [a, np.zeros(int(gap * SR), np.float32)]
        t += len(a) / SR + gap
    audio = np.concatenate(parts[:-1])
    sf.write(f'./voice/s{i+1:02d}.wav', audio, SR)
    out.append({'id': s['id'], 'len': round(len(audio) / SR, 3), 'sent': times})
    print(i + 1, s['id'], round(len(audio) / SR, 1), flush=True)
json.dump(out, open('./voice/voice.json', 'w'), indent=1)
print('done')
