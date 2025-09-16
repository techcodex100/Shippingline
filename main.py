import io
import re
import pdfplumber
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse

app = FastAPI(title="Shippingline Doc Extractor")

# ---------------------------
# Regex patterns
# ---------------------------
FIELD_PATTERNS = {
    "shipper": r"Name of shipper:\s*([^\n]+)",
    "consignee": r"Name of consignee:\s*([^\n]+)",
    "bl_number_date": r"B/L Number\s*&\s*date:\s*([^\n]+)",
    "goods": r"Goods:\s*([^\n]+)",
    "invoice_number": r"(INV/[A-Z]+/\d{4}/\d+)",
    "invoice_date": r"(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})",
    "vessel_name": r"Vessel name:\s*([^\n]+)",
    "lc_opener": r"LC OPENER:\s*([^\n]+)",
    "beneficiary": r"BENEFICIARY:\s*([^\n]+)",
    "amount": r"AMOUNT:\s*([^\n]+)",
}

# ---------------------------
# Extract text from PDF (per page)
# ---------------------------
def extract_text_from_pdf(pdf_bytes: bytes):
    pages_text = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            pages_text.append(page_text)
    return pages_text

# ---------------------------
# Extract fields per page
# ---------------------------
def extract_form_data(file_bytes: bytes, filename: str):
    if not filename.lower().endswith(".pdf"):
        return {"error": "Only PDF files are supported"}

    pages_text = extract_text_from_pdf(file_bytes)
    results = {}

    for idx, page_text in enumerate(pages_text, start=1):
        normalized_text = re.sub(r"\s+", " ", page_text)
        page_data = {}
        for field, pattern in FIELD_PATTERNS.items():
            match = re.search(pattern, normalized_text, re.IGNORECASE)
            if match:
                page_data[field] = match.group(1).strip()
            else:
                page_data[field] = "Not Found"
        results[f"page_{idx}"] = page_data

    return results

# ---------------------------
# API endpoint
# ---------------------------
@app.post("/extract-form/")
async def extract_form(file: UploadFile = File(...)):
    file_bytes = await file.read()
    extracted_data = extract_form_data(file_bytes, file.filename)
    return JSONResponse(content=extracted_data)
