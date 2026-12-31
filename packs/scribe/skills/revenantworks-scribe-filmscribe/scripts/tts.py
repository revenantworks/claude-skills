"""Voice each scene sentence by sentence; write voice/sNN.wav and voice/voice.json with sentence timings.

Run it in the episode folder, after `render.py info` has written timeline.json. Default voice: af_heart 70/30 with
af_bella, speed 0.92, 12 ms fades, gaps that follow the sentence (references/voice.md).

Examples:
  python tts.py                        every scene, the default voice
  python tts.py bm_george              one voice instead of the blend
  ONLY=open,storm python tts.py        voice only these scene ids again
                                       (PowerShell: $env:ONLY='open,storm' first, $env:ONLY='' after)

It also writes voice/phonemes.txt: how each sentence of this run was said.
"""
import json, os, re, sys
try:
    import numpy as np
except ImportError:
    np = None  # main() says what to install

SPEED = 0.92
SR = 24000

NAMES = [
 ("Amerigo Vespucci","əmˈɛɹɪɡoʊ vɛspˈuːtʃi"),("Pedro Menéndez","pˈeɪdɹoʊ mənˈɛndɛz"),
 ("Pánfilo de Narváez","pˈɑːnfiloʊ deɪ nɑːɹvˈɑːɛs"),("Álvar Núñez Cabeza de Vaca","ˈɑːlvɑːɹ nˈuːnjɛs kəbˈeɪsə deɪ vˈɑːkə"),
 ("García López de Cárdenas","ɡɑːɹsˈiːə lˈoʊpɛz deɪ kˈɑːɹdənɑːs"),("Juan Rodríguez Cabrillo","hwˈɑːn ɹɑːdɹˈiːɡɛz kəbɹˈiːoʊ"),
 ("Pedro Menéndez de Avilés","pˈeɪdɹoʊ mənˈɛndɛz deɪ ˌɑːviːlˈeɪs"),("Juan Ponce de León","hwˈɑːn pˌɔːnseɪ deɪ leɪˈoʊn"),
 ("Francisco Vázquez de Coronado","fɹænsˈɪskoʊ vˈɑːskɛz deɪ kˌɔːɹənˈɑːdoʊ"),("Giovanni da Verrazzano","dʒoʊvˈɑːni də vɛɹəzˈɑːnoʊ"),
 ("Juan de Oñate","hwˈɑːn deɪ oʊnjˈɑːteɪ"),("Ponce de León","pˌɔːnseɪ deɪ leɪˈoʊn"),("Hernando de Soto","ɛɹnˈɑːndoʊ də sˈoʊtoʊ"),
 ("De Soto","də sˈoʊtoʊ"),("Leif Erikson","lˈiːf ˈɛɹɪksən"),("L'Anse aux Meadows","lˈɑːns oʊ mˈɛdoʊz"),
 ("Haudenosaunee","hˌoʊdənoʊʃˈoʊni"),("Tsenacommacah","sˌɛnəkˈɑːməkə"),("Guanahani","ɡwˌɑːnəhˈɑːni"),("Lucayan","luːkˈaɪən"),
 ("Estevanico","ɛstˌɛvənˈiːkoʊ"),("Narváez","nɑːɹvˈɑːɛs"),("Tascalusa","tˌæskəlˈuːsə"),("Mabila","məbˈiːlə"),
 ("Cofitachequi","kˌoʊfiːtətʃˈɛki"),("Apalachee","ˌæpəlˈætʃi"),("Coosa","kˈuːsə"),("Cíbola","sˈiːbələ"),("Hawikuh","hˈɑːwɪkuː"),
 ("Tiguex","tˈiːɡwɛʃ"),("Quivira","kiːvˈɪɹə"),("Coronado","kˌɔːɹənˈɑːdoʊ"),("Cabrillo","kəbɹˈiːoʊ"),("Menéndez","mənˈɛndɛz"),
 ("Jean Ribault","ʒˈɑːn ɹiːbˈoʊ"),("Matanzas","mətˈænzəs"),("Oñate","oʊnjˈɑːteɪ"),("Ohkay Owingeh","ˈoʊkeɪ oʊwˈɪŋɡeɪ"),
 ("Acoma","ˈækəmə"),("Croatoan","kɹˌoʊətˈoʊən"),("Cahokia","kəhˈoʊkiə"),("Calusa","kəlˈuːsə"),("Cabot","kˈæbət"),
 ("Helluland","hˈɛlʊlænd"),("Powhatan","pˌaʊəhˈætən"),("Zuni","zˈuːni"),("Hopi","hˈoʊpi"),("Wichita","wˈɪtʃɪtɔː"),
 ("Huguenots","hjˈuːɡənɑːts"),("Secotan","sˈiːkətæn"),("Chumash","tʃˈuːmæʃ"),("Beringia","bɚɹˈɪndʒiə"),("Pueblo","pwˈɛbloʊ"),
 ("Grand Canyon","ɡɹˈænd kˈænjən"),("Santa Fe","sæntəfˈeɪ"),("Spaniards","spˈænjɚdz"),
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

SENT = re.compile(r'(?:St\.|Mt\.|Dr\.|\d\.\d|[^.!?:])+(?:[.!?:]+|$)')


def sentences(s):
    """Split narration into voiced units. St., Mt., Dr. and decimals stay inside a unit, and text after the
    last mark is kept (an older pattern dropped it, so the voice skipped words the captions showed)."""
    return [x.strip() for x in SENT.findall(s) if x.strip()]


def gap(x):
    """Pause after a unit: short after a colon or a short line, longer after a question."""
    if x.endswith(':'): return 0.28
    if x.endswith('?'): return 0.55
    return 0.3 if len(x.split()) < 5 else 0.4


def tighten(a, sr, lo=0.2, keep=0.15, frac=0.3, thr=0.012):
    """Shorten each pause inside a sentence. Kokoro holds a comma 0.3 to 0.55 s, as long as the gap between
    sentences, so a list or an aside sounds halting ("White Sands, ... New Mexico"). A silence of lo s or more
    becomes keep + frac * (d - keep): 0.44 s to 0.24 s, 0.54 s to 0.27 s. The cut comes from the middle of the
    silence with a 5 ms crossfade, so breaths and word edges stay as voiced."""
    n = int(sr * .01); m = len(a) // n
    if m < 3: return a
    q = np.abs(a[:m * n]).reshape(m, n).max(1) < thr
    out, last, i, xf = [], 0, 0, int(sr * .005)
    while i < m:
        if not q[i]: i += 1; continue
        j = i
        while j < m and q[j]: j += 1
        d = (j - i) * n / sr
        if d >= lo and i > 0 and j < m:
            cut = int((d - (keep + frac * (d - keep))) * sr)
            s0 = (i * n + j * n) // 2 - cut // 2; s1 = s0 + cut
            seg = a[last:s0 + xf].copy(); w = np.linspace(1, 0, xf, dtype=np.float32)
            seg[-xf:] = seg[-xf:] * w + a[s1:s1 + xf] * (1 - w)
            out.append(seg); last = s1 + xf
        i = j
    out.append(a[last:])
    return np.concatenate(out)


def reuse_problem(scenes, prev, only):
    """Why the clips of the last run cannot stand beside new ones for `only`; '' when they can. A clip is named by
    its place in the film, so after a scene was added or moved the old clips belong to other scenes."""
    ids = [s['id'] for s in scenes]
    if only - set(ids): return 'no scene ' + ', '.join(sorted(only - set(ids)))
    if [v['id'] for v in prev] != ids: return 'scenes were added, removed or moved since the last run; voice all of them again'
    for i, (s, v) in enumerate(zip(scenes, prev)):
        if s['id'] in only: continue
        if [x[2] for x in v['sent']] != sentences(s['narr']): return f"the text of {s['id']} changed; add it to ONLY"
        if not os.path.exists(f'voice/s{i+1:02d}.wav'): return f"the clip of {s['id']} is missing; add it to ONLY"
    return ''


def main():
    if {'-h', '--help'} & set(sys.argv[1:]):
        print(__doc__); return
    voice = sys.argv[1] if len(sys.argv) > 1 else ''  # empty: the heart/bella blend
    ONLY = set(filter(None, os.environ.get('ONLY', '').split(',')))  # re-voice only these scene ids
    if not os.path.exists('timeline.json'):
        sys.exit('tts: no timeline.json here. Run node build.js, then python render.py info.')
    scenes = json.load(open('timeline.json', encoding='utf-8'))['scenes']
    prev = json.load(open('voice/voice.json', encoding='utf-8')) if ONLY and os.path.exists('voice/voice.json') else []
    why = reuse_problem(scenes, prev, ONLY) if prev else ''
    if why:
        sys.exit(f'tts: {why}.')
    for f in ('voice/kokoro-v1.0.onnx', 'voice/voices-v1.0.bin'):
        if not os.path.exists(f):
            sys.exit(f'tts: {f} is missing. It is in the kokoro-onnx release model-files-v1.0 on GitHub.')
    try:
        import soundfile as sf
        from kokoro_onnx import Kokoro
    except ImportError as e:
        sys.exit(f'tts: {e}. Run pip install kokoro-onnx==0.6.1 soundfile==0.14.0')
    k = Kokoro('voice/kokoro-v1.0.onnx', 'voice/voices-v1.0.bin')
    VSTYLE = voice or k.get_voice_style('af_heart') * .7 + k.get_voice_style('af_bella') * .3
    prev = {v['id']: v for v in prev}
    out, said = [], []
    for i, s in enumerate(scenes):
        if ONLY and s['id'] not in ONLY and s['id'] in prev:
            out.append(prev[s['id']]); continue
        sent = sentences(s['narr'])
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
            said.append(f"{s['id']} | {x} | {p}")
            a, sr = k.create(p, voice=VSTYLE, speed=SPEED, lang='en-us', is_phonemes=True)
            a = np.asarray(a, dtype=np.float32)
            # trim leading/trailing near-silence
            nz = np.where(np.abs(a) > 0.01)[0]
            if len(nz): a = a[max(0, nz[0] - 600): nz[-1] + 1200]
            a = tighten(a, SR)  # a comma reads as a comma, not a full stop
            fd = int(SR * .012); a = a.copy(); a[:fd] *= np.linspace(0, 1, fd); a[-fd:] *= np.linspace(1, 0, fd)  # no clicks
            times.append([round(t, 3), round(t + len(a) / SR, 3), x])
            g = gap(x)
            parts += [a, np.zeros(int(g * SR), np.float32)]
            t += len(a) / SR + g
        audio = np.concatenate(parts[:-1])
        sf.write(f'voice/s{i+1:02d}.wav', audio, SR)
        out.append({'id': s['id'], 'len': round(len(audio) / SR, 3), 'sent': times})
        print(i + 1, s['id'], round(len(audio) / SR, 1), flush=True)
    json.dump(out, open('voice/voice.json', 'w', encoding='utf-8'), indent=1)
    open('voice/phonemes.txt', 'w', encoding='utf-8').write('\n'.join(said) + '\n')
    print('done')


if __name__ == '__main__':
    main()
