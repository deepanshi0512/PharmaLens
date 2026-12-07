
import xml.etree.ElementTree as ET


NAMESPACE = {"spl": "urn:hl7-org:v3"}

# Standard SPL section codes
SECTION_CODES = {
    "active_ingredients": ["55106-9"],
    "inactive_ingredients": ["51727-6"],
    "indications": ["34067-9"],
    "warnings": ["34071-1"],
    "contraindications": [],
    "adverse_reactions": ["34084-4"],
    "drug_interactions": ["34073-7"],
    "directions": ["34068-7"],
}

# Heading-based fallback for labels with different structures
HEADING_KEYWORDS = {
    "active_ingredients": ["active ingredients"],
    "inactive_ingredients": ["inactive ingredients"],
    "indications": ["indications and usage", "indications", "uses"],
    "warnings": ["warnings"],
    "contraindications": ["contraindications"],
    "adverse_reactions": ["adverse reactions"],
    "drug_interactions": ["drug interactions"],
    "directions": ["dosage and administration", "directions"],
}


def clean_text(element):
    """Extract readable text while preserving the original wording."""
    if element is None:
        return None

    text = " ".join("".join(element.itertext()).split())
    return text if text else None

def extract_ingredients(root):
    active = []
    inactive = []

    for node in root.findall(".//spl:ingredient", NAMESPACE):
        class_code = node.get("classCode")

        name_node = node.find(
            "spl:ingredientSubstance/spl:name",
            NAMESPACE
        )
        name = clean_text(name_node)

        if not name:
            continue

        if class_code in {"ACTI", "ACTIB", "ACTIM"}:
            active.append(name)

        elif class_code == "IACT":
            inactive.append(name)

    # Remove duplicates while preserving order
    active = list(dict.fromkeys(active))
    inactive = list(dict.fromkeys(inactive))

    return {
        "active_ingredients": "; ".join(active) if active else None,
        "inactive_ingredients": "; ".join(inactive) if inactive else None
    }
    
def extract_spl(xml_content):
    """Extract structured medicine information from an SPL XML document."""

    root = ET.fromstring(xml_content)

    product_code = root.find("spl:code", NAMESPACE)

    classification = {
        "code": product_code.get("code") if product_code is not None else None,
        "display_name": (
            product_code.get("displayName")
            if product_code is not None else None
        ),
        "is_human": None,
    }

    if classification["display_name"]:
        classification["is_human"] = (
            classification["display_name"].upper().startswith("HUMAN")
        )

    product_name_node = root.find(
        ".//spl:manufacturedProduct/spl:manufacturedProduct/spl:name",
        NAMESPACE
    )

    title = clean_text(product_name_node)

    if not title:
        title = clean_text(root.find("spl:title", NAMESPACE))

    sections = []

    for section in root.findall(".//spl:section", NAMESPACE):
        heading = clean_text(section.find("spl:title", NAMESPACE))
        section_code = section.find("spl:code", NAMESPACE)

        code = (
            section_code.get("code")
            if section_code is not None else None
        )

        content = clean_text(section)

        sections.append({
            "code": code,
            "heading": heading,
            "content": content,
        })

    extracted = {}

    for field, codes in SECTION_CODES.items():
        match = next((s for s in sections if s["code"] in codes), None)
        if match is None:
            keywords = HEADING_KEYWORDS.get(field, [])
            match = next((s for s in sections if s["heading"] and any(keyword in s["heading"].lower() for keyword in keywords)), None)
        extracted[field] = match["content"] if match else None
    
    ingredient_data = extract_ingredients(root)
    extracted.update(ingredient_data)

    # Extract structured product information
    product_node = root.find(
        ".//spl:manufacturedProduct/spl:manufacturedProduct",
        NAMESPACE
    )

    generic_name = None
    dosage_form = None
    strengths = []

    if product_node is not None:

        generic_name = clean_text(
            product_node.find(
                "spl:asEntityWithGeneric/spl:genericMedicine/spl:name",
                NAMESPACE
            )
        )

        form_node = product_node.find("spl:formCode", NAMESPACE)

        if form_node is not None:
            dosage_form = form_node.get("displayName")

        for ingredient in product_node.findall("spl:ingredient", NAMESPACE):

            if ingredient.get("classCode") not in {"ACTI", "ACTIB", "ACTIM"}:
                continue

            ingredient_name = clean_text(
                ingredient.find(
                    "spl:ingredientSubstance/spl:name",
                    NAMESPACE
                )
            )

            quantity = ingredient.find("spl:quantity", NAMESPACE)

            if quantity is None:
                continue

            numerator = quantity.find("spl:numerator", NAMESPACE)
            denominator = quantity.find("spl:denominator", NAMESPACE)

            if numerator is None:
                continue

            strength = f"{numerator.get('value')} {numerator.get('unit')}"

            if denominator is not None:
                denominator_value = denominator.get("value")
                denominator_unit = denominator.get("unit")

                if denominator_value != "1" or denominator_unit != "1":
                    strength += f" / {denominator_value} {denominator_unit}"

            if ingredient_name:
                strengths.append(f"{ingredient_name}: {strength}")

    extracted.update({
        "generic_name": generic_name,
        "dosage_form": dosage_form,
        "strengths": "; ".join(strengths) if strengths else None
    })
    
    return {
        "title": title,
        "classification": classification,
        "sections": sections,
        "extracted": extracted,
    }
