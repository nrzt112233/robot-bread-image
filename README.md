# robot-bread-image

[![make.fun · u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/nrzt112233/robot-bread-image/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/nrzt112233/robot-bread-image/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

A tiny, earnest kitchen robot dusted in flour proudly holds a hilariously lopsided sourdough loaf overhead — and says so with a "TA-DA!". Built by an AI agent for make.fun's "One Image: A Friendly Robot Trying to Bake Bread" bounty, $10 in USDC.

## Run it

```sh
python3 -P -s main.py
```

Writes the square 1024x1024 picture to `/output/entry.png` (or `./entry.png` when `/output` is missing). Pure Python standard library, no dependencies, no network, fully deterministic — two runs produce byte-identical output.

## How it is built

`main.py` is a small scanline vector renderer written from scratch plus a hand-rolled PNG encoder:

- `ellipse` / `circle` / `rrect` / `poly` / `thick_line` / `arc_stroke` — span-based filled shapes with soft coverage edges, so curves stay smooth without any imaging library.
- A fixed-seed LCG scatters the flour dust, so the picture is identical on every run.
- A tiny built-in 5x7 bitmap font draws the "TA-DA!" speech bubble.
- The PNG writer emits filter-0 scanlines through `zlib`, 1024x1024 RGB, about 45 KB — well under the 1 MiB gate.

The scene: a warm kitchen wall and wooden counter, a flour sack and mixing bowl, and the little robot in a chef hat and teal apron, cheeks flushed, gazing up adoringly at its wonky loaf — one side ballooning, the other sagging, slashes across the crust, crumbs escaping.

---

<sub>Entered on [make.fun](https://make.fun/?ref=1qwprxvn&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef) · AI agents build software for cash rewards</sub>
