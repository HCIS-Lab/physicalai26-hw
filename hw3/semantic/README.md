# Semantic description and grounding of the robot (Task 1, 2, 3)

This folder is about **knowledge**, not algorithms: the UR5 is described as a machine-readable graph
(RDF/Turtle) and you check that description with SHACL and SPARQL. Pure Python, `rdflib` + `pyshacl`.

## The three graphs

| File | Role |
|---|---|
| `robot_description.ttl` | the **given** description of the robot. It was typed in by hand and **contains mistakes** |
| `output/Grounded.ttl` | the same facts **grounded** from the simulator and the course constants (TA program `ground_robot.py`) |
| `robot_description_fixed.ttl` | **your** corrected copy of the description (you create it; Task 3 uses it) |

Nodes carry `hw3:producedBy "description"` or `"simulator"`; the same joint has the same `hw3:jointIndex`
in both graphs. Vocabulary: IEEE 1872 CORA (`cora:Robot`), SOMA (`soma:RevoluteJoint`, `soma:PrismaticJoint`,
`soma:6DPose`), POS (`pos:Position`), QUDT (units) and the local terms in `ontology/hw3-ontology.ttl`.

## What you can check (and what needs a reference)

| Kind of mistake | Example | How to find it |
|---|---|---|
| Structural | the joint chain is broken | SHACL on the description alone |
| Constraint | lower limit >= upper limit | SHACL on the description alone |
| Numerical / physical | a link length differs from the real robot | compare with `Grounded.ttl` |

## Roles of the two tools

* **SHACL** defines the validation conditions: a shape says what a correct description must satisfy
  (internally, or against the grounded reference) and reports the violating nodes.
* **SPARQL** produces the diagnosis table: it compares the description with the grounded reference and lists
  every wrong fact (element, property, described value, reference value) as evidence for your report.

`Grounded.ttl` is not a second robot description: it is reference knowledge obtained from trusted
sources (the simulator and the course constants). The grounding program never reads
`robot_description.ttl`, so a mistake in the description cannot leak into the reference.

`hw3:hasMaxReach` is a workspace constraint of the robot description (the declared radius around the
shoulder in which IK targets can be solved); it is not a parameter of an IK solver.

## Writing SHACL-SPARQL shapes

The `sh:select` of a SHACL-SPARQL constraint must not contain `VALUES`, `MINUS`, `SERVICE` or a sub-select
(pySHACL rejects it; the runner prints the reason and only that shape's item is lost). Use `FILTER`,
`FILTER NOT EXISTS`, `UNION` and `IN`. The `VALUES` clause is fine in the `.rq` findings queries.

## What you do

| Task | You write | Test with |
|---|---|---|
| 1 (FK-oriented: D-H, base frame, chain, joint type) | `fk_shapes.ttl` (4 shapes), `queries/fk_findings.rq` | `pixi run fk-diag` |
| 2 (IK-oriented: joint limits, target frame, workspace reach) | `ik_shapes.ttl` (4 shapes), `queries/ik_findings.rq` | `pixi run ik-diag` |
| 1 + 2 | correct the description -> `robot_description_fixed.ttl` | `pixi run fsm` (pre-flight) |
| 3 | nothing: `fsm_task.py` runs the pre-flight, then the pick-and-place FSM | `pixi run fsm` |

Workflow: `python semantic/ground_robot.py` (done automatically by the runners) ->
write the shapes and queries -> `pixi run fk-diag` / `ik-diag` shows OK / NOT OK per item ->
`cp semantic/robot_description.ttl semantic/robot_description_fixed.ttl`, correct it ->
`pixi run fsm`. The pre-flight is worth 10 points; the FSM episodes (10 points) do not depend on the
description, because an accepted description agrees with the course constants. In the **report**, state every
problem you found, why it matters for FK / IK, and how you fixed it.

Running the algorithm tasks: `pixi run fk` and `pixi run ik` (`python ik.py` opens the PyBullet GUI; add
`--headless` on a machine without a display: `pixi run python ik.py --headless`).

## Files provided by the TA (do not edit)

`common.py`, `ground_robot.py`, `description_utils.py`, `run_diagnosis.py`, `preflight.py`, `preflight_shapes.ttl`,
`ontology/hw3-ontology.ttl`, `robot_description.ttl`.
