"""
Configuration of approved official Indian labour and employment law sources.

Supported official sources:
1. India Code (Legislative Department, Ministry of Law and Justice)
2. Ministry of Labour & Employment (MoLE), Government of India
3. The Gazette of India (e-Gazette / Directorate of Printing)
4. State Labour Departments (Delhi, Maharashtra, Karnataka)
"""

from typing import Dict, Any, List

APPROVED_OFFICIAL_SOURCES: List[Dict[str, Any]] = [
    {
        "id": "india_code",
        "name": "India Code",
        "authority": "Legislative Department, Ministry of Law and Justice",
        "base_url": "https://www.indiacode.nic.in",
        "jurisdiction": "Central",
        "document_category": "Statutory Acts & Codes",
        "description": "Official digital repository for all Central Acts passed by the Parliament of India.",
        "seeds": [
            {
                "url": "https://www.indiacode.nic.in/handle/123456789/13111",
                "title": "The Code on Wages, 2019 (Act No. 29 of 2019)",
                "document_type": "Act",
                "jurisdiction": "Central",
                "publication_date": "2019-08-08",
                "effective_date": "Notified provisions effective",
            },
            {
                "url": "https://www.indiacode.nic.in/handle/123456789/15984",
                "title": "The Industrial Relations Code, 2020 (Act No. 35 of 2020)",
                "document_type": "Act",
                "jurisdiction": "Central",
                "publication_date": "2020-09-29",
                "effective_date": "Pending enforcement date",
            },
            {
                "url": "https://www.indiacode.nic.in/handle/123456789/15985",
                "title": "The Code on Social Security, 2020 (Act No. 36 of 2020)",
                "document_type": "Act",
                "jurisdiction": "Central",
                "publication_date": "2020-09-29",
                "effective_date": "Partially enforced",
            },
            {
                "url": "https://www.indiacode.nic.in/handle/123456789/15986",
                "title": "The Occupational Safety, Health and Working Conditions Code, 2020 (Act No. 37 of 2020)",
                "document_type": "Act",
                "jurisdiction": "Central",
                "publication_date": "2020-09-29",
                "effective_date": "Pending enforcement date",
            },
            {
                "url": "https://www.indiacode.nic.in/handle/123456789/1487",
                "title": "The Payment of Gratuity Act, 1972 (Act No. 39 of 1972)",
                "document_type": "Consolidated Legislation",
                "jurisdiction": "Central",
                "publication_date": "1972-08-21",
                "effective_date": "1972-09-16",
            },
            {
                "url": "https://www.indiacode.nic.in/handle/123456789/1689",
                "title": "The Maternity Benefit Act, 1961 (Act No. 53 of 1961)",
                "document_type": "Consolidated Legislation",
                "jurisdiction": "Central",
                "publication_date": "1961-12-12",
                "effective_date": "1963-11-01",
            },
        ],
    },
    {
        "id": "mole_central",
        "name": "Ministry of Labour & Employment",
        "authority": "Ministry of Labour & Employment, Government of India",
        "base_url": "https://labour.gov.in",
        "jurisdiction": "Central",
        "document_category": "Central Rules & Notifications",
        "description": "Central ministry publishing subordinate rules, welfare notifications, and circulars.",
        "seeds": [
            {
                "url": "https://labour.gov.in/sites/default/files/code_on_wages_central_rules_2026.pdf",
                "title": "Code on Wages (Central) Rules, 2026",
                "document_type": "Rules",
                "jurisdiction": "Central",
                "publication_date": "2026-01-15",
                "effective_date": "2026-04-01",
            },
            {
                "url": "https://labour.gov.in/sites/default/files/industrial_relations_central_rules_2026.pdf",
                "title": "Industrial Relations (Central) Rules, 2026",
                "document_type": "Rules",
                "jurisdiction": "Central",
                "publication_date": "2026-02-10",
                "effective_date": "2026-04-01",
            },
            {
                "url": "https://labour.gov.in/sites/default/files/social_security_central_rules_2026.pdf",
                "title": "Social Security (Central) Rules, 2026",
                "document_type": "Rules",
                "jurisdiction": "Central",
                "publication_date": "2026-02-18",
                "effective_date": "2026-04-01",
            },
            {
                "url": "https://labour.gov.in/sites/default/files/oshwc_central_rules_2026.pdf",
                "title": "Occupational Safety, Health and Working Conditions (Central) Rules, 2026",
                "document_type": "Rules",
                "jurisdiction": "Central",
                "publication_date": "2026-03-01",
                "effective_date": "2026-04-01",
            },
            {
                "url": "https://labour.gov.in/sites/default/files/draft_guidelines_work_from_home_2026.pdf",
                "title": "Draft Guidelines on Remote Work and Working Hours in IT & Service Establishments",
                "document_type": "Draft",
                "jurisdiction": "Central",
                "publication_date": "2026-05-12",
                "effective_date": None,
            },
        ],
    },
    {
        "id": "egazette_india",
        "name": "e-Gazette of India",
        "authority": "Directorate of Printing, Ministry of Housing and Urban Affairs",
        "base_url": "https://egazette.gov.in",
        "jurisdiction": "Central",
        "document_category": "Statutory Orders & Gazette Notifications",
        "description": "Official Gazette publication of enforcement notifications, statutory orders, and amendments.",
        "seeds": [
            {
                "url": "https://egazette.gov.in/WriteReadData/2026/245891.pdf",
                "title": "The Industrial Relations Code (Amendment) Act, 2026",
                "document_type": "Amendment",
                "jurisdiction": "Central",
                "publication_date": "2026-06-18",
                "effective_date": "2026-07-01",
            },
            {
                "url": "https://egazette.gov.in/WriteReadData/2026/246102.pdf",
                "title": "Notification S.O. 1290(E) - Specification of Minimum Overtime Rates for Factory Workers",
                "document_type": "Notification",
                "jurisdiction": "Central",
                "publication_date": "2026-07-05",
                "effective_date": "2026-07-05",
            },
        ],
    },
    {
        "id": "state_delhi",
        "name": "Delhi Labour Department",
        "authority": "Office of the Labour Commissioner, Government of NCT of Delhi",
        "base_url": "https://labour.delhi.gov.in",
        "jurisdiction": "State - Delhi",
        "document_category": "State Acts & Wage Orders",
        "description": "State regulations governing shops, commercial establishments, and minimum wages in NCT of Delhi.",
        "seeds": [
            {
                "url": "https://labour.delhi.gov.in/sites/default/files/delhi_shops_and_establishments_act_1954.pdf",
                "title": "Delhi Shops and Establishments Act, 1954 and Rules",
                "document_type": "Act",
                "jurisdiction": "State - Delhi",
                "publication_date": "1954-05-01",
                "effective_date": "1954-06-01",
            },
            {
                "url": "https://labour.delhi.gov.in/sites/default/files/delhi_minimum_wages_order_2026.pdf",
                "title": "Order No. F.12/DLC/2026 - Revision of Dearness Allowance and Minimum Wages in Delhi",
                "document_type": "Notification",
                "jurisdiction": "State - Delhi",
                "publication_date": "2026-04-01",
                "effective_date": "2026-04-01",
            },
        ],
    },
    {
        "id": "state_maharashtra",
        "name": "Maharashtra Labour Department",
        "authority": "Industry, Energy and Labour Department, Government of Maharashtra",
        "base_url": "https://mahakamgar.maharashtra.gov.in",
        "jurisdiction": "State - Maharashtra",
        "document_category": "State Acts & Rules",
        "description": "Official department overseeing employment conditions, contract labour, and shops in Maharashtra.",
        "seeds": [
            {
                "url": "https://mahakamgar.maharashtra.gov.in/sites/default/files/maharashtra_shops_and_establishments_act_2017.pdf",
                "title": "Maharashtra Shops and Establishments (Regulation of Employment and Conditions of Service) Act, 2017",
                "document_type": "Act",
                "jurisdiction": "State - Maharashtra",
                "publication_date": "2017-09-07",
                "effective_date": "2017-12-19",
            },
            {
                "url": "https://mahakamgar.maharashtra.gov.in/sites/default/files/maharashtra_contract_labour_rules_amendment_2026.pdf",
                "title": "Draft Maharashtra Contract Labour (Regulation and Abolition) (Amendment) Rules, 2026",
                "document_type": "Draft",
                "jurisdiction": "State - Maharashtra",
                "publication_date": "2026-03-15",
                "effective_date": None,
            },
        ],
    },
    {
        "id": "state_karnataka",
        "name": "Karnataka Labour Department",
        "authority": "Department of Labour, Government of Karnataka",
        "base_url": "https://labour.karnataka.gov.in",
        "jurisdiction": "State - Karnataka",
        "document_category": "State Acts & Rules",
        "description": "State regulations governing commercial establishments, working hours, and standing orders in Karnataka.",
        "seeds": [
            {
                "url": "https://labour.karnataka.gov.in/sites/default/files/karnataka_shops_and_commercial_establishments_act_1961.pdf",
                "title": "Karnataka Shops and Commercial Establishments Act, 1961 and Rules",
                "document_type": "Act",
                "jurisdiction": "State - Karnataka",
                "publication_date": "1961-02-15",
                "effective_date": "1962-03-01",
            },
            {
                "url": "https://labour.karnataka.gov.in/sites/default/files/karnataka_it_standing_orders_exemption_notification_2026.pdf",
                "title": "Notification No. LD 190 LET 2026 - Exemption of IT/ITeS Establishments from Industrial Employment Standing Orders",
                "document_type": "Notification",
                "jurisdiction": "State - Karnataka",
                "publication_date": "2026-05-20",
                "effective_date": "2026-05-20",
            },
        ],
    },
]


def get_source_config(source_id: str) -> Dict[str, Any]:
    for source in APPROVED_OFFICIAL_SOURCES:
        if source["id"] == source_id:
            return source
    raise ValueError(f"Unknown legal source identifier: {source_id}")


def list_approved_sources() -> List[Dict[str, Any]]:
    return [
        {
            "id": s["id"],
            "name": s["name"],
            "authority": s["authority"],
            "base_url": s["base_url"],
            "jurisdiction": s["jurisdiction"],
            "document_category": s["document_category"],
            "description": s["description"],
            "seed_count": len(s.get("seeds", [])),
        }
        for s in APPROVED_OFFICIAL_SOURCES
    ]
