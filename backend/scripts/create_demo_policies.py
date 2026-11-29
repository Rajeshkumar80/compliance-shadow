"""Generate 5 synthetic demo company policy PDFs for the Compliance Shadow demo.

DISCLAIMER: These are FICTIONAL company policy documents created solely for
demonstration purposes. They do not represent actual company policies, legal
advice, or official documents of any real organization.

Run from the backend directory:
    python scripts/create_demo_policies.py

Output: backend/scripts/demo_policies/ directory
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _write_pdf(output_path: Path, title: str, content: str) -> None:
    """Write content to a text file (UTF-8) — readable as plain text via .txt extension.
    We use .txt so extract_upload handles it natively without requiring pdf libraries.
    For a real PDF, we use pymupdf to create a valid PDF.
    """
    try:
        import fitz  # pymupdf
        doc = fitz.open()
        page = doc.new_page()
        # Simple monochrome text — no images needed for the demo
        y = 50
        for line in content.split("\n"):
            if y > 750:
                page = doc.new_page()
                y = 50
            page.insert_text(
                (50, y),
                line[:110],  # clip long lines
                fontsize=10,
                color=(0, 0, 0),
            )
            y += 14
        doc.save(str(output_path))
        doc.close()
        print(f"  ✅ Created PDF: {output_path.name}")
    except Exception as exc:
        # Fallback to .txt if PDF creation fails
        txt_path = output_path.with_suffix(".txt")
        txt_path.write_text(content, encoding="utf-8")
        print(f"  ⚠️  PDF failed ({exc}), wrote TXT: {txt_path.name}")


DEMO_POLICIES: list[tuple[str, str, str]] = [
    # -----------------------------------------------------------------------
    # Policy 1: Food Manufacturing Company (intentional gap: labelling, FSSAI)
    # -----------------------------------------------------------------------
    (
        "NutriPure_Foods_Policy.pdf",
        "NutriPure Foods Pvt Ltd — Food Safety and Quality Policy",
        """\
NUTRIPURE FOODS PRIVATE LIMITED
Food Safety and Quality Management Policy
Version: 2.1 | Effective Date: 01 April 2024

DISCLAIMER: This is a FICTIONAL document created for demonstration purposes only.
NutriPure Foods Pvt Ltd does not exist. This document is not a real company policy.

================================================================================
1. PURPOSE AND SCOPE
================================================================================
This policy establishes the food safety and quality management standards for
NutriPure Foods Pvt Ltd across all manufacturing and distribution operations.
It applies to all employees, contractors, and third-party suppliers.

================================================================================
2. REGULATORY FRAMEWORK
================================================================================
Our operations are governed by the Food Safety and Standards Act, 2006 and
regulations issued thereunder. We hold FSSAI Central Licence No. DEMO-XXXX.

================================================================================
3. FOOD SAFETY MANAGEMENT
================================================================================
3.1 HACCP Implementation
All manufacturing units shall implement Hazard Analysis Critical Control Points
(HACCP) as per Schedule 4 of FSS (Food Safety and Standards) Act.

3.2 Testing and Sampling
Products shall be tested before dispatch. Microbiological testing must be done
quarterly. Chemical testing annually.

3.3 Pest Control
Monthly pest control inspections. All contractors must be FSSAI approved.

================================================================================
4. LABELLING POLICY
================================================================================
4.1 All packaged products shall carry the product name, ingredients list,
and net weight.

4.2 Nutritional information shall be mentioned.

NOTE: [INTENTIONAL GAP — Labels do not currently include the mandatory
FSSAI licence number, nor mandatory allergen declarations, nor the
veg/non-veg mark as required by FSS (Labelling and Display) Regulations 2020]

================================================================================
5. RECORD RETENTION
================================================================================
Manufacturing records shall be retained for 2 years.

NOTE: [INTENTIONAL GAP — FSSAI regulations require records to be maintained
for a minimum of 3 years; 2 years is below the statutory requirement]

================================================================================
6. PERSONNEL AND TRAINING
================================================================================
All food handlers shall receive food hygiene training annually.
Medical fitness certificates required for all production staff.

================================================================================
7. SUPPLIER QUALIFICATION
================================================================================
All raw material suppliers must hold valid FSSAI registration or licence.
Supplier audits shall be conducted once every 3 years.

================================================================================
8. CUSTOMER COMPLAINTS
================================================================================
Customer complaints relating to food safety shall be investigated within 15 days.
All complaints are logged and tracked.

================================================================================
9. INTERNAL AUDIT
================================================================================
Internal food safety audits shall be conducted every 6 months.

================================================================================
10. CSR AND SUSTAINABILITY
================================================================================
NutriPure is committed to reducing plastic packaging. Single-use plastic shall
be replaced by 2025. E-waste from manufacturing equipment shall be disposed of
through authorized recyclers.

================================================================================
END OF POLICY DOCUMENT
================================================================================
""",
    ),
    # -----------------------------------------------------------------------
    # Policy 2: IT & SaaS Company (intentional gap: data protection, CERT-In)
    # -----------------------------------------------------------------------
    (
        "CloudNova_IT_DataPolicy.pdf",
        "CloudNova Technologies — Data Protection and Security Policy",
        """\
CLOUDNOVA TECHNOLOGIES PRIVATE LIMITED
Data Protection, Privacy, and Information Security Policy
Version: 3.0 | Effective Date: 15 January 2024

DISCLAIMER: This is a FICTIONAL document created for demonstration purposes only.
CloudNova Technologies does not exist. This document is not a real company policy.

================================================================================
1. PURPOSE AND SCOPE
================================================================================
This policy governs the collection, processing, storage, and protection of
personal data and sensitive information at CloudNova Technologies Pvt Ltd.
Applies to all employees, contractors, vendors, and cloud service providers.

================================================================================
2. LEGAL BASIS AND REGULATORY COMPLIANCE
================================================================================
CloudNova operates under Indian law including the Information Technology Act, 2000
and the Digital Personal Data Protection Act, 2023.

================================================================================
3. DATA COLLECTION AND CONSENT
================================================================================
3.1 Consent
We collect personal data only with the user's consent. Consent is obtained
at sign-up through a checkbox on the registration form.

3.2 Purpose Limitation
Data collected shall only be used for the stated purpose.

3.3 Data Types Collected
- Name, email, phone number
- Payment information (processed by payment gateway)
- Usage analytics and log data

================================================================================
4. DATA BREACH NOTIFICATION
================================================================================
4.1 In the event of a data breach, our security team shall:
(a) Identify and contain the breach within 24 hours.
(b) Notify affected customers within 7 days.
(c) Prepare a post-breach report within 30 days.

NOTE: [INTENTIONAL GAP — DPDPA 2023 requires notification to the Data
Protection Board of India as soon as possible (minimum within 72 hours).
Our current policy does not include notification to DPBI, only to customers,
and the 7-day customer notification timeline may also be non-compliant.]

================================================================================
5. INCIDENT REPORTING — CYBERSECURITY
================================================================================
5.1 All cybersecurity incidents shall be reported to the IT Security team
within 24 hours.
5.2 Major incidents shall be escalated to the CISO within 48 hours.

NOTE: [INTENTIONAL GAP — CERT-In Directions 2022 require mandatory reporting
of specified cyber incidents to CERT-In within 6 hours of noticing the incident.
Our 24-hour internal reporting threshold and lack of CERT-In reporting obligation
does not comply with these mandatory directions.]

================================================================================
6. DATA RETENTION
================================================================================
6.1 Customer data shall be retained for 5 years from the date of last transaction.
6.2 Employee data shall be retained for the duration of employment plus 7 years.
6.3 Log data shall be retained for 90 days.

================================================================================
7. ACCESS CONTROL
================================================================================
7.1 Role-Based Access Control (RBAC) is implemented for all systems.
7.2 Multi-Factor Authentication (MFA) is mandatory for all admin accounts.
7.3 Privileged access shall be reviewed quarterly.

================================================================================
8. INFORMATION SECURITY MANAGEMENT
================================================================================
CloudNova maintains ISO 27001:2013 certification for its cloud infrastructure.
Vulnerability assessments are conducted quarterly. Penetration testing annually.

================================================================================
9. DATA PRINCIPAL RIGHTS
================================================================================
9.1 Users may request access to their personal data via privacy@cloudnova.demo.
9.2 Data deletion requests shall be processed within 30 days.
9.3 Users may update their data through the account settings portal.

================================================================================
10. THIRD-PARTY PROCESSORS
================================================================================
All third-party data processors must sign a Data Processing Agreement (DPA)
and comply with our data protection standards.

================================================================================
END OF POLICY DOCUMENT
================================================================================
""",
    ),
    # -----------------------------------------------------------------------
    # Policy 3: Export-Import Company (intentional gap: IEC, customs, FEMA)
    # -----------------------------------------------------------------------
    (
        "GlobalTrade_ExportPolicy.pdf",
        "GlobalTrade India — Export and Import Compliance Policy",
        """\
GLOBALTRADE INDIA PRIVATE LIMITED
Export and Import Compliance Policy
Version: 1.5 | Effective Date: 01 July 2024

DISCLAIMER: This is a FICTIONAL document created for demonstration purposes only.
GlobalTrade India does not exist. This document is not a real company policy.

================================================================================
1. PURPOSE AND SCOPE
================================================================================
This policy establishes the compliance framework for all export and import
activities of GlobalTrade India Pvt Ltd. Applies to all business units involved
in cross-border trade.

================================================================================
2. REGULATORY FRAMEWORK
================================================================================
GlobalTrade operations are governed by:
- Foreign Trade (Development and Regulation) Act, 1992
- Foreign Trade Policy 2023 (DGFT)
- Customs Act, 1962
- Foreign Exchange Management Act, 1999

================================================================================
3. IMPORTER EXPORTER CODE (IEC)
================================================================================
3.1 All export and import transactions shall use the company's IEC number.
3.2 IEC number shall be mentioned on all customs documents.

NOTE: [INTENTIONAL GAP — FTP 2023 requires IEC to be updated/renewed annually
(April–June) through the DGFT portal. Our policy does not mention annual IEC
renewal as a mandatory obligation, risking IEC deactivation.]

================================================================================
4. EXPORT DOCUMENTATION
================================================================================
4.1 Shipping Bill
Shipping bills shall be filed with customs before departure of the vessel/aircraft.

4.2 Required Export Documents
- Commercial Invoice
- Packing List
- Shipping Bill
- Bill of Lading / Airway Bill
- Certificate of Origin (when required)
- Quality Certificate (for specified goods)

================================================================================
5. IMPORT DOCUMENTATION
================================================================================
5.1 Bill of Entry shall be filed before or on arrival of goods.
5.2 Import duty shall be paid as per applicable tariff.

================================================================================
6. RECORD RETENTION
================================================================================
Export and import records shall be retained for 3 years from the date of shipment.

NOTE: [INTENTIONAL GAP — Customs Act, 1962 requires retention for minimum
5 years. CGST Act requires 6 years. Our 3-year retention period is insufficient
under both statutes.]

================================================================================
7. FOREIGN EXCHANGE COMPLIANCE
================================================================================
7.1 All export remittances shall be received within 9 months of shipment.
7.2 Advance payment for imports must comply with RBI guidelines.
7.3 Foreign currency transactions shall be conducted through AD Category-I banks.

================================================================================
8. ADVANCE AUTHORISATION
================================================================================
8.1 Advance Authorisation holders shall fulfil export obligations within
the stipulated period (typically 18 months from date of import).
8.2 Redemption applications shall be filed with DGFT after fulfilment.

NOTE: [INTENTIONAL GAP — Policy does not specify the DGFT portal submission
requirement and the prescribed period for filing redemption applications. The
Advance Authorisation policy says "stipulated period" without defining it.]

================================================================================
9. DUTY DRAWBACK
================================================================================
Claims for duty drawback under Section 74/75 of Customs Act shall be filed
within 1 year of the date of export.

================================================================================
10. SANCTIONS AND RESTRICTED PARTY SCREENING
================================================================================
GlobalTrade shall screen all trade transactions against DGFT denied/restricted
entity lists before processing orders.

================================================================================
END OF POLICY DOCUMENT
================================================================================
""",
    ),
    # -----------------------------------------------------------------------
    # Policy 4: Electronics Manufacturing (BIS, EPF, e-waste, GST)
    # -----------------------------------------------------------------------
    (
        "TechMake_Electronics_Policy.pdf",
        "TechMake Electronics — Compliance and Operations Policy",
        """\
TECHMAKE ELECTRONICS MANUFACTURING PRIVATE LIMITED
Compliance and Operations Policy
Version: 2.0 | Effective Date: 01 April 2024

DISCLAIMER: This is a FICTIONAL document created for demonstration purposes only.
TechMake Electronics does not exist. This document is not a real company policy.

================================================================================
1. PURPOSE AND SCOPE
================================================================================
This policy covers statutory compliance, quality, HR, environmental, and
tax obligations for TechMake Electronics Manufacturing Pvt Ltd.

================================================================================
2. PRODUCT COMPLIANCE — BIS / ISI MARK
================================================================================
2.1 All products covered under mandatory Quality Control Orders (QCOs) shall
carry the ISI mark / BIS CRS mark before sale.
2.2 BIS licence shall be obtained before manufacturing of covered products.
2.3 Licence renewal shall be completed before expiry.

================================================================================
3. GST COMPLIANCE
================================================================================
3.1 GST Registration
The company holds valid GST registration (GSTIN: DEMO-XXXX).

3.2 Invoice Requirements
All sales invoices shall mention:
- GSTIN of supplier and buyer
- HSN code
- GST rate and amount
- Invoice date and number

3.3 Return Filing
GSTR-1 shall be filed monthly by the 11th of the following month.
GSTR-3B shall be filed monthly before the 20th.

3.4 Record Retention
GST records shall be maintained for 5 years.

NOTE: [INTENTIONAL GAP — CGST Act Section 36 requires retention for 72 months
(6 years). 5-year policy falls short of the statutory requirement.]

================================================================================
4. EMPLOYEE COMPLIANCE
================================================================================
4.1 Provident Fund (EPF)
Employee and employer contributions shall be deposited by the last day of the
following month.

NOTE: [INTENTIONAL GAP — EPFO requires PF contributions to be deposited by
the 15th of the following month. Our policy states "last day" which exceeds
the statutory deadline.]

4.2 Employee State Insurance (ESIC)
ESI contributions shall be paid as per the applicable rates.

4.3 Maternity Benefits
Women employees are entitled to maternity leave as per the Maternity Benefit Act.
Paid maternity leave of 12 weeks shall be provided for the first two children.

NOTE: [INTENTIONAL GAP — MBA 1961 (amended 2017) provides 26 weeks (not 12 weeks)
for first two children. Our policy states 12 weeks which is non-compliant.]

================================================================================
5. E-WASTE MANAGEMENT
================================================================================
5.1 The company has registered as a Producer on the CPCB EPR portal.
5.2 Annual EPR targets shall be met for e-waste collection.
5.3 E-waste shall be channelised only to CPCB-authorised dismantlers/recyclers.
5.4 Quarterly EPR reports shall be submitted to CPCB.

================================================================================
6. ENVIRONMENTAL COMPLIANCE
================================================================================
6.1 Single-use plastic items listed in Schedule I of the Plastic Waste Management
Rules 2022 shall not be used in product packaging.
6.2 Plastic packaging EPR registration shall be maintained with CPCB.

================================================================================
7. INTERNAL AUDIT
================================================================================
Compliance audits shall be conducted semi-annually. Findings shall be reported
to the Board within 30 days of audit completion.

================================================================================
8. DIRECTORS AND BOARD
================================================================================
8.1 Board meetings shall be held at least 4 times a year.
8.2 Statutory auditor shall be appointed at the AGM.
8.3 Annual accounts shall be filed with ROC within the prescribed time.

================================================================================
END OF POLICY DOCUMENT
================================================================================
""",
    ),
    # -----------------------------------------------------------------------
    # Policy 5: General Manufacturing + Listed Company (Companies Act, SEBI)
    # -----------------------------------------------------------------------
    (
        "IndusManufacturing_CorporatePolicy.pdf",
        "Indus Manufacturing Ltd — Corporate Governance and Compliance Policy",
        """\
INDUS MANUFACTURING LIMITED
Corporate Governance and Compliance Policy
(Listed on BSE and NSE)
Version: 4.0 | Effective Date: 01 April 2024

DISCLAIMER: This is a FICTIONAL document created for demonstration purposes only.
Indus Manufacturing Ltd does not exist. This document is not a real company policy.

================================================================================
1. PURPOSE AND SCOPE
================================================================================
This policy establishes corporate governance standards for Indus Manufacturing
Limited, a publicly listed company. Applies to directors, senior management,
and all employees.

================================================================================
2. BOARD COMPOSITION
================================================================================
2.1 Independent Directors
The Board shall have at least one-third independent directors. Currently
2 out of 7 directors are independent.

NOTE: [INTENTIONAL GAP — SEBI LODR and Companies Act 2013 Section 149
requires at least one-third of total directors to be independent. For a
7-member board, at least 3 (not 2) should be independent directors.]

2.2 Woman Director
The company shall endeavour to appoint a woman director.

NOTE: [INTENTIONAL GAP — Section 149(1) Companies Act 2013 makes it
mandatory (not an endeavour) for listed companies to have at least one
woman director.]

================================================================================
3. FINANCIAL REPORTING
================================================================================
3.1 Quarterly Results
Quarterly financial results shall be submitted to the stock exchanges
within 60 days of the end of each quarter.

NOTE: [INTENTIONAL GAP — SEBI LODR Regulation 33 requires quarterly results
within 45 days (not 60 days) of the end of each quarter. Only the annual
results have a 60-day window.]

3.2 Annual Results
Annual audited results shall be submitted within 60 days of year-end.

3.3 Statutory Audit
Statutory auditor appointed for 5 years at the AGM.

================================================================================
4. RELATED PARTY TRANSACTIONS (RPT)
================================================================================
4.1 All RPTs must be approved by the Audit Committee.
4.2 Material RPTs (above ₹2,000 crore or 15% of turnover) require shareholder approval.

NOTE: [INTENTIONAL GAP — SEBI LODR Regulation 23 defines material RPT threshold
as ₹1,000 crore or 10% of annual consolidated turnover, whichever is lower.
Our policy states a higher threshold, potentially exempting transactions that
would require shareholder approval under regulations.]

================================================================================
5. DIRECTORS' REPORT
================================================================================
The Annual Directors' Report shall include:
- State of company affairs
- Dividend declaration
- Material changes post year-end
- CSR activities and expenditure
- Related party transaction summary

================================================================================
6. CSR POLICY
================================================================================
Indus Manufacturing spends 2% of average net profit of preceding 3 years on CSR
as mandated by Section 135 of the Companies Act, 2013.
CSR activities focus on education and healthcare in manufacturing locations.

================================================================================
7. WHISTLE BLOWER / VIGIL MECHANISM
================================================================================
The company maintains a Board-approved Vigil Mechanism Policy.
Any employee or director can report concerns to the Ethics Committee.
Confidentiality is maintained. No retaliation against whistle blowers.

================================================================================
8. INSIDER TRADING POLICY
================================================================================
Trading by designated persons in company securities is restricted during the
Closure of Trading Window periods. SEBI (PIT) Regulations 2015 are followed.

================================================================================
9. SECRETARIAL COMPLIANCE
================================================================================
Annual Secretarial Compliance Report shall be obtained from a Company Secretary
in Practice and submitted to stock exchanges within 60 days of year-end.

================================================================================
10. DIVIDEND POLICY
================================================================================
Dividends shall be declared from profits only and paid within 30 days of AGM.
Unclaimed dividends shall be transferred to IEPF after 7 years.

================================================================================
END OF POLICY DOCUMENT
================================================================================
""",
    ),
]


def create_demo_policies() -> None:
    output_dir = Path(__file__).parent / "demo_policies"
    output_dir.mkdir(exist_ok=True)
    print(f"Creating demo policies in: {output_dir}")
    for filename, title, content in DEMO_POLICIES:
        output_path = output_dir / filename
        _write_pdf(output_path, title, content)
    print(f"\n✅ Created {len(DEMO_POLICIES)} demo policy files in {output_dir}")
    print("These are FICTIONAL documents for demonstration only.")


if __name__ == "__main__":
    create_demo_policies()
