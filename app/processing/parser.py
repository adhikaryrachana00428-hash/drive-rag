import io

import pdfplumber
import pypdfium2
import pytesseract
from docx import Document
from docx.table import Table


def _rows_to_text(rows):
    header, *body = [[" ".join((cell or "").split()) for cell in row] for row in rows]
    return "\n".join("; ".join(f"{h}: {v}" for h, v in zip(header, row)) for row in body)


def _ocr(data, page_number):
    image = pypdfium2.PdfDocument(data)[page_number].render(scale=3).to_pil()
    return pytesseract.image_to_string(image)


def _inside(obj, boxes):
    return any(x0 <= obj["x0"] <= x1 and top <= obj["top"] <= bottom for x0, top, x1, bottom in boxes)


def parse_pdf(data):
    pages = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for number, page in enumerate(pdf.pages):
            tables = page.find_tables()
            boxes = [t.bbox for t in tables]
            text = page.filter(lambda o: o["object_type"] != "char" or not _inside(o, boxes)).extract_text() or ""
            parts = [text] + [_rows_to_text(t.extract()) for t in tables]
            content = "\n".join(p for p in parts if p.strip())
            pages.append(content or _ocr(data, number))
    return "\n\n".join(pages)


def parse_docx(data):
    blocks = []
    for block in Document(io.BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            blocks.append(_rows_to_text([[c.text for c in row.cells] for row in block.rows]))
        else:
            blocks.append(block.text)
    return "\n".join(blocks)


def parse_txt(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


PARSERS = {".pdf": parse_pdf, ".docx": parse_docx, ".txt": parse_txt}
