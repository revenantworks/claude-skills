# Voice

**Read this page when** you make the narration or a name is said wrong.

Contents: The voice · Names · Pauses and flow · Numbers · The user's own recording · Starter IPA table · Science names and numbers

## The voice

- Engine: kokoro-onnx (Apache 2.0). It runs offline on the processor. Model files: its GitHub release `model-files-v1.0`.
- Default: `af_heart` blended 70/30 with `af_bella`, speed 0.92. The male voices `bm_george` and `am_michael` work and sound flatter
  (`python tts.py bm_george`).
- `tts.py` (map films) and `tts_scenes.py` (3D films) speak sentence by sentence, with 12 ms fades and a gap that follows the sentence: 0.3 s after
  one under five words, 0.4 s after most, 0.55 s after a question. The same gap everywhere sounds like a list being read out.

## Names

- Write a name in phonemes (IPA) with one main stress per word, never as "Hoe-dee-no-show-nee". Respellings sound like a robot.
- Add names to `NAMES` in `tts.py`, or as phoneme swaps in `PH` in `tts_scenes.py`.
- Before the first render, read how every sentence was said: `voice/phonemes.txt` (map films) or `phonemes.txt` (3D films). Common words go wrong too:
  "canyon" came out with three syllables. Swap those like any name.
- Say a two-word place as one word, stressed at its end (`sæntəfˈeɪ`). Two stressed words sound like two names.
- Read the "name not swapped" lines. A miss that the full name already covered is harmless.
- The user's ear decides. Ask for the times where a name sounds wrong.

## Pauses and flow

- The voice holds a comma almost as long as a full stop. `tighten()` in both scripts shortens such pauses (0.44 s becomes 0.24 s). Drop commas the
  sense does not need as well.
- The voice says each unit as a sentence of its own, and a colon ends a unit. Write "Matanzas, the Spanish word for slaughters", not "called
  Matanzas: slaughters".
- Each scene's first sentence picks up the last scene's thought. Use contractions where a person would, and full sentences in place of fragments.
- Read the whole script aloud, in order, before you record. Rewrite a line that only reads well on paper.

## Numbers

- `tts.py` turns years and dates into words: "fifteen forty two", "sixteen oh nine", "October twelfth".
- In a 3D film add each special number to `TXT` in `tts_scenes.py`: powers of ten as words ("ten to the minus forty-three"), decimals digit by digit
  ("two point seven two five"), "×" as "times".

## The user's own recording

For a map film, make the film with the local voice first, so every scene has its length. Then:

1. Give the user `out/<title> narration.txt` (`python gen_files.py "<title>"`). It has one block per scene.
2. The user records one clip per scene, no longer than the scene minus one second.
3. Turn each clip into the file it replaces: `ffmpeg -y -i take1.wav -ar 24000 -ac 1 voice/s01.wav`.
4. The captions still have the times of the first voice. Play the clips against them and correct the sentence times in `voice/voice.json` where they
   are off.
5. Go on from the timing step of the pipeline. It mixes the score with the new clips.

## Starter IPA table (American English)

| Name | IPA |
|---|---|
| Leif Erikson | lˈiːf ˈɛɹɪksən |
| Cabot | kˈæbət |
| Haudenosaunee | hoʊdənoʊʃˈoʊni |
| Tsenacommacah | sɛnəkˈɑːməkə |
| Guanahani | ɡwɑːnəhˈɑːni |
| Ponce de León | pɔːnseɪ də leɪˈoʊn |
| Cabeza de Vaca | kəbˈeɪsə də vˈɑːkə |
| Narváez | nɑːɹvˈɑːɛs |
| Cofitachequi | koʊfiːtətʃˈɛki |
| Mabila | məbˈiːlə |
| Cíbola | sˈiːbələ |
| Hawikuh | hˈɑːwɪkuː |
| Tiguex | tˈiːɡwɛʃ |
| Quivira | kiːvˈɪɹə |
| Cabrillo | kəbɹˈiːoʊ |
| Menéndez de Avilés | mənˈɛndɛz də ɑːviːlˈeɪs |
| Ribault | ɹiːbˈoʊ |
| Oñate | oʊnjˈɑːteɪ |
| Ohkay Owingeh | ˈoʊkeɪ oʊwˈɪŋɡeɪ |
| Croatoan | kɹoʊətˈoʊən |
| Powhatan | paʊəhˈætən |
| Hernando de Soto | ɛɹnˈɑːndoʊ də sˈoʊtoʊ |
| Verrazzano | vɛɹəzˈɑːnoʊ |
| Grand Canyon | ɡɹˈænd kˈænjən |
| Santa Fe | sæntəfˈeɪ |
| Spaniards | spˈænjɚdz |

## Science names and numbers

| Name | Automatic | IPA swap |
|---|---|---|
| Georges Lemaître | dʒˈɔːɹdʒᵻz lˈɛmeɪɾɚ | ʒˈɔːɹʒ ləmˈɛtɹə |
| Lemaître (alone) | lˈɛmeɪɾɚ | ləmˈɛtɹə |
| Guth | ɡˈʌθ | ɡˈuːθ |

- Powers of ten as words: "ten to the minus forty-three". Decimals as digits read out: "two point seven two five". "×" as "times".
- Swap text before phonemizing (numbers), phonemes after (names).
