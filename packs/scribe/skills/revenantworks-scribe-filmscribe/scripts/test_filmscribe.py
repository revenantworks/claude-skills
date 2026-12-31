"""Standard-library checks for filmscribe's shipped scripts and assets (no network, no shell tools)."""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import render  # noqa: E402
import tts  # noqa: E402
ASSETS = os.path.join(HERE, '..', 'assets')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


class Engine(unittest.TestCase):
    def test_make_engine_applies_every_edit(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(ASSETS, 'src.html'), d)
            shutil.copy(os.path.join(HERE, 'make_engine.py'), d)
            r = subprocess.run([sys.executable, 'make_engine.py'], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            e = read(os.path.join(d, 'engine.js'))
            for needle in ('let VW=1920, VH=1080, KF=1;', 'scale(BASE*z*KF)', 'let FREE=null;', 'c=FREE||camAt(si,f)'):
                self.assertIn(needle, e)

    def test_themes_share_keys(self):
        s = read(os.path.join(ASSETS, 'src.html'))
        m = re.search(r'const THEMES=\{\s*light:\{(.*?)\},\s*dark:\{(.*?)\}\};', s, re.S)
        self.assertIsNotNone(m)
        keys = lambda body: set(re.findall(r'(?<![\w.])([a-zA-Z]+):', body))
        self.assertEqual(keys(m.group(1)), keys(m.group(2)))

    def test_no_brand_or_personal_strings(self):
        for name in ('src.html', 'film.html', 'scenes.js'):
            s = read(os.path.join(ASSETS, name)).lower()
            for bad in ('/' + 'home/', 'c:' + '\\users', '.dev\''):
                self.assertNotIn(bad, s, name)


class Package(unittest.TestCase):
    def test_package_json_parses_and_pins_d3(self):
        p = json.loads(read(os.path.join(HERE, 'package.json')))
        self.assertIn('d3', p['dependencies'])
        self.assertIn('topojson-client', p['dependencies'])


class Words(unittest.TestCase):
    def test_years_and_ordinals_have_no_hyphens(self):
        ns = vars(tts)
        self.assertEqual(ns['year'](1492), 'fourteen ninety two')
        self.assertEqual(ns['year'](1609), 'sixteen oh nine')
        self.assertEqual(ns['year'](1000), 'one thousand')
        self.assertEqual(ns['speakable']('On October 12, 1492.'), 'On October twelfth, fourteen ninety two.')
        split = ns['sentences']
        self.assertEqual(split('He reached St. Augustine in 1565. Then he sailed on'),
                         ['He reached St. Augustine in 1565.', 'Then he sailed on'])
        self.assertEqual(split('It cooled to 2.725 kelvin. Why?'), ['It cooled to 2.725 kelvin.', 'Why?'])
        self.assertEqual(split('Three ships: the Nina, the Pinta.'), ['Three ships:', 'the Nina, the Pinta.'])
        self.assertEqual(ns['gap']('Why?'), 0.55)
        self.assertEqual(ns['gap']('Three ships:'), 0.28)

    def test_names_table_agrees_with_the_voice_guide(self):
        src = read(os.path.join(HERE, 'tts.py'))
        plain = lambda ipa: ipa.replace('ˌ', '').replace(' deɪ ', ' də ')
        names = {n: plain(p) for n, p in re.findall(r'\("([^"]+)","([^"]+)"\)', src)}
        rows = re.findall(r'^\| ([^|]+?) \| ([^|]*ˈ[^|]*?) \|$', read(os.path.join(HERE, '..', 'references', 'voice.md')), re.M)
        self.assertGreater(len(rows), 20)
        self.assertEqual({n: names.get(n) for n, _ in rows if n in names or n in ('Grand Canyon', 'Santa Fe', 'Spaniards')},
                         {n: plain(p) for n, p in rows if n in names or n in ('Grand Canyon', 'Santa Fe', 'Spaniards')})
        for n, p in names.items():
            self.assertNotRegex(p, 'ɾ|tsˈɑːnoʊ', n)


class Pauses(unittest.TestCase):
    def test_tighten_shortens_a_comma_pause_and_keeps_the_ends(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('numpy is not installed')
        ns = {'tighten': tts.tighten}
        sr = 24000
        tone = (np.sin(np.arange(int(sr * .5)) / 4) * .3).astype(np.float32)
        a = np.concatenate([tone, np.zeros(int(sr * .44), np.float32), tone])
        b = ns['tighten'](a, sr)
        self.assertAlmostEqual((len(a) - len(b)) / sr, .44 - .24, delta=.02)
        short = np.concatenate([tone, np.zeros(int(sr * .1), np.float32), tone])
        self.assertEqual(len(ns['tighten'](short, sr)), len(short))
        self.assertTrue(np.array_equal(b[:1000], a[:1000]) and np.array_equal(b[-1000:], a[-1000:]))


NODE = shutil.which('node')
TWO = "const SCENES=[\n {id:'open', title:'One', narr:'A first line.'},\n {id:'next', title:'Two', narr:'A last line.'}];\n"


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8')


def put(root, name, text):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


@unittest.skipUnless(NODE, 'node is not installed')
class Build(unittest.TestCase):
    def build(self, d, vo=None, scenes=TWO):
        shutil.copy(os.path.join(ASSETS, 'src.html'), d)
        shutil.copy(os.path.join(HERE, 'build.js'), d)
        put(d, 'scenes.js', scenes)
        put(d, 'geo.json', '{}')
        for f in ('@fontsource-variable/oswald/files/oswald-latin-wght-normal.woff2',
                  '@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2',
                  '@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2'):
            put(d, 'node_modules/' + f, 'x')
        if vo is not None:
            put(d, 'vo.json', vo)
        r = run([NODE, 'build.js'], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout, re.search(r'const VO=(.*?);\n', read(os.path.join(d, 'index.html'))).group(1)

    def test_no_voice_yet_builds_a_draft_page(self):
        with tempfile.TemporaryDirectory() as d:
            out, vo = self.build(d)
            self.assertIn('draft timing', out)
            self.assertEqual(json.loads(vo), [{'dur': 12, 'sent': []}] * 2)

    def test_a_scene_id_with_a_hyphen_is_counted(self):
        with tempfile.TemporaryDirectory() as d:
            _, vo = self.build(d, scenes=TWO.replace("'next'", "'new-world'"))
            self.assertEqual(len(json.loads(vo)), 2)

    def test_real_timing_is_used_when_it_fits(self):
        with tempfile.TemporaryDirectory() as d:
            real = '[{"dur":15,"sent":[]},{"dur":11.5,"sent":[]}]'
            out, vo = self.build(d, real)
            self.assertNotIn('draft timing', out)
            self.assertEqual(vo, real)

    def test_words_of_the_example_film_are_reported(self):
        def warned(scenes, film):
            with tempfile.TemporaryDirectory() as d:
                put(d, 'film.html', film)
                self.build(d, scenes=scenes)
                return run([NODE, 'build.js'], d).stderr
        example, clean = read(os.path.join(ASSETS, 'film.html')), '<title>Hastings</title>'
        got = warned(TWO, example)
        self.assertIn('WARNING: src.html still holds', got)
        self.assertIn('WARNING: film.html still holds', got)
        self.assertNotIn('film.html', warned(TWO, clean))
        self.assertIn('scenes.js still holds', warned("const SERIES='America in Maps';\n" + TWO, clean))
        self.assertEqual(warned(read(os.path.join(ASSETS, 'scenes.js')), example), '', 'the example itself is fine')

    def test_timing_of_an_older_script_falls_back_to_draft(self):
        with tempfile.TemporaryDirectory() as d:
            out, vo = self.build(d, '[{"dur":15,"sent":[]}]')
            self.assertIn('draft timing', out)
            self.assertEqual(len(json.loads(vo)), 2)


STOP_JS = r"""
const els={}, log=[];
const mk=()=>({attrs:{},classList:{s:new Set(),add(c){this.s.add(c)},remove(c){this.s.delete(c)}},querySelectorAll:()=>[],
  getAttribute(k){return this.attrs[k]},setAttribute(k,v){this.attrs[k]=String(v)}});
const $=s=>els[s]||(els[s]=mk()), esc=x=>x;
const SCENES=[{id:'a',t0:0,dur:10},{id:'b',t0:10,dur:30}], TOTAL=40, STOPS={b:{f:.5,q:'Which way?'}};
let t=0, playing=true;
const seek=x=>{t=x;}, setPlay=v=>{playing=v;};
$('#stp').attrs['aria-pressed']=PRESSED;
PART
const step=(from,to)=>{const t0=from;t=to;CROSS};
step(24.9,25.1);
const off={card:$('#pt').classList.s.has('on'),playing,t};
hidePt();$('#stp').attrs['aria-pressed']='true';
step(24.9,25.1);
const on={open:$('#stop').classList.s.has('on'),playing,t};
$('#stop').classList.s.clear();playing=true;step(25,25.2);
console.log(JSON.stringify({first:PRESSED,off,on,again:!playing,stop:[stopT[0].i,stopT[0].f]}));
"""


@unittest.skipUnless(NODE, 'node is not installed')
class Stops(unittest.TestCase):
    def test_a_stop_pauses_only_when_the_viewer_asks(self):
        page = read(os.path.join(ASSETS, 'film.html'))
        pressed = re.search(r'id="stp"[^>]*aria-pressed="(\w+)"', page).group(1)
        part = page[page.index('const STOPON'):page.index("$('#pt').onclick")]
        cross = re.search(r't\+=dt\*r;(.*)$', page, re.M).group(1)
        with tempfile.TemporaryDirectory() as d:
            put(d, 's.js', STOP_JS.replace('PART', part).replace('CROSS', cross).replace('PRESSED', repr(pressed)))
            r = run([NODE, 's.js'], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)
        self.assertEqual(got['first'], 'false', 'question stops start off')
        self.assertEqual(got['off'], {'card': True, 'playing': True, 't': 25.1})
        self.assertEqual(got['on'], {'open': True, 'playing': False, 't': 25})
        self.assertFalse(got['again'], 'going on from a stop does not stop there again')
        self.assertEqual(got['stop'], [1, .5], 'a dot is placed from its own scene')


class Score(unittest.TestCase):
    def test_a_battle_in_another_film_is_skipped(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('numpy is not installed')
        src = read(os.path.join(HERE, 'music.py'))
        body = src[src.index('ost = np.zeros'):src.index('sos = butter')]
        ns = {'np': np, 'N': 24000 * 30, 'SR': 24000, 'TOTAL': 24, 'starts': [0, 12], 'durs': [12, 12],
              'ids': ['open', 'siege'], 'BATTLE': {'desoto': (.35, .6), 'siege': (.4, .5)},
              'rng': np.random.default_rng(3), 'hz': lambda m: 100.0,
              'tone': lambda f, n, harm=8, det=(): np.ones(n, np.float32)}
        exec(compile(body, 'music_battles', 'exec'), ns)
        hot = np.flatnonzero(ns['ost'])
        self.assertGreaterEqual(hot[0] / 24000, 12 + .4 * 12 - .01)


class Voice(unittest.TestCase):
    def test_only_refuses_clips_that_belong_to_another_script(self):
        """ONLY keeps old clips by their place; a moved scene would get another scene's narration."""
        a, b, c = ({'id': i, 'narr': f'Line {i}.'} for i in 'abc')
        old = [{'id': s['id'], 'len': 1, 'sent': [[0, 1, s['narr']]]} for s in (a, b)]
        with tempfile.TemporaryDirectory() as d:
            here = os.getcwd()
            try:
                os.chdir(d)
                put(d, 'voice/s01.wav', 'x')
                put(d, 'voice/s02.wav', 'x')
                self.assertEqual(tts.reuse_problem([a, b], old, {'b'}), '')
                self.assertIn('moved', tts.reuse_problem([b, a], old, {'b'}))
                self.assertIn('moved', tts.reuse_problem([c, a, b], old, {'c'}))
                self.assertIn('text of a', tts.reuse_problem([dict(a, narr='New.'), b], old, {'b'}))
                self.assertIn('no scene x', tts.reuse_problem([a, b], old, {'x'}))
                os.remove('voice/s01.wav')
                self.assertIn('clip of a', tts.reuse_problem([a, b], old, {'b'}))
                put(d, 'timeline.json', json.dumps({'scenes': [b, a]}))
                put(d, 'voice/voice.json', json.dumps(old))
                r = subprocess.run([sys.executable, os.path.join(HERE, 'tts.py')], capture_output=True, text=True,
                                   encoding='utf-8', env=dict(os.environ, ONLY='b'))
                self.assertNotEqual(r.returncode, 0)
                self.assertIn('moved', r.stderr)
            finally:
                os.chdir(here)

    def test_every_scene_id_gets_its_timing(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(HERE, 'mkvo.py'), d)
            put(d, 'scenes.js', TWO.replace("'next'", "'new-world'"))
            put(d, 'voice/voice.json', json.dumps([{'id': i, 'len': 12, 'sent': []} for i in ('open', 'new-world')]))
            r = run([sys.executable, 'mkvo.py'], d)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(read(os.path.join(d, 'durs.json')))['ids'], ['open', 'new-world'])


class Files(unittest.TestCase):
    TL = {'scenes': [{'t0': 0, 'dur': 12, 'title': 'One', 'narr': 'A first line.',
                      'caps': [{'t0': 1, 't1': 3, 'txt': 'A first line.'}]},
                     {'t0': 12, 'dur': 12, 'title': 'Two', 'narr': 'A last line.', 'caps': []}]}

    def gen(self, d, *args):
        shutil.copy(os.path.join(HERE, 'gen_files.py'), d)
        put(d, 'timeline.json', json.dumps(self.TL))
        r = run([sys.executable, 'gen_files.py', *args], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = os.path.join(d, 'out')
        return {n: read(os.path.join(out, n)) for n in os.listdir(out)}

    def test_title_argument_names_every_file(self):
        with tempfile.TemporaryDirectory() as d:
            got = self.gen(d, "Rivers: the King's road")
            self.assertEqual(sorted(got), ['Rivers the Kings road narration.txt', 'Rivers the Kings road.srt'])
            self.assertTrue(got['Rivers the Kings road narration.txt'].startswith("Rivers: the King's road\n"))
            self.assertIn('00:00:01,000 --> 00:00:03,000', got['Rivers the Kings road.srt'])

    def test_no_title_uses_the_folder_name(self):
        with tempfile.TemporaryDirectory() as d:
            ep = os.path.join(d, 'harbor-film')
            os.makedirs(ep)
            self.assertIn('harbor-film.srt', self.gen(ep))


class ThreeD(unittest.TestCase):
    THREE = os.path.join(ASSETS, 'three')

    def cues(self, scenes):
        js = read(os.path.join(self.THREE, 'film.js'))
        body = js[js.index('const CUES'):]
        body = body[:body.index(';\n') + 1]
        with tempfile.TemporaryDirectory() as d:
            put(d, 'c.js', 'const SC=' + json.dumps(scenes) + ';const byId=x=>SC.find(s=>s.id===x);\n' + body
                + '\nconsole.log(JSON.stringify(CUES));\n')
            r = run([NODE, 'c.js'], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    @unittest.skipUnless(NODE, 'node is not installed')
    def test_a_cue_whose_scene_is_absent_is_skipped(self):
        cold, nxt = {'id': 'cold', 't0': 10, 'k': {'bang': 5}}, {'id': 'next', 't0': 40, 'k': {}}
        self.assertEqual(self.cues([cold, nxt]), [[15, 1.2], [40.3, .5]])
        self.assertEqual(self.cues([nxt]), [[40.3, .5]])

    def test_built_page_has_unix_line_ends(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ('build3d.py', 'page.html', 'film.js'):
                shutil.copy(os.path.join(self.THREE, name), d)
            put(d, 'scenes.json', json.dumps([{'id': 'only', 'title': 'One', 'narr': 'A first line. A second.'}]))
            put(d, 'audio/timing.json', json.dumps({'only': {'n': 2, 'len': 4, 'caps': [[0, 2], [2, 4]]}}))
            r = run([sys.executable, 'build3d.py'], d)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(d, 'film3d.html'), 'rb') as f:
                page = f.read()
            self.assertNotIn(b'\r\n', page)
            self.assertIn(b'"dur": 6.8', page)

    @unittest.skipUnless(NODE, 'node is not installed')
    def test_stub_player_fails_loudly(self):
        with tempfile.TemporaryDirectory() as d:
            put(d, 'bad.html', '<script>\nwindow.__doc={total:1,scenes:1,frame(){throw new Error("broken frame")}};\n</script>')
            r = run([NODE, os.path.join(HERE, 'stubtest3d.js'), 'bad.html'], d)
            self.assertIn('broken frame', r.stdout)
            self.assertNotEqual(r.returncode, 0)


FFMPEG = shutil.which('ffmpeg')
TONE = ['-f', 'lavfi', '-i', 'sine=frequency=300:duration=2:sample_rate=48000']


class Render(unittest.TestCase):
    def encode(self, d, code, frames=(b'x',)):
        tmp, out = os.path.join(d, 's01.tmp.mp4'), os.path.join(d, 's01.mp4')
        cmd = [sys.executable, '-c', f"import sys; open({tmp!r}, 'wb').write(sys.stdin.buffer.read()); sys.exit({code})"]
        return render.encode(cmd, frames, tmp, out), sorted(os.listdir(d))

    def test_a_good_scene_gets_its_name(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.encode(d, 0), (True, ['s01.mp4']))

    def test_a_failed_scene_leaves_nothing_for_the_join(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.encode(d, 1), (False, []))

    def test_a_failed_scene_drops_the_clip_of_an_earlier_render(self):
        with tempfile.TemporaryDirectory() as d:
            put(d, 's01.mp4', 'old')
            self.assertEqual(self.encode(d, 1), (False, []))

    def test_the_join_list_holds_this_film_only(self):
        with tempfile.TemporaryDirectory() as d:
            for n in (1, 2, 3):
                put(d, f'scenes/s0{n}.mp4', 'x')
            self.assertEqual(render.write_list(d, 2), [])
            self.assertEqual(read(os.path.join(d, 'list.txt')), "file 'scenes/s01.mp4'\nfile 'scenes/s02.mp4'\n")
            self.assertEqual(render.write_list(d, 4), ['scenes/s04.mp4'])
            self.assertFalse(os.path.exists(os.path.join(d, 'list.txt')), 'no list while a clip is missing')

    def test_a_folder_name_with_a_hash_still_opens(self):
        with tempfile.TemporaryDirectory() as d:
            url = render.page_url(os.path.join(d, 'film #2 x'), True)
            self.assertRegex(url, r'^file:///.*/film%20%232%20x/index\.html#exportdark$')

    def test_a_crash_while_drawing_leaves_nothing_either(self):
        def frames():
            yield b'x'
            raise RuntimeError('the page died')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError):
                self.encode(d, 0, frames())
            self.assertEqual(os.listdir(d), [])


def shell_lines(start):
    """The commands of engine.md that begin with `start`, as argument lists."""
    return [shlex.split(ln) for ln in read(os.path.join(HERE, '..', 'references', 'engine.md')).splitlines() if ln.startswith(start)]


@unittest.skipUnless(FFMPEG, 'ffmpeg is not installed')
class Finish(unittest.TestCase):
    def test_the_written_commands_make_the_files_the_page_and_the_video_need(self):
        """Runs the ffmpeg lines of engine.md as they stand: soundtrack, join, final film."""
        with tempfile.TemporaryDirectory() as d:
            for sub in ('voice', 'scenes', 'site'):
                os.makedirs(os.path.join(d, sub))
            run([FFMPEG, '-y', *TONE, '-ac', '2', 'voice/soundtrack.wav'], d)
            for n in (1, 2):
                run([FFMPEG, '-y', '-f', 'lavfi', '-i', 'color=black:size=64x36:rate=30:duration=1', '-pix_fmt', 'yuv420p', f'scenes/s0{n}.mp4'], d)
            put(d, 'scenes/s03.tmp.mp4', 'half a scene')
            self.assertEqual(render.write_list(d, 2), [])
            for name in ('voice/voice_only.wav', 'track.mp3'):
                run([FFMPEG, '-y', *TONE, '-ac', '1', name], d)
            lines = shell_lines('ffmpeg')
            self.assertEqual(len(lines), 5)
            for cmd in lines:
                r = run([FFMPEG, '-y', *cmd[1:]], d)
                self.assertEqual(r.returncode, 0, r.stderr)
            for f in ('voice/soundtrack.m4a', 'site/soundtrack.mp3', 'final.mp4'):
                self.assertGreater(os.path.getsize(os.path.join(d, f)), 0, f)
            info = run([FFMPEG, '-i', 'final.mp4'], d).stderr
            self.assertIn('Audio: aac', info)
            self.assertIn('stereo', info)


class CommandLine(unittest.TestCase):
    SCRIPTS = [os.path.join(p, f) for p in (HERE, os.path.join(ASSETS, 'three')) for f in sorted(os.listdir(p))
               if f.endswith(('.py', '.js')) and not f.startswith('test_') and f != 'film.js']

    def test_help_and_a_missing_input(self):
        self.assertEqual(len(self.SCRIPTS), 12)
        for path in self.SCRIPTS:
            tool = NODE if path.endswith('.js') else sys.executable
            if not tool:
                continue
            with self.subTest(os.path.basename(path)), tempfile.TemporaryDirectory() as d:
                shutil.copy(path, d)
                name = os.path.basename(path)
                r = run([tool, name, '--help'], d)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertRegex(r.stdout, r'(python|node) ' + re.escape(name))
                r = run([tool, name] + (['info'] if name == 'render.py' else []), d)
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)

    def test_render_names_a_wrong_call(self):
        for args in (['film'], ['stills'], ['scenes', 'one']):
            r = run([sys.executable, 'render.py', *args], HERE)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)


if __name__ == '__main__':
    unittest.main()
