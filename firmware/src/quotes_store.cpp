#include "quotes_store.h"

#include <Arduino.h>
#include <SPIFFS.h>
#include <stdio.h>
#include <string.h>

void QuotesStore::copyField(char* dst, size_t dstSize, const char* src) {
  if (!dstSize) return;
  if (!src) {
    dst[0] = 0;
    return;
  }
  strncpy(dst, src, dstSize - 1);
  dst[dstSize - 1] = 0;
}

bool QuotesStore::parseDeviceLine(char* line, Record& rec) {
  // id \t author \t dates \t citation \t text
  char* fields[5] = {};
  int n = 0;
  fields[n++] = line;
  for (char* p = line; *p && n < 5; ++p) {
    if (*p == '\t') {
      *p = 0;
      fields[n++] = p + 1;
    }
  }
  if (n != 5) return false;
  copyField(rec.id, sizeof(rec.id), fields[0]);
  copyField(rec.author, sizeof(rec.author), fields[1]);
  copyField(rec.dates, sizeof(rec.dates), fields[2]);
  copyField(rec.citation, sizeof(rec.citation), fields[3]);
  copyField(rec.text, sizeof(rec.text), fields[4]);
  return rec.text[0] != 0;
}

bool QuotesStore::loadCorpus() {
  corpusCount_ = 0;
  usingSpiffs_ = false;
  if (!SPIFFS.exists("/quotes.tsv")) return false;
  File f = SPIFFS.open("/quotes.tsv", "r");
  if (!f) return false;
  while (f.available() && corpusCount_ < MAX_CORPUS) {
    String raw = f.readStringUntil('\n');
    raw.trim();
    if (raw.isEmpty() || raw.startsWith("#")) continue;
    char line[384];
    copyField(line, sizeof(line), raw.c_str());
    if (parseDeviceLine(line, corpus_[corpusCount_])) corpusCount_++;
  }
  f.close();
  usingSpiffs_ = corpusCount_ > 0;
  return usingSpiffs_;
}

bool QuotesStore::loadCustom() {
  customCount_ = 0;
  if (!SPIFFS.exists("/custom.tsv")) return true;
  File f = SPIFFS.open("/custom.tsv", "r");
  if (!f) return false;
  while (f.available() && customCount_ < MAX_CUSTOM) {
    String raw = f.readStringUntil('\n');
    raw.trim();
    if (raw.isEmpty() || raw.startsWith("#")) continue;
    char line[384];
    copyField(line, sizeof(line), raw.c_str());
    if (parseDeviceLine(line, custom_[customCount_])) customCount_++;
  }
  f.close();
  return true;
}

bool QuotesStore::persistCustom() const {
  File f = SPIFFS.open("/custom.tsv", "w");
  if (!f) return false;
  f.println("# custom quotes: id author dates citation text");
  for (size_t i = 0; i < customCount_; ++i) {
    f.printf("%s\t%s\t%s\t%s\t%s\n", custom_[i].id, custom_[i].author, custom_[i].dates,
             custom_[i].citation, custom_[i].text);
  }
  f.close();
  return true;
}

bool QuotesStore::begin() {
  bool fsOk = SPIFFS.begin(true);
  if (fsOk) {
    loadCorpus();
    loadCustom();
  }
  if (!usingSpiffs_) {
    corpusCount_ = 0;
    for (size_t i = 0; i < BUNDLED_QUOTE_COUNT && corpusCount_ < MAX_CORPUS; ++i) {
      copyField(corpus_[i].id, sizeof(corpus_[i].id), BUNDLED_QUOTES[i].id);
      copyField(corpus_[i].author, sizeof(corpus_[i].author), BUNDLED_QUOTES[i].author);
      copyField(corpus_[i].dates, sizeof(corpus_[i].dates), BUNDLED_QUOTES[i].dates);
      copyField(corpus_[i].citation, sizeof(corpus_[i].citation), BUNDLED_QUOTES[i].citation);
      copyField(corpus_[i].text, sizeof(corpus_[i].text), BUNDLED_QUOTES[i].text);
      corpusCount_++;
    }
  }
  totalCount_ = corpusCount_ + customCount_;
  if (totalCount_ == 0) {
    copyField(corpus_[0].id, sizeof(corpus_[0].id), BUNDLED_QUOTES[0].id);
    copyField(corpus_[0].author, sizeof(corpus_[0].author), BUNDLED_QUOTES[0].author);
    copyField(corpus_[0].dates, sizeof(corpus_[0].dates), BUNDLED_QUOTES[0].dates);
    copyField(corpus_[0].citation, sizeof(corpus_[0].citation), BUNDLED_QUOTES[0].citation);
    copyField(corpus_[0].text, sizeof(corpus_[0].text), BUNDLED_QUOTES[0].text);
    corpusCount_ = 1;
    totalCount_ = 1;
  }
  return true;
}

bool QuotesStore::get(size_t index, StoicQuote& out) const {
  if (totalCount_ == 0) return false;
  index %= totalCount_;
  const Record& rec = (index < corpusCount_) ? corpus_[index] : custom_[index - corpusCount_];
  out.id = rec.id;
  out.author = rec.author;
  out.dates = rec.dates;
  out.text = rec.text;
  out.citation = rec.citation;
  return true;
}

bool QuotesStore::addCustom(const char* author, const char* dates, const char* text, const char* citation) {
  if (!author || !text || !author[0] || !text[0]) return false;
  if (customCount_ >= MAX_CUSTOM) return false;
  Record& rec = custom_[customCount_];
  snprintf(rec.id, sizeof(rec.id), "c%02u", (unsigned)(customCount_ + 1));
  copyField(rec.author, sizeof(rec.author), author);
  copyField(rec.dates, sizeof(rec.dates), dates ? dates : "");
  copyField(rec.text, sizeof(rec.text), text);
  copyField(rec.citation, sizeof(rec.citation), citation ? citation : "");
  customCount_++;
  totalCount_ = corpusCount_ + customCount_;
  return persistCustom();
}

bool QuotesStore::clearCustom() {
  customCount_ = 0;
  totalCount_ = corpusCount_;
  if (SPIFFS.exists("/custom.tsv")) SPIFFS.remove("/custom.tsv");
  return true;
}
