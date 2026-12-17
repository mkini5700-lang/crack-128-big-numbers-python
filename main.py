"""Factor up to 128 integers below 2^62, as fast as Python allows.

I/O contract (make.fun kit): read the single <id>.in file in
MAKEFUN_INPUT_DIR (fallback /input) -- line 1 is N, then N integers --
and write N lines of prime factors, non-decreasing, single-space
separated, to MAKEFUN_OUTPUT_DIR/<id>.out (fallback /output). If no
input directory is present, fall back to stdin/stdout so the brief's
sample can be piped locally. Fully deterministic: no randomness.

Method, cheapest test first:
  1. Small factors: one C-level gcd against the primorial of the
     primes below 1000 reveals every distinct small prime factor at
     once; only those primes are then divided out (with multiplicity).
  2. Perfect powers: an exact integer square root, then a float cube
     root verified exactly, crack prime squares/cubes instantly
     instead of sending them to rho.
  3. Primality: deterministic Miller-Rabin. Small inputs use the
     smallest proven base sets for their size; the rest use the seven
     bases known to decide every n < 2^64. A leftover below 1009^2
     with no factor below 1000 is prime outright.
  4. Splitting composites: Pollard's rho with Brent's cycle search,
     the inner loop unrolled eight steps with one modular reduction
     of the difference product per eight steps and a gcd every 192
     steps. If Brent passes phase 1024 without a factor (the smallest
     factor is probably large), a Pollard p-1 stage runs instead --
     pow() does the exponentiation in C -- then Brent resumes to
     phase 8192, a second p-1 stage runs, and Brent finishes.
     Repeated inputs are answered from a cache.
"""

from math import gcd, isqrt, prod
from os import environ, listdir

# Sieve: primes below 1000, and their product (the primorial).
_sieve = bytearray(b"\x01") * 1000
_sieve[0:2] = b"\x00\x00"
for _i in range(2, 32):
    if _sieve[_i]:
        _sieve[_i * _i :: _i] = b"\x00" * ((999 - _i * _i) // _i + 1)
PRIMES = [i for i in range(1000) if _sieve[i]]
PRIMORIAL = prod(PRIMES)
del _sieve, _i


def is_prime(n):
    """Deterministic Miller-Rabin; n is odd, > 1, and has no prime
    factor below 1000. Base sets are the smallest proven for each
    range: {2, 7, 61} below 4759123141, the first five primes below
    2152302898747 (the smallest strong pseudoprime to them), the
    first six below 3474749660383, and the seven bases that decide
    every n < 2^64 above that."""
    if n < 4759123141:
        bases = (2, 7, 61)
    elif n < 2152302898747:
        bases = (2, 3, 5, 7, 11)
    elif n < 3474749660383:
        bases = (2, 3, 5, 7, 11, 13)
    else:
        bases = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    for a in bases:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pollard_brent(n, r_limit, c=1, y=2, r=1):
    """Brent's rho on composite n, stopping before any phase with
    r > r_limit. Returns (factor, c, y, r); factor is None when the
    cap is hit, and the state can be passed back in to resume."""
    while True:
        g = 1
        x = ys = 0
        while g == 1:
            if r > r_limit:
                return None, c, y, r
            x = y
            for _ in range(r >> 3):
                y = (y * y + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
            for _ in range(r & 7):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                q = 1
                mm = 192 if r - k > 192 else r - k
                for _ in range(mm >> 3):
                    y = (y * y + c) % n; d1 = x - y
                    y = (y * y + c) % n; d2 = x - y
                    y = (y * y + c) % n; d3 = x - y
                    y = (y * y + c) % n; d4 = x - y
                    y = (y * y + c) % n; d5 = x - y
                    y = (y * y + c) % n; d6 = x - y
                    y = (y * y + c) % n; d7 = x - y
                    y = (y * y + c) % n; d8 = x - y
                    q = q * d1 * d2 * d3 * d4 * d5 * d6 * d7 * d8 % n
                for _ in range(mm & 7):
                    y = (y * y + c) % n
                    q = q * (x - y) % n
                g = gcd(q, n)
                k += 192
            r <<= 1
        if g == n:
            # The batch caught both factors at once; walk it again
            # one step at a time to separate them.
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g, c, y, r
        # Unlucky polynomial; retry with the next c.
        c += 1
        y = 2
        r = 1


_P1_STAGES = None


def _p1_stages():
    """Pollard p-1 exponents, built lazily once: stage 1 is the
    product of the prime powers p^k <= 2000 (i.e. lcm(1..2000));
    stage 2 multiplies in the prime powers for 2000 < p <= 4500."""
    global _P1_STAGES
    if _P1_STAGES is None:
        sieve = bytearray(b"\x01") * 4501
        sieve[0:2] = b"\x00\x00"
        for i in range(2, 68):
            if sieve[i]:
                sieve[i * i :: i] = b"\x00" * ((4500 - i * i) // i + 1)
        e1 = e2 = 1
        for p in range(2, 4501):
            if sieve[p]:
                pe = p
                if p <= 2000:
                    while pe * p <= 2000:
                        pe *= p
                    e1 *= pe
                else:
                    while pe * p <= 4500:
                        pe *= p
                    e2 *= pe
        _P1_STAGES = (e1, e2)
    return _P1_STAGES


def find_factor(n):
    """A nontrivial factor of composite n. Brent first; if it passes
    phase 1024 the smallest factor is probably large, so spend a
    Pollard p-1 stage (C-level pow) before resuming Brent, and a
    second stage after phase 8192."""
    g, c, y, r = pollard_brent(n, 1024)
    if g is not None:
        return g
    e1, e2 = _p1_stages()
    a = pow(2, e1, n)
    g = gcd(a - 1, n)
    if 1 < g < n:
        return g
    if g == 1:
        g, c, y, r = pollard_brent(n, 8192, c, y, r)
        if g is not None:
            return g
        a = pow(a, e2, n)
        g = gcd(a - 1, n)
        if 1 < g < n:
            return g
    return pollard_brent(n, 1 << 62, c, y, r)[0]


def factor(n, out):
    """Append the prime factors of n, with multiplicity, to out."""
    g = gcd(n, PRIMORIAL)
    if g > 1:
        # g is the product of the distinct primes below 1000 that
        # divide n; divide each out with its multiplicity. Once
        # p * p > g the remaining g is prime (a composite g would
        # still have a factor at most sqrt(g), already tested).
        for p in PRIMES:
            if p * p > g:
                break
            if g % p == 0:
                g //= p
                if p == 2:
                    e = (n & -n).bit_length() - 1
                    out.extend([2] * e)
                    n >>= e
                else:
                    while n % p == 0:
                        out.append(p)
                        n //= p
        if g > 1:
            while n % g == 0:
                out.append(g)
                n //= g
        if n == 1:
            return
    # Leftover n has no prime factor below 1000.
    stack = [n]
    while stack:
        m = stack.pop()
        if m == 1:
            continue
        if m < 1018081:
            # Composite would need two factors of at least 1009.
            out.append(m)
            continue
        r = isqrt(m)
        if r * r == m:
            stack.append(r)
            stack.append(r)
            continue
        r = round(m ** (1 / 3))
        for cand in (r - 1, r, r + 1):
            if cand > 1 and cand * cand * cand == m:
                stack.extend((cand, cand, cand))
                break
        else:
            if is_prime(m):
                out.append(m)
            else:
                d = find_factor(m)
                stack.append(d)
                stack.append(m // d)


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    lines = []
    cache = {}
    for x in nums[1 : 1 + nums[0]]:
        line = cache.get(x)
        if line is None:
            factors = []
            factor(x, factors)
            factors.sort()
            line = " ".join(map(str, factors))
            cache[x] = line
        lines.append(line)
    return "\n".join(lines) + "\n"


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        names = [name for name in listdir(in_dir) if name.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(in_dir + "/" + name, "rb") as fh:
            data = fh.read()
        out_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        with open(out_dir + "/" + name[:-3] + ".out", "w") as fh:
            fh.write(solve(data))
    else:
        from sys import stdin, stdout

        stdout.write(solve(stdin.buffer.read()))


if __name__ == "__main__":
    main()
