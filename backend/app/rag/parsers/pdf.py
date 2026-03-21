import pymupdf


def parse_pdf(file_bytes: bytes) -> str:
    doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    return "\n".join(page.get_text() for page in doc)
