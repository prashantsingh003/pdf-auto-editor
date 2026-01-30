"""
PDF text replacement engine using PyMuPDF (fitz).

Phase 3: Actually perform the replacements.

Strategy:
  1. For each target TextBox:
  2. Redact the area (draw white rectangle over it)
  3. Insert new text at same position with same font/size/color
  4. Save modified PDF
"""

import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Tuple, Optional

from core.models import TextBox, PDFDocument
from core.replacer import RuleSet


class PDFEditor:
    """
    Edit PDFs by redacting and reinserting text.
    
    This is the actual PDF modifier (write phase).
    """

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")
        
        self.doc = fitz.open(self.pdf_path)

    def replace_text(
        self,
        targets: List[Tuple[TextBox, str]],
        output_path: str,
        background_color: Tuple[float, float, float] = (1, 1, 1),  # White
    ):
        """
        Replace text in targets and save to output.

        Args:
            targets: List of (TextBox, replacement_text) tuples
            output_path: Where to save modified PDF
            background_color: RGB color for redaction background (normalized 0-1)
        """
        # Group targets by page for efficiency
        targets_by_page = {}
        for text_box, replacement in targets:
            page_num = text_box.page
            if page_num not in targets_by_page:
                targets_by_page[page_num] = []
            targets_by_page[page_num].append((text_box, replacement))

        # Process each page
        for page_num, page_targets in targets_by_page.items():
            page = self.doc[page_num]
            
            for text_box, replacement in page_targets:
                self._replace_text_on_page(
                    page, text_box, replacement, background_color
                )

        # Save
        self.doc.save(output_path)
        self.doc.close()

    def _replace_text_on_page(
        self,
        page: fitz.Page,
        text_box: TextBox,
        replacement: str,
        background_color: Tuple[float, float, float],
    ):
        """Replace a single text box on a page."""
        
        # Step 1: Redact the area (draw white rectangle)
        rect = fitz.Rect(text_box.x0, text_box.y0, text_box.x1, text_box.y1)
        
        # Draw filled rectangle (to cover old text)
        page.draw_rect(
            rect,
            color=None,
            fill=background_color,
            width=0,
        )

        # Step 2: Insert new text
        # Try to match original styling
        font_size = text_box.font.size
        
        # Map font name to PyMuPDF font
        font_name = self._map_font_name(text_box.font.name)
        
        # Normalize color from 0-255 to 0-1 if needed
        color = self._normalize_color(text_box.font.color)
        
        # Insert text at same position
        # Position: baseline at bottom of box
        insertion_point = fitz.Point(text_box.x0, text_box.y1)
        
        page.insert_text(
            insertion_point,
            replacement,
            fontsize=font_size,
            fontname=font_name,
            color=color,
        )

    @staticmethod
    def _map_font_name(font_name: str) -> str:
        """Map PDF font names to PyMuPDF standard fonts."""
        # Standard PDF fonts in PyMuPDF
        standard_fonts = {
            "times": "times-roman",
            "times-roman": "times-roman",
            "times-bold": "times-bold",
            "times-italic": "times-italic",
            "times-bolditalic": "times-bolditalic",
            "helvetica": "helvetica",
            "helvetica-bold": "helvetica-bold",
            "helvetica-oblique": "helvetica-oblique",
            "helvetica-boldoblique": "helvetica-boldoblique",
            "courier": "courier",
            "courier-bold": "courier-bold",
            "courier-oblique": "courier-oblique",
            "courier-boldoblique": "courier-boldoblique",
            "symbol": "symbol",
            "zapfdingbats": "zapf-dingbats",
        }

        font_lower = font_name.lower() if font_name else ""
        
        # Direct match
        if font_lower in standard_fonts:
            return standard_fonts[font_lower]

        # Partial match
        for key, val in standard_fonts.items():
            if key in font_lower:
                return val

        # Default to Helvetica
        return "helvetica"

    @staticmethod
    def _normalize_color(color: Tuple) -> Tuple[float, float, float]:
        """Ensure color is normalized to 0-1 range."""
        if not color or len(color) < 3:
            return (0, 0, 0)

        # Check if already normalized (all values <= 1)
        if all(c <= 1.0 for c in color[:3]):
            return tuple(color[:3])

        # Normalize from 0-255
        return tuple(c / 255.0 for c in color[:3])

    def close(self):
        """Close the PDF document."""
        if self.doc:
            self.doc.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class TextReplacer:
    """
    High-level API combining extraction, rule matching, and replacement.
    """

    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path

    def replace_by_rules(
        self,
        ruleset: RuleSet,
        doc: PDFDocument,
        output_path: str,
    ) -> dict:
        """
        Apply a ruleset to a PDF and save result.

        Args:
            ruleset: RuleSet with replacement rules
            doc: Extracted PDFDocument
            output_path: Where to save modified PDF

        Returns:
            Summary dict with statistics
        """
        # Find all targets
        targets = ruleset.find_all_targets(doc)

        # Prepare list of (TextBox, replacement) tuples
        replacements = [(text_box, replacement) for text_box, _, replacement in targets]

        # Perform replacements
        editor = PDFEditor(self.pdf_path)
        editor.replace_text(replacements, output_path)

        return {
            "num_replacements": len(replacements),
            "pages_affected": len(set(tb.page for tb, _ in replacements)),
            "output_file": output_path,
        }
