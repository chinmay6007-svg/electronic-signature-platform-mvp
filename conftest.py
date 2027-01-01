import os, pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

@pytest.fixture(autouse=True)
def postgres():
    url = os.getenv("TEST_DATABASE_URL")
    if not url: yield; return
    e = create_engine(url)
    with e.begin() as c: c.execute(text("drop schema public cascade; create schema public"))
    os.environ["DATABASE_URL"] = url
    command.upgrade(Config("alembic.ini"), "head"); yield
