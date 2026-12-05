import pymupdf
import re


def extract_text_from_pdf(pdf_file):

    # Open PDF directly from uploaded bytes
    document = pymupdf.open(
        stream=pdf_file,
        filetype="pdf"
    )

    extracted_text = ""

    for page in document:
        extracted_text += page.get_text()

    document.close()

    return extracted_text




def extract_customer_details(text):

    customer_details = {
        "name": "",
        "age": None,
        "gender": "",
        "phone_number": "",
        "city": "",
        "state": "",
        "number_of_children": None,
        "insurance_wanted": ""
    }

    patterns = {
        "name": r"Name:\s*(.+)",
        "age": r"Age:\s*(\d+)",
        "gender": r"Gender:\s*(Male|Female|Other)",
        "phone_number": r"Phone:\s*([6-9]\d{9})",
        "city": r"City:\s*(.+)",
        "state": r"State:\s*(.+)",
        "number_of_children": r"Number of Children:\s*(\d+)",
        "insurance_wanted": r"(?:Insurance Type|Insurance Wanted|Type of Insurance):\s*(Health|Life|Automobile|Home|Business|Others)"
    }

    for field, pattern in patterns.items():

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            value = match.group(1).strip()

            if field in ["age", "number_of_children"]:
                value = int(value)

            elif field == "gender":
                value = value.title()

            elif field == "insurance_wanted":
                value = value.title()

            customer_details[field] = value

    # Validate age
    if customer_details["age"] is not None:
        if not 1 <= customer_details["age"] <= 100:
            customer_details["age"] = None

    # Validate number of children
    if customer_details["number_of_children"] is not None:
        if not 0 <= customer_details["number_of_children"] <= 20:
            customer_details["number_of_children"] = None

    return customer_details


# Testing section

if __name__ == "__main__":

    pdf_path = "sample_pdfs/CUSTOMER DETAILS.pdf"

    with open(pdf_path, "rb") as file:
        pdf_bytes = file.read()

    text = extract_text_from_pdf(pdf_bytes)

    print("EXTRACTED PDF TEXT:")
    print(text)

    customer_details = extract_customer_details(text)

    print("\nSTRUCTURED CUSTOMER DETAILS:")
    print(customer_details)
