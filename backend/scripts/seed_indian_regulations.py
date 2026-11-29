"""Seed 25+ authentic Indian regulatory rules into the SQLite database.

Run from the backend directory:
    python scripts/seed_indian_regulations.py

This script is idempotent — safe to run multiple times. It will not duplicate
existing rules. Source URLs point to official Indian government portals.

DISCLAIMER: The obligation text below is a faithful plain-language summary of
publicly known statutory obligations from the cited official sources.
This is a demo tool — always consult the official text before legal reliance.
"""

from __future__ import annotations

import os
import sys

# Allow running from backend/ directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.local_store import SessionLocal, DEFAULT_ORG_ID, init_db
from app.db.models import RegulatoryRule, RuleEvidence

# ---------------------------------------------------------------------------
# Indian Regulatory Rules — 25 entries across major authorities
# Format: (rule_dict, evidence_dict)
# ---------------------------------------------------------------------------
INDIAN_RULES: list[tuple[dict, dict]] = [
    # -----------------------------------------------------------------------
    # 1. COMPANIES ACT, 2013 — MCA
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-CA-001",
            "version_label": "v1",
            "title": "Annual Financial Statements — Preparation and Filing",
            "obligation": (
                "Every company shall prepare a Balance Sheet, Statement of Profit and Loss, "
                "Cash Flow Statement, and Notes to Accounts for each financial year. "
                "Listed companies and large companies must prepare Consolidated Financial Statements. "
                "The financial statements must be approved by the Board of Directors and signed "
                "before filing with the Registrar of Companies within 60 days of AGM."
            ),
            "effective_date": "2014-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 129, Companies Act 2013",
            "supporting_excerpt": (
                "The financial statements shall give a true and fair view of the state of affairs of "
                "the company or companies, comply with the accounting standards notified under section 133 "
                "and shall be in the form or forms as may be provided for different class or classes of "
                "companies in Schedule III."
            ),
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/2192/1/AAA1201318.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CA-002",
            "version_label": "v1",
            "title": "Statutory Audit — Appointment of Auditor",
            "obligation": (
                "Every company shall appoint a statutory auditor at the first Annual General Meeting "
                "and the auditor shall hold office for 5 years. Individual auditors can serve for a "
                "maximum of 5 consecutive years; audit firms for 10 consecutive years. "
                "Mandatory rotation applies to listed companies and certain classes of unlisted companies."
            ),
            "effective_date": "2014-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 139, Companies Act 2013",
            "supporting_excerpt": (
                "Every company shall, at the first annual general meeting, appoint an individual or a "
                "firm as an auditor who shall hold office from the conclusion of that meeting till the "
                "conclusion of its sixth annual general meeting and thereafter till the conclusion of "
                "every sixth meeting."
            ),
            "source_url": "https://www.mca.gov.in/Ministry/pdf/CompaniesAct2013.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CA-003",
            "version_label": "v1",
            "title": "Board of Directors — Minimum Composition",
            "obligation": (
                "Every public company shall have at least 3 directors; a private company at least 2; "
                "and a One Person Company at least 1. Every listed company and certain public companies "
                "shall have at least one-third of the total directors as independent directors. "
                "Every company shall have at least one woman director (listed companies and large companies)."
            ),
            "effective_date": "2014-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 149, Companies Act 2013",
            "supporting_excerpt": (
                "Every public company shall have a minimum number of three directors and every private company "
                "shall have minimum two directors. Such class or classes of companies as may be prescribed "
                "shall have at least one woman director."
            ),
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/2192/1/AAA1201318.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CA-004",
            "version_label": "v1",
            "title": "Director's Report — Mandatory Disclosures",
            "obligation": (
                "The Board of Directors shall attach a Directors' Report to every Balance Sheet. "
                "It must include: state of company affairs, proposed dividend, material changes after "
                "year end, conservation of energy and technology absorption, foreign exchange earnings, "
                "CSR activities, details of related party transactions, and a statement on internal "
                "financial controls. Listed companies must include a Corporate Governance Report."
            ),
            "effective_date": "2014-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 134, Companies Act 2013",
            "supporting_excerpt": (
                "There shall be attached to statements laid before a company in general meeting, a report "
                "by its Board of Directors, which shall include— (a) the web address, if any, where annual "
                "return referred to in sub-section (3) of section 92 has been placed; (b) number of meetings "
                "of the Board; (c) Directors' Responsibility Statement."
            ),
            "source_url": "https://www.mca.gov.in/Ministry/pdf/CompaniesAct2013.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 2. GST / CGST — CBIC
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-GST-001",
            "version_label": "v1",
            "title": "GST Registration — Mandatory Threshold",
            "obligation": (
                "Every supplier whose aggregate turnover in a financial year exceeds ₹20 lakh "
                "(₹10 lakh for specified special category states) shall be liable to register under GST. "
                "Service providers with turnover above ₹20 lakh and goods suppliers above ₹40 lakh "
                "(for most states) must obtain GSTIN before commencing taxable supplies."
            ),
            "effective_date": "2017-07-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 22, CGST Act 2017",
            "supporting_excerpt": (
                "Every supplier shall be liable to be registered under this Act in the State or Union "
                "territory, other than special category States, from where he makes a taxable supply "
                "of goods or services or both, if his aggregate turnover in a financial year exceeds "
                "twenty lakh rupees."
            ),
            "source_url": "https://www.cbic.gov.in/resources//htdocs-cbec/gst/CGST-Act-updated-30092023.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-GST-002",
            "version_label": "v1",
            "title": "GST Returns — GSTR-1 Filing Deadline",
            "obligation": (
                "Every registered person shall furnish details of outward supplies in GSTR-1 by the "
                "11th of the following month (for monthly filers with turnover above ₹5 crore). "
                "Quarterly filers (QRMP scheme, turnover up to ₹5 crore) must file by the 13th of the "
                "month following each quarter. Late filing attracts interest at 18% per annum and "
                "late fee of ₹50 per day (₹20 for nil returns)."
            ),
            "effective_date": "2017-07-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 37, CGST Act 2017; Rule 59, CGST Rules 2017",
            "supporting_excerpt": (
                "Every registered person, other than an Input Service Distributor, a non-resident taxable "
                "person and a person paying tax under the provisions of section 10 or section 51 or "
                "section 52, shall furnish, electronically, in such form and in such manner as may be "
                "prescribed, the details of outward supplies of goods or services or both effected during "
                "a tax period on or before the eleventh day of the month succeeding the said tax period."
            ),
            "source_url": "https://www.cbic.gov.in/resources//htdocs-cbec/gst/CGST-Act-updated-30092023.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-GST-003",
            "version_label": "v1",
            "title": "GST — Tax Invoice Requirements",
            "obligation": (
                "A registered supplier of goods or services shall issue a tax invoice containing: "
                "name, address and GSTIN of supplier and recipient; consecutive invoice number; "
                "date of issue; HSN/SAC code; description, quantity and value of supply; taxable value; "
                "rate and amount of CGST, SGST/UTGST, IGST; place of supply; and digital signature. "
                "Invoice must be issued within 30 days of supply of services (45 days for banking/NBFC)."
            ),
            "effective_date": "2017-07-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 31, CGST Act 2017; Rule 46, CGST Rules 2017",
            "supporting_excerpt": (
                "A registered person supplying taxable goods shall, before or at the time of removal of "
                "goods for supply to the recipient, issue a tax invoice showing the description, quantity "
                "and value of goods, the tax charged thereon and such other particulars as may be prescribed."
            ),
            "source_url": "https://www.cbic.gov.in/resources//htdocs-cbec/gst/CGST-Act-updated-30092023.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-GST-004",
            "version_label": "v1",
            "title": "GST — Record Retention Period",
            "obligation": (
                "Every registered person shall keep and maintain accounts and records for a period of "
                "not less than 72 months (6 years) from the due date of furnishing of annual return "
                "for the year to which such records pertain. Records must include production, inward "
                "and outward supply, stock, input tax credit claimed, output tax payable and paid."
            ),
            "effective_date": "2017-07-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 36, CGST Act 2017",
            "supporting_excerpt": (
                "Every registered person required to keep and maintain books of account or other records "
                "in accordance with the provisions of sub-section (2) of section 35 shall retain them "
                "until the expiry of seventy-two months from the due date of furnishing of annual return "
                "for the year pertaining to such accounts and records."
            ),
            "source_url": "https://www.cbic.gov.in/resources//htdocs-cbec/gst/CGST-Act-updated-30092023.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 3. CUSTOMS ACT, 1962 — CBIC
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-CUS-001",
            "version_label": "v1",
            "title": "Customs — Bill of Entry Filing",
            "obligation": (
                "The importer of any goods shall file a Bill of Entry for customs clearance. "
                "For goods arriving by sea, the Bill of Entry must be filed before or on the day of "
                "arrival of the vessel. For air cargo, before or within one day of arrival. "
                "Late filing attracts interest at 15% per annum on the duty amount for the delay period."
            ),
            "effective_date": "1962-02-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 46, Customs Act 1962",
            "supporting_excerpt": (
                "The importer of any goods, other than goods intended for transit or transhipment, "
                "shall make entry thereof by presenting to the proper officer a bill of entry for "
                "home consumption or warehousing in such form and manner as may be prescribed."
            ),
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/1483/1/196252.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CUS-002",
            "version_label": "v1",
            "title": "Customs — Record Retention by Importers/Exporters",
            "obligation": (
                "Every person who is required to maintain accounts, documents or records under the "
                "Customs Act shall retain them for a period of not less than 5 years from the date of "
                "filing of the bill of entry or the shipping bill. Records must include commercial "
                "invoices, packing lists, bills of lading, insurance documents, and import/export licences."
            ),
            "effective_date": "1962-02-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 46A, Customs Act 1962",
            "supporting_excerpt": (
                "Every importer, exporter or agent shall maintain accounts, documents and records for "
                "a period of not less than five years from the relevant date and shall make them available "
                "for inspection by the proper officer whenever required."
            ),
            "source_url": "https://www.cbic.gov.in/resources//htdocs-cbec/customs/cs-act/files/cs-act-280118.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 4. FOREIGN TRADE POLICY — DGFT
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-FTP-001",
            "version_label": "v1",
            "title": "IEC — Importer Exporter Code Requirement",
            "obligation": (
                "No person shall make any import or export except under an Importer-Exporter Code (IEC) "
                "granted by the DGFT. The IEC must be obtained before the first import or export transaction. "
                "IEC is a 10-digit PAN-linked unique number. It must be updated/renewed digitally every year "
                "between April–June to maintain active status."
            ),
            "effective_date": "2015-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Chapter 2, Foreign Trade Policy 2023; Section 7, FT(D&R) Act 1992",
            "supporting_excerpt": (
                "No export or import shall be made by any person without an Importer-Exporter Code unless "
                "such person is specifically exempted. Any person, company or institution, intending to "
                "import or export shall obtain an Importer-Exporter Code from the Regional Authority."
            ),
            "source_url": "https://www.dgft.gov.in/CP/",
        },
    ),
    (
        {
            "rule_id": "IN-FTP-002",
            "version_label": "v1",
            "title": "SEIS/MEIS — Export Benefit Scheme Compliance",
            "obligation": (
                "Exporters claiming benefits under export promotion schemes (MEIS, SEIS, RoDTEP, RoSCTL) "
                "must file shipping bills with correct scheme codes, maintain relevant records, and comply "
                "with DGFT audit requirements. Benefits once claimed cannot be re-claimed. Any "
                "misrepresentation may result in recovery of benefits with interest and penalty."
            ),
            "effective_date": "2023-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Chapter 3-4, Foreign Trade Policy 2023",
            "supporting_excerpt": (
                "Export promotion schemes require exporters to maintain proper records of export "
                "transactions, file requisite applications within prescribed time limits, and comply "
                "with the terms and conditions of the respective schemes. Incorrect claims shall be "
                "liable for recovery with interest and imposition of penalty."
            ),
            "source_url": "https://www.dgft.gov.in/CP/",
        },
    ),
    # -----------------------------------------------------------------------
    # 5. RBI — Banking and Finance
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-RBI-001",
            "version_label": "v1",
            "title": "KYC — Know Your Customer Compliance",
            "obligation": (
                "All Regulated Entities (banks, NBFCs, payment systems) shall implement a Board-approved "
                "KYC Policy covering: Customer Acceptance Policy, Customer Identification Procedures, "
                "Risk Management, and Monitoring of Transactions. KYC documents must be collected at "
                "account opening and periodically updated (high-risk customers: 2 years; medium: 8 years; "
                "low-risk: 10 years). CDD must be performed for all customers."
            ),
            "effective_date": "2016-02-25",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Master Direction — KYC Direction, 2016 (RBI/2015-16/42)",
            "supporting_excerpt": (
                "REs shall develop and implement a Board-approved KYC Policy incorporating the following "
                "elements: (a) Customer Acceptance Policy; (b) Risk Management; (c) Customer Identification "
                "Procedures; and (d) Monitoring of Transactions. The periodic updation of KYC shall be "
                "carried out at least once in every two years for high risk customers."
            ),
            "source_url": "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11566",
        },
    ),
    (
        {
            "rule_id": "IN-RBI-002",
            "version_label": "v1",
            "title": "FEMA — Foreign Exchange Transaction Reporting",
            "obligation": (
                "Any person resident in India who receives or makes a payment to a person outside India "
                "must comply with FEMA reporting requirements. Capital account transactions require prior "
                "RBI approval or are covered under LRS (Liberalised Remittance Scheme). Current account "
                "transactions allowed under Schedule I, II, III. AD Banks must report all forex transactions "
                "to RBI within prescribed timelines."
            ),
            "effective_date": "1999-06-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 10, FEMA 1999; RBI Master Direction on Reporting",
            "supporting_excerpt": (
                "Every Authorised Dealer shall report to the Reserve Bank all purchases and sales of "
                "foreign exchange made by it in such form and at such intervals as the Reserve Bank may "
                "direct. No person shall, except with the general or special permission of the Reserve Bank, "
                "make any payment to or for the credit of any person resident outside India."
            ),
            "source_url": "https://www.rbi.org.in/Scripts/BS_FemaNotifications.aspx",
        },
    ),
    # -----------------------------------------------------------------------
    # 6. DIGITAL PERSONAL DATA PROTECTION ACT, 2023 — MeitY
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-DPDP-001",
            "version_label": "v1",
            "title": "DPDPA — Consent Requirements for Data Processing",
            "obligation": (
                "A Data Fiduciary shall not process the personal data of a Data Principal unless consent "
                "is obtained. Consent must be free, specific, informed, unconditional, unambiguous, and "
                "signified by a clear affirmative action. A consent notice must specify: purpose of "
                "processing, the goods/services for which data is sought, and rights of the Data Principal. "
                "Consent may be withdrawn at any time, and withdrawal shall be as easy as giving consent."
            ),
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 6-7, Digital Personal Data Protection Act 2023",
            "supporting_excerpt": (
                "A Data Fiduciary may process personal data of a Data Principal only in accordance with "
                "the provisions of this Act and for a lawful purpose for which such Data Principal has "
                "given her consent. Consent of the Data Principal shall be free, specific, informed, "
                "unconditional and unambiguous with a clear affirmative action."
            ),
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-DPDP-002",
            "version_label": "v1",
            "title": "DPDPA — Data Breach Notification Obligation",
            "obligation": (
                "A Data Fiduciary shall, in the event of a personal data breach, notify the Data "
                "Protection Board of India and each affected Data Principal, in such manner as may be "
                "prescribed. The notification must describe the nature of the breach, the data affected, "
                "likely consequences, and measures taken to address the breach. "
                "The notification to the Board must be made as soon as possible, and at minimum within "
                "72 hours of becoming aware of the breach."
            ),
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 8(6), Digital Personal Data Protection Act 2023",
            "supporting_excerpt": (
                "A Data Fiduciary shall, upon becoming aware of a personal data breach, unless otherwise "
                "prescribed, notify the Board and each affected Data Principal as soon as possible in "
                "such manner and subject to such conditions as may be prescribed."
            ),
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-DPDP-003",
            "version_label": "v1",
            "title": "DPDPA — Data Retention Limitation",
            "obligation": (
                "A Data Fiduciary shall not retain personal data beyond the period necessary to serve "
                "the purpose for which it was collected. After the purpose is served, or upon withdrawal "
                "of consent, the Data Fiduciary shall erase the personal data and cause the Data Processor "
                "to erase the same, unless retention is required by law."
            ),
            "effective_date": "2023-08-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 8(7), Digital Personal Data Protection Act 2023",
            "supporting_excerpt": (
                "A Data Fiduciary shall not retain personal data beyond the period necessary to satisfy "
                "the purpose for which it was processed and shall, upon the expiry of such period, delete "
                "the personal data in accordance with the prescribed procedure."
            ),
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/19420/1/2023_Act22_DPDP.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 7. INFORMATION TECHNOLOGY ACT, 2000 — MeitY
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-ITA-001",
            "version_label": "v1",
            "title": "IT Act — Reasonable Security Practices (SPDI Rules)",
            "obligation": (
                "Any body corporate that possesses, deals, or handles Sensitive Personal Data or "
                "Information (SPDI) shall implement and maintain reasonable security practices and "
                "procedures. These must include: a comprehensive information security policy, "
                "ISO 27001 or equivalent certification, or as otherwise approved. "
                "In case of data breach, the body corporate must notify the affected person."
            ),
            "effective_date": "2011-04-11",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 43A, IT Act 2000; IT (Reasonable Security Practices) Rules 2011",
            "supporting_excerpt": (
                "A body corporate, possessing, dealing or handling any sensitive personal data or "
                "information in a computer resource which it owns, controls or operates, shall be "
                "liable to pay damages by way of compensation to the person so affected if such body "
                "corporate is negligent in implementing and maintaining reasonable security practices."
            ),
            "source_url": "https://www.indiacode.nic.in/bitstream/123456789/13421/1/it_act_2000_updated.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-CERT-001",
            "version_label": "v1",
            "title": "CERT-In Directions — Mandatory Incident Reporting",
            "obligation": (
                "Service providers, intermediaries, data centres, body corporates, and government "
                "organisations shall mandatorily report cyber security incidents to CERT-In within "
                "6 hours of noticing such incidents or on being brought to notice about such incidents. "
                "Covered incidents include: data breach, ransomware, phishing, DDoS, malware, "
                "unauthorised access, and others specified in the Directions."
            ),
            "effective_date": "2022-04-28",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "CERT-In Directions 2022 (MeitY File No. 20(3)/2022-CERT-In)",
            "supporting_excerpt": (
                "Service providers, intermediaries, data centres, body corporates and Government "
                "organisations shall mandatorily report cyber security incidents to CERT-In within 6 "
                "hours of noticing such incidents or being brought to notice about such incidents. "
                "The incident report shall be furnished to CERT-In by e-mail, phone or fax."
            ),
            "source_url": "https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 8. FSSAI — Food Safety
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-FSSAI-001",
            "version_label": "v1",
            "title": "FSSAI — Food Business Licence/Registration",
            "obligation": (
                "No person shall commence or carry on any food business except under a licence from FSSAI "
                "or registration with the food authority. Food businesses with annual turnover above ₹12 lakh "
                "or producing for retail/wholesale must obtain a Licence. Businesses below the threshold "
                "must obtain Registration. Licences/registrations must be renewed before expiry and must "
                "be displayed prominently at the premises."
            ),
            "effective_date": "2011-08-05",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 31, Food Safety and Standards Act 2006; FSS (Licensing and Registration) Regulations 2011",
            "supporting_excerpt": (
                "No person shall commence or carry on any food business in India without obtaining a "
                "licence or registration from the Food Authority or the Food Safety Officer as the case "
                "may be. The licence shall be prominently displayed in the premises."
            ),
            "source_url": "https://www.fssai.gov.in/upload/uploadfiles/files/Compendium_Revised_FSS_Regulations_19_06_2018.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-FSSAI-002",
            "version_label": "v1",
            "title": "FSSAI — Food Labelling Requirements",
            "obligation": (
                "No food product shall be sold without a label that includes: name of food; list of "
                "ingredients in descending order; nutritional information per 100g or serving; "
                "net quantity; name and address of manufacturer/packer/importer; country of origin "
                "(for imported food); lot/batch number; best before date; FSSAI licence number; "
                "and mandatory declarations (veg/non-veg mark, allergens, additives)."
            ),
            "effective_date": "2011-08-05",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "FSS (Labelling and Display) Regulations 2020",
            "supporting_excerpt": (
                "Every package of food shall carry a label containing the following information: "
                "name of food; list of ingredients; nutritional information; net quantity; name, "
                "address and licence number of manufacturer; country of origin; lot or code number; "
                "and date of manufacture and best before."
            ),
            "source_url": "https://www.fssai.gov.in/upload/uploadfiles/files/Compendium_Revised_FSS_Regulations_19_06_2018.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 9. ENVIRONMENT — CPCB / MoEF
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-ENV-001",
            "version_label": "v1",
            "title": "E-Waste Management — Extended Producer Responsibility",
            "obligation": (
                "Producers, manufacturers, and importers of electrical and electronic equipment shall "
                "implement Extended Producer Responsibility (EPR) for e-waste management. They must: "
                "register on the CPCB EPR portal; obtain EPR authorisation; meet annual EPR targets; "
                "ensure collection and channelisation of e-waste to registered dismantlers/recyclers; "
                "maintain records; and submit quarterly EPR reports."
            ),
            "effective_date": "2022-04-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "E-Waste Management Rules 2022; Rule 5",
            "supporting_excerpt": (
                "Every producer of electrical and electronic equipment shall be responsible for channelising "
                "the e-waste generated from end-of-life of their products to authorised dismantler or recycler "
                "through extended producer responsibility. The producer shall register on the portal of the "
                "Central Pollution Control Board."
            ),
            "source_url": "https://www.cpcb.nic.in/openpdffile.php?id=TGF0ZXN0RmlsZS8xMjhfMTY0OTgyODA3MF9tZWRpYXBob3RvOTI1MDYucGRm",
        },
    ),
    (
        {
            "rule_id": "IN-ENV-002",
            "version_label": "v1",
            "title": "Plastic Waste Management — Producer Responsibility",
            "obligation": (
                "Producers, importers, and brand owners (PIBOs) of plastic packaging shall: "
                "register on the CPCB EPR portal; obtain EPR registration certificate; meet annual "
                "EPR targets for plastic waste collection, recycling, and reuse; maintain records; "
                "and submit annual returns. Single-use plastic (SUP) items listed in Schedule I are "
                "prohibited from manufacture, import, stocking, distribution, sale, and use."
            ),
            "effective_date": "2022-07-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Plastic Waste Management (Amendment) Rules 2022; Rule 9",
            "supporting_excerpt": (
                "Every producer, importer and brand owner shall, by the end of the financial year "
                "2024-25, ensure collection and recycling or reuse or other end of life disposal of "
                "plastic packaging material. No person shall manufacture, import, stock, distribute, "
                "sell, or use the following single-use plastic items as listed in Schedule I."
            ),
            "source_url": "https://www.cpcb.nic.in/openpdffile.php?id=TGF0ZXN0RmlsZS8xMjJfMTY1NjQwNDkzNl9tZWRpYXBob3RvOTIyNzkucGRm",
        },
    ),
    # -----------------------------------------------------------------------
    # 10. LABOUR LAWS — EPFO / ESIC / Ministry of Labour
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-EPF-001",
            "version_label": "v1",
            "title": "EPF — Employee Provident Fund Contribution",
            "obligation": (
                "Every employer covered under the EPF & MP Act, 1952 (establishments with 20+ employees) "
                "shall contribute 12% of basic wages + dearness allowance to the EPF account of each "
                "eligible employee. An equal employer contribution of 12% shall be made: 8.33% to EPS "
                "and 3.67% to EPF. Contributions must be deposited by the 15th of the following month. "
                "Electronic challan-cum-return (ECR) must be filed monthly."
            ),
            "effective_date": "1952-11-04",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 6, Employees Provident Funds & Miscellaneous Provisions Act 1952",
            "supporting_excerpt": (
                "The contribution payable by the employer under the Scheme shall be twelve per cent of "
                "the basic wages, dearness allowance and retaining allowance, if any, for the time being "
                "payable to each of the employees. The employer shall also pay an equal contribution to "
                "the Fund in respect of such employee."
            ),
            "source_url": "https://www.epfindia.gov.in/site_en/For_Employers.php",
        },
    ),
    (
        {
            "rule_id": "IN-ESI-001",
            "version_label": "v1",
            "title": "ESIC — Employee State Insurance Contribution",
            "obligation": (
                "Every employer covered under the ESI Act, 1948 (factories/establishments with 10+ employees "
                "in most states, 20+ in some) shall contribute 3.25% of wages as employer contribution and "
                "deduct 0.75% from employee wages as employee contribution to ESIC. "
                "Employees earning up to ₹21,000/month (₹25,000 for persons with disability) are covered. "
                "Contributions must be paid by the 15th of the following month."
            ),
            "effective_date": "1948-04-19",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 39-40, Employees State Insurance Act 1948",
            "supporting_excerpt": (
                "The employer shall pay his own contribution and also pay the employee's contribution "
                "to the Corporation. The rate of employer's contribution shall be three and one-quarter "
                "per cent of the wages paid and the rate of employee's contribution shall be seventy-five "
                "paise per cent of the wages paid."
            ),
            "source_url": "https://www.esic.nic.in/attachments/files/ESI_Act_1948.pdf",
        },
    ),
    (
        {
            "rule_id": "IN-LAB-001",
            "version_label": "v1",
            "title": "Maternity Benefit Act — Paid Maternity Leave",
            "obligation": (
                "Every employer shall allow maternity leave of 26 weeks (for first two children; "
                "12 weeks for third child and beyond) to women employees who have worked for at least "
                "80 days in the preceding 12 months. During maternity leave, employer shall pay "
                "maternity benefit at the rate of average daily wage. "
                "Establishments with 50+ employees must provide creche facility. "
                "Pregnant employees cannot be dismissed during maternity leave."
            ),
            "effective_date": "1961-12-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 5, Maternity Benefit Act 1961 (as amended 2017)",
            "supporting_excerpt": (
                "Subject to the provisions of this Act, every woman shall be entitled to, and her "
                "employer shall be liable for, the payment of maternity benefit at the rate of the "
                "average daily wage for the period of her actual absence immediately preceding and "
                "including the day of her delivery and for the six weeks immediately following that day."
            ),
            "source_url": "https://labour.gov.in/sites/default/files/THE_MATERNITY_BENEFIT_AMENDMENT_ACT2017.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 11. SEBI — Securities Markets
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-SEBI-001",
            "version_label": "v1",
            "title": "SEBI — LODR: Quarterly Results Filing",
            "obligation": (
                "Every listed entity shall submit quarterly financial results to stock exchanges within "
                "45 days from the end of each quarter (60 days for the last quarter/full year). "
                "Results must be signed by the MD/CEO and CFO, reviewed/audited by the statutory auditor, "
                "and submitted along with the Limited Review/Audit Report. "
                "Standalone and consolidated results must be submitted together."
            ),
            "effective_date": "2015-09-02",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Regulation 33, SEBI (LODR) Regulations 2015",
            "supporting_excerpt": (
                "Every listed entity shall submit quarterly and year-to-date standalone financial results "
                "to the stock exchange within forty-five days of end of each quarter, other than the last "
                "quarter. The annual audited standalone financial results shall be submitted to the stock "
                "exchange within sixty days from the end of the financial year."
            ),
            "source_url": "https://www.sebi.gov.in/legal/regulations/sep-2015/securities-and-exchange-board-of-india-listing-obligations-and-disclosure-requirements-regulations-2015_30- 384.html",
        },
    ),
    (
        {
            "rule_id": "IN-SEBI-002",
            "version_label": "v1",
            "title": "SEBI — LODR: Related Party Transaction Approval",
            "obligation": (
                "All material related party transactions shall require prior approval of the Audit Committee "
                "of the Board. Transactions with value exceeding ₹1,000 crore or 10% of annual consolidated "
                "turnover (whichever is lower) shall require shareholders' approval. "
                "Listed entities shall make quarterly disclosures of related party transactions to stock "
                "exchanges within 21 days of the end of each quarter."
            ),
            "effective_date": "2015-09-02",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Regulation 23, SEBI (LODR) Regulations 2015",
            "supporting_excerpt": (
                "All related party transactions shall require prior approval of the audit committee. "
                "All material related party transactions shall require approval of the shareholders "
                "through ordinary resolution and no related party shall vote to approve such resolutions "
                "whether the entity is a related party to the particular transaction or not."
            ),
            "source_url": "https://www.sebi.gov.in/legal/regulations/sep-2015/securities-and-exchange-board-of-india-listing-obligations-and-disclosure-requirements-regulations-2015_30-384.html",
        },
    ),
    # -----------------------------------------------------------------------
    # 12. BIS — Quality Control
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-BIS-001",
            "version_label": "v1",
            "title": "BIS — Mandatory BIS Certification (ISI Mark)",
            "obligation": (
                "Products covered under mandatory Quality Control Orders (QCOs) issued by BIS cannot "
                "be manufactured, stored, sold, imported, or used without a valid BIS licence carrying "
                "the ISI mark or CRS mark (for electronics). Manufacturers must obtain BIS certification "
                "before selling covered products. Importers must register on CIMS portal. "
                "Non-compliance can result in imprisonment up to 2 years and/or fine up to ₹5 lakh."
            ),
            "effective_date": "2016-03-22",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "Section 17, Bureau of Indian Standards Act 2016",
            "supporting_excerpt": (
                "If the Central Government is of the opinion that it is necessary or expedient in the "
                "public interest to do so, it may, by order notified in the Official Gazette, direct "
                "that every article or process of any scheduled industry shall conform to a particular "
                "Indian Standard, and no manufacturer shall manufacture or use in any process such "
                "article unless he holds a licence granted by the Bureau."
            ),
            "source_url": "https://www.bis.gov.in/index.php/about-bis/the-organisation/acts-rules-regulations/bis-act-2016/",
        },
    ),
    # -----------------------------------------------------------------------
    # 13. IRDAI — Insurance
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-IRDAI-001",
            "version_label": "v1",
            "title": "IRDAI — Insurance Policy Grievance Redressal",
            "obligation": (
                "Every insurer shall have a Board-approved grievance redressal policy and a "
                "designated Grievance Redressal Officer. Complaints must be acknowledged within "
                "3 days and resolved within 14 days. If not resolved, the policyholder can "
                "approach the Insurance Ombudsman. Insurers must report grievance data to IRDAI "
                "quarterly and display the grievance redressal mechanism prominently."
            ),
            "effective_date": "2017-01-01",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "IRDAI (Maintenance of Insurance Records) Regulations 2015; Circular on Grievances",
            "supporting_excerpt": (
                "Every insurer shall put in place a Board approved Grievance Redressal Policy with a "
                "dedicated Grievance Redressal Officer. All grievances should be resolved within 14 days "
                "of receipt. If the complainant is not satisfied, they may approach the Insurance "
                "Ombudsman for policies up to ₹50 lakh sum assured."
            ),
            "source_url": "https://irdai.gov.in/ADMINCMS/cms/Uploadedfiles/Reg/Insurance%20Ombudsman%20Rules%202017.pdf",
        },
    ),
    # -----------------------------------------------------------------------
    # 14. TRAI — Telecom
    # -----------------------------------------------------------------------
    (
        {
            "rule_id": "IN-TRAI-001",
            "version_label": "v1",
            "title": "TRAI — TCCCPR: Commercial Communications Consent",
            "obligation": (
                "Every Access Provider and Telemarketer shall comply with the Telecom Commercial "
                "Communications Customer Preference Regulations (TCCCPR 2018). "
                "No unsolicited commercial communication (voice calls or SMS) shall be sent to "
                "subscribers registered on the National Do Not Call (DNC) Registry. "
                "Telemarketers must register with Access Providers. PE (Principal Entity) headers "
                "and templates must be registered on the DLT blockchain platform."
            ),
            "effective_date": "2018-07-19",
            "jurisdiction": "IN",
            "status": "active",
        },
        {
            "document_version": "v1",
            "page": 1,
            "clause_reference": "TCCCPR 2018 (TRAI); DLT regulations",
            "supporting_excerpt": (
                "No access provider shall allow any commercial communication to be sent using "
                "unregistered headers or templates. All principal entities and telemarketers shall "
                "register on the distributed ledger technology platform maintained by access providers. "
                "Any violation shall be reported to TRAI within 24 hours."
            ),
            "source_url": "https://trai.gov.in/sites/default/files/TCCCPR_2018.pdf",
        },
    ),
]


def seed_indian_regulations() -> None:
    init_db()
    db = SessionLocal()
    added_rules = 0
    added_evidence = 0
    skipped = 0
    try:
        for rule_data, evidence_data in INDIAN_RULES:
            # Check if rule already exists
            existing = (
                db.query(RegulatoryRule)
                .filter_by(
                    rule_id=rule_data["rule_id"],
                    version_label=rule_data["version_label"],
                )
                .first()
            )
            if existing is None:
                db.add(
                    RegulatoryRule(
                        organisation_id=DEFAULT_ORG_ID,
                        **rule_data,
                    )
                )
                added_rules += 1
            else:
                skipped += 1

            # Check if evidence already exists
            has_evidence = (
                db.query(RuleEvidence)
                .filter_by(rule_id=rule_data["rule_id"])
                .first()
            )
            if has_evidence is None:
                db.add(
                    RuleEvidence(
                        organisation_id=DEFAULT_ORG_ID,
                        rule_id=rule_data["rule_id"],
                        **evidence_data,
                    )
                )
                added_evidence += 1

        db.commit()
        print(f"✅ Seeded {added_rules} new Indian regulatory rules ({skipped} already existed)")
        print(f"✅ Added {added_evidence} new evidence entries")
        total = db.query(RegulatoryRule).filter_by(organisation_id=DEFAULT_ORG_ID).count()
        print(f"📊 Total rules in DB: {total}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_indian_regulations()
    print("\n✅ Done. Run the backend and test DocumentCheck to verify RAG retrieval.")
