"""
Text extraction and mapping for text-based PDFs.

This is Phase 1: Build a complete map of all text with coordinates,
fonts, sizes, and colors—without modifying anything.

Uses pdfplumber for reliable text + metadata extraction.
"""

import pdfplumber
from pathlib import Path
from typing import List, Optional
import json

from core.models import (
    TextBox, FontStyle, PageLayout, PDFDocument, PDFType
)


class TextExtractor:
    """Extracts text with full metadata from text-based PDFs."""

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")

    def extract_all_pages(self) -> PDFDocument:
        """Extract text mapping from entire PDF."""
        pages = []
        
        with pdfplumber.open(self.pdf_path) as pdf:
            num_pages = len(pdf.pages)
            
            for page_num, page in enumerate(pdf.pages):
                page_layout = self._extract_page(page, page_num)
                pages.append(page_layout)

        doc = PDFDocument(
            filename=self.pdf_path.name,
            pdf_type=PDFType.TEXT_BASED,
            num_pages=num_pages,
            pages=pages
        )
        
        return doc

    def _extract_page(self, page, page_num: int) -> PageLayout:
        """Extract text boxes from a single page."""
        text_boxes = []

        # Get character-level data with coordinates
        chars = page.chars
        
        if not chars:
            # Fallback if chars not available
            return PageLayout(
                page_num=page_num,
                width=page.width,
                height=page.height,
                text_boxes=[]
            )

        # Group characters into text boxes (by proximity and style)
        boxes = self._group_chars_into_boxes(chars)
        
        for box_data in boxes:
            text_box = TextBox(
                text=box_data["text"],
                x0=box_data["x0"],
                y0=box_data["y0"],
                x1=box_data["x1"],
                y1=box_data["y1"],
                font=FontStyle(
                    name=box_data.get("font_name", "Unknown"),
                    size=box_data.get("size", 12.0),
                    color=self._parse_color(box_data.get("color")),
                    bold="bold" in box_data.get("font_name", "").lower(),
                    italic="italic" in box_data.get("font_name", "").lower(),
                ),
                page=page_num,
                confidence=1.0,
                is_ocr=False,
            )
            text_boxes.append(text_box)

        return PageLayout(
            page_num=page_num,
            width=page.width,
            height=page.height,
            text_boxes=text_boxes
        )

    @staticmethod
    def _group_chars_into_boxes(chars: List) -> List[dict]:
        """
        Group individual characters into logical text boxes.
        
        Characters with similar y-coordinates and fonts are grouped together.
        """
        if not chars:
            return []

        # Sort by y-position, then x-position
        sorted_chars = sorted(chars, key=lambda c: (c["top"], c["x0"]))

        boxes = []
        current_box = None
        y_threshold = 3.0  # Characters within 3 points vertically = same line

        for char in sorted_chars:
            if current_box is None:
                # Start new box
                current_box = {
                    "text": char["text"],
                    "x0": char["x0"],
                    "y0": char["top"],
                    "x1": char["x1"],
                    "y1": char["bottom"],
                    "font_name": char.get("fontname", "Unknown"),
                    "size": char.get("size", 12.0),
                    "color": char.get("color"),
                }
            else:
                # Check if character belongs to current box
                y_diff = abs(char["top"] - current_box["y0"])
                font_match = char.get("fontname") == current_box["font_name"]
                size_match = abs(char.get("size", 12.0) - current_box["size"]) < 0.5

                if y_diff < y_threshold and font_match and size_match:
                    # Extend current box
                    current_box["text"] += char["text"]
                    current_box["x1"] = max(current_box["x1"], char["x1"])
                    current_box["y1"] = max(current_box["y1"], char["bottom"])
                else:
                    # Save current box and start new one
                    if current_box["text"].strip():  # Skip empty boxes
                        boxes.append(current_box)
                    
                    current_box = {
                        "text": char["text"],
                        "x0": char["x0"],
                        "y0": char["top"],
                        "x1": char["x1"],
                        "y1": char["bottom"],
                        "font_name": char.get("fontname", "Unknown"),
                        "size": char.get("size", 12.0),
                        "color": char.get("color"),
                    }

        # Don't forget the last box
        if current_box and current_box["text"].strip():
            boxes.append(current_box)

        return boxes

    @staticmethod
    def _parse_color(color_value) -> tuple:
        """Convert color value to RGB tuple."""
        if color_value is None:
            return (0, 0, 0)
        if isinstance(color_value, (tuple, list)):
            if len(color_value) >= 3:
                return tuple(color_value[:3])
            elif len(color_value) == 1:
                # Grayscale to RGB
                val = int(color_value[0] * 255)
                return (val, val, val)
        return (0, 0, 0)

    def save_mapping_json(self, output_path: str = None) -> str:
        """
        Export text mapping to JSON for inspection/debugging.
        
        Args:
            output_path: Where to save. If None, uses PDF name with .json extension.
        
        Returns:
            Path to saved JSON file.
        """
        doc = self.extract_all_pages()
        
        if output_path is None:
            output_path = self.pdf_path.with_suffix(".mapping.json")

        data = {
            "filename": doc.filename,
            "pdf_type": doc.pdf_type.value,
            "num_pages": doc.num_pages,
            "pages": []
        }

        for page in doc.pages:
            page_data = {
                "page": page.page_num,
                "width": page.width,
                "height": page.height,
                "text_boxes": []
            }
            
            for box in page.text_boxes:
                page_data["text_boxes"].append({
                    "text": box.text,
                    "bbox": {
                        "x0": box.x0,
                        "y0": box.y0,
                        "x1": box.x1,
                        "y1": box.y1,
                    },
                    "font": {
                        "name": box.font.name,
                        "size": box.font.size,
                        "color": box.font.color,
                        "bold": box.font.bold,
                        "italic": box.font.italic,
                    },
                    "confidence": box.confidence,
                })
            
            data["pages"].append(page_data)

        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)

        return str(output_path)


def quick_extract(pdf_path: str) -> PDFDocument:
    """Quick one-liner to extract text mapping."""
    extractor = TextExtractor(pdf_path)
    return extractor.extract_all_pages()
