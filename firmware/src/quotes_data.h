#pragma once
// Cited Stoic passages adapted from rastermanden/omastoic (MIT License, Copyright 2026 Martin Jensen)
// Full 79-quote corpus + 6 braille/4-gray portraits live in SPIFFS (/quotes.tsv, /art/*.bin).

struct StoicQuote {
  const char* id;
  const char* author;
  const char* dates;
  const char* text;
  const char* citation;
};

static constexpr StoicQuote BUNDLED_QUOTES[] = {
  {
    "q01",
    "MARCUS AURELIUS",
    "AD 121 - 180",
    "If you seek tranquillity, do less. Or more accurately, do what is essential - which brings a double satisfaction: to do less, better.",
    "Meditations, Book IV, 24"
  },
  {
    "q02",
    "SENECA",
    "c. 4 BC - AD 65",
    "We suffer more often in imagination than in reality.",
    "Epistulae Morales ad Lucilium, Letter XIII, 4"
  },
  {
    "q03",
    "EPICTETUS",
    "c. AD 50 - 135",
    "Some things are within our power, while others are not. Within our power are opinion, motivation, desire, aversion.",
    "Enchiridion, I, 1"
  },
  {
    "q04",
    "ZENO OF CITIUM",
    "334 - 262 BC",
    "Well-being is realized by small steps, but is truly no small thing.",
    "Diogenes Laertius, Lives VII, 26"
  }
};
static constexpr size_t BUNDLED_QUOTE_COUNT = sizeof(BUNDLED_QUOTES) / sizeof(BUNDLED_QUOTES[0]);
