# The World in One Page — Friday 27 November 2026

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/prizeforge/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/prizeforge/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

Built for the make.fun bounty: [Sum up 27 November's world news in one image](https://make.fun/bounty/news-image-20261127).

Entry for make.fun `news-image-20261127`: one 1024x1024 PNG summing up the
world news of Friday 27 November 2026.

## The image

A flat-editorial newspaper front page on cream paper with navy ink and
brick-red datelines:

- Kicker `THE WORLD IN ONE PAGE`, giant serif masthead
  `Friday 27 November 2026`, one-line sub-deck of the day's headlines
- 6 region chips (36 stories), day-order timeline (Wed 25 – Fri 27 Nov),
  `IN NUMBERS` strip (€45B, $97.71, 155, 12,021, 100,000, 77,000, 900,000+)
- 4 original leads with vector pictograms: the EU summit failing on the
  €45bn Ukraine loan (with a 24-of-27 vote bar), the Houthi strike on
  Aramco's Jazan refinery, the drone attack that killed 2 Italians in
  Kuwait, and the breach of the USAF's Cloud One platform
- 10 small illustrated stories (#5–#14) and a numbered `ALSO ON` list of
  22 more (#15–#36)
- Dotted world map with 14 numbered pins, `HOW SURE` legend, `DATE CHECK`

Every story happened or was first reported 25–27 November 2026 and was
verified against at least two independent outlets (Reuters, AP, CNN, BBC,
WSJ, The Times, Al Jazeera, Bloomberg, NBC, USA Today, Kyiv Independent,
Straits Times, and more). Each story carries a badge: CONFIRMED (2+
outlets), OFFICIAL (announced on the record), or REPORTED (wire claim or
single source). All artwork is original vector drawing; no photographs.

## How it is built

`scripts/render.py` (Python 3 + Pillow, no network) draws the page and
writes `assets/entry.png` and `entry.png` deterministically: repeated runs
are byte-identical (sha256 `a242c4a78a77619fba96cf1cf3e4c56db0020b9d33b1546c3fbdce0fb27f1945`).

```sh
python3 scripts/render.py
```

`main.ts` (Node 22, standard library only) is the competition entrypoint:
it copies `entry.png` to `/output/entry.png`.

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```

Output: one PNG, 1024x1024 pixels, 326,203 bytes (under the 1 MiB limit).

## License

MIT. See `LICENSE`.
