"""WO-PY311: inspect the candidate tree even in the baseline replay environment."""
import re
from pathlib import Path

WORKOUT = Path(__file__).resolve().parents[1]
LOCKS = (WORKOUT / 'requirements.txt', WORKOUT / 'requirements-test.txt')


def test_no_orjson_dependency():
    files = (*LOCKS, *(lock.with_suffix('.in') for lock in LOCKS))
    forbidden = re.compile(r'^\s*orjson(?![\w.-])', re.I | re.M)
    found = [f.name for f in files if forbidden.search(f.read_text(encoding='utf-8'))]
    assert not found, 'NO_ORJSON'


def test_python_floor():
    workflow = (WORKOUT.parent / '.github/workflows/security.yml').read_text(encoding='utf-8')
    versions = re.findall(r'''python-version:\s*['"]([\d.]+)['"]''', workflow)
    legacy = any("python_full_version < '3.11'" in lock.read_text(encoding='utf-8') for lock in LOCKS)
    assert '3.11' in versions and '3.10' not in versions and not legacy, 'PYTHON_FLOOR'
