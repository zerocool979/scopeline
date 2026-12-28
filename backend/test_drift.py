import json
import tempfile
import subprocess
import sys
from pathlib import Path

tmp = Path(tempfile.mkdtemp())
db_url = 'sqlite:///' + str(tmp) + '/fresh.db'
DRIFT = '''
import json
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from app.database import Base, engine
from app import models
from app.migrate import run_migrations
run_migrations()
with engine.connect() as c:
    diffs = compare_metadata(MigrationContext.configure(c, opts={"compare_type": False}), Base.metadata)
    print(json.dumps([str(d) for d in diffs]))
'''
env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "SECRET_KEY": "k" * 48, "DATABASE_URL": db_url, "DATA_DIR": str(tmp)}
r = subprocess.run([sys.executable, "-c", DRIFT], cwd="/Users/agilzulfa/VAPT/BilalPersonal/scopeline/backend", env=env, capture_output=True, text=True, timeout=120)
print("STDOUT:", r.stdout[-10000:])
print("STDERR:", r.stderr[-2000:])