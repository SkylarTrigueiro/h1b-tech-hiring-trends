"""Group employer names at two levels: company (LinkedIn) and parent (Microsoft).

Employers type their own names, so one company appears under many spellings and legal
entities. Names are first cleaned by rule, then matched to the companies listed here.

A parent is whoever owned the company on September 30, 2026, the end of fiscal year 2026,
and that owner is used for every year. Slack's 2016 filings count under Salesforce, which
bought it in 2021. The evidence and the judgement calls are in section 7 of
notebooks/1.1-st-cleaning-rules.ipynb.
"""

import re
from html import unescape

import pandas as pd

LEGAL_SUFFIX = re.compile(
    r"\s+(?:INC|INCORPORATED|LLC|LLP|LP|LTD|LIMITED|CORP|CORPORATION|CO|COMPANY|PLLC|PC"
    r"|NATIONAL ASSOCIATION|NA|USA|US|UNITED STATES|AND)$"
)
# Anything after one of these is a description: "Hulu LLC, indirect subsidiary of ...".
TRAILING_TEXT = re.compile(r"^(.+? (?:INC|INCORPORATED|LLC|LLP|LTD|PLLC)) .+$")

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
    # Alphabet gave up control of Verily in March 2026. It filed as Google Life Sciences in 2015.
    "Verily": r"^VERILY\b|^GOOGLE LIFE SCIENCES",
    "Google": r"^GOOGLE\b",
    # Amazon
    "Twitch": r"^TWITCH INTERACTIVE",
    "Audible": r"^AUDIBLE$",
    "Zoox": r"^ZOOX\b",
    "IMDb": r"^IMDB",
    "Zappos": r"^ZAPPOS",
    "Whole Foods": r"^WHOLE FOODS",
    "Annapurna Labs": r"^ANNAPURNA LABS",
    "PillPack": r"^PILLPACK",
    "Goodreads": r"^GOODREADS",
    "Woot": r"^WOOT",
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
    "Xandr": r"^XANDR\b|^APPNEXUS\b",
    "Microsoft": r"^MICROSOFT\b",
    # Other large employers
    "Claris": r"^CLARIS INTERNATIONAL|^FILEMAKER$",
    "Apple": r"^APPLE$|^APPLE (?:PAYMENTS|PROCESSING)",
    "Jet": r"^JETCOM$",
    "Vizio": r"^VIZIO(?: SERVICES| INSCAPE.*)?$",
    "Walmart": r"^WAL ?MART\b",
    "Aetna": r"^AETNA\b",
    "Caremark": r"^CAREMARK\b",
    "Oak Street Health": r"^OAK STREET HEALTH",
    "Signify Health": r"^SIGNIFY HEALTH",
    "CVS": r"^CVS (?:PHARMACY|SHARED|HEALTH)|^CVS$",
    "Rally Health": r"^RALLY HEALTH",
    "naviHealth": r"^NAVIHEALTH",
    "Optum": r"^OPTUM(?!SOFT)",
    "Change Healthcare": r"^CHANGE HEALTHCARE",
    "UnitedHealthcare": r"^UNITED HEALTHCARE|^UNITEDHEALTH",
    "Discover": r"^DISCOVER (?:PRODUCTS|FINANCIAL|BANK)|^DFS (?:CORPORATE|SERVICES)",
    "Brex": r"^BREX$",
    "Capital One": r"^CAPITAL ONE\b",
    # TikTok U.S. Data Security and the joint venture that took over TikTok's American
    # business in January 2026 file under one tax ID, so they are one company. ByteDance
    # holds 19.9% of the joint venture, which is not control, so it has no parent here.
    "TikTok US joint venture": r"^TIKTOK USDS JOINT|^TIKTOK US DATA SECURITY",
    "TikTok": r"^TIKTOK\b|^BD TIKTOK|^TT COMMERCE",
    "ByteDance": r"^BYTEDANCE\b",
    "Red Hat": r"^RED HAT\b",
    "HashiCorp": r"^HASHICORP\b",
    "Confluent": r"^CONFLUENT$",
    "Apptio": r"^APPTIO\b",
    "DataStax": r"^DATASTAX\b",
    "IBM": r"^IBM\b|^INTERNATIONAL BUSINESS MACHINES",
    "Slack": r"^SLACK TECH",
    "Tableau": r"^TABLEAU\b",
    "MuleSoft": r"^MULESOFT\b",
    "Informatica": r"^INFORMATICA\b",
    "Demandware": r"^DEMANDWARE\b",
    "Vlocity": r"^VLOCITY\b",
    "Salesforce": r"^SALESFORCE",
    "Splunk": r"^SPLUNK\b",
    "AppDynamics": r"^APPDYNAMICS\b",
    "ThousandEyes": r"^THOUSANDEYES\b",
    "Cisco": r"^CISCO\b|^MERAKI\b",
    "Cerner": r"^CERNER\b",
    "NetSuite": r"^NETSUITE\b",
    "Oracle": r"^ORACLE\b",
    "Credit Karma": r"^CREDIT KARMA",
    "Mailchimp": r"^ROCKET SCIENCE GROUP",
    "Intuit": r"^INTUIT$",
    "Afterpay": r"^AFTERPAY\b",
    "Weebly": r"^WEEBLY\b",
    "Block": r"^BLOCK$|^SQUARE$|^SQUARE (?:FINANCIAL|CAPITAL)",
    "Marketo": r"^MARKETO\b",
    "Workfront": r"^WORKFRONT\b",
    "Adobe": r"^ADOBE(?: SYSTEMS)?$",
    "Vrbo": r"^HOMEAWAY",
    "Orbitz": r"^ORBITZ\b",
    "Expedia": r"^EXPEDIA\b|^HOTELSCOM",
    "Postmates": r"^POSTMATES\b",
    "Uber": r"^UBER (?:TECH|FREIGHT)",
    "X (Twitter)": r"^TWITTER$|^X$",
    # Also 17 filings before FY2020 by an unrelated scheduling startup of the same name.
    "xAI": r"^XAI$",
    "SpaceX": r"^SPACE EXPLORATION TECH",
    "Tesla": r"^TESLA(?: MOTORS)?$|^SOLARCITY\b",
    "Bill Me Later": r"^BILL ME LATER",
    "Honey": r"^HONEY SCIENCE",
    "Xoom": r"^XOOM$",
    "PayPal": r"^PAYPAL\b",
    "eBay": r"^EBAY\b",
    "Visa": r"^VISA$|^VISA TECHNOLOGY",
    "WePay": r"^WEPAY$",
    "JPMorgan Chase": r"^JP ?MORGAN",
    "Goldman Sachs": r"^GOLDMAN SACHS|^AYCO\b",
    "Bank of America": r"^BANK OF AMERICA|^BOFA|^MERRILL LYNCH",
    "Citi": r"^CITI(?:BANK|CORP|GROUP)\b",
    "Deloitte": r"^DELOITTE\b",
    "Hulu": r"^HULU\b",
    "ESPN": r"^ESPN\b",
    "Pixar": r"^PIXAR\b",
    "Disney": r"DISNEY",
    "NBCUniversal": r"^NBC ?UNIVERSAL",
    "DreamWorks Animation": r"^DREAMWORKS ANIMATION",
    "Comcast": r"^COMCAST\b",
    "Nike": r"^NIKE\b",
    "Mellanox": r"^MELLANOX\b",
    "Nvidia": r"^NVIDIA\b",
    "Fidelity": (
        r"^FIDELITY (?:TECHNOLOGY|BROKERAGE|WORKPLACE|INVESTMENTS|MANAGEMENT AND RESEARCH"
        r"|SERVICE$)|^FMR$"
    ),
    "Avanade": r"^AVANADE\b",
    "Accenture": r"^ACCENTURE\b",
    "LTIMindtree": r"^LTIMINDTREE|^LTM$|^MINDTREE$|^LARSEN AND TOUBRO INFOTECH",
    # Families found by shared tax IDs or a shared distinctive first word
    "American Express": r"^AMERICAN EXPRESS\b",
    "FedEx": r"^FEDEX\b|^FEDERAL EXPRESS",
    "Home Depot": r"^HOME DEPOT\b",
    "Qualcomm": r"^QUALCOMM\b",
    "Intel": r"^INTEL$|^INTEL (?:FEDERAL|AMERICAS|MOBILE|MASSACHUSETTS)",
    "Liberty Mutual": r"^LIBERTY MUTUAL",
    "LexisNexis": r"^LEXISNEXIS",
    "RELX": r"^RELX$|^REED ELSEVIER|^ELSEVIER\b",
    "Randstad": r"^RANDSTAD\b",
    "Capgemini": r"^CAPGEMINI\b",
    "Mastech": r"^MASTECH\b",
    "Tech Mahindra": r"^TECH MAHINDRA",
    "TriZetto": r"^TRIZETTO",
    "Cognizant": r"^COGNIZANT\b",
    "Fujitsu": r"^FUJITSU\b",
    # Not Rocket Software, Rocket Lawyer or Quicken, the personal finance software.
    "Rocket Companies": (
        r"^ROCKET (?:MORTGAGE|LIMITED PARTNERSHIP|CENTRAL|CLOSE|HOMES)|^ROCK CENTRAL$"
        r"|^AMROCK\b|^QUICKEN LOANS"
    ),
    "Redfin": r"^REDFIN$",
    "Mr. Cooper": r"^NATIONSTAR MORTGAGE|^MR COOPER\b",
    "EMC": r"^EMC$",
    "Dell": r"^DELL(?: PRODUCTS| MARKETING| SOFTWARE| TECHNOLOGIES| FINANCIAL SERVICES| USA)?$",
    "VMware": r"^VMWARE\b|^PIVOTAL SOFTWARE|^CARBON BLACK$",
    "CA Technologies": r"^CA$",
    "Brocade": r"^BROCADE COMMUNICATIONS",
    "Broadcom": r"^BROADCOM\b|^AVAGO TECH|^LSI CORPORATION AN AVAGO",
    # Symantec sold its enterprise business to Broadcom in 2019; the company itself became
    # NortonLifeLock, then Gen Digital.
    "Gen Digital": r"^GEN DIGITAL|^NORTONLIFELOCK|^SYMANTEC$|^LIFELOCK$",
    "Cruise": r"^CRUISE(?: AUTOMATION)?$|^GM CRUISE",
    "GM Financial": r"^GENERAL MOTORS FINANCIAL",
    "General Motors": r"^GENERAL MOTORS\b",
    "Express Scripts": r"^EXPRESS SCRIPTS",
    "Cigna": r"^CIGNA\b|^EVERNORTH\b",
    "Elevance Health": r"^ELEVANCE HEALTH|^ANTHEM$",
    "Verizon": r"^VERIZON\b|^CELLCO PARTNERSHIP",
    "AT&T": r"^AT AND T\b",
    "Yahoo": r"^YAHOO\b|^OATH(?: HOLDINGS)?$",
    "Mastercard": r"^MASTERCARD\b",
    "Samsung": r"^SAMSUNG\b",
    "Bungie": r"^BUNGIE\b",
    "Sony": r"^SONY\b",
    "Siemens Energy": r"^SIEMENS ENERGY",  # a separate company since 2020
    "Mentor Graphics": r"^MENTOR GRAPHICS",
    "Altair": r"^ALTAIR (?:ENGINEERING|PRODUCTDESIGN)",
    "Siemens": r"^SIEMENS\b",
    "GlobalLogic": r"^GLOBALLOGIC\b",
    "Hitachi": r"^HITACHI\b",
    "Moody's": r"^MOODYS\b",
    "Wolters Kluwer": r"^WOLTERS KLUWER",
    "Teradata": r"^TERADATA\b",
    "Wells Fargo": r"^WELLS FARGO",
    "Shipt": r"^SHIPT\b",
    "Target": r"^TARGET(?: ENTERPRISE| CORPORATE SERVICES)?$",
    "Instacart": r"^MAPLEBEAR",
    "Zoom": r"^ZOOM (?:VIDEO )?COMMUNICATIONS",
    "Pure Storage": r"^PURE STORAGE$|^EVERPURE$",
    "Grammarly": r"^GRAMMARLY$|^SUPERHUMAN PLATFORM",
    "Aurora": r"^AURORA (?:OPERATIONS|INNOVATION)",
    "Esri": r"^ENVIRONMENTAL SYSTEMS RESEARCH INSTITUTE",
    "GEICO": r"^GOVERNMENT EMPLOYEES? INSURANCE",
    "Rivian": r"^RIVIAN(?: AUTOMOTIVE)?$",
    "Rivian and VW joint venture": r"^RIVIAN AND (?:VW|VOLKSWAGEN)",
    # Families found by checking the largest employers of data roles against public records
    "84.51": r"^8451$",
    "Kroger": r"^KROGER\b",
    "Verisk": r"^INSURANCE SERVICES OFFICE|^ISO SERVICES|^VERISK ANALYTICS",
    "Genentech": r"^GENENTECH\b",
    "Flatiron Health": r"^FLATIRON HEALTH",
    "Foundation Medicine": r"^FOUNDATION MEDICINE",
    "Roche": r"^ROCHE (?:MOLECULAR|SEQUENCING|DIAGNOSTICS)|^HOFFMANN LA ROCHE",
    "Monsanto": r"^MONSANTO\b",
    "Climate Corporation": r"^CLIMATE$",
    "Bayer": r"^BAYER\b",
    "Sapient": r"^SAPIENT\b|^PUBLICIS SAPIENT",
    "Epsilon": r"^EPSILON DATA MANAGEMENT",
    "Digitas": r"^DIGITAS\b",
    "Razorfish": r"^RAZORFISH\b",
    "Publicis": r"^PUBLICIS\b",
    "Indeed": r"^INDEED$",
    "Glassdoor": r"^GLASSDOOR$",
    # Paramount bought Warner Bros. Discovery on October 6, 2026, after fiscal year 2026.
    "Warner Bros. Discovery": (
        r"^WARNERMEDIA\b|^WARNER BROS\b|^DISCOVERY COMMUNICATIONS|^HOME BOX OFFICE"
        r"|^TURNER (?:SERVICES|BROADCASTING)"
    ),
    "Paramount": r"^CBS INTERACTIVE|^VIACOM\b",
    "Dish": r"^DISH (?:NETWORK|WIRELESS)",
    "Juniper Networks": r"^JUNIPER NETWORKS",
    "Hewlett Packard Enterprise": r"^HEWLETT PACKARD ENTERPRISE",
    "Concur": r"^CONCUR TECHNOLOGIES",
    "Ariba": r"^ARIBA$",
    "SuccessFactors": r"^SUCCESSFACTORS\b",
    "SAP": r"^SAP$|^SAP (?:LABS|AMERICA|NATIONAL)",
    "Xilinx": r"^XILINX\b",
    "Pensando": r"^PENSANDO\b",
    "AMD": r"^ADVANCED MICRO DEVICES",
    "TD Ameritrade": r"^TD AMERITRADE",
    "Charles Schwab": r"^CHARLES SCHWAB",
    "IHS Markit": r"^IHS (?:GLOBAL|MARKIT)|^MARKIT\b",
    "S&P Global": r"^S AND P\b|^STANDARD AND POORS",
    "Refinitiv": r"^REFINITIV\b",
    "LSEG": r"^LONDON STOCK EXCHANGE",
    "Clover": r"^CLOVER NETWORK",
    "Fiserv": r"^FISERV\b",
    # In January 2026 FIS bought TSYS from Global Payments, which bought Worldpay.
    "TSYS": r"^TOTAL SYSTEM SERVICES|^TSYS\b",
    "FIS": r"^FIS MANAGEMENT|^FIDELITY NATIONAL INFORMATION",
    "Worldpay": r"^WORLDPAY\b",
    "Global Payments": r"^GLOBAL PAYMENTS? HOLDING",
    "Sprint": r"^SPRINT$|^SPRINT (?:UNITED|CORPORATION)",
    "T-Mobile": r"^T MOBILE\b",
    "Cox Communications": r"^COX COMMUNICATIONS",
    "Charter": r"^CHARTER COMMUNICATIONS",
    "Ansys": r"^ANSYS$",
    "Synopsys": r"^SYNOPSYS\b",
    "Kayak": r"^KAYAK\b",
    "OpenTable": r"^OPENTABLE\b",
    "Booking.com": r"^BOOKINGCOM",
    "Priceline": r"^PRICELINECOM",
    "Tinder": r"^TINDER$",
    "Hinge": r"^HINGE$",
    "Match Group": r"^MATCH GROUP",
    "Trulia": r"^TRULIA\b",
    "Zillow": r"^ZILLOW\b",
    "Zynga": r"^ZYNGA\b",
    "2K": r"^2K (?:GAMES|SPORTS)",
    "Rockstar Games": r"^ROCKSTAR (?:GAMES|SAN DIEGO|NEW ENGLAND|NORTH)",
    "Take-Two": r"^TAKE TWO INTERACTIVE",
    "Acxiom": r"^ACXIOM\b",
    "Kinesso": r"^KINESSO\b",
    "Mediabrands": r"^MEDIABRANDS\b",
    "Omnicom": r"^OMNICOM\b",
    "Neustar": r"^NEUSTAR\b",
    "TransUnion": r"^TRANSUNION\b",
    "Segment": r"^SEGMENTIO",
    "SendGrid": r"^SENDGRID\b",
    "Twilio": r"^TWILIO\b",
    "Loom": r"^LOOM$",
    "Atlassian": r"^ATLASSIAN\b",
    "Medidata": r"^MEDIDATA\b",
    "Dassault Systemes": r"^DASSAULT SYSTEMES",
    "Move (Realtor.com)": r"^MOVE$",
    "Dow Jones": r"^DOW JONES\b",
    "Grubhub": r"^GRUBHUB\b",
    "Wonder": r"^WONDER GROUP",
    "Moveworks": r"^MOVEWORKS\b",
    "ServiceNow": r"^SERVICENOW\b",
    "CyberArk": r"^CYBERARK\b",
    "Palo Alto Networks": r"^PALO ALTO NETWORKS",
    # New names for one company, with no parent
    "Chubb": r"^ACE AMERICAN INSURANCE|^CHUBB\b",
    "USAA": r"^UNITED SERVICES AUTOMOBILE|^USAA\b",
    "OpenAI": r"^OPENAI\b",
    "Anthropic": r"^ANTHROPIC\b",
    "SoFi": r"^SOCIAL FINANCE|^SOFI\b",
    "Atos": r"^ATOS (?:SYNTEL|IT SOLUTIONS|SOLUTIONS)|^SYNTEL$",
    "NTT Data": r"^NTT DATA\b",
}

# Parent -> companies it owned at the end of fiscal year 2026. The first is the main company.
# Left out on purpose, because the owner does not control them: Verily (Alphabet, a minority
# since March 2026), the TikTok US joint venture (ByteDance, 19.9%), Scale AI (Meta, 49%),
# Qualtrics (sold by SAP in 2023), Egencia (sold by Expedia in 2021) and Kyndryl (spun out
# of IBM in 2021).
PARENTS = {
    "Alphabet": ["Google", "Waymo", "Calico", "Wing", "Fitbit", "Intrinsic", "Mandiant", "Looker"],
    "Amazon": [
        "Amazon",
        "Twitch",
        "Audible",
        "Zoox",
        "IMDb",
        "Zappos",
        "Whole Foods",
        "Annapurna Labs",
        "PillPack",
        "Goodreads",
        "Woot",
    ],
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
    "CVS Health": ["CVS", "Aetna", "Caremark", "Oak Street Health", "Signify Health"],
    "UnitedHealth Group": [
        "UnitedHealthcare",
        "Optum",
        "Change Healthcare",
        "Rally Health",
        "naviHealth",
    ],
    "Capital One": ["Capital One", "Discover", "Brex"],  # Brex since April 2026
    "ByteDance": ["ByteDance", "TikTok"],
    "IBM": ["IBM", "Red Hat", "HashiCorp", "Confluent", "Apptio", "DataStax"],
    "Salesforce": [
        "Salesforce",
        "Slack",
        "Tableau",
        "MuleSoft",
        "Informatica",
        "Demandware",
        "Vlocity",
    ],
    "Cisco": ["Cisco", "Splunk", "AppDynamics", "ThousandEyes"],
    "Oracle": ["Oracle", "Cerner", "NetSuite"],
    "Intuit": ["Intuit", "Credit Karma", "Mailchimp"],
    "Block": ["Block", "Afterpay", "Weebly"],
    "Adobe": ["Adobe", "Marketo", "Workfront"],
    "Expedia": ["Expedia", "Vrbo", "Orbitz"],
    "Uber": ["Uber", "Postmates"],
    "Disney": ["Disney", "Hulu", "ESPN", "Pixar"],
    "Comcast": ["Comcast", "NBCUniversal", "DreamWorks Animation"],
    "RELX": ["RELX", "LexisNexis"],
    "Cognizant": ["Cognizant", "TriZetto"],
    "Dell": ["Dell", "EMC"],
    "Broadcom": ["Broadcom", "VMware", "CA Technologies", "Brocade"],
    "General Motors": ["General Motors", "Cruise", "GM Financial"],
    "Cigna": ["Cigna", "Express Scripts"],
    "SpaceX": ["SpaceX", "xAI", "X (Twitter)"],  # one company since February 2026
    "PayPal": ["PayPal", "Bill Me Later", "Honey", "Xoom"],
    "JPMorgan Chase": ["JPMorgan Chase", "WePay"],
    "Nvidia": ["Nvidia", "Mellanox"],
    "Accenture": ["Accenture", "Avanade"],
    "Rocket Companies": ["Rocket Companies", "Redfin", "Mr. Cooper"],
    "Sony": ["Sony", "Bungie"],
    "Siemens": ["Siemens", "Mentor Graphics", "Altair"],
    "Hitachi": ["Hitachi", "GlobalLogic"],
    "Target": ["Target", "Shipt"],
    "Kroger": ["Kroger", "84.51"],
    "Roche": ["Roche", "Genentech", "Flatiron Health", "Foundation Medicine"],
    "Bayer": ["Bayer", "Monsanto", "Climate Corporation"],
    "Publicis Groupe": ["Publicis", "Sapient", "Epsilon", "Digitas", "Razorfish"],
    "Recruit Holdings": ["Indeed", "Glassdoor"],
    "Hewlett Packard Enterprise": ["Hewlett Packard Enterprise", "Juniper Networks"],
    "SAP": ["SAP", "Concur", "Ariba", "SuccessFactors"],
    "AMD": ["AMD", "Xilinx", "Pensando"],
    "Charles Schwab": ["Charles Schwab", "TD Ameritrade"],
    "S&P Global": ["S&P Global", "IHS Markit"],
    "LSEG": ["LSEG", "Refinitiv"],
    "Fiserv": ["Fiserv", "Clover"],
    "FIS": ["FIS", "TSYS"],
    "Global Payments": ["Global Payments", "Worldpay"],
    "T-Mobile": ["T-Mobile", "Sprint"],
    "Charter": ["Charter", "Cox Communications"],  # since August 2026
    "Synopsys": ["Synopsys", "Ansys"],
    "Booking Holdings": ["Priceline", "Kayak", "OpenTable", "Booking.com"],
    "Match Group": ["Match Group", "Tinder", "Hinge"],
    "Zillow": ["Zillow", "Trulia"],
    "Take-Two": ["Take-Two", "Zynga", "2K", "Rockstar Games"],
    "Omnicom": ["Omnicom", "Acxiom", "Kinesso", "Mediabrands"],
    "TransUnion": ["TransUnion", "Neustar"],
    "Twilio": ["Twilio", "Segment", "SendGrid"],
    "Atlassian": ["Atlassian", "Loom"],
    "Dassault Systemes": ["Dassault Systemes", "Medidata"],
    "News Corp": ["Dow Jones", "Move (Realtor.com)"],
    "Wonder": ["Wonder", "Grubhub"],
    "ServiceNow": ["ServiceNow", "Moveworks"],
    "Palo Alto Networks": ["Palo Alto Networks", "CyberArk"],
}
PARENT_OF = {company: parent for parent, owned in PARENTS.items() for company in owned}
MAIN_COMPANIES = {owned[0] for owned in PARENTS.values()}


def clean_name(name: str) -> str:
    """Uppercase a name and drop punctuation, legal suffixes and any 'doing business as'."""
    text = unescape(name).upper().replace("&AMP;", "&").replace("&", " AND ")
    text = re.split(r"\b(?:D/?B/?A|F/?K/?A|A/?K/?A)\b", text)[0] or text
    text = re.sub(r"[^A-Z0-9]+", " ", re.sub(r"[.'’]", "", text)).strip()
    text = TRAILING_TEXT.sub(r"\1", text.removeprefix("THE "))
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
