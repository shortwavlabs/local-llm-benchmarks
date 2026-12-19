// DSP-01 evaluator. Reads cases from stdin, prints one "CHECK name PASS|FAIL detail" line per check.
// Expected values come from the formulas in TASK.md, never from a reference implementation.
#include "stereo_mod_delay.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <complex>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <limits>
#include <map>
#include <random>
#include <sstream>
#include <string>
#include <vector>

#if defined(__APPLE__) && !defined(SANITIZED)
// libmalloc calls this for every allocation and release, whether made by new or by malloc.
extern "C" { extern void (*malloc_logger)(uint32_t, uintptr_t, uintptr_t, uintptr_t, uintptr_t, uint32_t); }
static std::atomic<long> gEvents{0};
static void onMalloc(uint32_t, uintptr_t, uintptr_t, uintptr_t, uintptr_t, uint32_t) { gEvents++; }
#define COUNTS_ALLOCATIONS 1
#endif

using Vec = std::vector<float>;
using Delay = StereoModDelay;
constexpr double kTwoPi = 6.28318530717958647693;

struct Params { double left = 300, right = 300, feedback = 0, rate = 0, depth = 0, mix = 1; };
static void apply(Delay& d, const Params& p) {
    d.setDelayMs(float(p.left), float(p.right)); d.setFeedback(float(p.feedback));
    d.setModulation(float(p.rate), float(p.depth)); d.setMix(float(p.mix));
}
// Every output sample of every test passes through here or through render(), wherever the test itself looks.
static long gNotFinite = 0;
static void countNotFinite(const Vec& l, const Vec& r, size_t from, size_t to) {
    for (size_t i = from; i < to; i++) gNotFinite += !std::isfinite(l[i]) + !std::isfinite(r[i]);
}
// std::max ignores a NaN, so every worst-case search uses this: an error that is not finite is the largest error.
static void keepWorst(double& worst, double error) { worst = std::isfinite(error) ? std::max(worst, std::abs(error)) : 1e9; }

static void run(Delay& d, const Vec& l, const Vec& r, Vec& ol, Vec& orr, size_t from, size_t to, int block = 512) {
    for (size_t i = from; i < to; i += size_t(block))
        d.process(&l[i], &r[i], &ol[i], &orr[i], int(std::min(size_t(block), to - i)));
    countNotFinite(ol, orr, from, to);
}

static std::map<std::string, std::pair<bool, std::string>> results;
static void check(const std::string& name, bool ok, double value, const std::string& what) {
    char b[160]; std::snprintf(b, sizeof b, "%s=%.6g", what.c_str(), value);
    auto it = results.find(name);
    if (it == results.end()) results[name] = {ok, b};
    else if (it->second.first && !ok) it->second = {false, b};
}

// Feed cos and sin, read the two outputs as one complex tone, and compare its phase with the expected delay.
// expected(n, channel) is in samples. Returns the worst delay error in samples and the worst level error in dB.
struct ToneError { double samples = 0, dB = 0; };
static ToneError tone(double fs, const Params& p0, double cyclesPerSample, size_t n, size_t settle,
                      const std::function<double(size_t, int)>& expected, size_t changeAt = 0, const Params* p1 = nullptr) {
    std::vector<Vec> out;
    for (int q = 0; q < 2; q++) {
        Vec x(n), l(n), r(n);
        for (size_t i = 0; i < n; i++) {
            const double a = kTwoPi * std::fmod(cyclesPerSample * double(i), 1.0);
            x[i] = float(q ? std::sin(a) : std::cos(a));
        }
        Delay d; apply(d, p0); d.prepare(fs);
        if (p1) { run(d, x, x, l, r, 0, changeAt); apply(d, *p1); run(d, x, x, l, r, changeAt, n); }
        else run(d, x, x, l, r, 0, n);
        out.push_back(l); out.push_back(r);
    }
    ToneError e;
    for (int c = 0; c < 2; c++) for (size_t i = settle; i < n; i++) {
        const std::complex<double> z(out[size_t(c)][i], out[size_t(c) + 2][i]);
        const double ph = kTwoPi * std::fmod(cyclesPerSample * (double(i) - expected(i, c)), 1.0);
        const double err = std::arg(z * std::polar(1.0, -ph)) / (kTwoPi * cyclesPerSample);
        keepWorst(e.samples, err);
        keepWorst(e.dB, 20 * std::log10(std::abs(z) + 1e-12));
        if (e.samples >= 1e9 || e.dB >= 1e9) return {1e9, 1e9};
    }
    return e;
}

static void staticDelay(const std::string& name, double fs, double l, double r) {
    Params p; p.left = l; p.right = r;
    const double sl = double(float(l)) * fs / 1000, sr = double(float(r)) * fs / 1000;
    const size_t settle = size_t(std::max(sl, sr)) + 16;
    for (double f : {1.0 / 48, 1.0 / 35}) {
        const ToneError e = tone(fs, p, f, settle + 4000, settle, [&](size_t, int c) { return c ? sr : sl; });
        check(name, e.samples <= 0.02, e.samples, "delay_error_samples");
    }
}

static void modulated(const std::string& name, double fs, double l, double r, double rate, double depth) {
    Params p; p.left = l; p.right = r; p.rate = rate; p.depth = depth;
    const double rt = double(float(rate)), dp = double(float(depth));
    const auto law = [&](size_t n, int c) {
        const double m = std::sin(kTwoPi * std::fmod(rt / fs * double(n) + (c ? 0.25 : 0.0), 1.0));
        return std::clamp(double(float(c ? r : l)) + dp * m, 1.0, 1010.0) * fs / 1000;
    };
    const size_t settle = size_t((std::max(l, r) + depth) * fs / 1000) + 16;
    for (double f : {1.0 / 96, 1.0 / 71}) {
        const ToneError e = tone(fs, p, f, size_t(2 * fs), settle, law);
        check(name, e.samples <= 0.25, e.samples, "delay_error_samples");
    }
}

static void smoothing(const std::string& name, double fs) {
    const double k = 1 - std::exp(-1 / (0.020 * fs));
    const auto glide = [&](double a, double b, size_t steps) { return b + (a - b) * std::pow(1 - k, double(steps)); };
    const size_t at = size_t(0.3 * fs) / 512 * 512, n = size_t(0.8 * fs);
    {   // delay, then depth
        Params a, b; a.left = 100; a.right = 80; b.left = 112; b.right = 71;
        const auto law = [&](size_t i, int c) {
            const double from = c ? 80 : 100, to = c ? 71 : 112;
            return (i < at ? from : glide(from, to, i - at + 1)) * fs / 1000;
        };
        const ToneError e = tone(fs, a, 1.0 / 96, n, size_t(0.12 * fs), law, at, &b);
        check(name, e.samples <= 0.25, e.samples, "delay_error_samples");
        Params c = a, d = a; c.rate = d.rate = 3; c.depth = 1; d.depth = 6;
        const auto depthLaw = [&](size_t i, int ch) {
            const double m = std::sin(kTwoPi * std::fmod(3 / fs * double(i) + (ch ? 0.25 : 0.0), 1.0));
            return ((ch ? 80 : 100) + (i < at ? 1.0 : glide(1, 6, i - at + 1)) * m) * fs / 1000;
        };
        const ToneError g = tone(fs, c, 1.0 / 96, n, size_t(0.12 * fs), depthLaw, at, &d);
        check(name, g.samples <= 0.25, g.samples, "depth_error_samples");
    }
    {   // mix: the line is still empty, so the output is (1 - mix) * 1
        Delay d; Params p; p.left = p.right = 1000; p.mix = 0; apply(d, p); d.prepare(fs);
        Vec x(n, 1.0f), l(n), r(n);
        run(d, x, x, l, r, 0, at); d.setMix(0.8f); run(d, x, x, l, r, at, n);
        double worst = 0;
        for (size_t i = at; i < n; i++) keepWorst(worst, l[i] - (1 - glide(0, double(0.8f), i - at + 1)));
        check(name, worst <= 0.002, worst, "mix_error");
    }
    {   // feedback: constant input 1, so one delay after the change the wet output is 1 + feedback
        Delay d; Params p; p.left = p.right = 200; apply(d, p); d.prepare(fs);
        Vec x(n, 1.0f), l(n), r(n);
        run(d, x, x, l, r, 0, at); d.setFeedback(0.5f); run(d, x, x, l, r, at, n);
        const size_t D = size_t(std::lround(0.2 * fs));
        double worst = 0;
        for (size_t i = at + D + 2; i < std::min(n, at + 2 * D - 2); i++)
            keepWorst(worst, l[i] - (1 + glide(0, 0.5, i - D - at + 1)));
        check(name, worst <= 0.002, worst, "feedback_error");
    }
}

// The rate changes at once and the phase goes on from where it was: the law after the change starts at the old phase.
static void rateChange(double before, double after) {
    const double fs = 48000, r0 = double(float(before)), r1 = double(float(after));
    const size_t at = 43008, n = 96000;
    Params a; a.left = 60; a.right = 45; a.depth = 8; a.rate = before;
    Params b = a; b.rate = after;
    const auto law = [&](size_t i, int c) {
        const double phase = i < at ? r0 / fs * double(i) : r0 / fs * double(at) + r1 / fs * double(i - at);
        return ((c ? 45.0 : 60.0) + 8.0 * std::sin(kTwoPi * std::fmod(phase + (c ? 0.25 : 0.0), 1.0))) * fs / 1000;
    };
    const ToneError e = tone(fs, a, 1.0 / 96, n, 3600, law, at, &b);
    check("modulation_rate_change", e.samples <= 0.25, e.samples, "delay_error_samples");
}

static int randomBlock(std::mt19937& g) {
    switch (g() % 5) { case 0: return 0; case 1: return 1; case 2: return 4096; default: return int(g() % 700); }
}
// With `later`, every parameter changes to it at sample 20480, whatever the block sizes are.
static void render(const Params& p, double fs, Vec& l, Vec& r, int block, bool inPlace = false, std::mt19937* sizes = nullptr, const Params* later = nullptr) {
    Delay d; apply(d, p); d.prepare(fs);
    Vec a = l, b = r, ol(l.size()), orr(r.size());
    for (size_t i = 0; i < a.size();) {
        if (later && i == 20480) { apply(d, *later); later = nullptr; }
        const size_t end = later && i < 20480 ? 20480 : a.size();
        const int n = int(std::min(size_t(sizes ? randomBlock(*sizes) : block), end - i));
        if (inPlace) d.process(&a[i], &b[i], &a[i], &b[i], n);
        else d.process(&a[i], &b[i], &ol[i], &orr[i], n);
        i += size_t(n);
    }
    l = inPlace ? a : ol; r = inPlace ? b : orr;
    countNotFinite(l, r, 0, l.size());
}
static double difference(const Vec& a, const Vec& b) {
    double w = 0;
    for (size_t i = 0; i < a.size(); i++) keepWorst(w, double(a[i]) - b[i]);
    return w;
}
static Vec noise(size_t n, unsigned seed) {
    std::mt19937 g(seed); Vec v(n);
    for (float& s : v) s = float(double(g()) / 4294967295.0 * 2 - 1);
    return v;
}

static void echoes(double ms, double fb) {
    Params p; p.left = p.right = ms; p.feedback = fb;
    const size_t D = size_t(std::lround(ms * 48));
    Vec l(D * 22, 0.0f); l[0] = 1; Vec r = l;
    render(p, 48000, l, r, 256);
    double worst = 0;
    for (int k = 1; k <= 20; k++) keepWorst(worst, l[D * size_t(k)] / std::pow(fb, k - 1) - 1);
    check("feedback_level", worst <= 0.01, worst, "relative_error");
}

static void stability(const Params& p, unsigned seed) {
    const size_t on = 48000 * 6, n = 48000 * 18;
    Vec l = noise(n, seed), r = noise(n, seed + 1);
    std::fill(l.begin() + long(on), l.end(), 0.0f); std::fill(r.begin() + long(on), r.end(), 0.0f);
    render(p, 48000, l, r, 512);
    double peak = 0, end = 0;
    for (size_t i = 0; i < n; i++) for (float y : {l[i], r[i]}) {
        keepWorst(peak, double(y));
        if (i > n - 4800) keepWorst(end, double(y));
    }
    check("feedback_stability", peak <= 21, peak, "peak");
    check("feedback_stability", end <= 0.02, end, "tail_after_12_s");
}

static void boundaries(unsigned seed) {
    const double nan = std::numeric_limits<double>::quiet_NaN(), inf = std::numeric_limits<double>::infinity();
    const size_t N = 60000;
    const Params p{37.3, 3.1, -0.7, 4.7, 2.9, 0.6};
    const Vec nl = noise(N, seed + 2), nr = noise(N, seed + 3);
    const auto rendered = [&](const Params& q, int block, bool inPlace = false, std::mt19937* g = nullptr, const Params* later = nullptr) {
        Vec l = nl, r = nr; render(q, 48000, l, r, block, inPlace, g, later); return std::make_pair(l, r);
    };
    const auto apart = [](const std::pair<Vec, Vec>& a, const std::pair<Vec, Vec>& b) {
        return std::max(difference(a.first, b.first), difference(a.second, b.second));
    };
    const auto base = rendered(p, 512);
    std::mt19937 g(seed);
    double d = apart(base, rendered(p, 0, false, &g)); check("block_size_independence", d <= 1e-6, d, "max_difference");
    const Params next{21.7, 64.9, 0.4, 2.1, 6.3, 0.9};
    d = apart(rendered(p, 512, false, nullptr, &next), rendered(p, 0, false, &g, &next));
    check("block_size_independence", d <= 1e-6, d, "max_difference_with_changes");
    d = apart(base, rendered(p, 512, true)); check("in_place", d <= 1e-6, d, "max_difference");

    Delay u; apply(u, p); u.prepare(48000); std::pair<Vec, Vec> o{Vec(N), Vec(N)};
    // Twice, so that the old audio fills any sensible delay line before the reset.
    run(u, nr, nl, o.first, o.second, 0, N); run(u, nr, nl, o.first, o.second, 0, N);
    u.reset(); run(u, nl, nr, o.first, o.second, 0, N);
    d = apart(base, o); check("reset", d <= 1e-6, d, "max_difference");
    u.prepare(96000); u.prepare(48000); run(u, nl, nr, o.first, o.second, 0, N);
    d = apart(base, o); check("reset", d <= 1e-6, d, "max_difference_after_prepare");

    Delay w; w.prepare(48000); run(w, nl, nr, o.first, o.second, 0, N);
    double e = 0;
    for (size_t i = 0; i < N; i++) {
        keepWorst(e, double(o.first[i]) - (i < 14400 ? 0 : nl[i - 14400]));
        keepWorst(e, double(o.second[i]) - (i < 14400 ? 0 : nr[i - 14400]));
    }
    check("defaults", e <= 0.001, e, "max_error");

    d = apart(rendered({1e6, -5, 7, 99, 1e9, 3}, 512), rendered({1000, 1, 0.95, 10, 10, 1}, 512));
    check("range_limits", d <= 1e-4, d, "outside_one_way");
    d = apart(rendered({-1, 1e30, -7, -3, -4, 3}, 512), rendered({1, 1000, -0.95, 0, 0, 1}, 512));
    check("range_limits", d <= 1e-4, d, "outside_the_other_way");
    d = apart(rendered({5, 5, 0, 0, 0, -2}, 512), {nl, nr}); check("range_limits", d <= 1e-4, d, "mix_below_zero");
    Delay q; apply(q, p);
    q.setDelayMs(float(nan), float(p.right)); q.setDelayMs(float(p.left), float(inf)); q.setFeedback(float(nan));
    q.setModulation(float(inf), float(p.depth)); q.setModulation(float(p.rate), float(nan)); q.setMix(float(-inf)); q.prepare(48000);
    run(q, nl, nr, o.first, o.second, 0, N);
    d = apart(base, o); check("range_limits", d <= 1e-6, d, "not_finite");

    Params m = p; m.mix = 0;
    d = apart(rendered(m, 512), {nl, nr}); check("mix_law", d <= 1e-6, d, "dry_error");
    const auto mixed = rendered({10, 10, 0, 0, 0, 0.25}, 512); e = 0;
    for (size_t i = 480; i < N; i++) keepWorst(e, mixed.first[i] - (0.75 * nl[i] + 0.25 * nl[i - 480]));
    check("mix_law", e <= 0.001, e, "mixed_error");

    Vec fl = noise(400000, seed + 4), fr = fl; render({1000, 1, 0.95, 10, 10, 1}, 192000, fl, fr, 4096); e = 0;
    for (float y : fl) keepWorst(e, double(y));
    check("longest_delay", e > 0.5 && e < 21, e, "peak");
}

int main() {
    std::string line, token; unsigned seed = 1;
    std::cin >> token >> token; std::getline(std::cin, line);   // "token T": T is repeated on every result line
    while (std::getline(std::cin, line)) {
        std::istringstream s(line); std::string kind; s >> kind;
        std::vector<double> v; double x; while (s >> x) v.push_back(x);
        if (kind.empty() || kind[0] == '#') continue;
        if (kind == "seed") seed = unsigned(v.at(0));
        else if (kind == "static") staticDelay("delay_accuracy", 48000, v.at(0), v.at(1));
        else if (kind == "mod") modulated("modulation", 48000, v.at(0), v.at(1), v.at(2), v.at(3));
        else if (kind == "echo") echoes(v.at(0), v.at(1));
        else if (kind == "stable") stability({v.at(0), v.at(1), v.at(2), v.at(3), v.at(4), 1}, seed);
        else if (kind == "fraction") {   // delays in samples at 48 kHz
            Params p; p.left = v.at(0) / 48; p.right = v.at(1) / 48;
            const double dl = double(float(p.left)) * 48, dr = double(float(p.right)) * 48;
            for (double f : {1.0 / 8, 1.0 / 11}) {
                const ToneError e = tone(48000, p, f, 4000, size_t(std::max(dl, dr)) + 16, [&](size_t, int c) { return c ? dr : dl; });
                check("interpolation", e.dB <= 0.15, e.dB, "level_error_dB");
                check("interpolation", e.samples <= 0.02, e.samples, "delay_error_samples");
            }
        } else if (kind == "rate") {
            staticDelay("sample_rate_independence", v.at(0), v.at(1), v.at(2));
            modulated("sample_rate_independence", v.at(0), v.at(1), v.at(2), v.at(3), v.at(4));
            smoothing("sample_rate_independence", v.at(0));
        } else { std::fprintf(stderr, "unknown case %s\n", kind.c_str()); return 3; }
    }
    smoothing("parameter_smoothing", 48000);
    rateChange(1.3, 4.1); rateChange(3.7, 0);
    boundaries(seed);
#ifdef COUNTS_ALLOCATIONS
    {
        Delay d; d.prepare(48000); Vec l = noise(8192, 5), r = l;
        malloc_logger = onMalloc;
        void* volatile probe = std::malloc(64); std::free(probe);
        const long seen = gEvents.exchange(0);
        d.setDelayMs(900, 2); d.setFeedback(0.5f); d.setModulation(3, 4); d.setMix(0.5f);
        d.process(l.data(), r.data(), l.data(), r.data(), 4096); d.process(&l[4096], &r[4096], &l[4096], &r[4096], 4096);
        d.process(l.data(), r.data(), l.data(), r.data(), 1);
        d.reset(); d.process(l.data(), r.data(), l.data(), r.data(), 64);
        malloc_logger = nullptr;
        check("no_allocation", seen >= 2, double(seen), "counter_self_test");
        check("no_allocation", gEvents == 0, double(gEvents), "events");
    }
#endif
    check("finite_output", gNotFinite == 0, double(gNotFinite), "samples_not_finite");
    for (const auto& [name, r] : results) std::printf("%s CHECK %s %s %s\n", token.c_str(), name.c_str(), r.first ? "PASS" : "FAIL", r.second.c_str());
    std::printf("%s DONE\n", token.c_str());
}
