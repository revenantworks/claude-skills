"""Standard-library checks for filmscribe's shipped scripts and assets (no network, no shell tools)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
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
        src = read(os.path.join(HERE, 'tts.py'))
        head = src.split('k = Kokoro')[0]
        head = re.sub(r'^from kokoro_onnx import Kokoro\n', '', head, flags=re.M)
        head = re.sub(r'^scenes = .*\n', 'scenes = []\n', head, flags=re.M)
        head = re.sub(r'^import re, json, sys, numpy as np, soundfile as sf\n', 'import re, json, sys\n', head, flags=re.M)
        ns = {}
        exec(compile(head, 'tts_head', 'exec'), ns)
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


class Pauses(unittest.TestCase):
    def test_tighten_shortens_a_comma_pause_and_keeps_the_ends(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('numpy is not installed')
        src = read(os.path.join(HERE, 'tts.py'))
        body = src[src.index('def tighten'):src.index('\n\nk = Kokoro')]
        ns = {'np': np}
        exec(compile(body, 'tts_tighten', 'exec'), ns)
        sr = 24000
        tone = (np.sin(np.arange(int(sr * .5)) / 4) * .3).astype(np.float32)
        a = np.concatenate([tone, np.zeros(int(sr * .44), np.float32), tone])
        b = ns['tighten'](a, sr)
        self.assertAlmostEqual((len(a) - len(b)) / sr, .44 - .24, delta=.02)
        short = np.concatenate([tone, np.zeros(int(sr * .1), np.float32), tone])
        self.assertEqual(len(ns['tighten'](short, sr)), len(short))
        self.assertTrue(np.array_equal(b[:1000], a[:1000]) and np.array_equal(b[-1000:], a[-1000:]))


if __name__ == '__main__':
    unittest.main()
