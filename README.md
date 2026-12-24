# facade-vmu-revit

Python code for a **fictional** two-storey facade visual mock-up (VMU): a unitised curtain wall on a
free-standing steel frame. The building behind the facade is invented; nothing here is taken from a real
project. The numbers live in `vmu/config.py` (wind parameters in `vmu/wind.py`), most of them tagged as a
geometry decision, an assumption a real project would take from a supplier or survey, or a value taken from a
named standard clause.

**Status: early.** The geometry, facade weights, wind pressures, section properties and a general frame solver
are written, each with the checks listed under Tests. Not written yet:

- the Revit jobs that would build the model through Dynamo (there is no `revit/jobs/` folder), so there is no
  model, IFC or drawing output;
- the structural model: nothing connects the mock-up's steel and loads to the solver, so there are no member
  forces, deflections, load combinations or design checks of this frame. The limits, bolts, bearing and friction
  values in `config.py` are not used by any code yet.

## What is here

| Path | What it does |
|---|---|
| `vmu/config.py` | The numbers the mock-up is built from |
| `vmu/geometry.py` | Where each unit and its parts, the anchors, the steel and the footings go |
| `vmu/extrusions.py`, `vmu/profiles.py` | The aluminium extrusions of the unitised frame and their exact section outlines and properties |
| `vmu/sections.py` | Cold-formed structural hollow sections (EN 10219) |
| `vmu/loads.py` | Weights of the facade units and what each anchor receives from them (characteristic; corner posts, starters, closures and brackets not included) |
| `vmu/wind.py` | EN 1991-1-4 peak velocity pressure and free-standing-wall net pressures |
| `vmu/frame.py` | A small linear-elastic 3D frame solver (direct stiffness method), written to be read |
| `vmu/rvt.py`, `revit/bridge/`, `tools/` | Helpers for running Python jobs inside Revit 2027 through a Dynamo bridge |

## Tests

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

`tests/test_frame.py` checks the frame solver against closed-form results and equilibrium, and that it refuses
a mechanism or a load that would be dropped. `tests/test_library.py` checks the section areas, second moments of
area and plastic moduli against closed-form formulas (not the torsion constants, shear areas or section classes),
the extrusion clearances, that unit loads on the anchors balance the units' weight and wind in force and moment,
and the wind functions against a hand calculation and EN 1991-1-4 Table 7.9. Nothing has been compared with
another analysis program or with a Revit model. The structural numbers are illustrative, not a design.
