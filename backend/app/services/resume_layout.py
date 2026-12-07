"""Layout-aware PDF text, formatting, and hyperlink extraction using PyMuPDF."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median

import pymupdf

from app.core.exceptions import BadRequestError

LIGATURE_MAP = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\ufb05": "st",
    "\ufb06": "st",
}

UNICODE_CHAR_MAP = {
    **LIGATURE_MAP,
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u00a0": " ",
    "\u2002": " ",
    "\u2003": " ",
    "\u2009": " ",
    "\u200a": " ",
    "\u200b": "",
    "\u200c": "",
    "\u200d": "",
    "\ufeff": "",
    "\u00ad": "",
}

_TRANSLATION_TABLE = str.maketrans(UNICODE_CHAR_MAP)
_PUA_RE = re.compile(r"[\ue000-\uf8ff]")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_BULLET_PREFIX_RE = re.compile(
    r"^\s*(?:[•●○◦▪▫‣⁃∙■□◆◇➢➣➤➔→⇒✓✔★*]|[-](?=\s+\S))\s*(.+)$"
)
_RIGHT_DATE_ONLY_RE = re.compile(
    r"^(?:"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s*'?\d{2,4}"
    r"|\d{1,2}/\d{2,4}"
    r"|(?:19|20)\d{2}"
    r")(?:\s*[-to]+\s*(?:"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s*'?\d{2,4}"
    r"|\d{1,2}/\d{2,4}"
    r"|(?:19|20)\d{2}"
    r"|Present|Current|Now|Ongoing|Till\s+Date"
    r"))?$",
    re.IGNORECASE,
)
_HYPHEN_PREFIX_KEEP = {
    "full",
    "real",
    "end",
    "open",
    "self",
    "cross",
    "multi",
    "high",
    "low",
    "mid",
    "non",
    "pre",
    "post",
    "sub",
    "co",
    "re",
    "e",
    "front",
    "back",
    "client",
    "server",
    "cloud",
    "micro",
    "well",
}


@dataclass(slots=True)
class DocumentLine:
    """Single reconstructed logical line from a PDF page with visual metadata."""

    text: str
    raw_text: str
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    font_size: float
    is_bold: bool
    is_italic: bool
    is_bullet: bool
    column: str = "full"
    links: list[str] = field(default_factory=list)


@dataclass(slots=True)
class PdfLinkAnnotation:
    """A supported PDF link annotation with its source-page coordinates."""

    link_type: str
    uri: str
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    label: str = ""


@dataclass(slots=True)
class ExtractedPdfDocument:
    """Complete structured layout representation of a PDF resume."""

    lines: list[DocumentLine]
    links: list[str]
    link_annotations: list[PdfLinkAnnotation]
    text: str
    page_count: int
    is_two_column: bool
    body_font_size: float
    has_images: bool


def normalize_unicode_text(text: str) -> str:
    """Normalize ligatures, dashes, quotes, icon glyphs, and irregular whitespace."""
    if not text:
        return ""
    cleaned = unicodedata.normalize("NFKC", text).translate(_TRANSLATION_TABLE)
    cleaned = _PUA_RE.sub(" ", cleaned)
    cleaned = "".join(ch if (ch >= " " or ch in "\n\t") else " " for ch in cleaned)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned).strip()
    return cleaned


def clean_line_text(raw_text: str) -> tuple[str, bool]:
    """Strip bullet markers while reporting whether the line starts with a bullet."""
    normalized = normalize_unicode_text(raw_text)
    if not normalized:
        return "", False

    match = _BULLET_PREFIX_RE.match(normalized)
    if match:
        body = normalize_unicode_text(match.group(1))
        # Treat leading dash followed by year range (e.g., "- 2022") cautiously
        if normalized.lstrip().startswith("-") and re.match(r"^\d{4}\b", body):
            return normalized, False
        return body, bool(body)

    return normalized, False


def join_wrapped_lines(fragments: list[str]) -> str:
    """Join wrapped text fragments cleanly, repairing end-of-line hyphenation."""
    merged = ""
    for frag in fragments:
        part = normalize_unicode_text(frag)
        if not part:
            continue
        if not merged:
            merged = part
            continue
        if merged.endswith("-") and len(merged) >= 3 and merged[-2].isalpha() and part[0].islower():
            tail_word = merged[:-1].rsplit(None, 1)[-1].lower()
            if tail_word in _HYPHEN_PREFIX_KEEP:
                merged = f"{merged}{part}"
            else:
                merged = f"{merged[:-1]}{part}"
        else:
            merged = f"{merged} {part}"
    return _MULTI_SPACE_RE.sub(" ", merged).strip()


def _dedupe_urls(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for raw in urls:
        url = raw.strip()
        if not url:
            continue
        if url.lower().startswith("mailto:"):
            continue
        key = url.rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            result.append(url)
    return result


def _normalize_uri(uri: str | None) -> str | None:
    if not uri:
        return None
    cleaned = uri.strip()
    if not cleaned:
        return None
    lower = cleaned.lower()
    if lower.startswith(("http://", "https://", "mailto:")):
        return cleaned
    if lower.startswith("www."):
        return f"https://{cleaned}"
    return None


def _is_bold_span(span: dict) -> bool:
    flags = int(span.get("flags", 0))
    if flags & 16:
        return True
    font_name = str(span.get("font") or "").lower()
    return any(tok in font_name for tok in ("bold", "heavy", "black", "demi", "semibold"))


def _is_italic_span(span: dict) -> bool:
    flags = int(span.get("flags", 0))
    if flags & 2:
        return True
    font_name = str(span.get("font") or "").lower()
    return any(tok in font_name for tok in ("italic", "oblique", "slant"))


def _extract_page_raw_lines(
    page: pymupdf.Page, page_number: int
) -> tuple[list[DocumentLine], list[str], list[PdfLinkAnnotation]]:
    """Extract raw line fragments from PyMuPDF block/line/span dicts + link annotations."""
    page_links: list[tuple[pymupdf.Rect, str]] = []
    all_page_uris: list[str] = []
    annotations: list[PdfLinkAnnotation] = []

    for link in page.get_links():
        link_kind = int(link.get("kind", 0))
        if link_kind not in {int(getattr(pymupdf, "LINK_URI", 2)), 2}:
            continue
        uri = _normalize_uri(link.get("uri"))
        if not uri:
            continue
        all_page_uris.append(uri)
        rect_obj = link.get("from")
        if rect_obj is not None:
            rect = pymupdf.Rect(rect_obj)
            # Slight tolerance so slightly offset underline/link rects still associate cleanly
            rect = pymupdf.Rect(rect.x0 - 2.5, rect.y0 - 2.5, rect.x1 + 2.5, rect.y1 + 2.5)
            page_links.append((rect, uri))
            annotations.append(
                PdfLinkAnnotation(
                    link_type="mailto" if uri.lower().startswith("mailto:") else "uri",
                    uri=uri,
                    page=page_number,
                    x0=float(rect_obj.x0),
                    y0=float(rect_obj.y0),
                    x1=float(rect_obj.x1),
                    y1=float(rect_obj.y1),
                )
            )

    page_dict = page.get_text("dict")
    raw_lines: list[DocumentLine] = []

    for block in page_dict.get("blocks", []):
        if block.get("type", 0) != 0:
            continue
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            if not spans:
                continue

            parts: list[str] = []
            total_chars = 0
            weighted_size = 0.0
            bold_chars = 0
            italic_chars = 0

            for span in spans:
                text = normalize_unicode_text(span.get("text", ""))
                if not text:
                    continue
                parts.append(text)
                char_count = len(text.replace(" ", ""))
                if char_count <= 0:
                    continue
                total_chars += char_count
                weighted_size += float(span.get("size", 10.0)) * char_count
                if _is_bold_span(span):
                    bold_chars += char_count
                if _is_italic_span(span):
                    italic_chars += char_count

            raw_text = _MULTI_SPACE_RE.sub(" ", " ".join(parts)).strip()
            if not raw_text:
                continue

            bbox = line.get("bbox") or block.get("bbox") or (0.0, 0.0, 0.0, 0.0)
            line_rect = pymupdf.Rect(bbox)
            for annotation in annotations:
                annotation_rect = pymupdf.Rect(
                    annotation.x0, annotation.y0, annotation.x1, annotation.y1
                )
                if not line_rect.intersects(annotation_rect):
                    continue
                visible_parts: list[str] = []
                for span in spans:
                    span_rect = pymupdf.Rect(span.get("bbox") or (0, 0, 0, 0))
                    if span_rect.intersects(annotation_rect):
                        visible_parts.append(normalize_unicode_text(span.get("text", "")))
                annotation.label = _MULTI_SPACE_RE.sub(
                    " ", f"{annotation.label} {' '.join(visible_parts)}"
                ).strip()
            matched_links: list[str] = []
            for link_rect, uri in page_links:
                if line_rect.intersects(link_rect):
                    if uri.lower().startswith("mailto:"):
                        # Keep mailto URLs from polluting web URL lists; email text is already extracted
                        continue
                    matched_links.append(uri)

            cleaned_text, is_bullet = clean_line_text(raw_text)
            if not cleaned_text:
                continue

            avg_size = (weighted_size / total_chars) if total_chars > 0 else 10.0
            is_bold = total_chars > 0 and (bold_chars / total_chars) >= 0.55
            is_italic = total_chars > 0 and (italic_chars / total_chars) >= 0.55

            raw_lines.append(
                DocumentLine(
                    text=cleaned_text,
                    raw_text=raw_text,
                    page=page_number,
                    x0=float(bbox[0]),
                    y0=float(bbox[1]),
                    x1=float(bbox[2]),
                    y1=float(bbox[3]),
                    font_size=round(avg_size, 2),
                    is_bold=is_bold,
                    is_italic=is_italic,
                    is_bullet=is_bullet,
                    column="full",
                    links=_dedupe_urls(matched_links),
                )
            )

    return raw_lines, _dedupe_urls(all_page_uris), annotations


def _merge_baseline_fragments(lines: list[DocumentLine], column: str) -> list[DocumentLine]:
    """Merge horizontal line fragments sharing the same visual baseline."""
    if not lines:
        return []

    sorted_lines = sorted(lines, key=lambda ln: (ln.y0, ln.x0))
    rows: list[list[DocumentLine]] = []

    for ln in sorted_lines:
        ln_center = (ln.y0 + ln.y1) / 2.0
        ln_height = max(6.0, ln.y1 - ln.y0)
        if rows:
            prev_row = rows[-1]
            prev_center = sum((p.y0 + p.y1) / 2.0 for p in prev_row) / len(prev_row)
            prev_height = max(6.0, max(p.y1 - p.y0 for p in prev_row))
            tolerance = max(3.5, 0.42 * min(ln_height, prev_height))
            if abs(ln_center - prev_center) <= tolerance:
                prev_row.append(ln)
                continue
        rows.append([ln])

    merged_lines: list[DocumentLine] = []
    for row in rows:
        row.sort(key=lambda ln: ln.x0)
        if len(row) == 1:
            single = row[0]
            single.column = column
            merged_lines.append(single)
            continue

        combined_text = row[0].text
        combined_raw = row[0].raw_text
        combined_links = list(row[0].links)
        is_bullet = row[0].is_bullet
        is_bold = row[0].is_bold
        is_italic = row[0].is_italic

        for prev_seg, seg in zip(row, row[1:]):
            gap = seg.x0 - prev_seg.x1
            sep = " "
            if gap >= max(22.0, seg.font_size * 2.0):
                if not combined_text.endswith(("|", "·", "•")) and not seg.text.startswith(
                    ("|", "·")
                ):
                    sep = " | "
            combined_text = f"{combined_text}{sep}{seg.text}".strip()
            combined_raw = f"{combined_raw}{sep}{seg.raw_text}".strip()
            combined_links.extend(seg.links)

        merged_lines.append(
            DocumentLine(
                text=_MULTI_SPACE_RE.sub(" ", combined_text).strip(),
                raw_text=_MULTI_SPACE_RE.sub(" ", combined_raw).strip(),
                page=row[0].page,
                x0=min(r.x0 for r in row),
                y0=min(r.y0 for r in row),
                x1=max(r.x1 for r in row),
                y1=max(r.y1 for r in row),
                font_size=max(r.font_size for r in row),
                is_bold=is_bold,
                is_italic=is_italic,
                is_bullet=is_bullet,
                column=column,
                links=_dedupe_urls(combined_links),
            )
        )

    return merged_lines


def _detect_two_column_split(
    raw_lines: list[DocumentLine], page_width: float, page_height: float
) -> tuple[float, float] | None:
    """Detect genuine two-column body layout, returning (split_x, body_top_y) if present."""
    if len(raw_lines) < 10 or page_width <= 0:
        return None

    # Ignore tiny top margins or bottom page footers when analyzing column geometry
    candidates_x = [
        page_width * ratio
        for ratio in (0.30, 0.34, 0.38, 0.42, 0.46, 0.50, 0.54, 0.58, 0.62, 0.66)
    ]

    best_score: tuple[float, float, float] | None = None  # (score, split_x, body_top_y)
    tol = 6.0

    for split_x in candidates_x:
        # Lines near the top (above 34% page height) that cross split_x belong to full-width header banner
        top_crossing = [
            ln
            for ln in raw_lines
            if ln.y0 < page_height * 0.34 and ln.x0 < split_x - tol and ln.x1 > split_x + tol
        ]
        body_top_y = max((ln.y1 for ln in top_crossing), default=0.0) + 1.0

        body_lines = [
            ln
            for ln in raw_lines
            if ln.y0 >= body_top_y and ln.y1 <= page_height * 0.96
        ]
        if len(body_lines) < 8:
            continue

        left = [ln for ln in body_lines if ln.x1 <= split_x + tol]
        right = [ln for ln in body_lines if ln.x0 >= split_x - tol]
        crossing = [ln for ln in body_lines if ln not in left and ln not in right]

        if len(left) < 4 or len(right) < 4:
            continue
        if len(crossing) > max(1, int(0.10 * len(body_lines))):
            continue

        # Reject single-column resumes whose only right-column items are aligned dates/locations
        right_non_date_lines = [
            ln for ln in right if not _RIGHT_DATE_ONLY_RE.match(ln.text.strip())
        ]
        left_non_date_lines = [
            ln for ln in left if not _RIGHT_DATE_ONLY_RE.match(ln.text.strip())
        ]
        if len(right_non_date_lines) < 4 or len(left_non_date_lines) < 4:
            continue

        left_min_y, left_max_y = min(l.y0 for l in left), max(l.y1 for l in left)
        right_min_y, right_max_y = min(r.y0 for r in right), max(r.y1 for r in right)
        overlap_y = max(0.0, min(left_max_y, right_max_y) - max(left_min_y, right_min_y))
        min_span_y = max(1.0, min(left_max_y - left_min_y, right_max_y - right_min_y))
        overlap_ratio = overlap_y / min_span_y

        if overlap_ratio < 0.35:
            continue

        score = overlap_ratio * 100.0 - len(crossing) * 20.0 + min(len(left), len(right))
        if best_score is None or score > best_score[0]:
            best_score = (score, split_x, body_top_y)

    if best_score is None:
        return None
    return best_score[1], best_score[2]


def _order_page_lines(
    raw_lines: list[DocumentLine], page_width: float, page_height: float
) -> tuple[list[DocumentLine], bool]:
    """Reconstruct natural reading order for single- or two-column resume pages."""
    if not raw_lines:
        return [], False

    split = _detect_two_column_split(raw_lines, page_width, page_height)
    if split is None:
        return _merge_baseline_fragments(raw_lines, column="full"), False

    split_x, body_top_y = split
    tol = 6.0

    header_lines = [ln for ln in raw_lines if ln.y0 < body_top_y]
    body_lines = [ln for ln in raw_lines if ln.y0 >= body_top_y]

    left_lines = [ln for ln in body_lines if ln.x1 <= split_x + tol]
    right_lines = [ln for ln in body_lines if ln.x0 >= split_x - tol]
    footer_lines = [
        ln
        for ln in body_lines
        if ln not in left_lines and ln not in right_lines
    ]

    ordered: list[DocumentLine] = []
    ordered.extend(_merge_baseline_fragments(header_lines, column="full"))
    ordered.extend(_merge_baseline_fragments(left_lines, column="left"))
    ordered.extend(_merge_baseline_fragments(right_lines, column="right"))
    ordered.extend(_merge_baseline_fragments(footer_lines, column="full"))
    return ordered, True


def extract_document_from_pdf(pdf_path: Path) -> ExtractedPdfDocument:
    """Extract ordered, layout-aware DocumentLines and hyperlink metadata from a PDF."""
    try:
        doc = pymupdf.open(str(pdf_path))
    except Exception as exc:
        raise BadRequestError("Stored PDF could not be opened for extraction.") from exc

    try:
        if doc.needs_pass or doc.is_encrypted:
            raise BadRequestError(
                "Password-protected PDFs are not supported. Please upload an unlocked PDF."
            )

        page_count = doc.page_count
        if page_count <= 0:
            raise BadRequestError("Uploaded PDF contains no pages.")

        all_lines: list[DocumentLine] = []
        all_links: list[str] = []
        all_link_annotations: list[PdfLinkAnnotation] = []
        any_two_column = False
        has_images = False

        for page_index, page in enumerate(doc, start=1):
            if page.get_images(full=True):
                has_images = True
            raw_lines, page_links, page_annotations = _extract_page_raw_lines(page, page_index)
            all_links.extend(page_links)
            all_link_annotations.extend(page_annotations)
            ordered_page_lines, page_is_two_col = _order_page_lines(
                raw_lines,
                page_width=float(page.rect.width or 612.0),
                page_height=float(page.rect.height or 792.0),
            )
            if page_is_two_col:
                any_two_column = True
            all_lines.extend(ordered_page_lines)

        total_chars = sum(len(ln.text.replace(" ", "")) for ln in all_lines)
        if total_chars < 15:
            if has_images:
                raise BadRequestError(
                    "This PDF appears to be a scanned or image-only document without selectable text. "
                    "Please upload a text-based PDF resume or fill in your profile manually."
                )
            raise BadRequestError(
                "No readable text was found in the PDF. Ensure it is a text-based PDF rather than a scanned image."
            )

        font_sizes = [ln.font_size for ln in all_lines if len(ln.text) >= 12]
        body_font_size = float(median(font_sizes)) if font_sizes else 10.0

        reconstructed_text = "\n".join(ln.text for ln in all_lines).strip()

        return ExtractedPdfDocument(
            lines=all_lines,
            links=_dedupe_urls(all_links),
            link_annotations=all_link_annotations,
            text=reconstructed_text,
            page_count=page_count,
            is_two_column=any_two_column,
            body_font_size=round(body_font_size, 2),
            has_images=has_images,
        )
    finally:
        doc.close()


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Return reconstructed reading-order plain text from a stored PDF."""
    return extract_document_from_pdf(pdf_path).text


def document_from_plain_text(text: str) -> ExtractedPdfDocument:
    """Build a synthetic ExtractedPdfDocument from plain text (useful for fallback/tests)."""
    lines: list[DocumentLine] = []
    for idx, raw in enumerate(text.splitlines()):
        cleaned, is_bullet = clean_line_text(raw)
        if not cleaned:
            continue
        lines.append(
            DocumentLine(
                text=cleaned,
                raw_text=raw.strip(),
                page=1,
                x0=50.0,
                y0=float(50 + idx * 14),
                x1=500.0,
                y1=float(62 + idx * 14),
                font_size=10.0,
                is_bold=False,
                is_italic=False,
                is_bullet=is_bullet,
                column="full",
                links=[],
            )
        )
    return ExtractedPdfDocument(
        lines=lines,
        links=[],
        link_annotations=[],
        text="\n".join(ln.text for ln in lines),
        page_count=1,
        is_two_column=False,
        body_font_size=10.0,
        has_images=False,
    )
