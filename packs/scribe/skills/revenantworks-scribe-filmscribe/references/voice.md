# Voice

- Engine: kokoro-onnx (Apache 2.0), model files from its GitHub release `model-files-v1.0`. It runs offline on CPU.
- Voice: `af_heart` is the most natural voice. If the owner wants a male narrator, `bm_george` or `am_michael` work, but they sound flatter.
- Smooth and silky: blend `af_heart` 70/30 with `af_bella` (`k.get_voice_style(a)*.7+k.get_voice_style(b)*.3`, passed as `voice`), speed 0.92, a 12 ms fade at each end of a sentence, and gaps that follow the sentence: 0.3 s after one under five words, 0.4 s after most, 0.55 s after a question. A flat 0.45 s gap after every sentence reads as a list. Finish with `highpass=f=70,deesser=i=0.35,acompressor=threshold=0.18:ratio=2:attack=15:release=180,loudnorm=I=-16:TP=-1.5`. `assets/three/tts_scenes.py` does all of this.
- Pauses inside a sentence: Kokoro holds a comma 0.3 to 0.55 s, as long as the gap between sentences, so a list or an aside sounds halting ("White Sands, ... New Mexico"). `tighten()` in both voice scripts cuts each pause of 0.2 s or more to 0.15 s plus 30% of the rest (0.44 s becomes 0.24 s) from its middle, with a 5 ms crossfade. Drop commas the sense does not need too: "in the mud at White Sands in New Mexico" reads in one breath where "pressed into mud at White Sands, New Mexico," stops twice.
- Script that flows: each scene's first sentence picks up the last scene's thought ("And then...", "So where...", "That heat..."), contractions where a person would use them, and full sentences in place of runs of fragments. Read the whole script aloud in order before you record; a line that only makes sense on its own screen is a seam.
- Per sentence: phonemize with `k.tokenizer.phonemize(text, 'en-us')`, swap each name's automatic phonemes for the IPA in `NAMES`, then call `k.create(phonemes, is_phonemes=True)`.
- A swap can miss when English linking changes the final vowel (for example "Calusa ruled" becomes `kælˈuːsɚ`). The script also tries the form ending in `ɚ`. Read the "name not swapped" lines: a miss that the full-name swap already covered is harmless.
- Check pronunciations by printing the phonemes and reading the IPA. The owner's ear is the final check: ask them to flag timestamps.
- Print every unit's phonemes before the first render and read the whole list, not only the names table. Common words go wrong too: "canyon" as three syllables (`kˈænɪən`), "Santa Fe" with "fee" (`fˈiː`), "Soto" with a flap (`sˈoʊɾoʊ`), "Verrazzano" with a `ts`. Swap those in `NAMES` like any name. Say a two-word place as one word, stressed at its end (`sæntəfˈeɪ`): two stressed words sound like two names.
- Read each unit as a sentence of its own, because the voice says it as one. A colon splits a unit (0.28 s gap, a new breath), so "called Matanzas: slaughters" and "and lucky: an unknown continent" come out as two broken sentences. Write the gloss into one sentence ("Matanzas, the Spanish word for slaughters") and keep each colon for a list that is meant to land on its own.
- Rewrite a line that only reads well on paper: "holds wood cut in the year 1021" became "tree rings show that wood was cut there in the year 1021". A pause the sense needs ("home, long before the pyramids") is a comma the voice should take.
- Never use hyphenated respellings ("Hoe-dee-no-show-nee"). They sound robotic. Write IPA with one primary stress per word.
- Numbers: years become words ("fifteen forty two", "sixteen oh nine", "one thousand"), dates become ordinals ("October twelfth"). No hyphens.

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

## Science names and numbers (Origins, 2026-12-10)

| Name | Automatic | IPA swap |
|---|---|---|
| Georges Lemaître | dʒˈɔːɹdʒᵻz lˈɛmeɪɾɚ | ʒˈɔːɹʒ ləmˈɛtɹə |
| Lemaître (alone) | lˈɛmeɪɾɚ | ləmˈɛtɹə |
| Guth | ɡˈʌθ | ɡˈuːθ |

- Powers of ten as words: "ten to the minus forty-three". Decimals as digits read out: "two point seven two five". "×" as "times".
- Swap text before phonemizing (numbers), phonemes after (names).
