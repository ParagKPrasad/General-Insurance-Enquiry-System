
import pymupdf
import re
import pytesseract

from PIL import Image
from io import BytesIO


# Tesseract installation path
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


# ==========================================
# 1. EXTRACT TEXT FROM PDF USING OCR FALLBACK
# ==========================================

def extract_text_from_pdf(pdf_file):

    document = pymupdf.open(
        stream=pdf_file,
        filetype="pdf"
    )

    extracted_pages = []

    for page in document:

        # First try normal text extraction
        page_text = page.get_text().strip()

        # If no text is found, use OCR
        if not page_text:

            print("Scanned page detected. Applying OCR...")

            # Convert PDF page into an image at 300 DPI
            pix = page.get_pixmap(dpi=300)

            image_bytes = pix.tobytes("png")

            image = Image.open(
                BytesIO(image_bytes)
            )

            # Extract text using Tesseract
            page_text = pytesseract.image_to_string(
                image,
                lang="eng"
            )

        extracted_pages.append(page_text)

    document.close()

    return "\n".join(extracted_pages)


# ==========================================
# 2. EXTRACT CUSTOMER DETAILS
# ==========================================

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
        "insurance_wanted": (
            r"(?:Insurance Type|Insurance Wanted|Type of Insurance):\s*"
            r"(Health|Life|Automobile|Home|Business|Others)"
        )
    }

    for field, pattern in patterns.items():

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            value = match.group(1).strip()

            if field in ["age", "number_of_children"]:
                value = int(value)

            elif field in ["gender", "insurance_wanted"]:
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


# ==========================================
# 3. TESTING SECTION
# ==========================================

if __name__ == "__main__":
    pdf_path = "sample_pdfs/CUSTOMER SCANNED.pdf"

    with open(pdf_path, "rb") as file:
        pdf_bytes = file.read()

    text = extract_text_from_pdf(pdf_bytes)

    print("\nEXTRACTED PDF TEXT:")
    print(text)

    customer_details = extract_customer_details(text)

    print("\nSTRUCTURED CUSTOMER DETAILS:")
    print(customer_details)
