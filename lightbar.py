#!/usr/bin/env python3
"""
Monitor light bar in the style of the BenQ ScreenBar Halo 2 (no backlight),
designed to host two MCGOR 10" magnetic under-cabinet lights (254 x 40 x 9.4
mm) sitting end-to-end in a recessed, forward-tilted channel.

Clamp: a fixed front wall + short top shelf, and a minimal ARTICULATING REAR
ARM -- a flat paddle hinged on a 1.75 mm filament pin. Flip the paddle over
the monitor's back and gravity rests its face on the back top edge; the
contact point simply slides along the face as monitor thickness changes, so
one print fits ~10-60 mm monitors. No teeth, no springs, no hardware.

Coordinate system (assembled model):
  X = along the bar (0 at center)
  Y = depth (negative = toward the user / front, positive = toward monitor back)
  Z = up (0 = top surface of the monitor)

The monitor's front face is at y = MON_FRONT_Y, its top surface at z = 0.
The bar hangs entirely in front of and above the top edge of the screen, so it
obstructs nothing while in use.

Requires: trimesh, manifold3d, shapely, numpy

Usage:
  python3 lightbar.py --preview-thickness 24
"""

import argparse
import math
import os

import numpy as np
import shapely.geometry as sg
import trimesh
from trimesh.transformations import rotation_matrix

# ----------------------------------------------------------------------------
# Parameters (mm)
# ----------------------------------------------------------------------------

# MCGOR 10" light: 254 L x 40 W x 9.4 T, magnetic back
LIGHT_L, LIGHT_W, LIGHT_T = 254.0, 40.0, 9.4

BAR_LEN = 530.0          # overall bar length (Halo 2 is ~500 wide; we need 2x254 lights)
BAR_DEPTH = 52.0         # cross-section depth (y)
BAR_HEIGHT = 36.0        # cross-section height (z) at the front
TILT_DEG = 20.0          # light channel tilt: 20 deg forward of straight-down
CORNER_R = 4.5           # cross-section corner rounding

CHANNEL_L = 2 * LIGHT_L + 6.0   # 514: both lights end-to-end + clearance
CHANNEL_W = LIGHT_W + 1.0       # 41
CHANNEL_DEPTH = 13.0            # deep recess: the light (9.4 thick) sits fully
                                # inside with a ~3.6mm hood rim above its LED
                                # face, so the bar shields the user's eyes
                                # from direct glare
SCOOP_R = 9.0                   # thumb scoops in the rear rim (one per light)
                                # to pry the recessed lights out for charging

# Clamp: front wall + shelf + hinged rear arm
CLAMP_W = 160.0          # width of the front wall along the bar
FRONT_GAP = 0.5          # clearance between wall inner face and monitor front
LIP_DROP = 5.0           # front wall drop below the monitor top edge
                         # (keep <= your top bezel height so no pixels are covered)
MON_FRONT_Y = 26.0       # monitor front face position (fixed by wall geometry)
PAD_RECESS = 0.8         # felt/EVA pad recess depth on the front lip
SHELF = dict(y0=24.0, y1=36.0, z=6.0, w=56.0)  # rests on the monitor top

# Locking hinge: the arm swings freely to any monitor thickness, then a
# printed thumbscrew axle (knob | smooth shaft | coarse thread into the far
# lug) squeezes the lug-boss-lug sandwich and locks the arm angle rigid.
# Push the arm snug against the monitor back (compressing the felt pad),
# tighten the knob, and the clamp is a preloaded rigid claw.
HINGE_Y, HINGE_Z = 36.0, 14.0    # hinge axis position
LUG_R = 9.0
LUG_PLAIN = (-30.0, -24.0)       # left lug: plain bore for the shaft
LUG_THREAD = (24.0, 34.0)        # right lug: internally threaded
BORE_R = 4.15                    # plain bores (shaft is r 3.9)
THREAD = dict(r_min=3.0, r_max=4.0, pitch=2.5, clr=0.3)
KNOB_R, KNOB_L = 10.0, 8.0       # thumbscrew head (kept clear of wall/shelf)

ARM_W2 = 11.0            # locking-arm blade half-width
ARM_BOSS_W2 = 11.9       # locking-arm hinge boss half-width
ARM_BORE_R = 4.3
ARM_LEN = 62.0           # face length from the hinge axis
ARM_T = 5.0              # paddle thickness
ARM_FACE = 8.0           # contact face offset from the hinge axis (= boss radius)

# Weighted counterweight yoke: a second articulated arm on the SAME hinge.
# Two side plates flank the locking arm and join at a ballast-filled crossbar
# whose face gravity presses against the monitor's back panel - continuous
# preload at any thickness, plus counterweight for the front bar. Its
# knuckles ride on spacer SLEEVES over the shaft: the thumbscrew's clamp load
# runs lug -> sleeve -> boss, so locking the main arm never pinches the yoke.
YOKE_K0, YOKE_K1 = 12.4, 22.4    # knuckle plate span, each side
YOKE_KNUCKLE_R = 8.0
YOKE_BORE_R = 5.8                # rides the sleeve (r 5.5)
YOKE_PLATE = dict(y0=1.0, y1=9.0, z_top=-6.0, z_bot=-66.0)
YOKE_BAR = dict(y0=-7.0, y1=11.0, r0=64.0, r1=80.0)  # crossbar (front face -7)
YOKE_BAR_R = 3.5         # front rounding of the crossbar profile: a smooth
                         # curve (not a box edge) rests on the monitor's back.
                         # The front crown stays at y0 - pushing it further
                         # forward would flip the gravity-press on thin
                         # monitors - so the bulb grows rearward/outward:
YOKE_BULB = dict(y=5.0, r=-74.0, rad=10.0)   # blended rear bulb
YOKE_POCKET = dict(w2=18.5, y0=-3.0, y1=15.5, r0=66.0, r1=78.0)
SLEEVE = dict(r_out=5.5, r_in=4.1, len=12.05)

# Print segmentation
CUT_X = 90.0             # bar is cut at +/- CUT_X -> center piece 180 wide
TONGUE = dict(len=8.0, w=14.0, h=6.0, clr=0.25)  # glue tongue at each joint

FN = 64  # arc resolution


def boolean(op, meshes):
    return trimesh.boolean.boolean_manifold(meshes, operation=op)


def union(*m):
    return boolean("union", list(m))


def difference(a, *cutters):
    return boolean("difference", [a, *cutters])


def intersection(a, b):
    return boolean("intersection", [a, b])


def box(sx, sy, sz, center=(0, 0, 0)):
    b = trimesh.creation.box(extents=[sx, sy, sz])
    b.apply_translation(center)
    return b


def extrude_yz(poly, x0, x1):
    """Extrude a shapely polygon in the (y, z) plane along X from x0 to x1."""
    m = trimesh.creation.extrude_polygon(poly, height=x1 - x0)
    M = np.array([
        [0, 0, 1, x0],
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1.0],
    ])
    m.apply_transform(M)
    return m


def cylinder_x(r, x0, x1, y, z):
    c = trimesh.creation.cylinder(radius=r, height=x1 - x0, sections=FN)
    c.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
    c.apply_translation([(x0 + x1) / 2, y, z])
    return c


def thread_solid(r_min, r_max, pitch, length, lead_in=True, seg=64, spp=12):
    """Watertight coarse-thread solid along +Z from 0 to length (triangular
    profile, printable). With lead_in, the crest fades to r_min at both ends
    (external threads); without, full grooves run out both ends (for cutting
    internal threads)."""
    rows = max(2, int(length / pitch * spp)) + 1
    verts, faces = [], []
    for i in range(rows):
        z = length * i / (rows - 1)
        if lead_in:
            t = max(0.0, min(1.0, z / (0.8 * pitch),
                             (length - z) / (0.8 * pitch)))
        else:
            t = 1.0
        for j in range(seg):
            ang = 2 * math.pi * j / seg
            phase = (z / pitch - j / seg) % 1.0
            prof = 1.0 - 2.0 * abs(phase - 0.5)
            r = r_min + (r_max - r_min) * prof * t
            verts.append((r * math.cos(ang), r * math.sin(ang), z))
    for i in range(rows - 1):
        for j in range(seg):
            a = i * seg + j
            b = i * seg + (j + 1) % seg
            c = a + seg
            d = b + seg
            faces += [(a, b, d), (a, d, c)]
    vb = len(verts); verts.append((0, 0, 0))
    vt = len(verts); verts.append((0, 0, length))
    base = (rows - 1) * seg
    for j in range(seg):
        faces.append((vb, (j + 1) % seg, j))
        faces.append((vt, base + j, base + (j + 1) % seg))
    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces),
                        process=True)
    m.fix_normals()
    return m


def thread_x(r_min, r_max, pitch, x0, x1, y, z, lead_in=True):
    m = thread_solid(r_min, r_max, pitch, x1 - x0, lead_in=lead_in)
    m.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
    m.apply_translation([x0, y, z])
    return m


# ----------------------------------------------------------------------------
# Bar body (unchanged from v1)
# ----------------------------------------------------------------------------

def bar_cross_section():
    """Rounded cross-section polygon in (y, z). Flat top, bottom face tilted
    TILT_DEG so the light channel aims forward-down like the Halo 2 diffuser."""
    y0, y1 = -BAR_DEPTH + 22.0, 22.0          # y in [-30, 22]
    z_top = BAR_HEIGHT
    z_rear_bottom = BAR_DEPTH * math.tan(math.radians(TILT_DEG))
    pts = [(y0, 0.0), (y0, z_top), (y1, z_top), (y1, z_rear_bottom)]
    poly = sg.Polygon(pts)
    poly = poly.buffer(-CORNER_R, join_style=2).buffer(
        CORNER_R, join_style=1, quad_segs=FN // 4
    )
    return poly


def facet_frame():
    """Return (midpoint yz, outward normal yz) of the tilted bottom face."""
    t = math.radians(TILT_DEG)
    y0, y1 = -BAR_DEPTH + 22.0, 22.0
    p_front = np.array([y0, 0.0])
    p_rear = np.array([y1, BAR_DEPTH * math.tan(t)])
    mid = (p_front + p_rear) / 2
    outward = np.array([math.sin(t), -math.cos(t)])    # down & forward
    return mid, outward


def make_bar():
    m = extrude_yz(bar_cross_section(), -BAR_LEN / 2, BAR_LEN / 2)
    # deep hooded channel recess on the tilted facet
    mid, outward = facet_frame()
    cutter = trimesh.creation.box(
        extents=[CHANNEL_L, CHANNEL_W, 2 * CHANNEL_DEPTH])
    cutter.apply_transform(rotation_matrix(math.radians(TILT_DEG), [1, 0, 0]))
    cutter.apply_translation([0, mid[0], mid[1]])
    cutters = [cutter]
    # thumb scoops in the rear rim, one per light, to pry the lights out
    t = math.radians(TILT_DEG)
    along = np.array([math.cos(t), math.sin(t)])
    sc = mid + along * (CHANNEL_W / 2 - 2.0)
    for sx in (1, -1):
        cyl = trimesh.creation.cylinder(radius=SCOOP_R, height=40.0,
                                        sections=FN)
        cyl.apply_transform(rotation_matrix(t, [1, 0, 0]))
        cyl.apply_translation([sx * (LIGHT_L / 2 + 1.0), sc[0], sc[1]])
        cutters.append(cyl)
    return difference(m, *cutters)


def make_lights():
    """Two MCGOR lights snapped into the channel (for visualization)."""
    mid, outward = facet_frame()
    meshes = []
    for sx in (-1, 1):
        li = trimesh.creation.box(extents=[LIGHT_L, LIGHT_W, LIGHT_T])
        li.apply_transform(rotation_matrix(math.radians(TILT_DEG), [1, 0, 0]))
        c = mid + outward * (LIGHT_T / 2 - CHANNEL_DEPTH)
        li.apply_translation([sx * (LIGHT_L / 2 + 1.0), c[0], c[1]])
        meshes.append(li)
    return union(*meshes)


# ----------------------------------------------------------------------------
# Clamp: wall + shelf + hinge lugs (fixed), articulating arm (separate)
# ----------------------------------------------------------------------------

def make_fixed_clamp():
    wall_inner = MON_FRONT_Y - FRONT_GAP
    s = SHELF
    parts = []
    # front wall: bar rear face down past the top edge (rests near the bezel)
    parts.append(box(
        CLAMP_W, wall_inner - 18.5, BAR_HEIGHT + LIP_DROP,
        center=(0, (18.5 + wall_inner) / 2, (BAR_HEIGHT - LIP_DROP) / 2),
    ))
    # shelf resting on the monitor top (sets the vertical datum); narrow
    # enough that the thumbscrew knob clears it
    parts.append(box(
        s["w"], s["y1"] - s["y0"], s["z"],
        center=(0, (s["y0"] + s["y1"]) / 2, s["z"] / 2),
    ))
    # hinge lugs: disc around the axle + web down to the shelf, plus a
    # bulbous belly under the hinge whose lowest point is tangent to the
    # monitor top plane: thick monitors rest flush against it (co-planar
    # with the shelf), and thinner monitors' back top corner nestles into
    # its rounded rear curve - the hinge rests on the back of the monitor.
    lug_poly = sg.Point(HINGE_Y, HINGE_Z).buffer(LUG_R, quad_segs=FN // 4)
    lug_poly = lug_poly.union(sg.box(28.0, 0.0, HINGE_Y + 8.0, HINGE_Z))
    belly = sg.Point(HINGE_Y + 4.0, 9.0).buffer(9.0, quad_segs=FN // 4)
    lug_poly = lug_poly.union(belly)
    # smooth the concave junctions so the belly reads as one rounded form
    lug_poly = lug_poly.buffer(1.5, quad_segs=FN // 4).buffer(
        -1.5, quad_segs=FN // 4)
    for x0, x1 in (LUG_PLAIN, LUG_THREAD):
        parts.append(extrude_yz(lug_poly, x0, x1))
    clamp = union(*parts)

    cutters = []
    # swing clearance notch in the shelf top, under the arm boss and yoke
    # knuckles (both swing on r8 bodies about the hinge axis)
    cutters.append(box(2 * (YOKE_K1 + 1.5), 7.0, 1.4,
                       center=(0, s["y1"] - 3.0, s["z"] - 0.2)))
    # plain bore through the left lug (and boss travel), threaded right lug
    cutters.append(cylinder_x(BORE_R, LUG_PLAIN[0] - 1, LUG_THREAD[0] - 1,
                              HINGE_Y, HINGE_Z))
    t = THREAD
    cutters.append(thread_x(t["r_min"] + t["clr"], t["r_max"] + t["clr"],
                            t["pitch"], LUG_THREAD[0] - 0.5, LUG_THREAD[1] + 0.5,
                            HINGE_Y, HINGE_Z, lead_in=False))
    # felt-pad recess on the front lip's inner face
    cutters.append(box(
        CLAMP_W - 20, PAD_RECESS * 2, 4.0,
        center=(0, wall_inner, -(LIP_DROP / 2 + 0.5)),
    ))
    return difference(clamp, *cutters)


def make_arm():
    """Articulating rear arm in LOCAL coordinates: hinge axis = X axis through
    the origin, paddle hanging straight down (-Z), contact face at
    y = -ARM_FACE (tangent to the round boss)."""
    boss = extrude_yz(
        sg.Point(0, 0).buffer(ARM_FACE, quad_segs=FN // 2),
        -ARM_BOSS_W2, ARM_BOSS_W2)
    blade = box(
        2 * ARM_W2, ARM_T, ARM_LEN,
        center=(0, -ARM_FACE + ARM_T / 2, -ARM_LEN / 2),
    )
    # rounded tip
    tip = cylinder_x(ARM_T / 2, -ARM_W2, ARM_W2,
                     -ARM_FACE + ARM_T / 2, -ARM_LEN)
    arm = union(boss, blade, tip)
    return difference(arm, cylinder_x(ARM_BORE_R, -ARM_BOSS_W2 - 1,
                                      ARM_BOSS_W2 + 1, 0, 0))


def make_axle():
    """Printed thumbscrew axle, in GLOBAL coordinates at the hinge: knob head,
    smooth shaft through left lug + arm boss, coarse thread into the right
    lug. Tightening locks the arm angle rigid."""
    t = THREAD
    head = cylinder_x(KNOB_R, LUG_PLAIN[0] - KNOB_L, LUG_PLAIN[0],
                      HINGE_Y, HINGE_Z)
    # grip scallops around the knob rim
    scallops = []
    for k in range(8):
        a = 2 * math.pi * k / 8
        scallops.append(cylinder_x(
            2.4, LUG_PLAIN[0] - KNOB_L - 1, LUG_PLAIN[0] + 1,
            HINGE_Y + (KNOB_R + 1.4) * math.cos(a),
            HINGE_Z + (KNOB_R + 1.4) * math.sin(a)))
    head = difference(head, *scallops)
    shaft = cylinder_x(3.9, LUG_PLAIN[0] - 1, LUG_THREAD[0] + 0.5,
                       HINGE_Y, HINGE_Z)
    thread = thread_x(t["r_min"], t["r_max"], t["pitch"],
                      LUG_THREAD[0], LUG_THREAD[1] + 0.4,
                      HINGE_Y, HINGE_Z, lead_in=True)
    return union(head, shaft, thread)


def make_sleeve():
    """Spacer sleeve (print 2): carries the thumbscrew's clamp load from lug
    to arm boss while the yoke knuckle swings freely around it."""
    s = SLEEVE
    c = trimesh.creation.cylinder(radius=s["r_out"], height=s["len"],
                                  sections=FN)
    bore = trimesh.creation.cylinder(radius=s["r_in"], height=s["len"] + 2,
                                     sections=FN)
    ring = difference(c, bore)
    ring.apply_translation([0, 0, s["len"] / 2])
    return ring


def make_yoke():
    """Weighted counterweight arm in LOCAL coordinates (hinge axis = X axis
    through the origin, hanging straight down at rest). U-shaped: knuckle
    plates outboard of the locking arm, crossbar with ballast pocket at a
    radius beyond the locking blade's sweep, so the two arms never collide."""
    p, b, k = YOKE_PLATE, YOKE_BAR, YOKE_POCKET
    parts = []
    knuckle_poly = sg.Point(0, 0).buffer(YOKE_KNUCKLE_R, quad_segs=FN // 2)
    plate_poly = sg.box(p["y0"], p["z_bot"], p["y1"], p["z_top"])
    for sx in (1, -1):
        x0, x1 = sorted((sx * YOKE_K0, sx * YOKE_K1))
        parts.append(extrude_yz(knuckle_poly.union(plate_poly), x0, x1))
    # crossbar with a bulbous rounded profile: its front curve rests on the
    # monitor's back panel with a smooth tangent contact at any swing angle,
    # and a fat rear bulb adds volume (and ballast capacity) behind it
    rr = YOKE_BAR_R
    bar_poly = sg.box(b["y0"] + rr, -b["r1"] + rr,
                      b["y1"] - rr, -b["r0"] - rr).buffer(
        rr, quad_segs=FN // 4)
    bulb = sg.Point(YOKE_BULB["y"], YOKE_BULB["r"]).buffer(
        YOKE_BULB["rad"], quad_segs=FN // 4)
    bar_poly = bar_poly.union(bulb).buffer(1.2, quad_segs=FN // 4).buffer(
        -1.2, quad_segs=FN // 4)
    parts.append(extrude_yz(bar_poly, -YOKE_K1, YOKE_K1))
    yoke = union(*parts)
    cutters = [
        # ballast pocket, opening on the rear face (tape over after filling)
        box(2 * k["w2"], k["y1"] - k["y0"], k["r1"] - k["r0"],
            center=(0, (k["y0"] + k["y1"]) / 2, -(k["r0"] + k["r1"]) / 2)),
        cylinder_x(YOKE_BORE_R, -YOKE_K1 - 1, YOKE_K1 + 1, 0, 0),
    ]
    return difference(yoke, *cutters)


def yoke_angle(mon_t):
    """Resting rotation of the yoke when its crossbar's rounded front curve
    presses the monitor's back panel (contact on the front-top corner arc)."""
    dy = mon_t - (HINGE_Y - MON_FRONT_Y)
    cy = -YOKE_BAR["y0"] - YOKE_BAR_R          # arc center, forward of axis
    cr = YOKE_BAR["r0"] + YOKE_BAR_R           # arc center, radial
    c = math.hypot(cy, cr)
    return math.atan2(cy, cr) + math.asin((dy - YOKE_BAR_R) / c)


def place_yoke(yoke, mon_t):
    m = yoke.copy()
    m.apply_transform(rotation_matrix(yoke_angle(mon_t), [1, 0, 0]))
    m.apply_translation([0, HINGE_Y, HINGE_Z])
    return m


def sleeves_in_place():
    out = []
    for sx in (1, -1):
        s = make_sleeve()
        s.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
        x0 = min(sx * ARM_BOSS_W2, sx * (ARM_BOSS_W2 + SLEEVE["len"]))
        s.apply_translation([x0, HINGE_Y, HINGE_Z])
        out.append(s)
    return union(*out)


def arm_angle(mon_t):
    """Resting rotation of the arm (about +X, from hanging straight down) when
    its face lies on the back top edge of a monitor mon_t thick."""
    yc = MON_FRONT_Y + mon_t
    dy = yc - HINGE_Y
    d = math.hypot(dy, HINGE_Z)
    return math.atan2(dy, HINGE_Z) + math.asin(ARM_FACE / d)


def place_arm(arm, mon_t):
    m = arm.copy()
    m.apply_transform(rotation_matrix(arm_angle(mon_t), [1, 0, 0]))
    m.apply_translation([0, HINGE_Y, HINGE_Z])
    return m


# ----------------------------------------------------------------------------
# Segmentation for printing
# ----------------------------------------------------------------------------

def tongue_box(x_face, sign, grow=0.0):
    """Tongue protruding from a cut face toward the center. sign=+1 means the
    tongue extends in +x from x_face."""
    L = TONGUE["len"] + grow
    w = TONGUE["w"] + 2 * grow
    h = TONGUE["h"] + 2 * grow
    cx = x_face + sign * (L / 2 - grow / 2)
    # solid interior spot of the cross-section, above the deep channel floor
    return box(L, w, h, center=(cx, 0.0, 31.5))


def split_for_print(assembled):
    big = 1000.0
    center = intersection(assembled, box(2 * CUT_X, big, big, center=(0, 0, 0)))
    left = intersection(
        assembled, box(big, big, big, center=(-CUT_X - big / 2, 0, 0)))
    right = intersection(
        assembled, box(big, big, big, center=(CUT_X + big / 2, 0, 0)))

    clr = TONGUE["clr"]
    center = difference(
        center,
        tongue_box(-CUT_X, +1, grow=clr),
        tongue_box(+CUT_X, -1, grow=clr),
    )
    left = union(left, tongue_box(-CUT_X, +1))
    right = union(right, tongue_box(+CUT_X, -1))
    return center, left, right


def orient_for_print(mesh, stand_on="min_x"):
    """Stand a segment on one of its flat cut/end faces (X faces) so every
    extruded feature prints as vertical walls - no supports needed."""
    m = mesh.copy()
    if stand_on == "min_x":
        m.apply_transform(rotation_matrix(math.radians(-90), [0, 1, 0]))
    else:
        m.apply_transform(rotation_matrix(math.radians(90), [0, 1, 0]))
    return drop_to_bed(m)


def orient_arm_for_print(arm):
    """Lie the arm contact-face-down: the flat face and the boss tangent make
    one plane, so it prints flat with zero overhangs (pin bore is a horizontal
    tunnel; ream with a 2 mm bit or the pin itself)."""
    m = arm.copy()
    m.apply_transform(rotation_matrix(math.radians(90), [1, 0, 0]))
    return drop_to_bed(m)


def drop_to_bed(m):
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    return m


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-thickness", "--monitor-thickness",
                    dest="preview_thickness", type=float, default=25.0,
                    help="monitor thickness used ONLY to pose the arm in the "
                         "assembled preview; the printed parts fit ~10-60 mm")
    ap.add_argument("--out", default="output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    print(f"Building bar ({BAR_LEN} x {BAR_DEPTH} x {BAR_HEIGHT} mm)...")
    bar = make_bar()
    print("Building fixed clamp (wall + shelf + threaded hinge lugs)...")
    fixed = union(bar, make_fixed_clamp())
    print("Building articulating arm, weighted yoke, and thumbscrew axle...")
    arm = make_arm()
    yoke = make_yoke()
    axle = make_axle()

    assembled = union(fixed, place_arm(arm, args.preview_thickness),
                      place_yoke(yoke, args.preview_thickness),
                      axle, sleeves_in_place())

    print("Splitting into printable segments...")
    center, left, right = split_for_print(fixed)

    exports = {
        "lightbar_assembled.stl": assembled,
        "lightbar_fixed.stl": fixed,
        "arm.stl": arm,
        "yoke.stl": yoke,
        "axle.stl": axle,
        "lights.stl": make_lights(),
        "print_center.stl": orient_for_print(center, "min_x"),
        "print_left.stl": orient_for_print(left, "min_x"),
        "print_right.stl": orient_for_print(right, "max_x"),
        "print_arm.stl": orient_arm_for_print(arm),
        "print_yoke.stl": orient_for_print(yoke, "min_x"),
        "print_axle.stl": orient_for_print(axle, "min_x"),
        "print_sleeve.stl": make_sleeve(),
    }
    for name, m in exports.items():
        path = os.path.join(args.out, name)
        m.export(path)
        lo, hi = m.bounds
        size = hi - lo
        print(f"  {name:26s} {size[0]:6.1f} x {size[1]:6.1f} x {size[2]:6.1f} mm"
              f"  ({len(m.faces)} tris, watertight={m.is_watertight})")

    meta = dict(
        preview_thickness=args.preview_thickness,
        arm_angle_deg=round(math.degrees(arm_angle(args.preview_thickness)), 1),
        yoke_angle_deg=round(math.degrees(yoke_angle(args.preview_thickness)), 1),
        hinge=(HINGE_Y, HINGE_Z), arm_face=ARM_FACE, arm_len=ARM_LEN,
        fit_range_mm=(10, 60), bar_len=BAR_LEN, tilt_deg=TILT_DEG,
        lock="printed thumbscrew axle, thread d8 x p2.5 into right lug",
        counterweight="yoke crossbar with ballast pocket, print 2 sleeves",
    )
    print("meta:", meta)


if __name__ == "__main__":
    main()
