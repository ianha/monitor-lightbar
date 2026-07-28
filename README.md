# Monitor Light Bar — BenQ Halo 2 style, for MCGOR magnetic lights

A minimal, 3D-printable monitor light bar modeled on the BenQ ScreenBar Halo 2
(front light only — no backlight), designed to carry **two MCGOR 10″
rechargeable magnetic under-cabinet lights** (254 × 40 × 9.4 mm) end-to-end.

## How it works

- **Bar**: 530 × 52 × 36 mm, rounded Halo-style cross-section with a flat top.
  The underside is a facet tilted **20° forward** with a recessed
  514 × 41 × 3 mm channel. Stick the **adhesive metal plates that come with
  the MCGOR lights** into the channel floor; the lights' built-in magnets snap
  them in place, aimed down at your desk (no glare at eye level). Pop a light
  off any time to recharge it over USB-C.
- **Clamp**: Halo-style center saddle (160 mm wide). A front wall drops 5 mm
  over the top bezel, a bridge rests on the monitor's top surface, and a rear
  wing hangs 48 mm down the back. The bar body sits ~2 mm **above** the top
  edge of the screen — nothing is obstructed while the monitor is in use.
- Nominal fit is a **24 mm-thick monitor** (measured at the top edge, front
  face to back face). Regenerate for your monitor — see below.

## Files

| File | Purpose |
|---|---|
| `output/print_left.stl`, `print_center.stl`, `print_right.stl` | The three print-ready segments (bar is split to fit a normal bed) |
| `output/lightbar_assembled.stl` | Full assembled model (reference / viewing) |
| `lightbar_viewer.html` | Interactive 3D preview — open in any browser (needs internet for the three.js CDN) |
| `lightbar.py` | Parametric generator (source of truth) |
| `make_viewer.py` | Rebuilds the HTML viewer from the STLs |

## Fit it to *your* monitor (important)

Measure your monitor's thickness at the top edge in mm, then:

```bash
python3 -m venv venv && ./venv/bin/pip install trimesh manifold3d shapely numpy
./venv/bin/python lightbar.py --monitor-thickness <YOUR_MM>
./venv/bin/python make_viewer.py
```

Other tunables at the top of `lightbar.py`: `LIP_DROP` (keep ≤ your top-bezel
height so no pixels are covered), `TILT_DEG` (light aim), `REAR_DROP`,
clearances.

## Printing

- All three segments are **pre-oriented standing on their flat end faces** —
  every wall prints vertically, **no supports needed**. Heights: 183 / 180 /
  183 mm (needs ≥185 mm Z; if your printer is shorter, lay the outer segments
  down and use supports).
- Suggested: PETG or PLA, 0.2 mm layers, 4 perimeters, 25–40 % infill
  (stiffness matters more than weight here), brim for the tall pieces.
- The joints are 22 × 8 mm tongues with 0.25 mm clearance — test-fit, then
  glue (CA for PLA, or epoxy).

## Assembly

1. Glue left and right segments onto the center segment (tongues align them).
2. Stick the MCGOR adhesive metal plates into the channel recess.
3. Put adhesive **felt or 2 mm EVA foam strips** in the two shallow pockets on
   the clamp's gripping faces (front lip inner face + rear wing inner face) —
   this is what makes it snug and protects the monitor finish, exactly like
   the Halo's rubber pads.
4. Hook the saddle over the top of the monitor, front lip against the bezel.
5. Snap the lights in, magnets down. Done — tap a light to turn it on.

## Sources used for dimensions

- [MCGOR 10″ light — Amazon](https://www.amazon.ca/dp/B0CSJRZS97) (254 × 40 × 9.4 mm, magnetic, USB-C)
- [BenQ ScreenBar Halo 2 — BenQ](https://www.benq.com/en-us/lighting/monitor-light/screenbar-halo-2.html), [How-To Geek review](https://www.howtogeek.com/benq-screenbar-halo-2-review/) (~50 cm bar, clamp for 4–60 mm monitors)
