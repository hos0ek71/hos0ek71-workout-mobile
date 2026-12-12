"""Connection policy for the disposable mobile fixture."""
import os
from pathlib import Path

import psycopg

from backend.postgres_store import PostgresWorkoutStore
from backend.workbook import Blocked


class SyntheticStore(PostgresWorkoutStore):
    def runtime(self):
        return self.connect()

    def connect(self):
        settings = psycopg.conninfo.conninfo_to_dict(self.dsn)
        host = settings.get('host', '')
        expected = {'host': host, 'dbname': 'postgres', 'user': 'tester', 'port': '5432',
                    'passfile': str(Path(host) / 'empty.pgpass')}
        if (settings != expected or not os.path.isabs(host) or ',' in host
                or not (Path(host) / 'workout-synthetic-cluster').is_file()
                or any(key.startswith('PG') for key in os.environ)):
            raise Blocked('합성 PostgreSQL 전용 Unix 소켓이 필요합니다.')
        if self.service_dsn:
            role=psycopg.conninfo.conninfo_to_dict(self.service_dsn)['user']
            if not role.startswith('wo36_') or not role.endswith('_app'):
                raise Blocked('합성 앱 전용 DB 역할이 필요합니다.')
            return psycopg.connect(self.dsn,user=role,connect_timeout=8)
        return psycopg.connect(self.dsn, connect_timeout=8)
