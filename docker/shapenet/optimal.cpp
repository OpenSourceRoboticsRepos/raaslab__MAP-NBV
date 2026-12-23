// Exhaustive maximum joint coverage: choose n of k candidate views (bitsets) with the largest union.
// The union does not depend on which robot takes which view, so C(k, n) sets are enough.
#include <cstdint>
#include <vector>

namespace {
struct Search {
  const uint64_t* views;
  int k, words, n;
  int best;
  std::vector<int> pick, best_pick;
  std::vector<std::vector<uint64_t>> acc;

  void run(int depth, int first) {
    for (int c = first; c <= k - (n - depth); ++c) {
      const uint64_t* v = views + static_cast<int64_t>(c) * words;
      const std::vector<uint64_t>& prev = acc[depth];
      pick[depth] = c;
      if (depth == n - 1) {
        int count = 0;
        for (int w = 0; w < words; ++w) count += __builtin_popcountll(prev[w] | v[w]);
        if (count > best) {
          best = count;
          best_pick = pick;
        }
      } else {
        std::vector<uint64_t>& next = acc[depth + 1];
        for (int w = 0; w < words; ++w) next[w] = prev[w] | v[w];
        run(depth + 1, c + 1);
      }
    }
  }
};
}  // namespace

extern "C" int max_coverage(const uint64_t* views, int k, int words, int n, int* out) {
  Search s{views, k, words, n, -1, std::vector<int>(n), std::vector<int>(n), {}};
  s.acc.assign(n + 1, std::vector<uint64_t>(words, 0));
  s.run(0, 0);
  for (int i = 0; i < n; ++i) out[i] = s.best_pick[i];
  return s.best;
}
