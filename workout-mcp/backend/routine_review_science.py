"""Peer-reviewed evidence bundled with the server. No network lookup during review."""
import json
from pathlib import Path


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


def select_science(goal, axes, kinds):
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
    return sorted(papers, key=lambda card: card['evidence_id'])
