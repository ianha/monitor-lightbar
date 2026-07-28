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
CHANNEL_DEPTH = 3.0             # recess depth; light protrudes ~6.4mm (LED face clear)

# Clamp: front wall + shelf + hinged rear arm
CLAMP_W = 160.0          # width of the front wall along the bar
FRONT_GAP = 0.5          # clearance between wall inner face and monitor front
LIP_DROP = 5.0           # front wall drop below the monitor top edge
                         # (keep <= your top bezel height so no pixels are covered)
MON_FRONT_Y = 26.0       # monitor front face position (fixed by wall geometry)
PAD_RECESS = 0.8         # felt/EVA pad recess depth on the front lip
SHELF = dict(y0=24.0, y1=36.0, z=6.0, w=70.0)  # rests on the monitor top

HINGE_Y, HINGE_Z = 32.0, 14.0    # hinge axis position
LUG_X0, LUG_X1, LUG_R = 24.0, 34.0, 5.5
PIN_R_LUG = 0.975        # filament pin: grips in the lugs (dia 1.95)
PIN_R_ARM = 1.175        # ...free in the arm boss (dia 2.35)

ARM_W2 = 22.0            # arm half-width
ARM_LEN = 62.0           # face length from the hinge axis
ARM_T = 5.0              # paddle thickness
ARM_FACE = 8.0           # contact face offset from the hinge axis (= boss radius)

# Print segmentation
CUT_X = 90.0             # bar is cut at +/- CUT_X -> center piece 180 wide
TONGUE = dict(len=8.0, w=22.0, h=8.0, clr=0.25)  # glue tongue at each joint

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
    # channel recess on the tilted facet
    mid, outward = facet_frame()
    cutter = trimesh.creation.box(extents=[CHANNEL_L, CHANNEL_W, 8.0])
    cutter.apply_transform(rotation_matrix(math.radians(TILT_DEG), [1, 0, 0]))
    c = mid + outward * (CHANNEL_DEPTH - 4.0)  # bite CHANNEL_DEPTH into the body
    cutter.apply_translation([0, c[0], c[1]])
    return difference(m, cutter)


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
    # shelf resting on the monitor top (sets the vertical datum)
    parts.append(box(
        s["w"], s["y1"] - s["y0"], s["z"],
        center=(0, (s["y0"] + s["y1"]) / 2, s["z"] / 2),
    ))
    # hinge lugs: disc around the pin + web down to the shelf
    lug_poly = sg.Point(HINGE_Y, HINGE_Z).buffer(LUG_R, quad_segs=FN // 4)
    lug_poly = lug_poly.union(sg.box(26.0, 0.0, HINGE_Y + 2.0, HINGE_Z))
    for sx in (1, -1):
        x0, x1 = sorted((sx * LUG_X0, sx * LUG_X1))
        parts.append(extrude_yz(lug_poly, x0, x1))
    clamp = union(*parts)

    cutters = []
    # swing clearance notch in the shelf top, under the arm boss
    cutters.append(box(46.0, 14.0, 2.2, center=(0, 30.0, s["z"] - 0.4)))
    # pin bore through the lugs (1.75 mm filament, light press fit)
    cutters.append(cylinder_x(PIN_R_LUG, -36.0, 36.0, HINGE_Y, HINGE_Z))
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
        sg.Point(0, 0).buffer(ARM_FACE, quad_segs=FN // 2), -ARM_W2, ARM_W2)
    blade = box(
        2 * ARM_W2, ARM_T, ARM_LEN,
        center=(0, -ARM_FACE + ARM_T / 2, -ARM_LEN / 2),
    )
    # rounded tip
    tip = cylinder_x(ARM_T / 2, -ARM_W2, ARM_W2,
                     -ARM_FACE + ARM_T / 2, -ARM_LEN)
    arm = union(boss, blade, tip)
    return difference(arm, cylinder_x(PIN_R_ARM, -ARM_W2 - 1, ARM_W2 + 1, 0, 0))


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
    # solid interior spot of the cross-section, above the channel floor
    return box(L, w, h, center=(cx, -2.0, 24.0))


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
                    dest="preview_thickness", type=float, default=24.0,
                    help="monitor thickness used ONLY to pose the arm in the "
                         "assembled preview; the printed parts fit ~10-60 mm")
    ap.add_argument("--out", default="output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    print(f"Building bar ({BAR_LEN} x {BAR_DEPTH} x {BAR_HEIGHT} mm)...")
    bar = make_bar()
    print("Building fixed clamp (wall + shelf + hinge lugs)...")
    fixed = union(bar, make_fixed_clamp())
    print("Building articulating arm...")
    arm = make_arm()

    assembled = union(fixed, place_arm(arm, args.preview_thickness))

    print("Splitting into printable segments...")
    center, left, right = split_for_print(fixed)

    exports = {
        "lightbar_assembled.stl": assembled,
        "lightbar_fixed.stl": fixed,
        "arm.stl": arm,
        "lights.stl": make_lights(),
        "print_center.stl": orient_for_print(center, "min_x"),
        "print_left.stl": orient_for_print(left, "min_x"),
        "print_right.stl": orient_for_print(right, "max_x"),
        "print_arm.stl": orient_arm_for_print(arm),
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
        hinge=(HINGE_Y, HINGE_Z), arm_face=ARM_FACE, arm_len=ARM_LEN,
        fit_range_mm=(10, 60), bar_len=BAR_LEN, tilt_deg=TILT_DEG,
        pin="1.75 mm filament, 72 mm long",
    )
    print("meta:", meta)


if __name__ == "__main__":
    main()
