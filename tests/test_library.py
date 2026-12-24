"""Sections, extrusions, unit loads and wind against values worked out independently of the code."""
import math

import pytest

from vmu import config as C
from vmu import extrusions as X
from vmu import geometry as G
from vmu import loads
from vmu import profiles as P
from vmu import sections as S
from vmu import wind as W


def rounded(h, b, r):
    """Area, second moment about the axis across the depth h, and plastic modulus of a solid
    rectangle with corner radius r: the rectangle minus four square corners plus four quarter discs."""
    q = math.pi * r * r / 4
    c = 4 * r / (3 * math.pi)                       # centroid of a quarter disc from its centre
    ys, yq = h / 2 - r / 2, h / 2 - r + c
    area = b * h - 4 * (r * r - q)
    inertia = b * h ** 3 / 12 - 4 * (r ** 4 / 12 + r * r * ys ** 2) + \
        4 * (math.pi * r ** 4 / 16 - q * c * c + q * yq ** 2)
    plastic = b * h * h / 4 - 4 * r * r * ys + 4 * q * yq
    return area, inertia, plastic


@pytest.mark.parametrize("name,h,b,t,ro,ri", [
    ("SHS 100x100x5", 100, 100, 5, 10, 5),
    ("SHS 150x150x6.3", 150, 150, 6.3, 15.75, 9.45),
    ("RHS 200x100x6.3", 200, 100, 6.3, 15.75, 9.45)])
def test_hollow_sections_against_closed_form(name, h, b, t, ro, ri):
    p = S.properties(name)
    for hh, bb, inertia, plastic in ((h, b, "Iy", "Wpl_y"), (b, h, "Iz", "Wpl_z")):
        out, hole = rounded(hh, bb, ro), rounded(hh - 2 * t, bb - 2 * t, ri)
        assert p["A"] == pytest.approx(out[0] - hole[0], rel=1e-5)
        assert p[inertia] == pytest.approx(out[1] - hole[1], rel=1e-5)
        assert p[plastic] == pytest.approx(out[2] - hole[2], rel=1e-5)


def test_circular_section_against_closed_form():
    p = S.properties("CHS 76.1x3.2")
    d, di = 76.1, 76.1 - 6.4
    assert p["A"] == pytest.approx(math.pi / 4 * (d ** 2 - di ** 2), rel=1e-5)
    assert p["Iy"] == pytest.approx(math.pi / 64 * (d ** 4 - di ** 4), rel=1e-5)


@pytest.mark.parametrize("depth", [C.MULLION_D, C.TRANSOM_D])
def test_tongue_clearances_measured_on_the_outlines(depth):
    male = P.points(X.male(C.MULLION_W, depth)[0])
    female = P.points(X.female(C.MULLION_W, depth)[0])
    tongue = [p for p in male if p[0] < 0]
    legs = sorted({p[1] for p in female if p[0] > 0})          # two legs, two faces each
    lo, hi = min(p[1] for p in tongue), max(p[1] for p in tongue)
    joint_face = -C.JOINT / 2
    assert lo - legs[1] == pytest.approx(C.INTERLOCK_CLEAR)
    assert legs[2] - hi == pytest.approx(C.INTERLOCK_CLEAR)
    assert min(p[0] for p in tongue) - joint_face == pytest.approx(C.INTERLOCK_CLEAR)


def test_element_ids_are_unique():
    ids = [e["id"] for e in G.all_elements()]
    assert ids and len(ids) == len(set(ids))


def test_unit_loads_reach_existing_anchors_and_add_up():
    anchors = {b["id"] for b in G.brackets()}
    for unit in G.units():
        rows = loads.unit_anchor_loads(unit, lambda u: 0.8)
        assert {r[1] for r in rows} <= anchors
        mass, (ucg, _, _) = loads.unit_mass(unit)
        lo, hi, _, _ = G.unit_edges(unit["face"], unit["index"])
        assert lo < ucg < hi
        assert sum(r[3] for r in rows) == pytest.approx(mass * 9.81e-3)
        assert sum(r[4] for r in rows) == pytest.approx(0.0, abs=1e-12)
        assert sum(r[5] for r in rows) == pytest.approx(0.8 * (hi - lo) * 1e-3 * 4.0)


def test_unit_loads_balance_moments():
    """Moments of the anchor loads against those of the weight and the wind, for every unit whose two
    edges have an anchor of their own (next to the corner, the corner anchor takes the jamb's load)."""
    where = {b["id"]: b["u"] for b in G.brackets()}
    checked = 0
    for unit in G.units():
        if "corner" in (unit["lo_kind"], unit["hi_kind"]):
            continue
        checked += 1
        rows = loads.unit_anchor_loads(unit, lambda u: 0.8)
        mass, (ucg, wcg, _) = loads.unit_mass(unit)
        lo, hi, _, _ = G.unit_edges(unit["face"], unit["index"])
        weight, wind = mass * 9.81e-3, 0.8 * (hi - lo) * 1e-3 * 4.0
        assert sum(r[3] * where[r[1]] for r in rows) == pytest.approx(weight * ucg, rel=1e-6)
        assert sum(r[5] * where[r[1]] for r in rows) == pytest.approx(wind * (lo + hi) / 2, rel=1e-6)
        # about the stack joint: the hooks are 86 mm above the upper floor and 200 mm behind the glass
        arm = 4000.0 + 86.0 - 150.0
        top = [r for r in rows if r[0] == unit["hung_from"]]
        assert sum(r[4] for r in top) * arm == pytest.approx(-weight * (200.0 - wcg))
        assert sum(r[5] for r in top) * arm == pytest.approx(wind * 2000.0)
    assert checked == 12


def test_peak_pressure_against_a_hand_calculation():
    # z = 9 m, terrain II: c_r = 0.19 ln(180) = 0.98666, v_m = 19.733 m/s, I_v = 1 / ln(180) = 0.19257
    # q_p = (1 + 7 * 0.19257) * 0.5 * 1.25 * 19.733^2 = 571.4 Pa
    assert W.peak_pressure(9.0) == pytest.approx(0.5714, abs=1e-4)


def test_wall_coefficients_against_table_7_9():
    assert W.zone_coefficients(3.0, 1.0, 0.0) == {"A": 2.3, "B": 1.4, "C": 1.2, "D": 1.2}
    assert W.zone_coefficients(20.0, 1.0, 0.0) == {"A": 3.4, "B": 2.1, "C": 1.7, "D": 1.2}
    assert W.zone_coefficients(3.0, 1.0, 1.0) == pytest.approx({"A": 2.1, "B": 1.8, "C": 1.4, "D": 1.2})
    half = W.zone_coefficients(3.0, 1.0, 0.5)
    assert half["A"] == pytest.approx(2.2) and half["B"] == pytest.approx(1.6)
    zones = [W.cp_net_along(s, 1.0, half)[1] for s in (0.0, 0.29, 0.31, 1.99, 2.01, 3.99, 4.01)]
    assert zones == ["A", "A", "B", "B", "C", "C", "D"]
