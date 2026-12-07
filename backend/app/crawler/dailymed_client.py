
import httpx
import xml.etree.ElementTree as ET

API_URL = "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json"


def fetch_spl_page(page=1, page_size=5, drug_name=None, name_type="generic"):
    if page < 1:
        raise ValueError("Page must be at least 1")

    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100")

    params = {
        "page": page,
        "pagesize": page_size
    }

    if drug_name:
        params["drug_name"] = drug_name
        params["name_type"] = name_type

    response = httpx.get(API_URL, params=params, timeout=30)
    response.raise_for_status()

    result = response.json()

    if not isinstance(result.get("data"), list):
        raise ValueError("Unexpected DailyMed API response")

    return result

def fetch_spl_xml(setid):
    """Fetch the complete SPL XML document for a SET ID."""

    url = f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{setid}.xml"

    response = httpx.get(url, timeout=30)
    response.raise_for_status()

    return response.text

def get_product_classification(setid):
    """Extract product classification from an SPL XML document."""

    xml_content = fetch_spl_xml(setid)
    root = ET.fromstring(xml_content)

    namespace = {"spl": "urn:hl7-org:v3"}

    product_code = root.find("spl:code", namespace)

    if product_code is None:
        return {
            "code": None,
            "display_name": None,
            "is_human": None
        }

    code = product_code.get("code")
    display_name = product_code.get("displayName")

    is_human = (
        display_name.upper().startswith("HUMAN")
        if display_name
        else None
    )

    return {
        "code": code,
        "display_name": display_name,
        "is_human": is_human
    }

def inspect_spl_xml(setid):
    """Inspect product classification and basic XML structure."""

    xml_content = fetch_spl_xml(setid)
    root = ET.fromstring(xml_content)

    namespace = {"spl": "urn:hl7-org:v3"}

    product_code = root.find("spl:code", namespace)

    print("\nSPL XML inspection:")
    print("SET ID:", setid)

    if product_code is not None:
        print("Product code:", product_code.attrib)

    title = root.find("spl:title", namespace)

    if title is not None:
        print("Label title:", "".join(title.itertext()).strip())

    sections = root.findall(".//spl:section", namespace)

    print("Number of sections:", len(sections))

    print("\nFirst 10 section headings:")

    for section in sections[:10]:
        heading = section.find("spl:title", namespace)
        section_code = section.find("spl:code", namespace)

        heading_text = (
            "".join(heading.itertext()).strip()
            if heading is not None
            else "No heading"
        )

        code_value = (
            section_code.get("code")
            if section_code is not None
            else "No code"
        )

        section_text = " ".join(
            "".join(section.itertext()).split()
        )

        print("\nSection:", heading_text)
        print("Section code:", code_value)
        print("Content preview:", section_text[:250])


if __name__ == "__main__":
    result = fetch_spl_page(page=1, page_size=5)

    print("DailyMed API connection successful!")

    metadata = result.get("metadata", {})

    print("\nPagination details:")
    print("Total records:", metadata.get("total_elements"))
    print("Total pages:", metadata.get("total_pages"))
    print("Current page:", metadata.get("current_page"))

    if len(result["data"]) >= 4:
        print("\n========== HUMAN OTC EXAMPLE ==========")
        inspect_spl_xml(result["data"][0]["setid"])

        print("\n========== VETERINARY EXAMPLE ==========")
        inspect_spl_xml(result["data"][3]["setid"])
    else:
        print("Not enough records available for comparison.")

        print("\n========== CLASSIFICATION TEST ==========")

    for item in [result["data"][0], result["data"][3]]:
        classification = get_product_classification(item["setid"])

        print("\nProduct:", item["title"])
        print("Classification:", classification)
        
    print("\nFirst 5 records:")

    for item in result["data"]:
        print(
            f"Title: {item.get('title')}\n"
            f"SET ID: {item.get('setid')}\n"
            f"Version: {item.get('spl_version')}\n"
        )
