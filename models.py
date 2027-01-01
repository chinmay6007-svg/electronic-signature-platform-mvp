from sqlalchemy import Column, Double, ForeignKey, Integer, LargeBinary, Text, CheckConstraint, Index
from sqlalchemy.orm import declarative_base
Base = declarative_base()
def pk(): return Column(Integer, primary_key=True)
def fk(t, **kw): return Column(Integer, ForeignKey(t + ".id", ondelete="RESTRICT"), index=True, **kw)
class Org(Base):
    __tablename__ = "orgs"; id = pk(); name = Column(Text, nullable=False)
class User(Base):
    __tablename__ = "users"; id = pk(); email = Column(Text, unique=True, nullable=False); pw = Column(Text, nullable=False)
    org_id = fk("orgs"); role = Column(Text, nullable=False)
    __table_args__ = (CheckConstraint("role in ('owner','viewer')", name="ck_users_role"),)
class ApiKey(Base):
    __tablename__ = "api_keys"; id = pk(); org_id = fk("orgs", nullable=False); hash = Column(Text, unique=True, nullable=False)
    prefix = Column(Text); revoked = Column(Integer, server_default="0")
class Doc(Base):
    __tablename__ = "docs"; id = pk(); org_id = fk("orgs", nullable=False); title = Column(Text); path = Column(Text); sha = Column(Text)
    mode = Column(Text); status = Column(Text, server_default="draft")
    __table_args__ = (CheckConstraint("status in ('draft','pending','partially_signed','completed','declined','expired','cancelled')", name="ck_docs_status"),)
class Recipient(Base):
    __tablename__ = "recipients"; id = pk(); doc_id = fk("docs", nullable=False); name = Column(Text); email = Column(Text); pos = Column(Integer)
    status = Column(Text, server_default="pending"); token = Column(Text, index=True); expires = Column(Double); sig = Column(LargeBinary)
    kind = Column(Text); signed = Column(Double)
class Placement(Base):
    __tablename__ = "placements"; recipient_id = Column(Integer, ForeignKey("recipients.id", ondelete="CASCADE"), primary_key=True, autoincrement=False)
    page = Column(Integer); x = Column(Double); y = Column(Double); w = Column(Double); h = Column(Double)
class Audit(Base):
    __tablename__ = "audit"; id = pk(); org_id = fk("orgs"); doc_id = fk("docs"); actor = Column(Text); event = Column(Text)
    ts = Column(Double); doc_sha = Column(Text); prev = Column(Text); hash = Column(Text)
