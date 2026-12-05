# -*- coding: utf-8 -*-
"""Shared constants and helpers of the semantic scripts (TA-provided).

Pure Python: rdflib + pySHACL, no triple store. Every graph speaks the vocabulary
<http://taica.course/hw3/ontology#> (see ontology/hw3-ontology.ttl).

Three graphs matter:
  robot_description.ttl           the GIVEN description of the robot (it contains mistakes)
  output/Grounded.ttl             the same facts grounded from the simulator and the course constants
  robot_description_fixed.ttl     YOUR corrected description (Task 1 and Task 2 deliverable)
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HW_ROOT = os.path.abspath(os.path.join(HERE, '..'))
if HW_ROOT not in sys.path:
    sys.path.insert(0, HW_ROOT)

HW3_NS = 'http://taica.course/hw3/ontology#'
DESC_NS = 'http://taica.course/hw3/description#'
SIM_NS = 'http://taica.course/hw3/simulator#'

OUTPUT_DIR = os.path.join(HERE, 'output')
ONTOLOGY_FILE = os.path.join(HERE, 'ontology', 'hw3-ontology.ttl')
DESCRIPTION_FILE = os.path.join(HERE, 'robot_description.ttl')
FIXED_FILE = os.path.join(HERE, 'robot_description_fixed.ttl')
GROUNDED_FILE = os.path.join(OUTPUT_DIR, 'Grounded.ttl')

SIM_TIMESTEP = 1.0 / 240.0
SHOULDER_HEIGHT = 0.0892      # DH d1: shoulder height (m)
TARGET_FRAME = 'world'         # IK targets are expressed in the world frame
UR5_MAX_REACH = 0.76          # course reach (m), measured with the fixed home orientation and the course joint limits

PREFIXES = """@prefix hw3:  <http://taica.course/hw3/ontology#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix cora: <http://purl.org/ieee1872-owl/cora-bare#> .
@prefix soma: <http://www.ease-crc.org/ont/SOMA.owl#> .
@prefix pos:  <http://purl.org/ieee1872-owl/pos#> .
@prefix qudt: <http://qudt.org/schema/qudt/> .
@prefix unit: <http://qudt.org/vocab/unit/> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
"""


def _double(value):
    return '"{}"^^xsd:double'.format(round(float(value), 6))


def connect_sim():
    """DIRECT pybullet session with the course UR5; returns (robot, base_pos)."""
    import pybullet as p
    from pybullet_robot_envs.envs.ur5_envs.ur5_env import ur5Env

    physics_client_id = p.connect(p.DIRECT)
    p.resetSimulation()
    p.setPhysicsEngineParameter(numSolverIterations=150)
    p.setTimeStep(SIM_TIMESTEP)
    p.setGravity(0, 0, -9.8)
    robot = ur5Env(physics_client_id, use_IK=1)
    for _ in range(240):
        p.stepSimulation()
    return robot, list(robot._base_position)


def robot_to_ttl(prefix, spec, produced_by):
    """Serialize a robot specification as Turtle lines.

    spec = {'base': [x, y, z], 'max_reach': float, 'target_frame': str, 'joints': [ {index, type
            ('revolute'|'prismatic'), parent, child, a, d, alpha, lower, upper}, ... ]}
    Node names: <prefix>:ur5, <prefix>:ur5_joint<i>, <prefix>:ur5_base.
    """
    joints = ' , '.join('{}:ur5_joint{}'.format(prefix, j['index'])
                        for j in spec['joints'])
    b = spec['base']
    lines = [
        '{p}:ur5 a cora:Robot ;'.format(p=prefix),
        '    hw3:producedBy "{}" ;'.format(produced_by),
        '    hw3:hasDoF {} ;'.format(len(spec['joints'])),
        '    hw3:hasMaxReach {} ;'.format(_double(spec['max_reach'])),
        '    hw3:hasTargetFrame "{}" ;'.format(spec['target_frame']),
        '    hw3:hasBaseFrame {}:ur5_base ;'.format(prefix),
        '    hw3:hasJoint {} .'.format(joints),
        '',
        '{p}:ur5_base a soma:6DPose ;'.format(p=prefix),
        '    hw3:hasReferenceFrame "world" ;',
        '    hw3:hasPositionComponent {p}:ur5_base_pos .'.format(p=prefix),
        '{p}:ur5_base_pos a pos:Position ;'.format(p=prefix),
        '    qudt:hasUnit unit:M ;',
        '    hw3:hasPositionX {} ;'.format(_double(b[0])),
        '    hw3:hasPositionY {} ;'.format(_double(b[1])),
        '    hw3:hasPositionZ {} .'.format(_double(b[2])),
        '',
    ]
    for j in spec['joints']:
        cls = 'soma:RevoluteJoint' if j['type'] == 'revolute' \
            else 'soma:PrismaticJoint'
        lines += [
            '{}:ur5_joint{} a {} ;'.format(prefix, j['index'], cls),
            '    hw3:jointIndex {} ;'.format(j['index']),
            '    hw3:hasParentLink "{}" ;'.format(j['parent']),
            '    hw3:hasChildLink "{}" ;'.format(j['child']),
            '    hw3:dh_a {} ;'.format(_double(j['a'])),
            '    hw3:dh_d {} ;'.format(_double(j['d'])),
            '    hw3:dh_alpha {} ;'.format(_double(j['alpha'])),
            '    hw3:hasJointLowerLimit {} ;'.format(_double(j['lower'])),
            '    hw3:hasJointUpperLimit {} .'.format(_double(j['upper'])),
            '',
        ]
    return lines


def write_ttl(path, prefix, namespace, body_lines, comment):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    header = PREFIXES + '@prefix {}: <{}> .\n\n# {}\n\n'.format(
        prefix, namespace, comment)
    with open(path, 'w') as f:
        f.write(header + '\n'.join(body_lines) + '\n')
    return path
