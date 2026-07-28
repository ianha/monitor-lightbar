# Monitor Light Bar — BenQ Halo 2 style, for MCGOR magnetic lights

A minimal, 3D-printable monitor light bar modeled on the BenQ ScreenBar Halo 2
(front light only — no backlight), designed to carry **two MCGOR 10″
rechargeable magnetic under-cabinet lights** (254 × 40 × 9.4 mm) end-to-end.
**One print fits monitors from ~10 to ~60 mm thick** thanks to **two
articulated arms on a shared rear hinge**: a flat paddle that locks rigid
with a printed thumbscrew (the hard clamp), and a weighted counterweight
yoke that gravity-presses against the monitor's back panel (continuous
preload + counterbalance for the front bar), like the original ScreenBar's
weighted rear wing.

## How it works

- **Bar**: 530 × 52 × 36 mm, rounded Halo-style cross-section with a flat top.
  The underside is a facet tilted **20° forward** with a deep
  514 × 41 × 13 mm channel: the lights sit **fully recessed**, with a
  ~3.6 mm hood rim standing proud of the LED face all around. The bar acts
  as a hood — from the user's eye line the emitting face is hidden behind
  the front rim, so no direct glare; only the desk gets lit. Stick the
  **adhesive metal plates that come with the MCGOR lights** into the channel
  floor; the lights' built-in magnets snap them in place. Each light has a
  **thumb scoop** in the channel's rear rim (invisible from the front) —
  slip a fingertip under the light's rear edge to pry it out for USB-C
  charging.
- **Fixed clamp half**: a front wall drops 5 mm over the top bezel and a short
  shelf rests on the monitor's top surface, ending in two hinge lugs. Each
  lug carries a **bulbous belly** under the hinge whose lowest point is
  tangent to the monitor's top plane: on most monitors the hinge rests
  directly on the top back of the monitor (flush with the shelf, so nothing
  rocks), and on thinner monitors the back top corner nestles into the
  belly's rounded rear curve. The bar body sits ~2 mm *above* the screen's
  top edge — nothing is obstructed while the monitor is in use.
- **Articulating rear arm**: a single flat paddle (44 mm wide, 5 mm thick,
  rounded heel and tip). Gravity rests its face on the monitor's **back top
  edge**, and the contact point slides along the face as thickness changes
  (steep for thin monitors, nearly flat for thick ones).
- **Locking hinge (the hard clamp)**: the hinge axle is a **printed
  thumbscrew** — scalloped knob, smooth Ø7.8 shaft through the left lug and
  arm boss, and a coarse printed thread (Ø8 × 2.5 mm pitch) that screws into
  the right lug. Press the arm firmly against the monitor's back (compressing
  the felt) and tighten: the lug–boss–lug sandwich locks the arm angle rigid
  and the monitor is squeezed between the front lip and the arm. Hinge
  friction at hand-tight (~12 kg·cm) is several times the worst-case tipping
  load. No purchased hardware.
- **Weighted counterweight yoke (continuous press)**: a second articulated
  arm on the same hinge — two side plates flanking the locking arm, joined by
  a crossbar with a **bulbous rounded profile** and a **ballast pocket**
  (fill with a 10 mm steel rod, lead shot, or M6 nuts; tape over the
  opening). Gravity swings the crossbar's smooth front curve against the
  monitor's **back panel** at any thickness — tangent curve contact, no box
  edge digging in: ~10–150 gf of
  press per 100 g of ballast (growing with monitor thickness), and the mass
  hanging behind the monitor counterbalances part of the bar's forward
  moment. The crossbar orbits at a radius beyond the locking blade's tip, so
  the two arms can never collide. Its knuckles ride on two **spacer
  sleeves** over the shaft — the thumbscrew's clamp load runs lug → sleeve →
  boss, so locking the main arm never pinches the yoke; it stays free.

## Files

| File | Purpose |
|---|---|
| `output/print_left.stl`, `print_center.stl`, `print_right.stl` | Bar segments (split to fit a normal bed) |
| `output/print_arm.stl` | The articulating rear arm |
| `output/print_axle.stl` | The printed thumbscrew axle that locks the hinge |
| `output/print_yoke.stl` | The weighted counterweight yoke (fill its pocket with ballast) |
| `output/print_sleeve.stl` | Hinge spacer sleeve — **print 2** |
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
`TILT_DEG` (light aim), `ARM_LEN`, `THREAD`, hinge position.

## Printing

- **No supports on any part.** The three bar segments stand on their flat end
  faces (heights 183 / 180 / 183 mm — needs ≥185 mm Z; if your printer is
  shorter, lay the outer segments down and use supports). The arm prints
  **flat on its contact face** (its round hinge boss is tangent to that face,
  so the whole part lies flush). The axle prints **standing on its knob**, so
  the thread comes out clean. The yoke stands on its end faces (bores
  vertical); the ballast-pocket roof is a short bridge — any printer handles
  it. Sleeves print as-is (remember: two of them).
- PLA or PETG, 0.2 mm layers, 4 perimeters, 25–40 % infill, brim for the
  tall pieces. Print the **axle solid (100 % infill)** and at 0.15 mm layers
  if you can — it carries the clamping load.
- Thread clearance is 0.3 mm/side; if your printer runs tight, chase the lug
  thread by running the axle in and out a few times. The arm's bore (Ø8.6)
  swings freely on the Ø7.8 shaft.
- Bar joints are 22 × 8 mm tongues with 0.25 mm clearance — test-fit, then
  glue (CA or epoxy).

## Assembly

1. Glue left and right bar segments onto the center segment (tongues align).
2. Stick the MCGOR adhesive metal plates into the light channel recess.
3. Assemble the hinge in order: push the axle through the left lug, then
   slide on — sleeve, yoke knuckle (left), arm boss, yoke knuckle (right),
   sleeve — and screw the axle into the right lug. (Each sleeve sits inside
   a yoke knuckle bore.) Leave it loose so both arms swing.
3b. Drop ballast into the yoke's crossbar pocket (10 mm steel rod, lead
   shot, or a row of M6 nuts — 50–150 g) and tape over the opening. More
   ballast = firmer press and better counterbalance.
4. Put an adhesive **felt or EVA strip (2–3 mm)** in the front lip's recessed
   pocket, and one on the arm's contact face — this is the preload cushion as
   well as monitor protection.
5. Hook the clamp over the monitor top, front lip against the bezel, shelf
   on the top surface. Let the weighted yoke swing down until its crossbar
   rests against the back panel. Then swing the locking arm down, **press it
   firmly so the felt compresses**, and tighten the thumbscrew. The bar is
   now clamped by the locked arm AND continuously pressed by the yoke.
6. Snap the lights in, magnets down. Done — tap a light to turn it on.

## Sources used for dimensions

- [MCGOR 10″ light — Amazon](https://www.amazon.ca/dp/B0CSJRZS97) (254 × 40 × 9.4 mm, magnetic, USB-C)
- [BenQ ScreenBar Halo 2 — BenQ](https://www.benq.com/en-us/lighting/monitor-light/screenbar-halo-2.html), [How-To Geek review](https://www.howtogeek.com/benq-screenbar-halo-2-review/) (~50 cm bar, clamp for 4–60 mm monitors)
