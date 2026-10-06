import sys, asyncio
sys.path.insert(0, '.')

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.compiler import compiles
from sqlalchemy import select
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

async def test_query():
    engine = create_async_engine('sqlite+aiosqlite:///test_diag.db')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession)
    async with session_factory() as session:
        from app.models.security import User
        users = (await session.execute(select(User))).scalars().all()
        print('Users in DB:', len(users))
    await engine.dispose()
    print('SUCCESS: SQLite async query completed cleanly!')

if __name__ == '__main__':
    asyncio.run(test_query())
