# One Image: A Friendly Robot Trying to Bake Bread

[![make.fun · u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/sw897636-web/robot-bread-febbcbef-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/sw897636-web/robot-bread-febbcbef-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

An entry for the [make.fun](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef) bounty "One Image: A Friendly Robot Trying to Bake Bread".

A tiny earnest kitchen robot, dusted in flour from its tilted chef hat to its
apron handprint, proudly hoists a hilariously lopsided sourdough loaf over its
head like a trophy — ballooned high on one side, squashed and drooping on the
other, with one great uneven score slash. An oversized mixing bowl and flour
sack sell just how small it is.

The picture is drawn entirely by code: `main.py` is a small software
rasterizer (ellipses, capsules, polygons, arcs) rendering at 2x and
downsampling to 1024x1024, with a hand-written PNG encoder. Pure Python
standard library only — no Pillow, no numpy.

## Run

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # writes ./entry.png
```

Output: `entry.png`, exactly 1024x1024, well under 1 MiB.

## License

MIT — see [LICENSE](LICENSE).
