# Strategy and benchmarks

## Problem shape (from the kit RULES)

N = 1..128 integers, 2 <= X <= 2^62 - 1, prime factors non-decreasing,
0.75 s wall cap per case including interpreter start, lowest CPU wins.
Hidden tests hold only a few hardest numbers (at most ~5 with both
prime factors above 2^28, ~11 above 2^24); the rest are mixes: small
prime x large prime, mostly primes, near 2^62, strong pseudoprimes /
Carmichael numbers, prime powers, smooth numbers, uniform draws. The
kit's reference is trial division by primes below 1000 + Miller-Rabin
with the seven <2^64 bases + Pollard-Brent with a gcd every 128 steps
(0.12-0.22 s per hidden case on make.fun graders, Python start
included). Every choice below was benchmarked against that shape.

## Final algorithm (main.py)

1. **Small factors by primorial gcd.** One C-level
   `gcd(n, product of primes < 1000)` gives the product of the
   distinct small prime factors; only those are divided out (2s via
   bit_length). Measured locally: ~1.6 us vs ~15.8 us for the
   168-prime Python trial loop on a large prime.
2. **Perfect powers before rho.** Exact `isqrt` square check, then a
   float cube root verified exactly (candidates r-1, r, r+1). Prime
   squares/cubes (a named hidden-test kind) cost microseconds instead
   of a rho search. Cube-root float safety was checked for all bases
   < 5000, 20k random bases < 2^21, and the top of the range.
3. **Tiered deterministic Miller-Rabin.** {2,7,61} below
   4759123141; first five prime bases below 2152302898747; first six
   below 3474749660383; the seven <2^64 bases above. The thresholds
   are the smallest strong pseudoprimes to those sets (verified
   locally that each threshold number really is a strong pseudoprime
   to the smaller set and is caught by the next tier). A leftover
   below 1009^2 with no factor below 1000 is prime outright, no test.
4. **Pollard-Brent, unrolled.** Inner loop unrolled 8 steps, the
   difference product reduced mod n once per 8 steps, gcd every 192
   steps, deterministic polynomial x^2+1 from y=2 (c increments only
   on the rare both-factors-at-once failure). ~10% faster than the
   plain loop on hard semiprimes locally.
5. **Pollard p-1 stages interleaved with Brent.** If Brent passes
   phase r=1024 unfactored, the smallest factor is probably large,
   so a p-1 stage with exponent lcm(1..2000) runs via C-level
   `pow()` (~0.6 ms); Brent resumes to r=8192, a second stage
   multiplies in prime powers up to 4500, then Brent finishes. The
   exponents are built lazily once (~0.34 ms) only when a hard
   composite actually appears.
6. Duplicate inputs answered from a cache; output sorted, single
   spaces, trailing LF. No randomness: byte-identical reruns
   (verified).

## Variants compared

- **A — reference shape:** trial loop <1000, 7-base MR, plain Brent
  gcd/128.
- **B — micro-optimized:** primorial-gcd trial, tiered MR, unrolled
  Brent, square/cube shortcuts, cache.
- **C — B + staged p-1** between Brent caps (the p-1 idea simulated
  first on populations of hard semiprimes: staged p-1 cut total
  splitting time ~9% vs plain Brent; a single large stage or a
  higher Brent cap was worse, and small-factor populations were
  barely affected because Brent finishes before the cap).
- **D — C + stack prime shortcut (m < 1009^2), square/cube before
  MR, 2-adic extraction.** Shipped (as the full rewrite of main.py).
- Rejected after measuring: accumulating the Brent difference
  product unreduced (big-int growth makes it ~45% slower); joint
  CRT Brent over several numbers at once (modulus grows, mulmod cost
  is quadratic — slower even for 3 numbers); trial bounds 500 and
  2000 (within noise of 1000); Brent gcd batch 64/256 and growth
  factors 1.5/3 (no better than 192 / doubling).

## Local timings

Machine: this VM (AMD EPYC, Python 3.12.3; grader runs 3.13), shared
CPU, so treat absolutes as rough and ratios as the signal. Startup
floor here is ~30-40 ms per process (grader null entry 40-70 ms,
subtracted from cpu_us).

Public examples, final main.py, median of 5 whole-process runs
(`python3 -P -s main.py`, env-dir I/O), all byte-equal to reference:

| case | median |
|---|---|
| ex1-brief (3 nums) | 44.5 ms |
| ex2-edges (15) | 81.9 ms |
| p1-practice (89) | 83.1 ms |
| p2-full (128) | 64.5 ms |

Synthetic hidden-like cases (own generator, seeded; mixes mirroring
the RULES descriptions, some deliberately harder than hidden, e.g.
more prime squares), median of 5 whole-process runs, final main.py:
hard5 (5 semiprimes ~2^31x2^31 + mixed) 100 ms; hard11 106 ms;
midproducts 278 ms; smallxlarge 237 ms; mostlyprimes 122 ms;
neartop 144 ms; smooth 130 ms; uniform 95 ms; pseudoprimes 46 ms;
primepowers 37 ms; smallnums 31 ms; duplicates 31 ms; single hard
semiprime 40 ms. All outputs verified independently (product equals
X, every factor prime by 12-base MR, non-decreasing, and equal to
the constructed factorization where known).

Variant totals over the 17 cases above (sum of per-case medians,
whole process): A 2527 ms, B 1801 ms, C 1667 ms, D/final 1671 ms
(C vs D within noise; D's tweaks are principled micro-savings).
In-process solve() totals (startup excluded): B 1292 ms, C 1140 ms,
D 1135 ms. Note the synthetic mixes overweight prime squares, which
flatters B/C/D against A; on the public p2-full the in-process times
were A 54 ms, B 44 ms, C/D 34 ms.

## Correctness checks

- Brief sample via stdin: exact expected output.
- All 4 public examples byte-equal to the kit reference outputs.
- Exhaustive 2..19999 and 300 uniform draws < 2^62 verified
  (product + primality + order).
- Edge list: 2, 3, 4, 2^62-1, 2^62-2, largest prime below 2^62,
  2^61, 3^39, 999999937^2, 2047, 3215031751, 561, 1001, 4294967297,
  and the strong pseudoprimes 2152302898747, 3474749660383,
  341550071728321, 3825123056546413051, 4759123141 — all factored
  correctly.
- Determinism: two runs on p2-full byte-identical.

## Risks

- Local Python is 3.12, grader 3.13; relative variant ranking should
  carry over, absolutes will differ.
- The p-1 stages are a bet on factor smoothness: expected-value
  positive in simulation, but on a specific hidden draw they can
  waste ~0.6-1.9 ms per hard composite that Brent would have
  finished soon after the cap. The 0.75 s cap has large headroom
  either way (worst local synthetic case 278 ms including startup).
- A test of 128 maximal semiprimes would blow the cap for any
  Python rho; the RULES state hidden tests are sized so the
  reference passes with 3.4x margin, and this entry is faster than
  the reference shape on every local case.
