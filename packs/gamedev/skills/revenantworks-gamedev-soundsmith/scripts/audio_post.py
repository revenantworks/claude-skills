#!/usr/bin/env python3
"""audio_post.py - measure any audio file by numbers (soundsmith). Run, not read.

Stdlib only. Reads RIFF/WAVE directly (PCM 8/16/24/32-bit, IEEE float 32/64-bit, the
extensible header). Any other format (Ogg Vorbis, MP3, FLAC) is decoded to a temporary float WAV
by ffmpeg when ffmpeg is on PATH; without it that file is reported NOT-RUN. It does not matter
what made the file: a local model, a cloud API, a recorder, a sound library.

Never writes, moves or edits a source file. The only write is ffmpeg's temporary decode, inside a
temporary folder that is removed after each file; a WAV needs none. Metadata text (INFO tags, ID3, bext) is never printed:
the report lists chunk ids only, because tag text is data and can carry anything.

Subcommands
  measure FILE... [--category sfx|ui|voice|music|ambience|any] [--loop] [--loop-begin N]
                  [--loop-end N] [--target-lufs X] [--tolerance LU] [--spread LU] [--full-tp] [--json]
  mix FILE [--platform console|portable] [--full-tp] [--json]

Exit codes: 0 no FAIL; 1 at least one FAIL; 2 a usage error or a file that could not be read.

Methods: loudness per ITU-R BS.1770 (K-weighting, 400 ms blocks with 75 % overlap, absolute gate
-70 LUFS, relative gate -10 LU). True peak is a 4x oversampled estimate (windowed-sinc
interpolation) around the loudest samples; --full-tp interpolates every sample pair.
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import json
import math
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
from array import array
from operator import mul, sub as operator_sub
from pathlib import Path

VERSION = "0.2.0"

SILENCE_DBFS = -50.0        # Godot's import Trim threshold; also the "silent" line here
TRUE_PEAK_MAX = -1.0        # dBTP ceiling, ASWG-R001 item 7
CLIP_LEVEL = 0.999          # |sample| at or above this counts toward a clipped run
CLIP_RUN = 3                # consecutive samples at CLIP_LEVEL = one clipped run
DC_WARN = 0.005             # |mean| above this (about -46 dBFS) is a DC offset
MAX_USEFUL_RATE = 48000     # Godot docs: no audible benefit above 48 kHz
LOOP_GAP_MS = 20.0          # silence at a loop seam longer than this is an audible gap
SEAM_WINDOW_MS = 10.0       # window either side of a seam for the local step size
LEVEL_WINDOW_MS = 50.0      # window either side of a seam for the level-jump check
LEVEL_JUMP_DB = 3.0
SPREAD_LU = 3.0             # category consistency: distance from the batch median
TP_CANDIDATE_DB = 6.0       # oversample sample pairs within this many dB of the sample peak
PLATFORM_TARGETS = {"console": -24.0, "portable": -18.0}   # ASWG-R001 items 4 and 5
MIX_TOLERANCE = 2.0                                         # ASWG-R001: (+/-2) LKFS
MIX_MIN_MINUTES = 30.0                                      # ASWG-R001 item 10
CATEGORIES = {
    #            mono expected, max leading silence (ms) or None
    "sfx":      (True, 10.0),
    "ui":       (True, 5.0),
    "voice":    (True, 50.0),
    "music":    (False, None),
    "ambience": (False, None),
    "any":      (False, None),
}
BEGIN_ONLY_EXT = {".ogg", ".oga", ".mp3"}   # Godot: loop offset only, no loop end
WAV_EXT = {".wav", ".wave"}

# BS.1770 published K-weighting coefficients at 48 kHz (stage 1 shelf, stage 2 high-pass).
_K48 = ((1.53512485958697, -2.69169618940638, 1.19839281085285), (-1.69065929318241, 0.73248077421585),
        (1.0, -2.0, 1.0), (-1.99004745483398, 0.99007225036621))


class AudioError(Exception):
    """A file that cannot be read as audio. The message never carries file content."""


def db(x: float) -> float:
    return -math.inf if x <= 0 else 20.0 * math.log10(x)


def fmt_db(x: float | None, unit: str) -> str:
    if x is None:
        return "n/a"
    return f"-inf {unit}" if x == -math.inf else f"{x:.1f} {unit}"


# ---------------------------------------------------------------------------- reading

class Wav:
    """A RIFF/WAVE file read a block at a time: a half-hour capture never sits in memory whole."""

    def __init__(self, path: Path):
        self.file = path.open("rb")
        try:
            self._parse(path.stat().st_size)
        except BaseException:
            self.file.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.file.close()

    def _parse(self, total: int) -> None:
        head = self.file.read(12)
        if len(head) < 12 or head[:4] != b"RIFF" or head[8:12] != b"WAVE":
            raise AudioError("not a RIFF/WAVE file")
        pos, fmt, data, self.chunks, self.smpl_loops = 12, None, None, [], []
        while pos + 8 <= total:
            self.file.seek(pos)
            cid, size = struct.unpack("<4sI", self.file.read(8))
            start, end = pos + 8, min(pos + 8 + size, total)
            self.chunks.append(cid.decode("ascii", "replace").strip() or "?")
            if cid == b"fmt ":
                fmt = self.file.read(min(end - start, 40))
            elif cid == b"data":
                data = (start, end)
            elif cid == b"smpl" and end - start >= 36:
                body = self.file.read(min(end - start, 36 + 24 * 16))
                count = struct.unpack_from("<I", body, 28)[0]
                for off in range(36, 36 + 24 * min(count, 16), 24):
                    if off + 24 > len(body):
                        break
                    _cue, ltype, lbeg, lend, _frac, _plays = struct.unpack_from("<6I", body, off)
                    self.smpl_loops.append({"type": ltype, "begin": lbeg, "end": lend + 1})  # smpl end is inclusive
            pos = start + size + (size & 1)
        if fmt is None or len(fmt) < 16:
            raise AudioError("no fmt chunk")
        if data is None:
            raise AudioError("no data chunk")
        tag, ch, rate, _bps, align, _bits = struct.unpack_from("<HHIIHH", fmt, 0)
        if tag == 0xFFFE and len(fmt) >= 26:
            tag = struct.unpack_from("<H", fmt, 24)[0]   # first two bytes of the SubFormat GUID
        if ch < 1 or rate < 1 or align < ch:
            raise AudioError("invalid fmt chunk")
        width = align // ch
        if (tag, width) not in {(1, 1), (1, 2), (1, 3), (1, 4), (3, 4), (3, 8)}:
            raise AudioError(f"unsupported sample format (tag {tag}, {width * 8}-bit)")
        self.tag, self.width, self.align, self.start = tag, width, align, data[0]
        self.rate, self.nch, self.frames = rate, ch, (data[1] - data[0]) // align
        self.sample_format = ("float" if tag == 3 else "pcm") + str(width * 8)

    def read(self, a: int, b: int) -> list[array]:
        """Frames a to b (clamped to the file) as one float array in [-1, 1] per channel."""
        a, b = max(0, a), min(self.frames, b)
        if a >= b:
            return [array("d") for _ in range(self.nch)]
        self.file.seek(self.start + a * self.align)
        raw = self.file.read((b - a) * self.align)
        if len(raw) != (b - a) * self.align:
            raise AudioError("the file changed or ended while it was read")
        if self.tag == 1 and self.width == 1:
            vals, scale = array("d", (v - 128 for v in raw)), 1 / 128.0
        elif self.tag == 1 and self.width == 3:
            wide = bytearray(len(raw) // 3 * 4)
            wide[1::4], wide[2::4], wide[3::4] = raw[0::3], raw[1::3], raw[2::3]
            vals, scale = array("i", bytes(wide)), 1 / 2147483648.0
        elif self.tag == 1:
            vals, scale = (array("h", raw), 1 / 32768.0) if self.width == 2 else (array("i", raw), 1 / 2147483648.0)
        else:
            vals, scale = array("f" if self.width == 4 else "d", raw), 1.0
        if sys.byteorder == "big" and self.width > 1:   # RIFF is little-endian; arrays use native order
            vals.byteswap()
        return [array("d", [v * scale for v in vals[c::self.nch]]) for c in range(self.nch)]


def silent_run(audio: Wav, begin: int, end: int, back: bool) -> int:
    """Frames below the silence line at the start of begin..end, or at its end with back."""
    amp, size, done = 10 ** (SILENCE_DBFS / 20), max(1, audio.rate // 10), 0
    while begin + done < end:
        a, b = (max(begin, end - done - size), end - done) if back else (begin + done, min(end, begin + done + size))
        runs = []
        for x in audio.read(a, b):
            order = range(len(x) - 1, -1, -1) if back else range(len(x))
            runs.append(next((n for n, i in enumerate(order) if abs(x[i]) > amp), b - a))
        done += min(runs)
        if min(runs) < b - a:
            break
    return done


def load(path: Path, tmpdir: str | None) -> tuple[Wav | None, str | None]:
    """(audio, None) or (None, reason-for-NOT-RUN). Raises AudioError on a broken WAV."""
    if path.suffix.lower() in WAV_EXT:
        return Wav(path), None
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None, "not a WAV, and ffmpeg is not on PATH to decode it: install ffmpeg, or export the file as WAV"
    out = Path(tmpdir) / (path.stem + ".decoded.wav")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-y", "-i", str(path), "-map", "0:a:0",
                           "-c:a", "pcm_f32le", "-f", "wav", str(out)],
                          capture_output=True, creationflags=flags)
    if proc.returncode != 0 or not out.exists():
        raise AudioError(f"ffmpeg could not decode the file (exit {proc.returncode})")
    audio = Wav(out)
    audio.chunks = ["(decoded by ffmpeg; source chunks not listed)"]
    return audio, None


# ---------------------------------------------------------------------------- loudness

def k_coeffs(rate: int, published: bool = True):
    """K-weighting biquads for a sample rate: published values at 48 kHz, derived elsewhere."""
    if published and rate == 48000:
        return _K48
    gain_db, q_s, f_s = 3.999843853973347, 0.7071752369554196, 1681.974450955533
    q_h, f_h = 0.5003270373238773, 38.13547087602444
    k = math.tan(math.pi * f_s / rate)
    vh, vb = 10 ** (gain_db / 20.0), (10 ** (gain_db / 20.0)) ** 0.4996667741545416
    a0 = 1.0 + k / q_s + k * k
    shelf_b = ((vh + vb * k / q_s + k * k) / a0, 2.0 * (k * k - vh) / a0, (vh - vb * k / q_s + k * k) / a0)
    shelf_a = (2.0 * (k * k - 1.0) / a0, (1.0 - k / q_s + k * k) / a0)
    k = math.tan(math.pi * f_h / rate)
    a0 = 1.0 + k / q_h + k * k
    hp_a = (2.0 * (k * k - 1.0) / a0, (1.0 - k / q_h + k * k) / a0)
    return shelf_b, shelf_a, (1.0, -2.0, 1.0), hp_a


def kweighted_energy(x: array, coeffs, state: list[float]) -> float:
    """Sum of the K-weighted signal's squares over one block; the filter state carries on."""
    (b0, b1, b2), (a1, a2), (c0, c1, c2), (d1, d2) = coeffs
    x1, x2, s1, s2, h1, h2 = state
    acc = 0.0
    for xi in x:
        s = b0 * xi + b1 * x1 + b2 * x2 - a1 * s1 - a2 * s2
        h = c0 * s + c1 * s1 + c2 * s2 - d1 * h1 - d2 * h2
        x2, x1, s2, s1, h2, h1 = x1, xi, s1, s, h1, h
        acc += h * h
    state[:] = x1, x2, s1, s2, h1, h2
    return acc


def channel_weights(n: int) -> list[float]:
    if n == 6:
        return [1.0, 1.0, 1.0, 0.0, 1.41, 1.41]   # L R C LFE Ls Rs
    if n == 5:
        return [1.0, 1.0, 1.0, 1.41, 1.41]
    return [1.0] * n


def block_loudness(steps: list[float], step: int, count: int) -> list[float]:
    """Mean square per window of `count` 0.1 s steps, one window per step; empty when the file is shorter."""
    return [math.fsum(steps[i:i + count]) / (step * count) for i in range(len(steps) - count + 1)]


def lufs(z: float) -> float:
    return -math.inf if z <= 0 else -0.691 + 10.0 * math.log10(z)


def integrated(blocks: list[float]) -> float | None:
    if not blocks:
        return None
    gated = [z for z in blocks if lufs(z) > -70.0]
    if not gated:
        return -math.inf
    rel = lufs(sum(gated) / len(gated)) - 10.0
    kept = [z for z in gated if lufs(z) > rel]
    return lufs(sum(kept) / len(kept)) if kept else -math.inf


def loudness_range(short_blocks: list[float]) -> float | None:
    """EBU Tech 3342 LRA from 3 s short-term blocks (10 Hz hop): absolute gate -70 LUFS,
    relative gate 20 LU below the gated power mean, then the 95th minus the 10th percentile.
    None when there is no short-term block or nothing survives the gates."""
    gated = [z for z in short_blocks if lufs(z) > -70.0]
    if not gated:
        return None
    rel = lufs(sum(gated) / len(gated)) - 20.0
    vals = sorted(lufs(z) for z in gated if lufs(z) > rel)
    if not vals:
        return None

    def pct(p: float) -> float:
        k = (len(vals) - 1) * p
        lo = math.floor(k)
        hi = min(lo + 1, len(vals) - 1)
        return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)

    return pct(0.95) - pct(0.10)


LOW_END_HZ = 150.0                                          # listen line L9: small speakers roll off below this


def _lowpass_coeffs(rate: int, fc: float):
    """Second-order Butterworth low-pass (RBJ cookbook biquad)."""
    w0 = 2 * math.pi * fc / rate
    alpha = math.sin(w0) / (2 * math.sqrt(0.5))
    cw = math.cos(w0)
    a0 = 1 + alpha
    return (1 - cw) / 2 / a0, (1 - cw) / a0, -2 * cw / a0, (1 - alpha) / a0


def low_energy(x: array, coeffs, state: list[float]) -> float:
    """Sum of squares of one block below LOW_END_HZ (the low-pass twice: fourth order)."""
    b0, b1, a1, a2 = coeffs
    x1, x2, y1, y2, z1, z2 = state
    acc = 0.0
    for v in x:
        y = b0 * (v + x2) + b1 * x1 - a1 * y1 - a2 * y2
        z = b0 * (y + y2) + b1 * y1 - a1 * z1 - a2 * z2
        x2, x1, y2, y1, z2, z1 = x1, v, y1, y, z1, z
        acc += z * z
    state[:] = x1, x2, y1, y2, z1, z2
    return acc


# ---------------------------------------------------------------------------- peaks and edges

def _tp_kernels(half: int = 8) -> list[list[float]]:
    kernels = []
    for p in (0.25, 0.5, 0.75):
        w = []
        for j in range(-half + 1, half + 1):
            t = p - j
            w.append(math.sin(math.pi * t) / (math.pi * t) * 0.5 * (1 + math.cos(math.pi * t / (half + 0.5))))
        total = sum(w)
        kernels.append([v / total for v in w])
    return kernels


_KERNELS = _tp_kernels()


def true_peak(audio: Wav, block: int, block_peaks: list[list[float]], full: bool) -> float:
    """Highest |value| of any channel at 4x oversampling (estimate); never below the sample peak."""
    n, half, best = audio.frames, len(_KERNELS[0]) // 2, max(map(max, block_peaks))
    limits = [0.0 if full else max(p) * 10 ** (-TP_CANDIDATE_DB / 20.0) for p in block_peaks]
    for k in range(len(block_peaks[0])):
        wanted = [c for c, p in enumerate(block_peaks) if max(p) > 0 and max(p[k:k + 2]) >= limits[c]]
        if not wanted:
            continue
        a, b = k * block, min((k + 1) * block, n - 1)
        chans = audio.read(a - half + 1, b + half)
        pad = max(0, half - 1 - a)
        for c in wanted:
            x, thr = array("d", bytes(8 * pad)) + chans[c], limits[c]
            x.extend([0.0] * (b - a + 2 * half - len(x)))
            for i in range(half - 1, half - 1 + b - a):
                if abs(x[i]) < thr and abs(x[i + 1]) < thr:
                    continue
                seg = x[i - half + 1:i + half + 1]
                for ker in _KERNELS:
                    v = abs(sum(map(mul, seg, ker)))
                    if v > best:
                        best = v
    return best


def clipped_runs(x: array, length: int) -> tuple[int, int]:
    """(new runs in this block, length of the run still open at its end)."""
    runs = 0
    for v in x:
        if abs(v) >= CLIP_LEVEL:
            length += 1
            if length == CLIP_RUN:
                runs += 1
        else:
            length = 0
    return runs, length


def scan(audio: Wav, low_end: bool) -> dict:
    """One pass in 0.1 s blocks. Kept per block: its loudness energy and its peak, nothing else."""
    rate, n, nch = audio.rate, audio.frames, audio.nch
    step = max(1, round(0.1 * rate))
    amp, weights = 10 ** (SILENCE_DBFS / 20), channel_weights(nch)
    kco, lco = k_coeffs(rate), _lowpass_coeffs(rate, LOW_END_HZ)
    kst, lst = [[0.0] * 6 for _ in range(nch)], [[0.0] * 6 for _ in range(nch)]
    steps, peaks = [], [[] for _ in range(nch)]
    total, squares, open_run = [0.0] * nch, [0.0] * nch, [0] * nch
    runs, low, first, last, dual = 0, 0.0, n, -1, nch == 2
    for a in range(0, n, step):
        chans = audio.read(a, a + step)
        energy = 0.0
        for c, x in enumerate(chans):
            peak = max(max(x), -min(x))
            peaks[c].append(peak)
            total[c] += sum(x)
            squares[c] += sum(map(mul, x, x))
            if peak >= CLIP_LEVEL:
                new, open_run[c] = clipped_runs(x, open_run[c])
                runs += new
            else:
                open_run[c] = 0
            if peak > amp:
                if a < first:
                    first = min(first, a + next(i for i, v in enumerate(x) if abs(v) > amp))
                last = max(last, a + next(i for i in range(len(x) - 1, -1, -1) if abs(x[i]) > amp))
            energy += weights[c] * kweighted_energy(x, kco, kst[c])
            if low_end:
                low += low_energy(x, lco, lst[c])
        if len(chans[0]) == step:
            steps.append(energy)
        dual = dual and max(map(abs, map(operator_sub, *chans))) < 1e-4
    return {"step": step, "steps": steps, "peaks": peaks, "mean_sq": sum(squares) / n / nch,
            "dc": max(abs(s / n) for s in total), "runs": runs, "dual": dual,
            "low": (None if sum(squares) <= 0 else -math.inf if low <= 0 else 10 * math.log10(low / sum(squares))),
            "lead": n if last < 0 else first, "trail": n if last < 0 else n - 1 - last}


def rms(x: array) -> float:
    return math.sqrt(sum(map(mul, x, x)) / len(x)) if x else 0.0


def seam(audio: Wav, begin: int, end: int) -> dict:
    """Step across the loop point (end-1 -> begin) against the largest step either side of it."""
    w = max(2, round(SEAM_WINDOW_MS / 1000 * audio.rate))
    lw = max(1, round(LEVEL_WINDOW_MS / 1000 * audio.rate))
    step = local = jump = 0.0
    near = zip(audio.read(max(begin, end - 1 - w), end), audio.read(begin, min(end, begin + w + 1)))
    for before, after in near:
        step = max(step, abs(after[0] - before[-1]))
        for x in (before, after):
            local = max(local, max(abs(q - p) for p, q in zip(x, x[1:])))
    for before, after in zip(audio.read(end - lw, end), audio.read(begin, begin + lw)):
        tail, head = rms(before), rms(after)
        if tail > 10 ** (SILENCE_DBFS / 20) and head > 10 ** (SILENCE_DBFS / 20):
            jump = max(jump, abs(db(tail) - db(head)))
    return {"step": step, "local": local, "level_jump_db": jump}


# ---------------------------------------------------------------------------- one file

def check(checks: list, cid: str, status: str, value: str, note: str = "") -> None:
    checks.append({"id": cid, "status": status, "value": value, "note": note})


def measure_one(path: Path, args) -> dict:
    rec = {"file": str(path), "checks": []}
    checks = rec["checks"]
    ext = path.suffix.lower()
    if ext in BEGIN_ONLY_EXT and args.loop_end is not None:
        check(checks, "begin-only-loop-end", "FAIL", f"--loop-end {args.loop_end}",
              "Godot imports Ogg Vorbis and MP3 with a loop offset only, no loop end: cut the file "
              "so it ends exactly at the loop end")
    if not path.is_file():
        rec["status"] = "ERROR"
        rec["error"] = "file not found"
        return rec
    early = list(checks)
    try:
        with contextlib.nullcontext() if ext in WAV_EXT else tempfile.TemporaryDirectory(prefix="audio_post_") as tmpdir:
            audio, reason = load(path, tmpdir)
            if audio is not None:
                with audio:
                    return measure_audio(rec, audio, args)
    except (AudioError, OSError) as exc:   # one bad file, or no temporary folder, never ends the batch
        why = str(exc) if isinstance(exc, AudioError) else f"could not be opened ({exc.strerror or type(exc).__name__})"
        return {"file": rec["file"], "checks": early, "status": "ERROR", "error": why}
    check(checks, "decode", "NOT-RUN", ext or "(no extension)", reason)
    rec["status"] = "NOT-RUN"
    return rec


def measure_audio(rec: dict, audio: Wav, args) -> dict:
    checks, rate, frames = rec["checks"], audio.rate, audio.frames
    rec.update({"rate": rate, "channels": audio.nch, "frames": frames, "seconds": frames / rate,
                "sample_format": audio.sample_format, "chunks": audio.chunks})
    if frames == 0:
        check(checks, "empty", "FAIL", "0 frames", "the data chunk holds no audio")
        rec["status"] = "measured"
        return rec

    mix_extras = getattr(args, "mix_extras", False)
    s = scan(audio, mix_extras)
    peak = max(map(max, s["peaks"]))
    tp = true_peak(audio, s["step"], s["peaks"], args.full_tp)
    mean_sq, lead, trail = s["mean_sq"], s["lead"], s["trail"]
    mom, short = block_loudness(s["steps"], s["step"], 4), block_loudness(s["steps"], s["step"], 30)
    amp = 10 ** (SILENCE_DBFS / 20)
    rec.update({
        "sample_peak_dbfs": db(peak), "true_peak_dbtp": db(tp), "rms_dbfs": 10 * math.log10(mean_sq) if mean_sq > 0 else -math.inf,
        "integrated_lufs": integrated(mom), "momentary_max_lufs": max(map(lufs, mom)) if mom else None,
        "short_term_max_lufs": max(map(lufs, short)) if short else None,
        "lead_ms": 1000 * lead / rate, "trail_ms": 1000 * trail / rate,
        "dc_offset": s["dc"],
        "clipped_runs": s["runs"],
        "smpl_loops": audio.smpl_loops,
    })

    if lead >= frames:
        check(checks, "silent", "FAIL", f"below {SILENCE_DBFS:.0f} dBFS throughout", "the file is silent")
    tp_db = rec["true_peak_dbtp"]
    check(checks, "true-peak", "PASS" if tp_db <= TRUE_PEAK_MAX else "FAIL", fmt_db(tp_db, "dBTP"),
          f"ceiling {TRUE_PEAK_MAX:.1f} dBTP (estimate; 4x oversampled)")
    check(checks, "clipping", "FAIL" if rec["clipped_runs"] else "PASS", f"{rec['clipped_runs']} runs",
          f"{CLIP_RUN}+ consecutive samples at full scale")
    check(checks, "dc-offset", "WARN" if rec["dc_offset"] > DC_WARN else "PASS", f"{rec['dc_offset']:.4f}")
    check(checks, "sample-rate", "WARN" if rate > MAX_USEFUL_RATE else "PASS", f"{rate} Hz",
          "no audible benefit above 48 kHz in a game" if rate > MAX_USEFUL_RATE else "")
    if rec["integrated_lufs"] is None:
        check(checks, "integrated", "NOT-RUN", f"{frames / rate:.3f} s",
              "shorter than one 400 ms block: integrated loudness is undefined; peak and RMS stand in")

    mono_expected, max_lead = CATEGORIES[args.category]
    if audio.nch == 2:
        if s["dual"]:
            check(checks, "dual-mono", "WARN", "L == R", "identical channels: import with Force Mono (half the size)")
        elif mono_expected:
            check(checks, "channels", "WARN", "stereo", f"{args.category} is usually mono; keep stereo only if the brief asks")
    if max_lead is not None:
        check(checks, "leading-silence", "WARN" if rec["lead_ms"] > max_lead else "PASS",
              f"{rec['lead_ms']:.1f} ms", f"over {max_lead:.0f} ms delays the sound after its trigger")

    begin, end = args.loop_begin, args.loop_end
    source = "arguments" if begin is not None or end is not None else "whole file"
    if source == "whole file" and audio.smpl_loops:
        begin, end, source = audio.smpl_loops[0]["begin"], audio.smpl_loops[0]["end"], "smpl chunk"
    if args.loop or begin is not None or end is not None:
        begin = 0 if begin is None else begin
        end = frames if end is None or end > frames else end
        rec["loop"] = {"begin": begin, "end": end, "source": source}
        if not 0 <= begin < end - 1:
            check(checks, "loop-seam", "FAIL", f"begin {begin}, end {end}", "loop points out of range")
        else:
            join = seam(audio, begin, end)
            click = join["step"] > 2 * join["local"] and join["step"] > amp
            check(checks, "loop-seam", "FAIL" if click else "PASS",
                  f"step {fmt_db(db(join['step']), 'dBFS')} vs local {fmt_db(db(join['local']), 'dBFS')}",
                  "a jump larger than twice any nearby step is an audible click" if click else "")
            check(checks, "loop-level", "WARN" if join["level_jump_db"] > LEVEL_JUMP_DB else "PASS",
                  f"{join['level_jump_db']:.1f} dB", f"level change across the seam over {LEVEL_JUMP_DB:.0f} dB")
            quiet = silent_run(audio, begin, end, back=False) + silent_run(audio, begin, end, back=True)
            gap = 1000 * min(quiet, end - begin) / rate
            check(checks, "loop-gap", "WARN" if gap > LOOP_GAP_MS else "PASS", f"{gap:.1f} ms",
                  f"silence over {LOOP_GAP_MS:.0f} ms at the seam is a gap")

    if mix_extras:
        lra = loudness_range(short)
        rec["loudness_range_lu"] = lra
        if lra is None:
            check(checks, "loudness-range", "NOT-RUN", f"{frames / rate:.3f} s",
                  "needs at least one 3 s short-term block above the gates")
        else:
            check(checks, "loudness-range", "INFO", f"{lra:.1f} LU",
                  "EBU Tech 3342 LRA; read it against the game's dynamics, no pass line")
        share = s["low"]
        rec["low_end_share_db"] = share
        check(checks, "low-end-share", "INFO", fmt_db(share, "dB"),
              f"energy below {LOW_END_HZ:.0f} Hz; a small speaker reproduces little of it (listen line L9)")

    if args.target_lufs is not None:
        value, note = rec["integrated_lufs"], f"target {args.target_lufs:.1f} +/- {args.tolerance:.1f}"
        if value is None:
            check(checks, "target", "NOT-RUN", f"{frames / rate:.3f} s", f"{note}; integrated loudness needs 400 ms")
        else:
            ok = value != -math.inf and abs(value - args.target_lufs) <= args.tolerance
            check(checks, "target", "PASS" if ok else "FAIL", f"{fmt_db(value, '')} (integrated)", note)
    rec["status"] = "measured"
    return rec





def category_spread(records: list[dict], spread: float) -> dict | None:
    measured = [r for r in records if r.get("status") == "measured" and r.get("frames")]
    if len(measured) < 3:
        return None
    all_long = all(r.get("integrated_lufs") is not None for r in measured)
    field, metric, unit = ("integrated_lufs", "integrated", "LU") if all_long else ("rms_dbfs", "RMS", "dB")
    keys = [(r, r[field] if r[field] != -math.inf else None) for r in measured]   # one metric for the whole batch
    vals = [k for _, k in keys if k is not None]
    if len(vals) < 3:
        return None
    med = statistics.median(vals)
    for r, k in keys:
        if k is None:
            continue
        off = k - med
        check(r["checks"], "category-spread", "WARN" if abs(off) > spread else "PASS",
              f"{off:+.1f} {unit} from the batch median ({metric})",
              f"same-category files should sit within {spread:.0f} {unit} of each other; the mix sets balance")
    return {"metric": metric, "median": med, "files": len(vals)}


# ---------------------------------------------------------------------------- output

def render(report: dict) -> str:
    out = [f"audio_post {VERSION} - {report['mode']}" + (f" (category {report['category']})" if report.get("category") else "")]
    for r in report["files"]:
        if r.get("status") == "ERROR":
            out.append(f"FILE {r['file']}  ERROR  {r['error']}")
            continue
        if "rate" in r:
            out.append(f"FILE {r['file']}  {r['sample_format']} {r['rate']} Hz {r['channels']} ch {r['seconds']:.3f} s")
            if r.get("frames"):
                out.append(f"  peak {fmt_db(r['sample_peak_dbfs'], 'dBFS')} | true peak {fmt_db(r['true_peak_dbtp'], 'dBTP')}"
                           f" | rms {fmt_db(r['rms_dbfs'], 'dBFS')} | integrated {fmt_db(r['integrated_lufs'], 'LUFS')}"
                           f" | momentary max {fmt_db(r['momentary_max_lufs'], 'LUFS')}")
                out.append(f"  lead {r['lead_ms']:.1f} ms | trail {r['trail_ms']:.1f} ms | dc {r['dc_offset']:.4f}"
                           f" | chunks {', '.join(r['chunks'])} (contents not printed)")
            if r.get("loop"):
                lp = r["loop"]
                out.append(f"  loop {lp['begin']}..{lp['end']} samples ({lp['source']})")
        else:
            out.append(f"FILE {r['file']}")
        for c in r["checks"]:
            out.append(f"  {c['status']:<7} {c['id']:<20} {c['value']}" + (f"  - {c['note']}" if c["note"] else ""))
    if report.get("spread"):
        sp = report["spread"]
        out.append(f"BATCH {sp['files']} files, {sp['metric']} median {sp['median']:.1f}")
    s = report["summary"]
    out.append(f"SUMMARY files {s['files']} | FAIL {s['FAIL']} | WARN {s['WARN']} | NOT-RUN {s['NOT-RUN']} | ERROR {s['ERROR']}")
    out.append("Numbers only: whether it sounds right is the user's call after a listen.")
    return "\n".join(out)


def summarise(records: list[dict]) -> dict:
    s = {"files": len(records), "FAIL": 0, "WARN": 0, "NOT-RUN": 0, "ERROR": 0}
    for r in records:
        if r.get("status") == "ERROR":
            s["ERROR"] += 1
        for c in r["checks"]:
            if c["status"] in s:
                s[c["status"]] += 1
    return s


def _jsonable(obj):
    if isinstance(obj, float) and math.isinf(obj):
        return "-inf" if obj < 0 else "inf"
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_jsonable(v) for v in obj]
    return obj


def run(argv: list[str] | None = None) -> tuple[int, dict]:
    ap = argparse.ArgumentParser(
        prog="audio_post.py", description="Measure audio files by numbers. Read-only.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="examples:\n"
               "  audio_post.py measure step_01.wav step_02.wav step_03.wav --category sfx\n"
               "  audio_post.py measure theme.ogg --category music --loop\n"
               "  audio_post.py mix capture.wav --platform portable\n\n"
               "exit codes: 0 no FAIL, 1 at least one FAIL, 2 a usage error or an unreadable file")
    sub = ap.add_subparsers(dest="mode", required=True)
    m = sub.add_parser("measure", help="per-file checks; a batch of 3+ also gets the category spread check")
    m.add_argument("files", nargs="+")
    m.add_argument("--category", choices=sorted(CATEGORIES), default="any")
    m.add_argument("--loop", action="store_true", help="check the whole file as a loop")
    m.add_argument("--loop-begin", type=int, help="loop begin, in samples")
    m.add_argument("--loop-end", type=int, help="loop end (exclusive), in samples")
    m.add_argument("--target-lufs", type=float)
    m.add_argument("--tolerance", type=float, default=2.0)
    m.add_argument("--spread", type=float, default=SPREAD_LU)
    m.add_argument("--full-tp", action="store_true")
    m.add_argument("--json", action="store_true")
    x = sub.add_parser("mix", help="a whole-mix capture against a platform target")
    x.add_argument("file")
    x.add_argument("--platform", choices=sorted(PLATFORM_TARGETS), default="console")
    x.add_argument("--full-tp", action="store_true")
    x.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.mode == "measure":
        files = [g for f in args.files for g in ([f] if Path(f).exists() else sorted(glob.glob(f)) or [f])]
        records = [measure_one(Path(f), args) for f in files]   # PowerShell and cmd pass *.wav on unexpanded
        report = {"mode": "measure", "category": args.category, "files": records,
                  "spread": category_spread(records, args.spread)}
    else:
        ns = argparse.Namespace(category="any", loop=False, loop_begin=None, loop_end=None,
                                target_lufs=PLATFORM_TARGETS[args.platform], tolerance=MIX_TOLERANCE,
                                full_tp=args.full_tp, mix_extras=True)
        rec = measure_one(Path(args.file), ns)
        if rec.get("seconds") is not None and rec["seconds"] < MIX_MIN_MINUTES * 60:
            check(rec["checks"], "capture-length", "WARN", f"{rec['seconds'] / 60:.1f} min",
                  f"a mix capture should cover at least {MIX_MIN_MINUTES:.0f} minutes of representative play")
        for c in rec["checks"]:
            if c["id"] == "target":
                c["id"] = f"mix-{args.platform}"
        records = [rec]
        report = {"mode": f"mix ({args.platform}, target {PLATFORM_TARGETS[args.platform]:.0f} LUFS)",
                  "files": records}
    report["summary"] = summarise(records)
    s = report["summary"]
    code = 2 if s["ERROR"] else (1 if s["FAIL"] else 0)
    return code, report


def main(argv: list[str] | None = None) -> int:
    try:
        code, report = run(argv)
    except SystemExit as exc:          # argparse usage errors
        return 2 if exc.code not in (0, None) else 0
    except Exception as exc:           # never echo content: type only
        print(f"audio_post: internal error ({type(exc).__name__})", file=sys.stderr)
        return 2
    as_json = "--json" in (argv if argv is not None else sys.argv[1:])
    print(json.dumps(_jsonable(report), indent=2) if as_json else render(report))
    return code


if __name__ == "__main__":
    sys.exit(main())
