import sys, time
sys.path.insert(0, '.')

from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.compiler import compiles
import app.models
from app.database import Base

@compiles(JSONB, 'sqlite')
def _compile_jsonb_sqlite(type_, compiler, **kw):
    return 'JSON'

@compiles(UUID, 'sqlite')
def _compile_uuid_sqlite(type_, compiler, **kw):
    return 'TEXT'

for table in Base.metadata.tables.values():
    table.schema = None

engine = create_engine('sqlite:///test_diag.db')
Base.metadata.create_all(engine)
print(f"SUCCESS: Created all {len(Base.metadata.tables)} tables in SQLite!")
