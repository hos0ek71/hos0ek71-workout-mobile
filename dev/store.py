"""Connection policy for the disposable mobile fixture."""
import os
from pathlib import Path

import psycopg

from backend.postgres_store import PostgresWorkoutStore
from backend.workbook import Blocked


class SyntheticStore(PostgresWorkoutStore):
    def connect(self):
        settings = psycopg.conninfo.conninfo_to_dict(self.dsn)
        host = settings.get('host', '')
        expected = {'host': host, 'dbname': 'postgres', 'user': 'tester', 'port': '5432',
                    'passfile': str(Path(host) / 'empty.pgpass')}
        if (settings != expected or not os.path.isabs(host) or ',' in host
                or not (Path(host) / 'workout-synthetic-cluster').is_file()
                or any(key.startswith('PG') for key in os.environ)):
            raise Blocked('합성 PostgreSQL 전용 Unix 소켓이 필요합니다.')
        return psycopg.connect(self.dsn, connect_timeout=8)
