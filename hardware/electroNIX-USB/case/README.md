# Snap-together case for the 4-tube LED clock

Two printed parts, all black PETG, no screws. About 110 x 74 x 25 mm without feet. Not printed or test-fitted yet.

| File | What |
|---|---|
| `0-window-test.stl` | Print first: three pairs of colon windows, 0.2 / 0.4 / 0.6 mm thick (1, 2 or 3 dimples inside) |
| `0-clip-test-shell.stl`, `0-clip-test-base.stl` | Print first: one clip and its groove |
| `1-shell-window-0.4.stl`, `1-shell-window-0.2.stl` | Shell, two window thicknesses. Print one |
| `2-base.stl` | Vented base with four clips |
| `clock-case.3mf` | Shell (0.4 mm) and base on one plate |
| `case.py` | Source, all sizes at the top: `python case.py OUTDIR` (needs `manifold3d`, `numpy`) |

- **Print:** as oriented (shell upside down, windows on the bed), no supports, 0.2 mm layers **and 0.2 mm first layer**, 3 walls.
- **Clips:** calculated, not tested: 0.65 mm bend, 1.7 % strain. Too loose or tight: change `HOOK` by 0.1.
- **Assembly:** tubes out, board into the shell with its tube side to the deck, press the base in until all four clips click, then plug the tubes in from above. Four stick-on rubber feet up to 10 mm.
- **Opening:** unplug, tubes out, then a flat screwdriver in the slots in the middle of the front and back edges.
- **Colon:** each LED has its own channel down to 0.1 mm above the board, with a 1.6 mm wall between them.
- **Depth:** allows L1 up to 7 mm tall and C19 of 6 mm diameter lying down (0.6 mm spare at L1). For an 8 mm C19 set `BOT = -12.6`.
- **170 V:** the adapter sockets sit about 8 mm below the deck. The base has no vents under the tube pins.
