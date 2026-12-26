"""Group employer names at two levels: company (LinkedIn) and parent (Microsoft).

Employers type their own names, so one company appears under many spellings and legal
entities. Names are first cleaned by rule, then matched to the companies listed here.
"""

import re
from html import unescape

import pandas as pd

LEGAL_SUFFIX = re.compile(
    r"\s+(?:INC|INCORPORATED|LLC|LLP|LP|LTD|LIMITED|CORP|CORPORATION|CO|COMPANY|PLLC|PC"
    r"|NATIONAL ASSOCIATION|USA|US|UNITED STATES|AND)$"
)

# Company -> pattern matched against the cleaned name. The first match wins.
COMPANIES = {
    # Alphabet
    "Waymo": r"^WAYMO\b",
    "Calico": r"^CALICO(?: LIFE SCIENCES)?$",
    "Wing": r"^WING AVIATION",
    "Fitbit": r"^FITBIT\b",
    "Intrinsic": r"^INTRINSIC INNOVATION",
    "Mandiant": r"^MANDIANT\b",
    "Looker": r"^LOOKER DATA",
    "Google": r"^GOOGLE\b",
    # Amazon
    "Twitch": r"^TWITCH INTERACTIVE",
    "Audible": r"^AUDIBLE$",
    "Zoox": r"^ZOOX\b",
    "IMDb": r"^IMDB",
    "Zappos": r"^ZAPPOS",
    "Whole Foods": r"^WHOLE FOODS",
    "Amazon": r"^AMAZON|^A2Z DEVELOPMENT|^A9COM",
    # Meta
    "WhatsApp": r"^WHATSAPP\b",
    "Meta": r"^META PLATFORMS|^META PAYMENTS|^FACEBOOK\b|^OCULUS 360|^INSTAGRAM\b",
    # Microsoft
    "LinkedIn": r"^LINKEDIN\b",
    "GitHub": r"^GITHUB\b",
    "Nuance": r"^NUANCE COMMUNICATIONS",
    "Activision Blizzard": r"^ACTIVISION\b|^BLIZZARD ENT",
    "ZeniMax": r"^ZENIMAX",
    "Xandr": r"^XANDR\b",
    "Microsoft": r"^MICROSOFT\b",
    # Other large employers
    "Apple": r"^APPLE$",
    "Jet": r"^JETCOM$",
    "Vizio": r"^VIZIO(?: SERVICES| INSCAPE.*)?$",
    "Walmart": r"^WAL ?MART\b",
    "Aetna": r"^AETNA\b",
    "Caremark": r"^CAREMARK\b",
    "Oak Street Health": r"^OAK STREET HEALTH",
    "CVS": r"^CVS (?:PHARMACY|SHARED|HEALTH)|^CVS$",
    "Optum": r"^OPTUM(?!SOFT)",
    "Change Healthcare": r"^CHANGE HEALTHCARE",
    "UnitedHealthcare": r"^UNITED HEALTHCARE|^UNITEDHEALTH",
    "Discover": r"^DISCOVER (?:PRODUCTS|FINANCIAL)|^DFS CORPORATE",
    "Capital One": r"^CAPITAL ONE\b",
    "TikTok US joint venture": r"^TIKTOK USDS JOINT",
    "TikTok": r"^TIKTOK\b|^BD TIKTOK|^TT COMMERCE",
    "ByteDance": r"^BYTEDANCE\b",
    "Red Hat": r"^RED HAT\b",
    "HashiCorp": r"^HASHICORP\b",
    "IBM": r"^IBM\b|^INTERNATIONAL BUSINESS MACHINES",
    "Slack": r"^SLACK TECH",
    "Tableau": r"^TABLEAU\b",
    "MuleSoft": r"^MULESOFT\b",
    "Informatica": r"^INFORMATICA\b",
    "Salesforce": r"^SALESFORCE",
    "Splunk": r"^SPLUNK\b",
    "AppDynamics": r"^APPDYNAMICS\b",
    "Cisco": r"^CISCO\b|^MERAKI\b",
    "Cerner": r"^CERNER\b",
    "NetSuite": r"^NETSUITE\b",
    "Oracle": r"^ORACLE\b",
    "Credit Karma": r"^CREDIT KARMA",
    "Mailchimp": r"^ROCKET SCIENCE GROUP",
    "Intuit": r"^INTUIT$",
    "Afterpay": r"^AFTERPAY\b",
    "Block": r"^BLOCK$|^SQUARE$|^SQUARE (?:FINANCIAL|CAPITAL)",
    "Marketo": r"^MARKETO\b",
    "Workfront": r"^WORKFRONT\b",
    "Adobe": r"^ADOBE(?: SYSTEMS)?$",
    "Vrbo": r"^HOMEAWAY",
    "Expedia": r"^EXPEDIA\b|^HOTELSCOM",
    "Postmates": r"^POSTMATES\b",
    "Uber": r"^UBER (?:TECH|FREIGHT)",
    "X (Twitter)": r"^TWITTER$|^X$",
    "Tesla": r"^TESLA(?: MOTORS)?$",
    "PayPal": r"^PAYPAL\b",
    "eBay": r"^EBAY\b",
    "Visa": r"^VISA$|^VISA TECHNOLOGY",
    "JPMorgan Chase": r"^JP ?MORGAN",
    "Goldman Sachs": r"^GOLDMAN SACHS",
    "Bank of America": r"^BANK OF AMERICA|^BOFA|^MERRILL LYNCH",
    "Citi": r"^CITI(?:BANK|CORP|GROUP)\b",
    "Deloitte": r"^DELOITTE\b",
    "Hulu": r"^HULU\b",
    "ESPN": r"^ESPN\b",
    "Disney": r"DISNEY",
    "NBCUniversal": r"^NBC ?UNIVERSAL",
    "Comcast": r"^COMCAST\b",
    "Nike": r"^NIKE\b",
    "Nvidia": r"^NVIDIA\b",
    "Fidelity": r"^FIDELITY TECHNOLOGY|^FMR$",
    "Accenture": r"^ACCENTURE\b",
    "LTIMindtree": r"^LTIMINDTREE|^LTM$|^MINDTREE$|^LARSEN AND TOUBRO INFOTECH",
}

# Parent -> companies it owned at the end of fiscal year 2026. The first is the main company.
PARENTS = {
    "Alphabet": ["Google", "Waymo", "Calico", "Wing", "Fitbit", "Intrinsic", "Mandiant", "Looker"],
    "Amazon": ["Amazon", "Twitch", "Audible", "Zoox", "IMDb", "Zappos", "Whole Foods"],
    "Meta": ["Meta", "WhatsApp"],
    "Microsoft": [
        "Microsoft",
        "LinkedIn",
        "GitHub",
        "Nuance",
        "Activision Blizzard",
        "ZeniMax",
        "Xandr",
    ],
    "Walmart": ["Walmart", "Jet", "Vizio"],
    "CVS Health": ["CVS", "Aetna", "Caremark", "Oak Street Health"],
    "UnitedHealth Group": ["UnitedHealthcare", "Optum", "Change Healthcare"],
    "Capital One": ["Capital One", "Discover"],
    "ByteDance": ["ByteDance", "TikTok"],
    "IBM": ["IBM", "Red Hat", "HashiCorp"],
    "Salesforce": ["Salesforce", "Slack", "Tableau", "MuleSoft", "Informatica"],
    "Cisco": ["Cisco", "Splunk", "AppDynamics"],
    "Oracle": ["Oracle", "Cerner", "NetSuite"],
    "Intuit": ["Intuit", "Credit Karma", "Mailchimp"],
    "Block": ["Block", "Afterpay"],
    "Adobe": ["Adobe", "Marketo", "Workfront"],
    "Expedia": ["Expedia", "Vrbo"],
    "Uber": ["Uber", "Postmates"],
    "Disney": ["Disney", "Hulu", "ESPN"],
    "Comcast": ["Comcast", "NBCUniversal"],
}
PARENT_OF = {company: parent for parent, owned in PARENTS.items() for company in owned}
MAIN_COMPANIES = {owned[0] for owned in PARENTS.values()}


def clean_name(name: str) -> str:
    """Uppercase a name and drop punctuation, legal suffixes and any 'doing business as'."""
    text = unescape(name).upper().replace("&AMP;", "&").replace("&", " AND ")
    text = re.split(r"\bD/?B/?A\b|\bF/?K/?A\b", text)[0] or text
    text = re.sub(r"[^A-Z0-9]+", " ", re.sub(r"[.']", "", text)).strip()
    text = text.removeprefix("THE ")
    while (shorter := LEGAL_SUFFIX.sub("", text)) != text:
        text = shorter
    return text


def company_name(name: str) -> str:
    cleaned = clean_name(name)
    for company, pattern in COMPANIES.items():
        if re.search(pattern, cleaned):
            return company
    return cleaned.title()


def add_companies(filings: pd.DataFrame) -> pd.DataFrame:
    """Add company and parent columns. Companies without a listed parent are their own."""
    companies = {name: company_name(name) for name in filings["employer"].dropna().unique()}
    company = filings["employer"].map(companies)
    return filings.assign(company=company, parent=company.map(PARENT_OF).fillna(company))
