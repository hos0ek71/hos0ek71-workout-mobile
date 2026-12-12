"""Peer-reviewed evidence bundled with the server. No network lookup during review."""
import json
from pathlib import Path

from .routine_review_analysis import USABLE as USABLE_PROGRESS_STATES


def load_catalog():
    # Return fresh public dictionaries; callers may prune fields for the model.
    return json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))


CHANGE_TOPICS = {
    'sets': {'volume'}, 'reps': {'load', 'repetitions'},
    'rest_seconds': {'rest'}, 'position': {'order'},
}


def change_research(card, goal, kind, *, before, after):
    """Describe topic/outcome fit for this actual citation. Never rate a prescribed dose."""
    if kind not in card['kinds'] or not CHANGE_TOPICS.get(kind, set()).intersection(card['topics']):
        return None
    if goal in card['goals']:
        strength = 'direct'
        direction = card.get('direct_directions', {}).get(kind, 'either')
    else:
        strength = 'indirect'
        direction = card.get('transfer_directions', {}).get(goal, {}).get(kind)
    if (direction == 'either' or (direction == 'increase' and after > before)
            or (direction == 'decrease' and after < before)):
        return strength
    return None


def contextual_papers(goal, axes, targets):
    """Select background literature from server observations; confer no change authority."""
    progression = axes.get('progression', {})
    signals = set(progression.get('signals', ()))
    frequency = axes.get('frequency', {})
    has_records = bool(progression.get('samples'))
    contexts = {
        'weekly': bool(frequency.get('samples') or axes.get('volume', {}).get('selected_routine_sessions')),
        'maintenance': goal == 'maintenance',
        'progression': bool(signals & USABLE_PROGRESS_STATES),
        'performance': bool(progression.get('comparable')),
        'effort_measurement': has_records and not progression.get('comparable'),
        'order': len(targets) > 1 and has_records,
        'variety': len(targets) > 1,
        'equipment': {'free_weight', 'machine'} <= {t['equipment_type'] for t in targets},
        'decline': bool(signals.intersection(('down', 'stall'))),
        'stall': 'stall' in signals,
    }
    path = Path(__file__).with_name('routine_review_science_context.json')
    cards = json.loads(path.read_text(encoding='utf-8'))
    return [card for card in cards if goal in card['goals'] and set(card['axes']).intersection(axes)
            and contexts[card['selection_context']]]


def select_science(goal, axes, kinds, *, targets=()):
    """Include applicable papers in a stable order, independently of Python recommendations."""
    available = set(kinds)
    progression = axes.get('progression', {})
    signals = progression.get('signals', ())
    papers = []
    for card in load_catalog():
        transfers = card.get('transfer_directions', {}).get(goal, {})
        if goal not in card['goals'] and not available.intersection(transfers):
            continue
        if not set(card['axes']).intersection(axes):
            continue
        if card['kinds'] and not available.intersection(card['kinds']):
            continue
        if 'fatigue' in card['topics'] and not set(signals).intersection(('down', 'stall')):
            continue
        # The full local dossier retains study designs and measured outcomes. Only
        # include relevant supporting observations in this request's model context.
        sources = card.pop('supporting_sources', [])
        if sources:
            card['context_sources'] = [
                {k: source[k] for k in ('authors', 'year', 'doi', 'finding', 'limitations')}
                for source in sources if goal in source['goals'] and available.intersection(source['kinds'])
            ]
        papers.append(card)
    papers.extend(contextual_papers(goal, axes, targets))
    return sorted(papers, key=lambda card: card['evidence_id'])
