# -*- coding: utf-8 -*-
"""Task 1 / Task 2 semantic diagnosis: runner and scorer (TA-provided, nothing to edit).

    python semantic/run_diagnosis.py            # both tasks
    python semantic/run_diagnosis.py --task fk  # Task 1 part only
    python semantic/run_diagnosis.py --task ik  # Task 2 part only

Steps: ground the simulator (output/Grounded.ttl) -> merge robot_description.ttl,
Grounded.ttl and the ontology into ONE data graph -> run YOUR SHACL shapes (pySHACL) and
YOUR SPARQL query on it -> compare what you found with what really differs.

Each item prints OK / NOT OK together with its points.
"""

import argparse
import os
import sys

import rdflib
from rdflib import Graph, Namespace, RDF

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import description_utils as du  # noqa: E402
try:                          # optional grading oracle, not part of the student package
    import checks  # noqa: E402
except ImportError:
    checks = None
import hashlib  # noqa: E402
import json  # noqa: E402

SH = Namespace('http://www.w3.org/ns/shacl#')
DEBUG = checks is not None and os.environ.get('HW3_TA_DEBUG') == '1'
DIGEST_FILE = os.path.join(common.HERE, 'expected_digests.json')
SALT = 'hw3-2026-fall'
HERE = common.HERE
ROWS = []                     # rows of your findings query, shown by score_part

# (id, label, points, kind, key)   kind: 'shape' (flag set) or 'query' (findings set)
FK_ITEMS = [
    ('T1D-1', 'DH_MISMATCH shape', 3, 'shape', 'DH_MISMATCH'),
    ('T1D-2', 'BASE_MISMATCH shape', 2, 'shape', 'BASE_MISMATCH'),
    ('T1D-3', 'CHAIN_BROKEN shape', 3, 'shape', 'CHAIN_BROKEN'),
    ('T1D-4', 'TYPE_MISMATCH shape', 2, 'shape', 'TYPE_MISMATCH'),
    ('T1D-5', 'fk_findings.rq', 5, 'query', 'FK'),
]
IK_ITEMS = [
    ('T2D-1', 'LIMIT_ORDER shape', 3, 'shape', 'LIMIT_ORDER'),
    ('T2D-2', 'LIMIT_MISMATCH shape', 4, 'shape', 'LIMIT_MISMATCH'),
    ('T2D-3', 'TARGET_FRAME shape', 2, 'shape', 'TARGET_FRAME_MISMATCH'),
    ('T2D-4', 'REACH_MISMATCH shape', 2, 'shape', 'REACH_MISMATCH'),
    ('T2D-5', 'ik_findings.rq', 4, 'query', 'IK'),
]
FILES = {'FK': ('fk_shapes.ttl', 'queries/fk_findings.rq'),
         'IK': ('ik_shapes.ttl', 'queries/ik_findings.rq')}


def _collect(report, flagged):
    for res in report.subjects(RDF.type, SH.ValidationResult):
        focus = report.value(res, SH.focusNode)
        msg = str(report.value(res, SH.resultMessage) or '')
        flagged.setdefault(msg.split(':')[0].strip(), set()).add(focus)


def _copy_closure(src, node, dst):
    """Copy `node` and everything reachable through blank nodes."""
    todo, seen = [node], set()
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        for p, o in src.predicate_objects(n):
            dst.add((n, p, o))
            if isinstance(o, rdflib.BNode):
                todo.append(o)


def _validate(data_graph, shapes):
    from pyshacl import validate
    _c, report, text = validate(data_graph, shacl_graph=shapes, advanced=True,
                                inference='none', abort_on_first=False)
    if not isinstance(report, Graph):          # pySHACL refused the shapes graph
        raise ValueError(str(text).strip().splitlines()[0][:160] if str(text).strip()
                         else 'pySHACL could not process the shapes')
    return report


def run_shapes(data_graph, shapes_path):
    """Return ({message-prefix: set(focus IRIs)}, {shape name: error}) from pySHACL.

    All shapes are validated together; if pySHACL refuses the shapes graph (e.g. a forbidden
    construct such as VALUES inside a SHACL-SPARQL constraint), every NodeShape is validated on
    its own, so one broken shape only loses its own item."""
    shapes = Graph().parse(shapes_path, format='turtle')
    flagged, errors = {}, {}
    try:
        _collect(_validate(data_graph, shapes), flagged)
        return flagged, errors
    except Exception:                               # noqa: BLE001
        flagged = {}
    shared = Graph()                                # prefix declarations
    for holder in set(shapes.subjects(SH.declare, None)):
        _copy_closure(shapes, holder, shared)
        for d in shapes.objects(holder, SH.declare):
            _copy_closure(shapes, d, shared)
    for shape in set(shapes.subjects(RDF.type, SH.NodeShape)):
        sub = Graph()
        for t in shared:
            sub.add(t)
        _copy_closure(shapes, shape, sub)
        try:
            _collect(_validate(data_graph, sub), flagged)
        except Exception as exc:                    # noqa: BLE001
            errors[str(shape).split('#')[-1]] = (str(exc).splitlines() or [''])[0][:120]
    return flagged, errors


def run_findings(data_graph, query_path):
    """Return {(element local name, property local name)} from your SPARQL query."""
    with open(query_path) as f:
        text = f.read()
    result = data_graph.query(text)
    out = set()
    for row in result:
        d = row.asdict()
        if 'element' not in d or 'property' not in d:
            raise ValueError('the query must return ?element and ?property')
        prop = 'type' if str(d['property']).endswith('#type') else \
            du.local(d['property'])
        out.add((du.local(d['element']), prop))
        ROWS.append((du.local(d['element']), prop, d.get('described'), d.get('reference')))
    return out


def canon(items):
    """Canonical string of a flag set / findings set (for the digest comparison)."""
    names = sorted(i if isinstance(i, str) else (':'.join(i) if isinstance(i, tuple)
                                                 else du.local(i)) for i in items)
    return '|'.join(names)


def digest(key, items):
    return hashlib.sha256((SALT + key + '#' + canon(items)).encode()).hexdigest()


def make_digests(desc_path):
    """TA: write the digests of the expected sets (the student package carries only these)."""
    flags, findings = checks.expected_flags(desc_path)
    table = {k: digest(k, v) for k, v in flags.items()}
    table.update({k: digest(k, v) for k, v in findings.items()})
    with open(DIGEST_FILE, 'w') as f:
        json.dump(table, f, indent=1, sort_keys=True)
    return table


def score_part(name, items, data_graph, desc_path):
    if checks is not None:
        flags, findings = checks.expected_flags(desc_path)
        expected_sets = dict(flags)
        expected_sets.update(findings)
        digests = None
    else:
        expected_sets = None
        digests = json.load(open(DIGEST_FILE))
    shapes_file, query_file = FILES[name]
    total = sum(i[2] for i in items)
    got = 0.0
    shape_result, shape_error, shape_errors = {}, None, {}
    try:
        shape_result, shape_errors = run_shapes(data_graph, os.path.join(HERE, shapes_file))
    except Exception as exc:                      # noqa: BLE001
        shape_error = exc
    for bad_shape, msg in sorted(shape_errors.items()):
        print('  [shapes] {} could not be validated by pySHACL: {}'.format(bad_shape, msg))
    for tid, label, pts, kind, key in items:
        actual = expected = None
        del ROWS[:]
        try:
            if kind == 'shape':
                if shape_error:
                    raise shape_error
                actual = set(shape_result.get(key, set()))
            else:
                actual = run_findings(data_graph, os.path.join(HERE, query_file))
            if digests is not None:
                ok = digest(key, actual) == digests[key]
            else:
                expected = expected_sets[key]
                ok = canon(actual) == canon(expected)
            note = ''
        except Exception as exc:                  # noqa: BLE001
            ok = False
            note = '  [{}: {}]'.format(type(exc).__name__, (str(exc).splitlines() or [''])[0][:100])
        got += pts if ok else 0
        print('[{}] {:26s} {:6s} ({} / {} pts){}'.format(
            tid, label, 'OK' if ok else 'NOT OK', pts if ok else 0, pts, note))
        # what YOUR shape / query produced (your own output, not the answer): use it to debug and to
        # decide what to fix in the description
        if kind == 'shape' and actual is not None:
            print('        your shape flags : {}'.format(
                ', '.join(sorted(du.local(n) for n in actual)) or '(nothing)'))
        elif kind == 'query' and actual is not None:
            print('        your query rows  : {}'.format(len(ROWS)))
            for el, prop, dv, rv in sorted(ROWS, key=lambda r: (r[0], r[1]))[:40]:
                print('          {} . {} : described={} reference={}'.format(el, prop, dv, rv))
        if DEBUG:
            print('        expected={}\n        actual  ={}'.format(
                canon(expected) if expected is not None else None,
                canon(actual) if actual is not None else None))
    task = '1' if name == 'FK' else '2'
    print('- Task {} diagnosis score : {:.3f} / {:.3f}'.format(task, got, total))
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--task', choices=['fk', 'ik', 'all'], default='all')
    ap.add_argument('--description', default=common.DESCRIPTION_FILE,
                    help='description to diagnose (default: the given robot_description.ttl)')
    args = ap.parse_args()

    from ground_robot import main as ground
    ground()
    data = du.merged(args.description, common.GROUNDED_FILE)
    print('\n============================ Semantic diagnosis of the robot description '
          '============================')
    if args.task in ('fk', 'all'):
        score_part('FK', FK_ITEMS, data, args.description)
    if args.task in ('ik', 'all'):
        score_part('IK', IK_ITEMS, data, args.description)


if __name__ == '__main__':
    main()
