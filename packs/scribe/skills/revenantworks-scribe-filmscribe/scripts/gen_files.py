import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
tl = json.load(open(os.path.join(HERE, 'timeline.json')))

def ts(t, sep=','):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}'

srt, n = [], 0
for s in tl['scenes']:
    for c in s['caps']:
        n += 1
        srt.append(f"{n}\n{ts(c['t0'])} --> {ts(c['t1'])}\n{c['txt']}\n")
open(os.path.join(OUT, 'America in Maps Part 1.srt'), 'w', encoding='utf-8').write('\n'.join(srt))

lines = ['America in Maps, Part One: Discovery', 'Narration script. One clip per scene. Name each clip sNN.wav to match.', '']
for i, s in enumerate(tl['scenes']):
    lines += [f"=== s{i+1:02d} | starts {ts(s['t0'] + 1, '.')[3:-4]} | scene length {s['dur']:.1f} s | {s['title']}", s['narr'], '']
open(os.path.join(OUT, 'America in Maps Part 1 narration.txt'), 'w', encoding='utf-8').write('\n'.join(lines))

starts = ', '.join(f"{(s['t0'] + 1):.2f}" for s in tl['scenes'])
ps = r'''# Lays the voice clips over the rendered video and writes a voiced copy.
# Folder layout (create it once):
#   C:\Users\<you>\Videos\AmericaInMaps\America in Maps Part 1.mp4
#   C:\Users\<you>\Videos\AmericaInMaps\voice\s01.wav ... s17.wav   (any you have; missing clips are skipped)
# Needs ffmpeg on PATH (winget install Gyan.FFmpeg).
$Dir   = Join-Path $env:USERPROFILE 'Videos\AmericaInMaps'
$Video = Join-Path $Dir 'America in Maps Part 1.mp4'
$Voice = Join-Path $Dir 'voice'
$Out   = Join-Path $Dir 'America in Maps Part 1 voiced.mp4'
$Starts = @(__STARTS__)

if (-not (Test-Path $Video)) { throw "Video not found: $Video" }
$inputs = @('-i', $Video); $parts = @(); $labels = ''; $k = 0
for ($i = 0; $i -lt $Starts.Count; $i++) {
  $clip = Join-Path $Voice ('s{0:D2}.wav' -f ($i + 1))
  if (-not (Test-Path $clip)) { Write-Host "skip  $clip"; continue }
  $k++; $inputs += @('-i', $clip)
  $ms = [int]([double]$Starts[$i] * 1000)
  $parts += "[$($k):a]aresample=48000,adelay=$($ms):all=1[a$k]"; $labels += "[a$k]"
}
if ($k -eq 0) { throw "No clips found in $Voice" }
$filter = ($parts -join ';') + ";$($labels)amix=inputs=$($k):normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
& ffmpeg -y @inputs -filter_complex $filter -map 0:v -map '[aout]' -c:v copy -c:a aac -b:a 192k -shortest:0 $Out
if ($LASTEXITCODE -eq 0) { Write-Host "Wrote $Out" } else { throw "ffmpeg failed ($LASTEXITCODE)" }
'''.replace('__STARTS__', starts).replace(' -shortest:0', '')
open(os.path.join(OUT, 'assemble-voice.ps1'), 'w', encoding='utf-8').write(ps)
print('ok', n, 'captions')
