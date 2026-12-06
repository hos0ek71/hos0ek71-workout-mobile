"""Run the standalone Workout regressions with a new private database."""
import os
from pathlib import Path
import sys

import pytest

from .cluster import disposable_postgres


def main():
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root / 'python' / 'workout'))
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    with disposable_postgres() as dsn:
        os.environ['WORKOUT_TEST_POSTGRES_DSN'] = dsn
        return pytest.main(['-p', 'no:cacheprovider', '-q', str(root / 'python/workout/tests'), str(root / 'dev/tests')])


if __name__ == '__main__':
    raise SystemExit(main())
