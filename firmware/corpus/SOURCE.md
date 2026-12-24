# Quote corpus source

These files are copied from the MIT-licensed repository
https://github.com/rastermanden/omastoic (`data/quotes.tsv`, `data/authors.tsv`, `art/*.txt`).

`firmware/tools/generate_assets.py` converts them into:

- `firmware/data/quotes.tsv` — SPIFFS image payload
- `firmware/src/quotes_fallback.inc` — compiled fallback corpus
- `firmware/src/braille_portraits.h` — compiled braille portraits

Do not invent quotes or citations. If the upstream corpus changes, recopy the source files and rerun the generator.
