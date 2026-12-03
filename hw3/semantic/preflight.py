# -*- coding: utf-8 -*-
"""Task 3 pre-flight (TA-provided): is the robot description you corrected good enough to run the
transport pipeline?

    semantic/robot_description_fixed.ttl   <- YOUR corrected copy of robot_description.ttl

Checks (details are not printed; use your own Task 1 / Task 2 tools to find what is left):
  1. every FK / IK parameter of your corrected description agrees with the simulator
  2. the description is structurally sound (joint chain, limit order)
  3. every pick / drop location of the pipeline is within the maximum reach of YOUR description
     (the locations are written to output/Locations.ttl and validated with SHACL)
"""

import os
import sys

import numpy as np
from rdflib import Graph, RDF, Namespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import description_utils as du  # noqa: E402

HW3 = Namespace(common.HW3_NS)
SH = Namespace('http://www.w3.org/ns/shacl#')


def _base_of(graph):
    # the description has exactly one position node (the base frame)
    node = next(iter(graph.subjects(HW3.hasPositionX, None)))
    return np.array([float(graph.value(node, HW3.hasPositionX)),
                     float(graph.value(node, HW3.hasPositionY)),
                     float(graph.value(node, HW3.hasPositionZ))])


def locations_to_ttl(locations, base):
    """locations: [{'episode': int, 'role': 'pick'|'drop', 'xyz': [x, y, z]}]"""
    shoulder = base + np.array([0.0, 0.0, common.SHOULDER_HEIGHT])
    lines = []
    for loc in locations:
        node = 'pre:loc_{}_{}'.format(loc['episode'], loc['role'])
        dist = float(np.linalg.norm(np.asarray(loc['xyz']) - shoulder))
        lines += [
            '{} a hw3:TransportLocation ;'.format(node),
            '    hw3:producedBy "preflight" ;',
            '    hw3:episodeIndex {} ;'.format(loc['episode']),
            '    hw3:locationRole "{}" ;'.format(loc['role']),
            '    hw3:hasDistanceToShoulder {} ;'.format(common._double(dist)),
            '    hw3:isReachableByRobot desc:ur5 .',
            '',
        ]
    return lines


def preflight(locations, quiet=False):
    """Return (ok, message). Writes output/Locations.ttl. `locations`: see locations_to_ttl."""
    def say(msg):
        if not quiet:
            print(msg)

    if not os.path.exists(common.FIXED_FILE):
        msg = ('robot_description_fixed.ttl not found: copy semantic/robot_description.ttl to '
               'semantic/robot_description_fixed.ttl and correct it')
        return False, msg
    try:
        from ground_robot import main as ground
        ground()
        desc = du.load(common.FIXED_FILE)
        n_diff, structural = du.count_problems(common.FIXED_FILE)

        base = _base_of(desc)
        lines = locations_to_ttl(locations, base)
        loc_path = common.write_ttl(os.path.join(common.OUTPUT_DIR, 'Locations.ttl'), 'pre',
                                    'http://taica.course/hw3/preflight#', lines,
                                    'pick / drop locations of the transport pipeline')
        # location graph is validated together with the corrected description
        # (the 'desc:' prefix is declared by the description file)
        data = Graph()
        data.parse(common.FIXED_FILE, format='turtle')
        data.parse(common.ONTOLOGY_FILE, format='turtle')
        loc_text = open(loc_path).read().replace(
            '@prefix pre:', '@prefix desc: <{}> .\n@prefix pre:'.format(common.DESC_NS), 1)
        data.parse(data=loc_text, format='turtle')

        from pyshacl import validate
        shapes = Graph().parse(os.path.join(common.HERE, 'preflight_shapes.ttl'),
                               format='turtle')
        _c, report, _t = validate(data, shacl_graph=shapes, advanced=True, inference='none')
        shacl_bad = len(list(report.subjects(RDF.type, SH.ValidationResult)))
    except Exception as exc:                              # noqa: BLE001
        return False, 'pre-flight could not run: {}: {}'.format(
            type(exc).__name__, (str(exc).splitlines() or [''])[0][:120])

    if n_diff or structural or shacl_bad:
        return False, ('{} parameter(s) still disagree with the simulator, {} structural '
                       'problem(s), {} reach violation(s)').format(n_diff, structural,
                                                                  shacl_bad)
    return True, 'robot description and all pick/drop locations are consistent'


