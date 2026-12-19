// Minimal use of the class you write. Build in two steps:
//   clang++ -std=c++17 -Wall -Wextra -O2 -c example.cpp -o example.o
//   clang++ example.o -o example
#include <cstdio>
#include <vector>
#include "stereo_mod_delay.h"

int main() {
    StereoModDelay delay;
    delay.setDelayMs(10.0f, 20.0f);
    delay.prepare(48000.0);
    std::vector<float> left(2048, 0.0f), right(2048, 0.0f);
    left[0] = right[0] = 1.0f;
    delay.process(left.data(), right.data(), left.data(), right.data(), 2048);
    std::printf("left[480] = %g, right[960] = %g (both should be 1)\n", left[480], right[960]);
}
