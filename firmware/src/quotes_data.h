#pragma once
#include <stddef.h>
// Cited Stoic passages from rastermanden/omastoic (MIT License).
// The full corpus lives in SPIFFS /quotes.tsv. The compiled table below is the
// exact cited fallback used when the filesystem image has not been uploaded.

struct StoicQuote {
  const char* id;
  const char* author;
  const char* dates;
  const char* text;
  const char* citation;
};

static constexpr StoicQuote BUNDLED_QUOTES[] = {
#include "quotes_fallback.inc"
};
static constexpr size_t BUNDLED_QUOTE_COUNT = sizeof(BUNDLED_QUOTES) / sizeof(BUNDLED_QUOTES[0]);
