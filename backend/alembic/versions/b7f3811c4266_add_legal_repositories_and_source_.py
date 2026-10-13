"""add_legal_repositories_and_source_enhancements

Revision ID: b7f3811c4266
Revises: d7893cdddc71
Create Date: 2026-10-13 14:06:34.680096

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7f3811c4266'
down_revision: Union[str, Sequence[str], None] = 'd7893cdddc71'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema and seed official repositories."""
    # 1. Create legal_repositories table
    op.create_table('legal_repositories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('repo_key', sa.String(length=128), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('base_url', sa.String(length=1024), nullable=False),
        sa.Column('organization', sa.String(length=255), nullable=False),
        sa.Column('jurisdiction', sa.String(length=128), nullable=False),
        sa.Column('jurisdiction_region', sa.String(length=128), nullable=True),
        sa.Column('source_category', sa.String(length=128), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('verification_status', sa.String(length=64), nullable=False, server_default='VERIFIED'),
        sa.Column('last_verified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_archived', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_legal_repositories_id'), 'legal_repositories', ['id'], unique=False)
    op.create_index(op.f('ix_legal_repositories_repo_key'), 'legal_repositories', ['repo_key'], unique=True)

    # 2. Add enhanced columns to legal_sources
    op.add_column('legal_sources', sa.Column('resolved_url', sa.String(length=1024), nullable=True))
    op.add_column('legal_sources', sa.Column('source_type', sa.String(length=64), nullable=False, server_default='OFFICIAL_WEB'))
    op.add_column('legal_sources', sa.Column('source_verification_status', sa.String(length=64), nullable=False, server_default='UNVERIFIED'))
    op.add_column('legal_sources', sa.Column('local_document_ref', sa.String(length=255), nullable=True))
    op.add_column('legal_sources', sa.Column('repository_id', sa.Integer(), nullable=True))
    op.add_column('legal_sources', sa.Column('indexing_status', sa.String(length=64), nullable=False, server_default='NOT_INDEXED'))
    
    op.alter_column('legal_sources', 'source_url',
               existing_type=sa.VARCHAR(length=1024),
               nullable=True)
    op.create_index(op.f('ix_legal_sources_local_document_ref'), 'legal_sources', ['local_document_ref'], unique=False)
    op.create_foreign_key(None, 'legal_sources', 'legal_repositories', ['repository_id'], ['id'], ondelete='SET NULL')

    # 3. Seed the 6 approved official repositories
    op.execute("""
        INSERT INTO legal_repositories (repo_key, name, base_url, organization, jurisdiction, jurisdiction_region, source_category, description, is_enabled, verification_status)
        VALUES 
        ('india_code', 'India Code', 'https://www.indiacode.nic.in', 'Legislative Department, Ministry of Law and Justice', 'Central', 'All India', 'Statutory Repository', 'Official digital repository for all Central Acts passed by the Parliament of India.', true, 'VERIFIED'),
        ('mole_central', 'Ministry of Labour & Employment', 'https://labour.gov.in', 'Ministry of Labour & Employment, Government of India', 'Central', 'All India', 'Central Ministry', 'Central ministry publishing subordinate rules, welfare notifications, and circulars.', true, 'VERIFIED'),
        ('egazette_india', 'e-Gazette of India', 'https://egazette.gov.in', 'Directorate of Printing, Ministry of Housing and Urban Affairs', 'Central', 'All India', 'Official Gazette', 'Official Gazette publication of enforcement notifications, statutory orders, and amendments.', true, 'VERIFIED'),
        ('state_delhi', 'Delhi Labour Department', 'https://labour.delhi.gov.in', 'Office of the Labour Commissioner, Government of NCT of Delhi', 'State - Delhi', 'Delhi', 'State Labour Department', 'State regulations governing shops, commercial establishments, and minimum wages in NCT of Delhi.', true, 'VERIFIED'),
        ('state_maharashtra', 'Maharashtra Labour Department', 'https://mahakamgar.maharashtra.gov.in', 'Industry, Energy and Labour Department, Government of Maharashtra', 'State - Maharashtra', 'Maharashtra', 'State Labour Department', 'Official department overseeing employment conditions, contract labour, and shops in Maharashtra.', true, 'VERIFIED'),
        ('state_karnataka', 'Karnataka Labour Department', 'https://labour.karnataka.gov.in', 'Department of Labour, Government of Karnataka', 'State - Karnataka', 'Karnataka', 'State Labour Department', 'State regulations governing commercial establishments, working hours, and standing orders in Karnataka.', true, 'VERIFIED')
        ON CONFLICT (repo_key) DO NOTHING;
    """)

    # 4. Migrate existing bundled documents: set source_type='BUNDLED', indexing_status='INDEXED' where active, and clean bundled:// prefix
    op.execute("""
        UPDATE legal_sources 
        SET source_type = 'BUNDLED',
            source_verification_status = 'VERIFIED',
            indexing_status = CASE WHEN is_active THEN 'INDEXED' ELSE 'NOT_INDEXED' END,
            local_document_ref = 'doc_' || id,
            source_url = NULL
        WHERE source_url LIKE 'bundled://%';

        UPDATE legal_sources
        SET local_document_ref = 'doc_' || id,
            source_verification_status = 'OFFICIAL_DOMAIN',
            indexing_status = CASE WHEN is_active THEN 'INDEXED' ELSE 'NOT_INDEXED' END
        WHERE local_document_ref IS NULL;
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(None, 'legal_sources', type_='foreignkey')
    op.drop_index(op.f('ix_legal_sources_local_document_ref'), table_name='legal_sources')
    op.alter_column('legal_sources', 'source_url',
               existing_type=sa.VARCHAR(length=1024),
               nullable=False)
    op.drop_column('legal_sources', 'indexing_status')
    op.drop_column('legal_sources', 'repository_id')
    op.drop_column('legal_sources', 'local_document_ref')
    op.drop_column('legal_sources', 'source_verification_status')
    op.drop_column('legal_sources', 'source_type')
    op.drop_column('legal_sources', 'resolved_url')
    op.drop_index(op.f('ix_legal_repositories_repo_key'), table_name='legal_repositories')
    op.drop_index(op.f('ix_legal_repositories_id'), table_name='legal_repositories')
    op.drop_table('legal_repositories')
