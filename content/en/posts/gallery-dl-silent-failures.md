---
title: "gallery-dl's two silent failures: empty and hung"
slug: gallery-dl-silent-failures
date: 2026-12-06T12:10:00+08:00
lastmod: 2026-12-18
tags: ["Web Scraping", "Data Verification"]
categories: ["Tools"]
cover:
  image: /images/covers/en/gallery-dl-silent-failures.png
  hidden: true
  alt: ""
  caption: ""
summary: One run returns zero items for every account with exit code 0; another hangs on CLOSE_WAIT forever. Neither reports an error, and the wrapper just retries the same broken path.
---

> **Abstract**: gallery-dl failed for me in two ways that both looked successful. First, after X renamed frontend assets, every account enumerated zero items while the exit code stayed 0. Second, while enumerating through a proxy, the process sat on `CLOSE_WAIT` with almost no CPU and no progress for more than ten minutes. The first is a broken library-level endpoint; the second is a missing subprocess-level timeout. This article gives reproducible tests for both and the two fixes: upgrade, and bound the process tree.
>
> **Keywords**: gallery-dl; silent failure; CLOSE_WAIT; timeout; scraping

## 1 Introduction

The dangerous failure in batch scraping is not an error — it is the absence of one. I hit two with gallery-dl: every account returned "0 items", and another run hung on a proxy connection and never moved. Both exited cleanly, and neither logged anything unusual.

## 2 First: zero items for every account, exit code 0

X renamed some frontend assets, and the transaction-key bootstrap in the old gallery-dl started returning 404. It did not raise; it wrapped the failure in valid JSON (gallery-dl, 2026):

```text
[[-1, {"error":"HttpError","message":
  "'404 Not Found' for '.../ondemand.s.*.js'"}]]}]
```

The wrapper only reads fields such as `aweme_list`; finding none, it records zero and treats that as "nothing new today". A dozen accounts all "had no updates", and the scheduled run reported success.

## 3 Test and fix

Do not trust the wrapper's summary. Pick one account and run the raw command:

```bash
gallery-dl --cookies <cookies.txt> \
  --proxy http://127.0.0.1:<port> \
  --range 1-3 -j "https://x.com/id:<uid>/media"
```

If the output contains `"error": "HttpError"` pointing at `ondemand.s.*.js`, the library is broken — the account is not idle. (The `--proxy` flag reflects the setup of the time; since 2026-12-12 this machine uses a direct VPN route, so drop `--proxy`.)

The fix is an upgrade:

```bash
python3 -m pip install --upgrade gallery-dl
```

On 26 November 2026, **1.32.9 → 1.32.21** restored it; a single-account retest went from zero items back to normal.

## 4 Two side effects, easily misread

- **Counts change after the upgrade**: the new version filters deleted or invisible posts more accurately; the creator did not delete them
- **The old version capped some accounts at a fixed number**: one account stopped at 722 items and looked like "X rate limiting"; the new version returned 800. Re-check old conclusions

## 5 Second: hanging on CLOSE_WAIT

Another round kept stalling on several accounts: the gallery-dl worker's connection to `127.0.0.1:<proxy port>` sat in `CLOSE_WAIT`, cumulative CPU stayed under 3 seconds, progress was zero for over ten minutes, and the log stopped right after the `===== account =====` line.

The cause is not a gallery-dl flag but the caller: `subprocess.run(cmd, capture_output=True)` **has no timeout**. gallery-dl's own `--http-timeout` (30 s by default) covers connect and read, not "the peer half-closed and we keep waiting" (Python Software Foundation, 2026). Only a subprocess-level timeout provides the real backstop.

## 6 Test and permanent fix

With `psutil`, three signs together mean a hang:

- `CLOSE_WAIT` among the child's `net_connections`
- cumulative `cpu_times` under 3 seconds
- alive for more than 3 minutes

The fix bounds the whole process tree:

```python
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
out, err = proc.communicate(timeout=600)
```

On timeout, `taskkill /F /T` kills the tree and raises `RuntimeError`, letting the existing three retries take over. After the 27 November 2026 rollout a single-account smoke test passed, and a watchdog that scans every 20 seconds sits behind it.

## 7 The common thread: the wrapper's summary lies

Both failures come down to the same mistake — **the outer script reads "no results" as "no change"**.

- Zero items → it retries the same broken path; three retries cannot fix a library-level problem
- A hang → without a timeout it never returns, and the whole run stalls indefinitely

So the test has to sit on **the raw command's output and the process state**, not on the wrapper's summary.

## 8 Rule of thumb

"Zero new items across every account" is not a business conclusion but a channel failure: run raw gallery-dl once, and if you see a 404 on `ondemand.s.*.js`, upgrade. If a process lives past 3 minutes with under 3 seconds of CPU and a connection in `CLOSE_WAIT`, kill the tree and give the caller a subprocess-level timeout.

## References

- gallery-dl. (2026). *gallery-dl documentation*. https://github.com/mikf/gallery-dl
- Python Software Foundation. (2026). *subprocess — Subprocess management*. https://docs.python.org/3/library/subprocess.html
