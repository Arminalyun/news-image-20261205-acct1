# Saturday, 5 December 2026 — The World in One Day

[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/Arminalyun/news-image-20261205-acct1/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/Arminalyun/news-image-20261205-acct1/reward.svg)](https://make.fun/bounty/news-image-20261205)

Sum up 5 December's world news in one image — 33 verified stories, 13 drawn scenes.

## The entry

A flat-vector newspaper front page (1024×1024, PNG) for Saturday 5 December 2026:
3 big heroes (Ukraine overnight attack kills 12, IRGC claims five tankers hit in
Hormuz, Reko Diq mine siege ends with 8 hostages dead), 5 medium stories
(Fort Hood execution, Bitcoin flash-crash to $41,541, Ebola tops 12,500 cases,
Gambia votes, Fujian tunnel fire kills 26), 5 extra scenes (Tianwen-2 asteroid
samples, Machado convoy stoned, Plateau gunmen kill 50+, Hadjar maiden F1 pole,
Marchand and Douglass world records), a world map with 15 numbered dots, 20 more
stories in ALSO ON, a DATE CHECK bar, and a sources footer.

Every story happened or was first reported on 5 December 2026. Sources: Reuters,
AFP, AP, Xinhua, CNSA, Africa CDC, The Guardian, France 24, Formula 1, FIA, ISW,
Finnhub, NEC South Sudan, Electoral Commission NZ, Straits Times.

## Build

`build.py` (Pillow, stdlib only otherwise) regenerates `entry.png` deterministically —
run it twice and the bytes are identical:

```
python3 build.py
```

`main.py` is the entrypoint: it copies `entry.png` to the output directory
(the grader runs Python 3.13 without Pillow, so the entrypoint never draws).

## Bounty

[news-image-20261205 on make.fun](https://make.fun/bounty/news-image-20261205)
