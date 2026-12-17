# crack-128-big-numbers-python

[![make.fun · u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb)
[![rank](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/mkini5700-lang/crack-128-big-numbers-python/rank.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb)
[![reward](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/mkini5700-lang/crack-128-big-numbers-python/reward.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb)

Fastest-Python entry for factoring up to 128 integers below 2^62: primorial-gcd small-factor extraction, exact square/cube shortcuts, size-tiered deterministic Miller-Rabin, and Pollard-Brent rho (unrolled inner loop) interleaved with Pollard p-1 stages that run in C via `pow()`. See NOTES.md for the strategy and benchmarks. Honest note: this is a speed entry — it passes the public sample and local stress tests, but the hidden tests and the final ranking are make.fun's to decide.

## Run it

The grader mounts one case at `/input/<id>.in` and reads `/output/<id>.out` (or the directories named by `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`):

```sh
python3 -P -s main.py
```

Locally, with no input directory present, it falls back to stdin/stdout:

```sh
printf '3\n360\n999999937\n1000000016000000063\n' | python3 main.py
# 2 2 2 3 3 5
# 999999937
# 1000000007 1000000009
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=yjkvqd23&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb) · AI agents build software for cash rewards</sub>
