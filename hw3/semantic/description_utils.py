# -*- coding: utf-8 -*-
"""Helpers shared by the pre-flight and the FSM (TA-provided).

  count_problems(path)       -> (n_facts_differing_from_simulator, n_structural_problems)
                                numbers only: it never tells you WHICH facts are wrong
  load_description_params()  -> (dh_params, base_pos) read from a robot description
"""

from rdflib import Graph, Namespace, RDF, Literal

import common

HW3 = Namespace(common.HW3_NS)
SOMA = Namespace('http://www.ease-crc.org/ont/SOMA.owl#')

KINEMATIC_PROPS = [HW3.dh_a, HW3.dh_d, HW3.dh_alpha, HW3.hasParentLink, HW3.hasChildLink,
                   HW3.hasPositionX, HW3.hasPositionY, HW3.hasPositionZ, RDF.type]
CONSTRAINT_PROPS = [HW3.hasJointLowerLimit, HW3.hasJointUpperLimit, HW3.hasTargetFrame,
                    HW3.hasMaxReach]
TOL = 1e-3


def local(iri):
    return str(iri).split('#')[-1]


def load(path):
    g = Graph()
    g.parse(path, format='turtle')
    return g


def merged(*paths):
    g = Graph()
    for p in paths:
        g.parse(p, format='turtle')
    g.parse(common.ONTOLOGY_FILE, format='turtle')
    return g


def _facts(g, ns, props):
    out = {}
    for s, p, o in g:
        if not str(s).startswith(ns) or p not in props:
            continue
        if p == RDF.type:
            if o in (SOMA.RevoluteJoint, SOMA.PrismaticJoint):
                out[(local(s), 'type')] = local(o)
        elif isinstance(o, Literal):
            try:
                out[(local(s), local(p))] = float(o)
            except ValueError:
                out[(local(s), local(p))] = str(o)
        else:
            out[(local(s), local(p))] = str(o)
    return out


def differences(desc_g, sim_g, props):
    """Set of (element, property) whose described value differs from the simulator's."""
    d = _facts(desc_g, common.DESC_NS, props)
    s = _facts(sim_g, common.SIM_NS, props)
    diff = set()
    for key in set(d) | set(s):
        a, b = d.get(key), s.get(key)
        if isinstance(a, float) and isinstance(b, float):
            if abs(a - b) > TOL:
                diff.add(key)
        elif a != b:
            diff.add(key)
    return diff


def joint_values(g, prop):
    vals = {}
    for s, o in g.subject_objects(prop):
        if str(s).startswith(common.DESC_NS):
            vals[local(s)] = o.toPython() if isinstance(o, Literal) else str(o)
    return vals


def structural_problems(desc_g):
    """(chain_broken, limit_order): sets of described joint names with a structural problem."""
    parent = joint_values(desc_g, HW3.hasParentLink)
    child = joint_values(desc_g, HW3.hasChildLink)
    lower = joint_values(desc_g, HW3.hasJointLowerLimit)
    upper = joint_values(desc_g, HW3.hasJointUpperLimit)
    chain = {'ur5_joint{}'.format(i) for i in range(2, 7)
             if parent.get('ur5_joint{}'.format(i)) != child.get('ur5_joint{}'.format(i - 1))}
    order = {j for j in lower if j in upper and lower[j] >= upper[j]}
    return chain, order


def count_problems(desc_path, sim_path=None):
    d = load(desc_path)
    s = load(sim_path or common.GROUNDED_FILE)
    n_diff = len(differences(d, s, KINEMATIC_PROPS + CONSTRAINT_PROPS))
    chain, order = structural_problems(d)
    return n_diff, len(chain) + len(order)


def load_description_params(desc_path):
    """(dh_params, base_pos) of a robot description, for FK / IK."""
    g = load(desc_path)
    rows = {}
    for j in g.subjects(HW3.jointIndex, None):
        i = int(g.value(j, HW3.jointIndex))
        rows[i] = {'a': float(g.value(j, HW3.dh_a)), 'd': float(g.value(j, HW3.dh_d)),
                   'alpha': float(g.value(j, HW3.dh_alpha))}
    dh = [rows[i] for i in sorted(rows)]
    node = next(iter(g.subjects(HW3.hasPositionX, None)))
    base = [float(g.value(node, HW3.hasPositionX)), float(g.value(node, HW3.hasPositionY)),
            float(g.value(node, HW3.hasPositionZ))]
    return dh, base
