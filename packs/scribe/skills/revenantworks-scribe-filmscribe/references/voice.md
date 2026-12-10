# Voice

- Engine: kokoro-onnx (Apache 2.0), model files from its GitHub release `model-files-v1.0`. It runs offline on CPU.
- Voice: `af_heart` is the most natural voice. If the owner wants a male narrator, `bm_george` or `am_michael` work, but they sound flatter.
- Per sentence: phonemize with `k.tokenizer.phonemize(text, 'en-us')`, swap each name's automatic phonemes for the IPA in `NAMES`, then call `k.create(phonemes, is_phonemes=True)`.
- A swap can miss when English linking changes the final vowel (for example "Calusa ruled" becomes `kælˈuːsɚ`). The script also tries the form ending in `ɚ`. Read the "name not swapped" lines: a miss that the full-name swap already covered is harmless.
- Check pronunciations by printing the phonemes and reading the IPA. The owner's ear is the final check: ask them to flag timestamps.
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

## Science names and numbers (Origins, 2026-12-10)

| Name | Automatic | IPA swap |
|---|---|---|
| Georges Lemaître | dʒˈɔːɹdʒᵻz lˈɛmeɪɾɚ | ʒˈɔːɹʒ ləmˈɛtɹə |
| Lemaître (alone) | lˈɛmeɪɾɚ | ləmˈɛtɹə |
| Guth | ɡˈʌθ | ɡˈuːθ |

- Powers of ten as words: "ten to the minus forty-three". Decimals as digits read out: "two point seven two five". "×" as "times".
- Swap text before phonemizing (numbers), phonemes after (names).
