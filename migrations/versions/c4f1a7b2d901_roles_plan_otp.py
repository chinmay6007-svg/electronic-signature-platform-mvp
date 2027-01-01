"""admin role, org plan, demo OTP fields"""
from alembic import op
import sqlalchemy as sa

revision = "c4f1a7b2d901"
down_revision = "b71c4e9a203f"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("users") as t:
        t.drop_constraint("ck_users_role", type_="check")
        t.create_check_constraint("ck_users_role", "role in ('admin','owner','viewer')")
    op.execute("update users set role='admin' where role='owner'")
    op.add_column("orgs", sa.Column("plan", sa.Text(), nullable=False, server_default="trial"))
    op.add_column("recipients", sa.Column("otp_hash", sa.Text()))
    op.add_column("recipients", sa.Column("otp_expires", sa.Double()))
    op.add_column("recipients", sa.Column("otp_tries", sa.Integer(), nullable=False, server_default="0"))

def downgrade():
    op.execute("update users set role='owner' where role='admin'")
    with op.batch_alter_table("users") as t:
        t.drop_constraint("ck_users_role", type_="check")
        t.create_check_constraint("ck_users_role", "role in ('owner','viewer')")
    for table, column in (("orgs", "plan"), ("recipients", "otp_hash"), ("recipients", "otp_expires"), ("recipients", "otp_tries")):
        op.drop_column(table, column)
