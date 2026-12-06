"""Run the standalone Workout regressions with a new private database."""
import os
from pathlib import Path
import sys

import pytest

from .cluster import disposable_postgres


def main():
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root / 'workout-mcp'))
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    with disposable_postgres() as dsn:
        os.environ['WORKOUT_TEST_POSTGRES_DSN'] = dsn
        names = (
            'test_equipment.py',
            'test_equipment_grouping.py',
            'test_joined_equipment_dates.py',
            'test_progress.py',
            'test_routine_review_analysis.py',
            'test_routine_review_holdout.py',
            'test_routine_review_regressions.py',
            'test_routine_review_selection.py',
            'test_routines.py',
        )
        suites = [str(root / "workout-mcp/tests" / name) for name in names]
        return pytest.main(['-p', 'no:cacheprovider', '-q', *suites, str(root / 'dev/tests')])


if __name__ == '__main__':
    raise SystemExit(main())
