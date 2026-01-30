"""
Core data models for PDF text extraction and manipulation.

These models provide a neutral internal representation that all
PDF strategies (text-based, hybrid, scanned) can work with.
"""

from dataclasses import dataclass
from typing import Optional, Tuple, List
from enum import Enum


class PDFType(Enum):
    """Categories of PDFs based on content type."""
    TEXT_BASED = "text_based"      # Selectable text, embedded fonts
    HYBRID = "hybrid"               # Mix of text and images
    SCANNED = "scanned"             # Image-only, requires OCR


@dataclass
class FontStyle:
    """Represents font styling for text."""
    name: str                        # e.g., "Helvetica", "Arial"
    size: float                      # Font size in points
    color: Tuple[float, float, float] = (0, 0, 0)  # RGB (0-255) or normalized (0-1)
    bold: bool = False
    italic: bool = False
    underline: bool = False

    def __repr__(self):
        return f"FontStyle({self.name}, {self.size}pt, rgb{self.color})"


@dataclass
class TextBox:
    """
    Represents a single text element on a PDF page.
    
    This is the core unit of text in the system.
    (x0, y0) is top-left, (x1, y1) is bottom-right.
    Origin is top-left of page.
    """
    text: str                        # The actual text content
    x0: float                        # Left coordinate
    y0: float                        # Top coordinate
    x1: float                        # Right coordinate
    y1: float                        # Bottom coordinate
    font: FontStyle                  # Font styling
    page: int                        # Page number (0-indexed)
    confidence: float = 1.0          # 1.0 = perfect (extracted), <1.0 = OCR
    language: str = "en"             # For OCR'd text
    is_ocr: bool = False             # Whether this was OCR'd (vs extracted)

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0

    @property
    def center_x(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def center_y(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def bbox(self) -> Tuple[float, float, float, float]:
        """Return bounding box as (x0, y0, x1, y1)."""
        return (self.x0, self.y0, self.x1, self.y1)

    def distance_to(self, other: "TextBox") -> float:
        """Euclidean distance between centers."""
        import math
        return math.sqrt(
            (self.center_x - other.center_x) ** 2 +
            (self.center_y - other.center_y) ** 2
        )

    def __repr__(self):
        return f'TextBox("{self.text[:20]}", bbox=({self.x0:.1f}, {self.y0:.1f}, {self.x1:.1f}, {self.y1:.1f}), page={self.page})'


@dataclass
class PageLayout:
    """
    Represents all text elements on a single page.
    """
    page_num: int
    width: float                    # Page width in points
    height: float                   # Page height in points
    text_boxes: List[TextBox]       # All text elements on this page

    def get_text_near(self, x: float, y: float, radius: float = 50.0) -> List[TextBox]:
        """Find text boxes within a certain distance from a point."""
        results = []
        for box in self.text_boxes:
            if box.distance_to(TextBox("", x, y, x, y, FontStyle("", 0))) <= radius:
                results.append(box)
        return sorted(results, key=lambda b: b.distance_to(
            TextBox("", x, y, x, y, FontStyle("", 0))
        ))

    def get_text_below(self, reference_text: str, offset_y: float = 15.0) -> List[TextBox]:
        """Find text boxes positioned below a reference text."""
        ref_box = None
        for box in self.text_boxes:
            if reference_text.lower() in box.text.lower():
                ref_box = box
                break

        if not ref_box:
            return []

        results = []
        for box in self.text_boxes:
            if box.y0 > ref_box.y1 and box.y0 - ref_box.y1 <= offset_y:
                results.append(box)
        return sorted(results, key=lambda b: b.x0)


@dataclass
class PDFDocument:
    """
    Represents the entire extracted PDF structure.
    """
    filename: str
    pdf_type: PDFType
    num_pages: int
    pages: List[PageLayout]

    def get_all_text_boxes(self) -> List[TextBox]:
        """Flatten all text boxes across all pages."""
        boxes = []
        for page in self.pages:
            boxes.extend(page.text_boxes)
        return boxes

    def find_text(self, search_term: str, exact: bool = False) -> List[TextBox]:
        """Search for text across all pages."""
        results = []
        for box in self.get_all_text_boxes():
            if exact:
                if box.text == search_term:
                    results.append(box)
            else:
                if search_term.lower() in box.text.lower():
                    results.append(box)
        return results
