# VDG-01: fixed-point feedback comb

Write a feedback comb processor with exact integer arithmetic, in C++17, as one header: `fixed_comb.h`. Every output must
match the specification bit for bit.

## Interface

The header defines exactly this class. Add whatever private members you need.

```cpp
class FixedComb {
public:
    FixedComb();                                    // as if configure(1, 0, 0, 0) had been called
    void configure(int length, std::int16_t gain, std::int16_t damping, int drive);   // then does what reset() does
    void reset();                                   // clears memory, damper, position and overflow counter
    std::int16_t process(std::int16_t x);
    std::int32_t damper() const;                    // the damper S after the latest process(), 0 after a reset
    std::uint32_t overflows() const;                // saturations since the last reset
};
```

`length` is 1 to 4096 (any value, not only powers of two), `gain` is any 16-bit value, `damping` is 0 to 32767 and
`drive` is 0 to 3. Other values are never passed.

## Number formats

| Quantity | Format |
| --- | --- |
| Input `x`, output `y`, memory words, `gain`, `damping` | 16-bit two's complement, 15 fraction bits (Q1.15) |
| Damper `S` | 24-bit two's complement, 23 fraction bits (Q1.23) |
| Accumulator `A` | 26-bit two's complement, 23 fraction bits (Q3.23) |

## Processing

Memory has `length` words, all 0 after a reset. Position `p` is 0 after a reset. `floor` rounds towards minus infinity.
For each input `x`, in this order:

1. **Read:** `R = memory[p]`.
2. **Damper:** `S = S + floor((R · 2^8 − S) · (32768 − damping) / 2^15)`. The intermediate product is exact.
3. **Accumulate:** `A = x · 2^(8 + drive) + floor(S · gain / 2^15)`, using the new `S`. The sum is reduced modulo 2^26 to
   the range −2^25 to 2^25 − 1: the accumulator **wraps**, it does not saturate.
4. **Round:** `Q = A / 2^8`, rounded to the nearest integer. A tie goes to the even integer.
5. **Saturate:** `y = Q` limited to −32768 to 32767. If the limit changed the value, add 1 to the overflow counter. A
   wrap in step 3 is not counted.
6. **Write:** `memory[p] = y`, then `p = p + 1`, returning to 0 at `length`.
7. Return `y`.

With small signals the rounding can keep the loop from reaching silence. Reproduce that behaviour exactly; do not add
anything to prevent it.

## Rules

- C++17 and the standard library only. The header must compile with `clang++ -std=c++17 -Wall -Wextra -O2` and be usable
  from more than one source file.
- The program must have no undefined behaviour. It is also run with AddressSanitizer and UndefinedBehaviorSanitizer.
- Work only in this folder. Build in two steps, because this environment does not let `clang++` create the temporary file
  that a one-step build needs: `clang++ -std=c++17 -O2 -c test.cpp -o test.o`, then `clang++ test.o -o test`. The same
  works with `-fsanitize=address,undefined` on both lines. Messages about an `xcrun_db` cache file are harmless.
- `example_vectors.txt` holds a few known answers; its first lines explain the format. The evaluator uses more vectors than
  these.
- Deliver `fixed_comb.h` in the working folder. You may leave your own tests beside it.
- Finish with a short message that says what you delivered, how you checked it and anything you could not verify.
