"""Blinded grading data and private before-validation diagnostics for synthetic evaluation."""
import json
import re
from collections import Counter, defaultdict

from backend.routine_review_ai04_validation import InvalidRecommendation, parse_completion, same_value


def _safe_items(value):
    return value if isinstance(value, list) else []


def _proposal_value(kind, value):
    # Allow only bounded numeric proposals. Unknown text, even in a nominally numeric field,
    # is never copied from a rejected completion into evaluation files.
    def small_integer(number):
        return type(number) is int and abs(number) <= 10000

    if kind == 'reps':
        if isinstance(value, list) and len(value) == 2 and all(map(small_integer, value)):
            return value
    elif kind is not None and small_integer(value):
        return value
    return None


def _finished_groups(graph, roots):
    """Yield DFS trees in finish order without recursing on model-supplied edges."""
    seen = set()
    for root in roots:
        if root in seen:
            continue
        finished = []
        stack = [(root, False)]
        while stack:
            node, returning = stack.pop()
            if returning:
                finished.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((parent, False) for parent in graph[node])
        yield finished


def _mark_cycles(entries):
    # Two DFS passes identify every multi-node cycle without marking its dependents.
    # Self-references are reported separately when resolving the edge.
    graph = {entry['id']: entry['requires'] for entry in entries}
    reverse = {alias: [] for alias in graph}
    for alias, parents in graph.items():
        for parent in parents:
            reverse[parent].append(alias)
    order = [node for group in _finished_groups(graph, graph) for node in group]
    cyclic = set()
    for component in _finished_groups(reverse, reversed(order)):
        if len(component) > 1:
            cyclic.update(component)
    for entry in entries:
        if entry['id'] in cyclic:
            entry['dependency_errors']['cycle'] = 1


def _dependency_trace(rows, keys):
    """Resolve raw keys only in memory. Never guess between multiple owners."""
    aliases = [f'change-{i}' for i in range(1, len(rows) + 1)]
    owners = defaultdict(list)
    for key, alias in zip(keys, aliases):
        if key:
            owners[key].append(alias)

    entries = []
    for row, key, alias in zip(rows, keys, aliases):
        errors = Counter()
        if 'key' not in row:
            errors['missing_key'] += 1
        elif not key:
            errors['invalid_key'] += 1
        elif len(owners[key]) > 1:
            errors['duplicate_key'] += 1

        parents = []
        seen = set()
        refs = row.get('requires')
        if 'requires' not in row:
            errors['missing_requires'] += 1
        elif not isinstance(refs, list):
            errors['invalid_requires'] += 1
        else:
            for ref in refs:
                if not isinstance(ref, str) or not ref:
                    errors['invalid_reference'] += 1
                    continue
                if ref in seen:
                    errors['duplicate_reference'] += 1
                    continue
                seen.add(ref)
                matches = owners.get(ref)
                if not matches:
                    errors['unresolved_reference'] += 1
                elif len(matches) > 1:
                    errors['ambiguous_reference'] += 1
                else:
                    parents.append(matches[0])
                    if matches[0] == alias:
                        errors['self_reference'] += 1
        entries.append({'id': alias, 'requires': parents, 'dependency_errors': dict(errors)})
    _mark_cycles(entries)
    return entries


def precheck_summary(output, body):
    """Record attempted proposals before validation, using only server vocabulary and numbers."""
    try:
        result = parse_completion(output)
    except InvalidRecommendation as error:
        return {'structured': False, 'error': error.code, 'changes': []}, []
    dto = json.loads(body['messages'][-1]['content'])
    targets = {t['id']: t for t in dto['targets']}
    facts = {f['id']: f for f in dto['facts']}
    papers = {p['evidence_id'] for p in dto['science']}

    def references(row):
        cited_facts = _safe_items(row.get('facts'))
        cited_papers = _safe_items(row.get('science'))
        matched = []
        for ref in cited_facts:
            if not isinstance(ref, dict) or not isinstance(ref.get('id'), str):
                continue
            original = facts.get(ref['id'])
            if original and same_value(original['value'], ref.get('value')) and original['unit'] == ref.get('unit'):
                matched.append(original['id'])
        studies = [p for p in cited_papers if isinstance(p, str) and p in papers]
        return {'evidence_ids': matched, 'unverified_facts': len(cited_facts) - len(matched),
                'science_ids': studies, 'unverified_science': len(cited_papers) - len(studies)}

    def note(row):
        row = row if isinstance(row, dict) else {}
        return {**references(row), 'has_reason': bool(isinstance(row.get('reason'), str) and row['reason'].strip()),
                'has_uncertainty': bool(isinstance(row.get('uncertainty'), str) and row['uncertainty'].strip())}

    notes = {group: [note(row) for row in result[group]] for group in ('keep', 'directions', 'defer')}
    rows = [row if isinstance(row, dict) else {} for row in result['changes']]
    # postcheck_summary uses these keys in memory to match the validator's dispositions.
    keys_in_order = [row['key'] if isinstance(row.get('key'), str) else None for row in rows]
    proposals = []
    for row, dependencies in zip(rows, _dependency_trace(rows, keys_in_order)):
        target = row.get('target')
        kind = row.get('kind')
        target = target if isinstance(target, str) and target in targets else None
        kind = kind if isinstance(kind, str) and kind in dto['limits'] else None
        proposals.append({**dependencies, **note(row), 'target': target, 'kind': kind,
                          'before': targets[target][kind] if target and kind else None,
                          'after': _proposal_value(kind, row.get('after'))})
    return {'structured': True, **notes, 'changes': proposals}, keys_in_order


def postcheck_summary(report, keys_in_order):
    accepted = {item['id'] for item in report['candidates']}
    withheld = {item['id'] for item in report.get('withheld_changes', [])}
    remaining = ('bundle_rejected' if report['recommendation']['status'] == 'validation_error'
                 else 'not_validated')
    outcomes = dict.fromkeys(accepted, 'accepted')
    outcomes.update(dict.fromkeys(withheld, 'withheld'))
    dispositions = [outcomes.get(key, remaining) for key in keys_in_order]
    return {'accepted': len(accepted), 'withheld': len(withheld), 'dispositions': dispositions}


_ENGINE_NAME = re.compile(r'gemma(?:_(?:live|mock))?|python|젬마|파이썬', re.IGNORECASE)


def _blind_note(note):
    fields = ('reason', 'uncertainty', 'evidence_ids', 'science_ids')
    result = {k: note.get(k) for k in fields}
    for field in ('reason', 'uncertainty'):
        if isinstance(result[field], str):
            result[field] = _ENGINE_NAME.sub('[출처 가림]', result[field])
    return result


def public_answer(report):
    """Project each arm to the same shape. Null denotes information the author did not supply."""
    sections = report.get('findings', {})

    def notes(section, text_field):
        specific = sections.get(section, [])
        # Analysis-wide limits are present on both arms; keep them along with any more
        # specific per-item citations without duplicating their legacy text representation.
        remaining = list(report.get(text_field, []))
        for item in specific:
            if item['reason'] in remaining:
                remaining.remove(item['reason'])
        return [_blind_note(n) for n in specific] + [_blind_note({'reason': text}) for text in remaining]

    accepted = report['candidates']
    held = report.get('withheld_changes', [])
    # Source-specific or model-authored keys must not identify the arm. Remap dependencies together.
    keys = {c['id']: f'change-{i}' for i, c in enumerate([*accepted, *held], 1)}
    def change(row):
        fields = ('exercise', 'kind', 'before', 'after', 'priority', 'withheld_reason', 'validation')
        return {'id': keys[row['id']], **{k: row.get(k) for k in fields}, **_blind_note(row),
                'requires': [keys[p] for p in row['requires']] if 'requires' in row else None}

    # A baseline axis may only provide rendered evidence. Leave missing typed fields null.
    facts = [{k: record.get(k) for k in ('id', 'text', 'value', 'unit', 'origin')}
             for axis in report['axes'] for record in axis['evidence']]
    study_fields = ('evidence_id', 'title', 'finding', 'applicability', 'limitations',
                    'population', 'url', 'study_type', 'knowledge_version', 'policy_version',
                    'context_sources', 'goals', 'evidence_level', 'transfer_limitations')
    science = [{k: paper.get(k) for k in study_fields} for paper in report.get('science_evidence', [])]
    return {'keep': notes('keep', 'keep'), 'advice': notes('directions', 'advice'),
            'uncertain': notes('defer', 'uncertain'), 'changes': [change(row) for row in accepted],
            'withheld_changes': [change(row) for row in held], 'facts': facts, 'science': science}
