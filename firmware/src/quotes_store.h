#pragma once
#include <stddef.h>
#include "quotes_data.h"

class QuotesStore {
public:
  static constexpr size_t MAX_CORPUS = 96;
  static constexpr size_t MAX_CUSTOM = 12;
  static constexpr size_t MAX_TOTAL = MAX_CORPUS + MAX_CUSTOM;

  bool begin();
  size_t count() const { return totalCount_; }
  bool get(size_t index, StoicQuote& out) const;
  bool addCustom(const char* author, const char* dates, const char* text, const char* citation);
  bool clearCustom();
  size_t customCount() const { return customCount_; }
  bool usingSpiffsCorpus() const { return usingSpiffs_; }

private:
  struct Record {
    char id[12];
    char author[40];
    char dates[28];
    char citation[64];
    char text[240];
  };

  bool loadCorpus();
  bool loadCustom();
  bool persistCustom() const;
  static bool parseDeviceLine(char* line, Record& rec);
  static void copyField(char* dst, size_t dstSize, const char* src);

  Record corpus_[MAX_CORPUS];
  Record custom_[MAX_CUSTOM];
  size_t corpusCount_ = 0;
  size_t customCount_ = 0;
  size_t totalCount_ = 0;
  bool usingSpiffs_ = false;
};
