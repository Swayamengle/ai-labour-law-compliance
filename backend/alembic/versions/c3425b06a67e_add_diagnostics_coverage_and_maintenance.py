"""add_diagnostics_coverage_and_maintenance

Revision ID: c3425b06a67e
Revises: b7f3811c4266
Create Date: 2026-10-13 14:55:58.656768

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import func


# revision identifiers, used by Alembic.
revision: str = 'c3425b06a67e'
down_revision: Union[str, Sequence[str], None] = 'b7f3811c4266'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Add diagnostic and provenance columns to legal_sources
    op.add_column('legal_sources', sa.Column('http_status', sa.Integer(), nullable=True))
    op.add_column('legal_sources', sa.Column('failure_category', sa.String(length=64), nullable=True))
    op.add_column('legal_sources', sa.Column('download_attempts', sa.Integer(), server_default='1', nullable=False))
    op.add_column('legal_sources', sa.Column('last_attempted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('legal_sources', sa.Column('alternative_source_url', sa.String(length=1024), nullable=True))
    op.add_column('legal_sources', sa.Column('gazette_notification_number', sa.String(length=255), nullable=True))
    op.add_column('legal_sources', sa.Column('issuing_authority', sa.String(length=255), nullable=True))
    op.add_column('legal_sources', sa.Column('upload_reason', sa.Text(), nullable=True))

    # 2. Create legal_coverage_requirements table
    op.create_table(
        'legal_coverage_requirements',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('compliance_topic', sa.String(length=128), nullable=False, index=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('instrument_type', sa.String(length=64), nullable=False),
        sa.Column('jurisdiction', sa.String(length=128), nullable=False),
        sa.Column('region_state', sa.String(length=128), nullable=True),
        sa.Column('issuing_authority', sa.String(length=255), nullable=False),
        sa.Column('statutory_reference', sa.String(length=255), nullable=True),
        sa.Column('is_mandatory', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=64), server_default='REQUIRED_MISSING', nullable=False, index=True),
        sa.Column('matched_source_id', sa.Integer(), sa.ForeignKey('legal_sources.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False),
    )

    # 3. Create maintenance_job_logs table
    op.create_table(
        'maintenance_job_logs',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('job_type', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=64), server_default='RUNNING', nullable=False),
        sa.Column('triggered_by', sa.String(length=128), server_default='SYSTEM_SCHEDULER', nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=func.now(), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('items_checked', sa.Integer(), server_default='0', nullable=False),
        sa.Column('items_recovered', sa.Integer(), server_default='0', nullable=False),
        sa.Column('items_failed', sa.Integer(), server_default='0', nullable=False),
        sa.Column('error_summary', sa.Text(), nullable=True),
        sa.Column('details_json', sa.Text(), nullable=True),
    )

    # 4. Seed baseline statutory requirements for Indian employment compliance
    op.execute("""
        INSERT INTO legal_coverage_requirements (
            compliance_topic, title, instrument_type, jurisdiction, region_state, issuing_authority, statutory_reference, is_mandatory, description, status
        ) VALUES 
        (
            'Wages & Remuneration',
            'The Code on Wages, 2019',
            'Code',
            'Central',
            NULL,
            'Parliament of India / Ministry of Labour & Employment',
            'Act No. 29 of 2019',
            true,
            'Consolidates laws relating to minimum wages, payment of wages, bonus, and equal remuneration.',
            'REQUIRED_MISSING'
        ),
        (
            'Wages & Remuneration',
            'Code on Wages (Central) Rules, 2026',
            'Rules',
            'Central',
            NULL,
            'Ministry of Labour & Employment',
            'G.S.R. Central Rules',
            true,
            'Prescribes procedure for fixation of minimum wages, calculation of standard working hours and overtime.',
            'REQUIRED_MISSING'
        ),
        (
            'Industrial Relations',
            'The Industrial Relations Code, 2020',
            'Code',
            'Central',
            NULL,
            'Parliament of India / Ministry of Labour & Employment',
            'Act No. 35 of 2020',
            true,
            'Consolidates Trade Unions Act, Industrial Employment (Standing Orders) Act, and Industrial Disputes Act.',
            'REQUIRED_MISSING'
        ),
        (
            'Industrial Relations',
            'Industrial Relations (Central) Rules, 2026',
            'Rules',
            'Central',
            NULL,
            'Ministry of Labour & Employment',
            'Central Subordinate Rules',
            true,
            'Model standing orders, dispute conciliation procedures, and notice of strike/lock-out requirements.',
            'REQUIRED_MISSING'
        ),
        (
            'Social Security & Welfare',
            'The Code on Social Security, 2020',
            'Code',
            'Central',
            NULL,
            'Parliament of India / Ministry of Labour & Employment',
            'Act No. 36 of 2020',
            true,
            'Extends social security to employees, gig workers, platform workers, and unorganized workers.',
            'REQUIRED_MISSING'
        ),
        (
            'Social Security & Welfare',
            'Social Security (Central) Rules, 2026',
            'Rules',
            'Central',
            NULL,
            'Ministry of Labour & Employment',
            'Central Subordinate Rules',
            true,
            'Rules covering provident fund, gratuity, maternity benefit, employee compensation, and cess.',
            'REQUIRED_MISSING'
        ),
        (
            'Occupational Safety & Health',
            'The Occupational Safety, Health and Working Conditions Code, 2020',
            'Code',
            'Central',
            NULL,
            'Parliament of India / Ministry of Labour & Employment',
            'Act No. 37 of 2020',
            true,
            'Regulates safety, health, and working conditions across factories, establishments, and IT premises.',
            'REQUIRED_MISSING'
        ),
        (
            'Occupational Safety & Health',
            'Occupational Safety, Health and Working Conditions (Central) Rules, 2026',
            'Rules',
            'Central',
            NULL,
            'Ministry of Labour & Employment',
            'Central Subordinate Rules',
            true,
            'Operational standards for health, cleanliness, ventilation, canteen, and leave with wages.',
            'REQUIRED_MISSING'
        ),
        (
            'Social Security & Welfare',
            'The Payment of Gratuity Act, 1972',
            'Act',
            'Central',
            NULL,
            'Parliament of India',
            'Act No. 39 of 1972',
            true,
            'Statutory scheme for payment of gratuity to employees in factories, shops, and other establishments.',
            'REQUIRED_MISSING'
        ),
        (
            'Social Security & Welfare',
            'The Maternity Benefit Act, 1961',
            'Act',
            'Central',
            NULL,
            'Parliament of India',
            'Act No. 53 of 1961',
            true,
            'Regulates employment of women in certain establishments during maternity and provides paid leave.',
            'REQUIRED_MISSING'
        ),
        (
            'State Shops & Commercial Establishments',
            'Delhi Shops and Establishments Act, 1954 and Rules',
            'Act',
            'State - Delhi',
            'Delhi',
            'Government of NCT of Delhi / Labour Commissioner',
            'Delhi Act No. 7 of 1954',
            true,
            'Working hours, opening/closing times, overtime rates, and leave for shops and commercial offices in Delhi.',
            'REQUIRED_MISSING'
        ),
        (
            'State Shops & Commercial Establishments',
            'Maharashtra Shops and Establishments (Regulation of Employment and Conditions of Service) Act, 2017',
            'Act',
            'State - Maharashtra',
            'Maharashtra',
            'Government of Maharashtra / Labour Department',
            'Maharashtra Act No. LXI of 2017',
            true,
            'Regulation of employment, conditions of service, weekly holidays, and working hours in Maharashtra.',
            'REQUIRED_MISSING'
        ),
        (
            'State Shops & Commercial Establishments',
            'Karnataka Shops and Commercial Establishments Act, 1961 and Rules',
            'Act',
            'State - Karnataka',
            'Karnataka',
            'Government of Karnataka / Department of Labour',
            'Karnataka Act No. 8 of 1962',
            true,
            'Regulation of conditions of work and employment in shops and commercial establishments in Karnataka.',
            'REQUIRED_MISSING'
        );

        -- Immediately associate existing active bundled laws with matching coverage requirements
        UPDATE legal_coverage_requirements r
        SET matched_source_id = s.id,
            status = 'APPROVED_INDEXED'
        FROM legal_sources s
        WHERE (s.document_title ILIKE '%' || r.title || '%' OR r.title ILIKE '%' || REPLACE(s.document_title, '.pdf', '') || '%')
          AND s.is_active = true;
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('maintenance_job_logs')
    op.drop_table('legal_coverage_requirements')
    op.drop_column('legal_sources', 'upload_reason')
    op.drop_column('legal_sources', 'issuing_authority')
    op.drop_column('legal_sources', 'gazette_notification_number')
    op.drop_column('legal_sources', 'alternative_source_url')
    op.drop_column('legal_sources', 'last_attempted_at')
    op.drop_column('legal_sources', 'download_attempts')
    op.drop_column('legal_sources', 'failure_category')
    op.drop_column('legal_sources', 'http_status')
