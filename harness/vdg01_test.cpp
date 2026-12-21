// VDG-01 evaluator. Reads known answers from stdin and compares every value exactly.
//   token T               first line; T is repeated on every result line
//   case CHECK FIELD      start a case; FIELD is what it compares: y, damper or overflows
//   config L G D V        configure(length, gain, damping, drive)
//   reset                 reset()
//   X Y S N               process(X) must return Y and leave damper S and overflow count N
#include "fixed_comb.h"

#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <map>
#include <memory>
#include <sstream>
#include <string>

int main() {
    std::map<std::string, std::string> first;   // check -> first mismatch, empty while it passes
    std::unique_ptr<FixedComb> comb;
    std::string line, check, field, token;
    std::cin >> token >> token; std::getline(std::cin, line);
    long caseNumber = 0, sample = 0;
    while (std::getline(std::cin, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::istringstream s(line);
        if (std::isalpha(static_cast<unsigned char>(line[0]))) {
            std::string word; s >> word;
            if (word == "case") {
                s >> check >> field; caseNumber++; sample = 0;
                comb = std::make_unique<FixedComb>(); first.emplace(check, "");
            } else if (word == "config") {
                int l, g, d, v; s >> l >> g >> d >> v;
                comb->configure(l, std::int16_t(g), std::int16_t(d), v);
            } else if (word == "reset") comb->reset();
            else { std::fprintf(stderr, "bad line: %s\n", line.c_str()); return 3; }
            if (!s && word != "reset") { std::fprintf(stderr, "bad line: %s\n", line.c_str()); return 3; }
            continue;
        }
        long x, y, damper, overflows;
        if (!(s >> x >> y >> damper >> overflows)) { std::fprintf(stderr, "bad line: %s\n", line.c_str()); return 3; }
        const long gotY = comb->process(std::int16_t(x));
        const long want = field == "y" ? y : field == "damper" ? damper : overflows;
        const long got = field == "y" ? gotY : field == "damper" ? long(comb->damper()) : long(comb->overflows());
        if (got != want && first[check].empty()) {
            char b[160];
            std::snprintf(b, sizeof b, "case %ld sample %ld %s: got %ld, expected %ld", caseNumber, sample, field.c_str(), got, want);
            first[check] = b;
        }
        sample++;
    }
    for (const auto& [name, why] : first) std::printf("%s CHECK %s %s %s\n", token.c_str(), name.c_str(), why.empty() ? "PASS" : "FAIL", why.empty() ? "exact" : why.c_str());
    std::printf("%s DONE\n", token.c_str());
}
