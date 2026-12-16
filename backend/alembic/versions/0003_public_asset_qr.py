"""Add revocable public asset QR token hashes."""

from alembic import op
import sqlalchemy as sa

revision = "0003_public_asset_qr"
down_revision = "0002_backend_completion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assets", sa.Column("public_token_hash", sa.String(64), nullable=True))
    op.add_column("assets", sa.Column("public_access_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("assets", sa.Column("public_token_created_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("assets", sa.Column("public_token_revoked_at", sa.DateTime(timezone=True), nullable=True))
    op.create_unique_constraint("uq_assets_public_token_hash", "assets", ["public_token_hash"])


def downgrade() -> None:
    op.drop_constraint("uq_assets_public_token_hash", "assets", type_="unique")
    op.drop_column("assets", "public_token_revoked_at")
    op.drop_column("assets", "public_token_created_at")
    op.drop_column("assets", "public_access_enabled")
    op.drop_column("assets", "public_token_hash")
