# HW3: A Robot Manipulation Framework

Forward and inverse kinematics of a UR5, a diagnosis of its machine-readable robot description with
SHACL and SPARQL, and an integrated pick-and-place pipeline. The assignment specification (PDF) is the
authoritative description; this file only tells you how to run things.

## Points (100)

| Task | What | Points |
|---|---|---|
| 1 | `your_fk` + Jacobian in `fk.py` | 20 (FK 10, Jacobian 10) |
| 1 | FK-related diagnosis (`semantic/fk_shapes.ttl`, `queries/fk_findings.rq`) | 15 |
| 2 | `your_ik` in `ik.py` | 30 |
| 2 | IK-related diagnosis (`semantic/ik_shapes.ttl`, `queries/ik_findings.rq`) | 15 |
| 3 | semantic pre-flight of `semantic/robot_description_fixed.ttl` | 10 |
| 3 | pick-and-place FSM (10 episodes) | 10 |

The two findings queries (9 of the 30 diagnosis points) count only if your report names the problems.

## Setup (Linux, Pixi)

```bash
curl -fsSL https://pixi.sh/install.sh | bash     # if Pixi is not installed
cd hw3
pixi install
```

## Commands

```bash
pixi run fk                                  # Task 1, FK + Jacobian
pixi run fk-diag                             # Task 1, diagnosis items T1D-1 .. T1D-5
pixi run python ik.py                        # Task 2, IK (opens the GUI)
pixi run python ik.py --headless             # Task 2, IK without a display
pixi run ik-diag                             # Task 2, diagnosis items T2D-1 .. T2D-5
pixi run python fsm_task.py --preflight-only # Task 3, only the semantic pre-flight
pixi run fsm                                 # Task 3, pre-flight + FSM
```

Details of the semantic part: `semantic/README.md`. Do not edit course-owned files (`fsm_task.py`, the
scoring functions, `semantic/ground_robot.py`, `semantic/robot_description.ttl`, the runners).
