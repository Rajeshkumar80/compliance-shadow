"""Local SQLite store: engine, session factory, schema init + seed, and the
``get_db`` FastAPI dependency.

``DATA_BACKEND=local`` (the default) selects this store. The module-level
``engine`` and ``SessionLocal`` are reference-replaced by the test fixture to
point at a temp database.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Any, Generator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import (
    Base,
    BusinessRecord,
    DocumentVersion,
    Organisation,
    RegulatoryChange,
    RegulatoryRule,
    RuleEvidence,
    SourceDocument,
)

# The id of the organisation seeded by init_db(); used as the default org by the
# auth dependency when no bearer token is supplied.
DEFAULT_ORG_ID = "ORG001"


def _default_db_path() -> Path:
    """Path to ``backend/.data/compliance.db`` (created if missing)."""
    # __file__ is backend/app/db/local_store.py → .parent.parent.parent = backend/
    backend_dir = Path(__file__).resolve().parent.parent.parent
    data_dir = backend_dir / ".data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "compliance.db"


DATABASE_URL: str = os.environ.get(
    "DATABASE_URL", f"sqlite:///{_default_db_path().as_posix()}"
)

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}, future=True
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    """Enable SQLite WAL journaling for safe concurrent reads and online backups."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()

SessionLocal = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False, future=True
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped session (closed on exit)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Demo rule library: sample obligations across jurisdictions so the rule
# library page has data on a fresh install. Fictional summaries, not official text.
SEED_RULES: list[tuple[dict[str, Any], dict[str, Any]]] = [
    (
        {
            "rule_id": "RULE001",
            "version_label": "v1",
            "title": "Maintain valid export documentation",
            "obligation": "Exporters shall maintain valid export documentation for each shipment.",
            "effective_date": "2024-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 4,
            "clause_reference": "3.2",
            "supporting_excerpt": "Exporters shall maintain valid export documentation for each shipment.",
        },
    ),
    (
        {
            "rule_id": "RULE002",
            "version_label": "v1",
            "title": "Refund of integrated tax on zero-rated supplies",
            "obligation": "A refund of integrated tax may be claimed on zero-rated supplies, subject to proof of export.",
            "effective_date": "2023-10-02",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 2,
            "clause_reference": "2.4",
            "supporting_excerpt": "A refund of integrated tax may be claimed on zero-rated supplies of services.",
        },
    ),
    (
        {
            "rule_id": "RULE003",
            "version_label": "v1",
            "title": "Advance authorisation redemption",
            "obligation": "Advance authorisation holders shall submit a redemption request within the stipulated period.",
            "effective_date": "2024-02-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "2.1",
            "supporting_excerpt": "Advance authorisation holders shall submit a redemption request within the stipulated period.",
        },
    ),
    (
        {
            "rule_id": "RULE004",
            "version_label": "v1",
            "title": "Refund application deadline for zero-rated supplies",
            "obligation": "An application for refund of integrated tax on zero-rated supplies shall be filed within 2 years from the relevant date.",
            "effective_date": "2023-10-02",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 5,
            "clause_reference": "Rule 96",
            "supporting_excerpt": "An application for refund of integrated tax on zero-rated supplies shall be filed within 2 years from the relevant date.",
        },
    ),
    (
        {
            "rule_id": "RULE005",
            "version_label": "v1",
            "title": "Export record retention period",
            "obligation": "Exporters shall retain shipping bills and export-related records for not less than 6 years from the date of export.",
            "effective_date": "2024-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 3,
            "clause_reference": "3.3",
            "supporting_excerpt": "Exporters shall retain shipping bills and export-related records for not less than 6 years from the date of export.",
        },
    ),
    (
        {
            "rule_id": "RULE006",
            "version_label": "v1",
            "title": "Personal data breach notification",
            "obligation": "A data fiduciary shall notify the Data Protection Board of India of a personal data breach within 72 hours of becoming aware of it.",
            "effective_date": "2025-05-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 8,
            "clause_reference": "8.2",
            "supporting_excerpt": "A data fiduciary shall notify the Data Protection Board of India of a personal data breach within 72 hours of becoming aware of it.",
        },
    ),
    (
        {
            "rule_id": "RULE-EU-001",
            "version_label": "v1",
            "title": "Customs declaration records retention",
            "obligation": "Importers and exporters shall retain customs declaration records for the period set by customs authorities.",
            "effective_date": "2023-05-01",
            "jurisdiction": "EU",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 6,
            "clause_reference": "Art. 51",
            "supporting_excerpt": "Economic operators shall keep documents and information for the period required by the customs authority.",
        },
    ),
    (
        {
            "rule_id": "RULE-EU-002",
            "version_label": "v1",
            "title": "Data subject access request response",
            "obligation": "Organisations shall respond to a data subject access request within the statutory period.",
            "effective_date": "2018-05-25",
            "jurisdiction": "EU",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 12,
            "clause_reference": "Art. 15",
            "supporting_excerpt": "The controller shall provide a copy of the personal data undergoing processing without undue delay.",
        },
    ),
    (
        {
            "rule_id": "RULE-US-001",
            "version_label": "v1",
            "title": "Import manifest retention",
            "obligation": "Importers shall retain import manifest and entry records for the period required by customs.",
            "effective_date": "2024-01-01",
            "jurisdiction": "US",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 3,
            "clause_reference": "19 CFR 163",
            "supporting_excerpt": "Records required to be kept shall be retained for the period specified by regulation.",
        },
    ),
    (
        {
            "rule_id": "RULE-US-003",
            "version_label": "v1",
            "title": "Entry summary filing deadline",
            "obligation": "An entry summary for imported merchandise shall be filed within 10 days of the entry of the merchandise.",
            "effective_date": "2024-01-01",
            "jurisdiction": "US",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 2,
            "clause_reference": "19 CFR 142.12",
            "supporting_excerpt": "An entry summary for imported merchandise shall be filed within 10 days of the entry of the merchandise.",
        },
    ),
    (
        {
            "rule_id": "RULE-US-002",
            "version_label": "v1",
            "title": "Export licence screening for restricted items",
            "obligation": "Exporters shall screen restricted items against the applicable licence requirements before export.",
            "effective_date": "2023-11-14",
            "jurisdiction": "US",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "§ 736.2",
            "supporting_excerpt": "No person may export items subject to the regulations without the required authorisation.",
        },
    ),
    (
        {
            "rule_id": "IN-DPDP-001",
            "version_label": "v1",
            "title": "DPDPA 2023 — Personal Data Breach Notification",
            "obligation": "A data fiduciary shall notify the Data Protection Board of India and affected data principals of a personal data breach within 72 hours of becoming aware of it. The notification shall include the nature of the breach, categories of data affected, and remedial action taken.",
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 8(6), DPDPA 2023",
            "supporting_excerpt": "A Data Fiduciary shall, upon becoming aware of a personal data breach, notify the Board and each affected Data Principal within 72 hours.",
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-DPDP-002",
            "version_label": "v1",
            "title": "DPDPA 2023 — Data Retention Limitation",
            "obligation": "A data fiduciary shall not retain personal data beyond the period necessary for the purpose for which the data was collected. Personal data shall be erased once the purpose is fulfilled. Data fiduciaries must implement a documented data retention and deletion policy.",
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 8(7), DPDPA 2023",
            "supporting_excerpt": "A Data Fiduciary shall erase personal data upon the Data Principal withdrawing consent or as soon as the purpose is no longer being served.",
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-DPDP-003",
            "version_label": "v1",
            "title": "DPDPA 2023 — Data Principal Consent Requirements",
            "obligation": "A data fiduciary shall obtain free, specific, informed, unconditional, and unambiguous consent from the data principal before processing personal data. The consent request must be presented separately from other information and in clear plain language. Data principals must be able to withdraw consent at any time.",
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 6, DPDPA 2023",
            "supporting_excerpt": "Consent of the Data Principal shall be free, specific, informed, unconditional and unambiguous.",
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-DPDP-004",
            "version_label": "v1",
            "title": "DPDPA 2023 — Significant Data Fiduciary Obligations",
            "obligation": "A Significant Data Fiduciary must appoint a Data Protection Officer based in India, undertake periodic Data Protection Impact Assessments, and conduct an independent data audit at least annually. Cloud service providers processing large volumes of personal data may be classified as Significant Data Fiduciaries.",
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 10, DPDPA 2023",
            "supporting_excerpt": "A Significant Data Fiduciary shall appoint a Data Protection Officer and undertake a Data Protection Impact Assessment.",
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-DPDP-005",
            "version_label": "v1",
            "title": "DPDPA 2023 — Cross-Border Data Transfer",
            "obligation": "Personal data may only be transferred outside India to countries notified by the Central Government. Data fiduciaries must ensure that the recipient country provides an adequate level of protection for personal data equivalent to DPDPA standards.",
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 16, DPDPA 2023",
            "supporting_excerpt": "The Central Government may restrict the transfer of personal data to countries or territories outside India.",
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CERT-001",
            "version_label": "v1",
            "title": "CERT-In 2022 — Mandatory Cyber Incident Reporting within 6 Hours",
            "obligation": "Service providers, intermediaries, data centres, body corporates, and government organisations shall mandatorily report cyber security incidents to CERT-In within 6 hours of noticing such incidents. Incidents include data breaches, ransomware attacks, unauthorised access, and malware infections.",
            "effective_date": "2022-04-28",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Direction 1, CERT-In Directions 2022 (Section 70B IT Act)",
            "supporting_excerpt": "Service providers, intermediaries, data centres and body corporates shall mandatorily report cyber security incidents to CERT-In within 6 hours of noticing such incidents.",
            "source_url": "https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CERT-002",
            "version_label": "v1",
            "title": "CERT-In 2022 — ICT System Log Retention for 180 Days",
            "obligation": "All ICT system logs, including access logs, security logs, and transaction logs, must be securely maintained within Indian jurisdiction for a rolling period of 180 days. Logs must be provided to CERT-In upon demand.",
            "effective_date": "2022-04-28",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 2,
            "clause_reference": "Direction 2(iii), CERT-In Directions 2022",
            "supporting_excerpt": "All ICT system logs shall be maintained securely within Indian jurisdiction for a rolling period of 180 days and shall be provided to CERT-In as and when directed.",
            "source_url": "https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CERT-003",
            "version_label": "v1",
            "title": "CERT-In 2022 — Mandatory NTP Synchronisation",
            "obligation": "All ICT infrastructure components must synchronise their system clocks with the Network Time Protocol (NTP) server of the National Informatics Centre (NIC) or National Physical Laboratory (NPL). Accurate timestamps are essential for incident forensics.",
            "effective_date": "2022-04-28",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 2,
            "clause_reference": "Direction 2(iv), CERT-In Directions 2022",
            "supporting_excerpt": "All ICT system clocks must be synchronised with Network Time Protocol (NTP) server of NIC or NPL.",
            "source_url": "https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-GST-001",
            "version_label": "v1",
            "title": "CGST Act 2017 — GST Record Retention for 72 Months",
            "obligation": "Every registered person shall keep and maintain accounts, records, and books of accounts at the principal place of business for not less than 72 months (6 years) from the due date of furnishing the annual return for the year to which such records pertain.",
            "effective_date": "2017-07-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 36, CGST Act 2017",
            "supporting_excerpt": "Every registered person shall keep and maintain books of account or other records until the expiry of seventy-two months from the due date of furnishing of annual return.",
            "source_url": "https://www.cbic.gov.in/resources//htdocs-cbec/gst/CGST-Act-updated-30092023.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CA-001",
            "version_label": "v1",
            "title": "Companies Act 2013 — Financial Records Retention for 8 Years",
            "obligation": "Every company shall keep and maintain books of account and financial statements for a period of not less than 8 years immediately preceding the current year. Electronic records must be backed up to servers physically located in India.",
            "effective_date": "2014-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 128(5), Companies Act 2013",
            "supporting_excerpt": "Every company shall keep its books of account for every financial year for a period of not less than eight years immediately preceding the relevant financial year.",
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/2192/1/AAA1201318.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CA-002",
            "version_label": "v1",
            "title": "Companies Act 2013 — Data Localisation for Electronic Records",
            "obligation": "Where books of account and financial statements are kept in electronic form, the servers and other hardware where the books are kept should be physically located in India at all times. A backup of such data must be maintained in Indian servers.",
            "effective_date": "2014-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 128(1) proviso, Companies Act 2013",
            "supporting_excerpt": "Where such books of account are kept in electronic mode, the books of account and other relevant books and papers shall remain accessible in India at all times.",
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/2192/1/AAA1201318.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-RBI-001",
            "version_label": "v1",
            "title": "RBI Payment Aggregator Guidelines — Data Storage in India",
            "obligation": "Payment aggregators and payment gateways must store all payment transaction data exclusively in India. End-to-end transaction data, including customer data, must not be stored abroad. Only for processing purposes may the data be transmitted outside India, but it must be deleted from foreign systems within one business day.",
            "effective_date": "2021-07-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "RBI PA/PG Guidelines 2020 — Storage of Payment Data",
            "supporting_excerpt": "All data related to payment systems shall be stored in systems only in India. Only for processing, data may be sent outside India but shall not be stored and must be deleted within one business day.",
            "source_url": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11822",
        },
    ),
]


def _seed_rules(db: Session) -> None:
    """Insert any missing demo rules + evidence (safe to run on every start)."""
    for rule, evidence in SEED_RULES:
        exists = (
            db.query(RegulatoryRule)
            .filter_by(rule_id=rule["rule_id"], version_label=rule["version_label"])
            .first()
        )
        if exists is None:
            db.add(RegulatoryRule(organisation_id=DEFAULT_ORG_ID, **rule))
        has_evidence = (
            db.query(RuleEvidence).filter_by(rule_id=rule["rule_id"]).first()
        )
        if has_evidence is None:
            db.add(
                RuleEvidence(
                    organisation_id=DEFAULT_ORG_ID, rule_id=rule["rule_id"], **evidence
                )
            )
    db.commit()


def _seed(db: Session) -> None:
    """Seed sample data so list endpoints return data with no cloud keys."""
    if db.get(Organisation, DEFAULT_ORG_ID) is not None:
        return

    db.add(
        Organisation(
            organisation_id=DEFAULT_ORG_ID,
            name="Compliance Shadow — Indian Regulatory Intelligence",
            jurisdiction="IN",
            industry="regulatory-intelligence",
            policy_profile="indian_regulations",
        )
    )

    db.add(
        SourceDocument(
            source_id="SRC001",
            organisation_id=DEFAULT_ORG_ID,
            source_url="https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
            authority="MeitY",
            title="Digital Personal Data Protection Act, 2023",
            publication_date="2023-08-11",
            content_hash="sha256:dpdpa2023",
            duckduckgo_query="DPDPA 2023 India Code",
        )
    )

    db.add(
        DocumentVersion(
            version_id="VER001",
            document_id="SRC001",
            organisation_id=DEFAULT_ORG_ID,
            version_label="v1",
            retrieval_timestamp=datetime.utcnow(),
            extraction_status="complete",
        )
    )

    for shipment_id in ("SHIP001", "SHIP002", "SHIP003", "SHIP004"):
        db.add(
            BusinessRecord(
                organisation_id=DEFAULT_ORG_ID,
                record_type="shipment",
                shipment_id=shipment_id,
                record_metadata={
                    "destination": "sample-destination",
                    "product_category": "textiles",
                    "invoice_value": 25000,
                },
            )
        )
    db.add(
        BusinessRecord(
            organisation_id=DEFAULT_ORG_ID,
            record_type="product",
            product_id="PROD001",
            record_metadata={
                "product_category": "textiles",
                "hs_code": "6109",
            },
        )
    )

    # An authentic Indian regulatory change
    db.add(
        RegulatoryChange(
            change_id="CHANGE001",
            organisation_id=DEFAULT_ORG_ID,
            title="DPDPA 2023: Section 8(6) Mandatory Personal Data Breach Notification",
            description=(
                "Data fiduciaries must notify the Data Protection Board of India "
                "and data principals of personal data breaches within 72 hours under "
                "Section 8(6) of DPDPA 2023."
            ),
            status="active",
            source_document_id="SRC001",
        )
    )

    db.commit()


def _ensure_columns() -> None:
    """Add newer nullable columns to existing SQLite databases.

    ``create_all`` never alters existing tables, so demo databases created
    before a column was added need this one-off patch.
    """
    # shortcut: sqlite-only ALTERs; use Alembic when another backend matters.
    with engine.begin() as connection:
        # rule_evidence.source_url
        columns = {
            row[1]
            for row in connection.exec_driver_sql("PRAGMA table_info(rule_evidence)")
        }
        if columns and "source_url" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE rule_evidence ADD COLUMN source_url VARCHAR"
            )
        # regulatory_rules.authority
        columns = {
            row[1]
            for row in connection.exec_driver_sql("PRAGMA table_info(regulatory_rules)")
        }
        if columns and "authority" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE regulatory_rules ADD COLUMN authority VARCHAR"
            )
        # regulatory_rules.category
        if columns and "category" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE regulatory_rules ADD COLUMN category VARCHAR"
            )
        # regulatory_rules.applies_to
        if columns and "applies_to" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE regulatory_rules ADD COLUMN applies_to JSON"
            )
        # regulatory_rules.sector_tags
        if columns and "sector_tags" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE regulatory_rules ADD COLUMN sector_tags JSON"
            )
        # regulatory_rules.threshold
        if columns and "threshold" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE regulatory_rules ADD COLUMN threshold JSON"
            )
        # organization_profiles business-profile columns
        columns = {
            row[1]
            for row in connection.exec_driver_sql(
                "PRAGMA table_info(organization_profiles)"
            )
        }
        if columns:
            for name, sql_type in (
                ("legal_name", "VARCHAR"),
                ("size_class", "VARCHAR"),
                ("sector", "VARCHAR"),
                ("handles_personal_data", "BOOLEAN"),
                ("handles_payments", "BOOLEAN"),
                ("uses_cloud", "BOOLEAN"),
                ("exports", "BOOLEAN"),
                ("employee_count", "INTEGER"),
                ("annual_turnover_inr", "FLOAT"),
            ):
                if name not in columns:
                    connection.exec_driver_sql(
                        f"ALTER TABLE organization_profiles ADD COLUMN {name} {sql_type}"
                    )


def init_db() -> None:
    """Create all tables (if absent) and seed sample data (idempotent)."""
    Base.metadata.create_all(bind=engine)
    _ensure_columns()
    with SessionLocal() as session:
        _seed(session)
        _seed_rules(session)


__all__ = [
    "DEFAULT_ORG_ID",
    "DATABASE_URL",
    "engine",
    "SessionLocal",
    "get_db",
    "init_db",
]
