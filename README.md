# Monitor Light Bar — BenQ Halo 2 style, for MCGOR magnetic lights

A minimal, 3D-printable monitor light bar modeled on the BenQ ScreenBar Halo 2
(front light only — no backlight), designed to carry **two MCGOR 10″
rechargeable magnetic under-cabinet lights** (254 × 40 × 9.4 mm) end-to-end.
**One print fits monitors from ~10 to ~60 mm thick** thanks to an
**articulating rear arm** — a flat paddle on a hinge, like the original
ScreenBar's pivoting rear wing.

## How it works

- **Bar**: 530 × 52 × 36 mm, rounded Halo-style cross-section with a flat top.
  The underside is a facet tilted **20° forward** with a recessed
  514 × 41 × 3 mm channel. Stick the **adhesive metal plates that come with
  the MCGOR lights** into the channel floor; the lights' built-in magnets snap
  them in place, aimed down at your desk (no glare at eye level). Pop a light
  off any time to recharge it over USB-C.
- **Fixed clamp half**: a front wall drops 5 mm over the top bezel and a short
  70 × 12 mm shelf rests on the monitor's top surface, ending in two hinge
  lugs. The bar body sits ~2 mm *above* the screen's top edge — nothing is
  obstructed while the monitor is in use.
- **Articulating rear arm**: a single flat paddle (44 mm wide, 5 mm thick,
  rounded heel and tip) hinged on a **72 mm piece of 1.75 mm filament** — no
  other hardware. Flip it over the monitor's back and let go: gravity rests
  its flat face on the monitor's **back top edge**, and the contact point
  simply slides along the face as monitor thickness changes. Thin monitor →
  arm hangs steep; thick monitor → arm lies nearly flat. Its weight always
  acts behind the hinge, so it self-closes onto the edge and doubles as a
  small counterweight. At rest (off the monitor) it folds forward against the
  shelf edge.

## Files

| File | Purpose |
|---|---|
| `output/print_left.stl`, `print_center.stl`, `print_right.stl` | Bar segments (split to fit a normal bed) |
| `output/print_arm.stl` | The articulating rear arm |
| `output/lightbar_assembled.stl` | Full assembled model (reference) |
| `lightbar_viewer.html` | Interactive 3D preview — drag the **monitor thickness slider (10–60 mm)** to watch the arm articulate. Needs internet for the three.js CDN |
| `lightbar.py` | Parametric generator (source of truth) |
| `make_viewer.py` | Rebuilds the HTML viewer from the STLs |

Regenerate everything with:

```bash
python3 -m venv venv && ./venv/bin/pip install trimesh manifold3d shapely numpy
./venv/bin/python lightbar.py && ./venv/bin/python make_viewer.py
```

(`--preview-thickness` only poses the arm in the assembled preview — the
printed parts themselves are universal.) Tunables at the top of `lightbar.py`:
`LIP_DROP` (keep ≤ your top-bezel height so no pixels are covered),
`TILT_DEG` (light aim), `ARM_LEN`, hinge position.

## Printing

- **No supports on any part.** The three bar segments stand on their flat end
  faces (heights 183 / 180 / 183 mm — needs ≥185 mm Z; if your printer is
  shorter, lay the outer segments down and use supports). The arm prints
  **flat on its contact face** (its round hinge boss is tangent to that face,
  so the whole part lies flush; the print is 16 mm tall).
- PLA or PETG, 0.2 mm layers, 4 perimeters, 25–40 % infill, brim for the
  tall pieces. Print the arm at **higher infill (50 %+)** — a little extra
  mass improves its grip and counterweight effect.
- The pin bore prints as a small horizontal tunnel: ream it with a 2 mm bit
  or by pushing the filament pin through a few times. Lug bores (Ø1.95) grip
  the pin; the arm bore (Ø2.35) swings free.
- Bar joints are 22 × 8 mm tongues with 0.25 mm clearance — test-fit, then
  glue (CA or epoxy).

## Assembly

1. Glue left and right bar segments onto the center segment (tongues align).
2. Stick the MCGOR adhesive metal plates into the light channel recess.
3. Set the arm's boss between the hinge lugs and push a straight **72 mm
   length of 1.75 mm filament** through lug → arm → lug. Trim flush; a drop
   of CA on each lug end (not the arm!) locks the pin.
4. Put an adhesive **felt or EVA strip** in the front lip's recessed pocket,
   and one on the arm's contact face — protects the monitor and adds grip.
5. Hook the clamp over the monitor top, front lip against the bezel, shelf on
   the top surface, then flip the arm back over the monitor and let it rest
   on the back edge.
6. Snap the lights in, magnets down. Done — tap a light to turn it on.

## Sources used for dimensions

- [MCGOR 10″ light — Amazon](https://www.amazon.ca/dp/B0CSJRZS97) (254 × 40 × 9.4 mm, magnetic, USB-C)
- [BenQ ScreenBar Halo 2 — BenQ](https://www.benq.com/en-us/lighting/monitor-light/screenbar-halo-2.html), [How-To Geek review](https://www.howtogeek.com/benq-screenbar-halo-2-review/) (~50 cm bar, clamp for 4–60 mm monitors)
