"""Peer-reviewed evidence bundled with the server. No network lookup during review."""
import json
from pathlib import Path


def load_catalog():
    # Return fresh public dictionaries; callers may prune fields for the model.
    return json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))


def select_science(goal, axes, kinds):
    """Include applicable papers in a stable order, independently of Python recommendations."""
    available = set(kinds)
    progression = axes.get('progression', {})
    signals = progression.get('signals', ())
    papers = []
    for card in load_catalog():
        if goal not in card['goals'] or not set(card['axes']).intersection(axes):
            continue
        if card['kinds'] and not available.intersection(card['kinds']):
            continue
        if 'fatigue' in card['topics'] and not set(signals).intersection(('down', 'stall')):
            continue
        papers.append(card)
    return sorted(papers, key=lambda card: card['evidence_id'])
