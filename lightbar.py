#!/usr/bin/env python3
"""
Monitor light bar in the style of the BenQ ScreenBar Halo 2 (no backlight),
designed to host two MCGOR 10" magnetic under-cabinet lights (254 x 40 x 9.4 mm)
sitting end-to-end in a recessed, forward-tilted channel.

Coordinate system (assembled model):
  X = along the bar (0 at center)
  Y = depth (negative = toward the user / front, positive = toward monitor back)
  Z = up (0 = top surface of the monitor)

The monitor's front face is at y = MON_FRONT_Y, its top surface at z = 0.
The bar hangs entirely in front of and above the top edge of the screen, so it
obstructs nothing while in use.

Requires: trimesh, manifold3d, shapely, numpy  (see venv used by generate.sh)

Usage:
  python3 lightbar.py --monitor-thickness 24
"""

import argparse
import math
import os

import numpy as np
import shapely.geometry as sg
import trimesh
from trimesh.transformations import rotation_matrix, translation_matrix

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

# Clamp (center saddle, Halo-style)
CLAMP_W = 160.0          # width of the clamp along the bar
WALL_T = 5.5             # front wall thickness (bar rear -> monitor front)
FRONT_GAP = 0.5          # clearance between wall inner face and monitor front
LIP_DROP = 5.0           # how far the front wall drops below the monitor top edge
                         # (keep <= your top bezel height so no pixels are covered)
BRIDGE_T = 8.0           # top bridge plate thickness
REAR_ARM_T = 3.4         # rear arm wall thickness
REAR_GAP = 0.6           # clearance behind monitor back face
REAR_DROP = 48.0         # how far the rear arm hangs down the back
PAD_RECESS = 0.8         # felt/EVA pad recess depth on both gripping faces

# Print segmentation
CUT_X = 90.0             # bar is cut at +/- CUT_X -> center piece 180 wide
TONGUE = dict(len=8.0, w=22.0, h=8.0, clr=0.25)  # glue tongue at each joint

FN = 64  # arc resolution for rounded corners


def boolean(op, meshes):
    res = trimesh.boolean.boolean_manifold(meshes, operation=op)
    return res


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


# ----------------------------------------------------------------------------
# Bar body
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
    return poly, (y0, y1, z_top, z_rear_bottom)


def facet_frame():
    """Return (midpoint yz, outward normal yz, along-facet dir yz) of the
    tilted bottom face."""
    t = math.radians(TILT_DEG)
    y0, y1 = -BAR_DEPTH + 22.0, 22.0
    p_front = np.array([y0, 0.0])
    p_rear = np.array([y1, BAR_DEPTH * math.tan(t)])
    mid = (p_front + p_rear) / 2
    along = np.array([math.cos(t), math.sin(t)])       # front->rear along facet
    outward = np.array([math.sin(t), -math.cos(t)])    # down & forward
    return mid, outward, along


def make_bar():
    poly, _ = bar_cross_section()
    m = trimesh.creation.extrude_polygon(poly, height=BAR_LEN)
    # extrude is along +Z with polygon in XY; remap (px, py, pz) -> (pz, px, py)
    M = np.array([
        [0, 0, 1, -BAR_LEN / 2],
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1.0],
    ])
    m.apply_transform(M)

    # channel recess on the tilted facet
    mid, outward, _ = facet_frame()
    cutter = trimesh.creation.box(extents=[CHANNEL_L, CHANNEL_W, 8.0])
    cutter.apply_transform(rotation_matrix(math.radians(TILT_DEG), [1, 0, 0]))
    c = mid + outward * (CHANNEL_DEPTH - 4.0)  # bite CHANNEL_DEPTH into the body
    cutter.apply_translation([0, c[0], c[1]])
    return difference(m, cutter)


def make_lights():
    """Two MCGOR lights snapped into the channel (for visualization)."""
    mid, outward, _ = facet_frame()
    meshes = []
    for sx in (-1, 1):
        li = trimesh.creation.box(extents=[LIGHT_L, LIGHT_W, LIGHT_T])
        li.apply_transform(rotation_matrix(math.radians(TILT_DEG), [1, 0, 0]))
        c = mid + outward * (LIGHT_T / 2 - CHANNEL_DEPTH)
        li.apply_translation([sx * (LIGHT_L / 2 + 1.0), c[0], c[1]])
        meshes.append(li)
    return union(*meshes)


# ----------------------------------------------------------------------------
# Clamp
# ----------------------------------------------------------------------------

def make_clamp(mon_t):
    y_bar_rear = 22.0
    y_mon_front = y_bar_rear + WALL_T - 1.5   # wall bites 1.5mm into bar for union
    wall_y0 = y_bar_rear - 1.5
    wall_y1 = y_mon_front - FRONT_GAP + FRONT_GAP  # inner face
    wall_inner = y_mon_front - FRONT_GAP
    y_mon_back = y_mon_front + mon_t
    arm_y0 = y_mon_back + REAR_GAP
    arm_y1 = arm_y0 + REAR_ARM_T

    parts = []
    # front wall: bar rear face down past the top edge (rests near the bezel)
    parts.append(box(
        CLAMP_W, wall_inner - wall_y0, BAR_HEIGHT + LIP_DROP,
        center=(0, (wall_y0 + wall_inner) / 2, (BAR_HEIGHT - LIP_DROP) / 2),
    ))
    # bridge over the monitor top
    parts.append(box(
        CLAMP_W, arm_y1 - wall_y0, BRIDGE_T,
        center=(0, (wall_y0 + arm_y1) / 2, BRIDGE_T / 2),
    ))
    # rear arm ("wing") hanging down the back
    parts.append(box(
        CLAMP_W, REAR_ARM_T, REAR_DROP + BRIDGE_T,
        center=(0, (arm_y0 + arm_y1) / 2, (BRIDGE_T - REAR_DROP) / 2),
    ))
    clamp = union(*parts)

    # felt-pad recesses on both gripping faces
    front_pad = box(
        CLAMP_W - 20, PAD_RECESS * 2, 5.0,
        center=(0, wall_inner, -(LIP_DROP / 2 + 0.5)),
    )
    rear_pad = box(
        CLAMP_W - 20, PAD_RECESS * 2, 10.0,
        center=(0, arm_y0, -(REAR_DROP - 8.0)),
    )
    clamp = difference(clamp, front_pad, rear_pad)
    return clamp, y_mon_front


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
    lo = m.bounds[0]
    m.apply_translation([-(m.bounds[0][0] + m.bounds[1][0]) / 2,
                         -(m.bounds[0][1] + m.bounds[1][1]) / 2,
                         -lo[2]])
    return m


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--monitor-thickness", type=float, default=24.0,
                    help="thickness of the monitor at its top edge, mm "
                         "(measure yours; Halo 2 range is ~4-60)")
    ap.add_argument("--out", default="output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    print(f"Building bar ({BAR_LEN} x {BAR_DEPTH} x {BAR_HEIGHT} mm)...")
    bar = make_bar()
    print(f"Building clamp (monitor thickness {args.monitor_thickness} mm)...")
    clamp, y_mon_front = make_clamp(args.monitor_thickness)
    assembled = union(bar, clamp)

    print("Splitting into printable segments...")
    center, left, right = split_for_print(assembled)

    exports = {
        "lightbar_assembled.stl": assembled,
        "lights.stl": make_lights(),
        "print_center.stl": orient_for_print(center, "min_x"),
        "print_left.stl": orient_for_print(left, "min_x"),
        "print_right.stl": orient_for_print(right, "max_x"),
    }
    for name, m in exports.items():
        path = os.path.join(args.out, name)
        m.export(path)
        b = m.bounds
        size = b[1] - b[0]
        print(f"  {name:26s} {size[0]:6.1f} x {size[1]:6.1f} x {size[2]:6.1f} mm"
              f"  ({len(m.faces)} tris, watertight={m.is_watertight})")

    meta = dict(
        monitor_thickness=args.monitor_thickness,
        monitor_front_y=y_mon_front,
        bar_len=BAR_LEN, bar_depth=BAR_DEPTH, bar_height=BAR_HEIGHT,
        tilt_deg=TILT_DEG,
    )
    print("meta:", meta)


if __name__ == "__main__":
    main()
