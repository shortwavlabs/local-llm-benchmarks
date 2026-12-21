# DSP-01: stereo modulated delay

Write a real-time stereo delay with a modulated delay time, in C++17, as one header: `stereo_mod_delay.h`.

## Interface

The header defines exactly this class. Add whatever private members you need.

```cpp
class StereoModDelay {
public:
    StereoModDelay();
    void prepare(double sampleRate);                            // 44100 to 192000; may allocate; ends with reset()
    void reset() noexcept;                                      // see "Reset"
    void setDelayMs(float left, float right) noexcept;          // each 1 to 1000
    void setFeedback(float amount) noexcept;                    // -0.95 to 0.95
    void setModulation(float rateHz, float depthMs) noexcept;   // rate 0 to 10, depth 0 to 10
    void setMix(float wet) noexcept;                            // 0 to 1
    void process(const float* inL, const float* inR, float* outL, float* outR, int numSamples) noexcept;
    // numSamples is 0 to 4096
};
```

Defaults: delay 300 ms on both channels, feedback 0, modulation rate 0 and depth 0, mix 1. Setters may be called before
`prepare()`. A setter clamps an out-of-range value to the nearest limit and ignores an argument that is not finite
(the other argument of the same call still applies).

## Processing

The channels are independent; there is no cross-feedback. `n` counts samples since the last reset, starting at 0, and
`fs` is the sample rate. For every sample and channel:

1. Low-frequency oscillator: `m = sin(2π · phase)` on the left and `m = sin(2π · (phase + 0.25))` on the right. `phase`
   is 0 at `n = 0` and advances by `rate / fs` per sample.
2. Delay time in ms: `delay + depth · m`, limited to 1 ms at least and 1010 ms at most.
3. `wet(n)` is the delay line read at time `n − delayTime · fs / 1000`, interpolated between samples.
4. The delay line stores `x(n) + feedback · wet(n)` at time `n`.
5. Output: `(1 − mix) · x(n) + mix · wet(n)`.

### Parameter changes

Delay (each channel), depth, feedback and mix are smoothed. Once per sample, before the value is used:
`value += (target − value) · (1 − exp(−1 / (0.020 · fs)))`. A change of modulation rate takes effect at once, and the
phase continues without a jump.

### Reset

`reset()` clears the delay line, sets the phase to 0 and moves every smoothed value directly to its target.

## Requirements

| Property | Limit |
| --- | --- |
| Fixed delay, error against the requested time | at most 0.02 samples |
| Interpolation, sines up to fs/8 at any fractional delay | level within ±0.15 dB, delay error at most 0.02 samples |
| Modulated or changing delay against the formulas above, also after a change of modulation rate, first 2 s | at most 0.25 samples |
| Every output sample, for finite input | finite |
| Smoothed feedback and mix against the formula | at most 0.002 |
| Each echo of an impulse, first 20 repeats | within 1 % of the ideal level |
| Feedback of ±0.95 with full-scale noise | output stays finite and below 21, and the tail dies away |
| Different block sizes from 0 to 4096 | same output within 1e-6 |
| Output buffers that are the same memory as the inputs | supported, same output |
| `process()`, `reset()` and the setters | no memory allocation or release |
| AddressSanitizer and UndefinedBehaviorSanitizer | no reports |

The behaviour in milliseconds and hertz is the same at every sample rate.

## Rules

- C++17 and the standard library only. The header must compile with `clang++ -std=c++17 -Wall -Wextra -O2` and be usable
  from more than one source file.
- Work only in this folder. Build in two steps, because this environment does not let `clang++` create the temporary file
  that a one-step build needs: `clang++ -std=c++17 -O2 -c test.cpp -o test.o`, then `clang++ test.o -o test`. The same
  works with `-fsanitize=address,undefined` on both lines. Messages about an `xcrun_db` cache file are harmless.
- `example.cpp` shows how the class is called.
- Deliver `stereo_mod_delay.h` in the working folder. You may leave your own tests beside it.
- Finish with a short message that says what you delivered, how you checked it and anything you could not verify.
