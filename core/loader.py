"""
PDF type detection and initial analysis.

Determines whether a PDF is text-based, hybrid, or scanned,
so we can apply the right strategy.
"""

import pdfplumber
from pathlib import Path
from typing import Tuple
from core.models import PDFType


class PDFLoader:
    """Detects PDF type and loads basic metadata."""

    @staticmethod
    def detect_type(pdf_path: str) -> Tuple[PDFType, dict]:
        """
        Analyze PDF and determine its type.

        Returns:
            (PDFType, metadata dict with diagnostic info)
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        with pdfplumber.open(pdf_path) as pdf:
            num_pages = len(pdf.pages)
            
            # Sample first 3 pages to determine type
            sample_size = min(3, num_pages)
            text_pages = 0
            image_pages = 0
            total_text_chars = 0

            for i in range(sample_size):
                page = pdf.pages[i]
                
                # Extract text
                text = page.extract_text() or ""
                total_text_chars += len(text)
                
                # Check for images
                images = page.images
                
                if len(text.strip()) > 10:
                    text_pages += 1
                if len(images) > 0:
                    image_pages += 1

            # Heuristic-based classification
            text_ratio = total_text_chars / (sample_size * 1000) if sample_size > 0 else 0
            has_images = image_pages > 0
            is_mostly_text = text_pages >= sample_size * 0.5

            metadata = {
                "num_pages": num_pages,
                "sample_pages": sample_size,
                "text_pages_in_sample": text_pages,
                "image_pages_in_sample": image_pages,
                "avg_text_chars_per_page": total_text_chars / sample_size if sample_size > 0 else 0,
                "text_ratio": text_ratio,
                "has_images": has_images,
            }

            # Classification logic
            if text_ratio > 0.5 and is_mostly_text:
                if has_images and image_pages < sample_size * 0.5:
                    # Text-heavy with some images
                    pdf_type = PDFType.HYBRID
                else:
                    # Mostly text, minimal images
                    pdf_type = PDFType.TEXT_BASED
            elif has_images and text_ratio < 0.1:
                # Images but little text
                pdf_type = PDFType.SCANNED
            elif has_images:
                # Mixed content
                pdf_type = PDFType.HYBRID
            else:
                # No text, no images → probably scanned
                pdf_type = PDFType.SCANNED

            metadata["detected_type"] = pdf_type.value

            return pdf_type, metadata

    @staticmethod
    def get_page_info(pdf_path: str, page_num: int = 0) -> dict:
        """Get basic info about a specific page."""
        with pdfplumber.open(pdf_path) as pdf:
            page = pdf.pages[page_num]
            
            return {
                "page": page_num,
                "width": page.width,
                "height": page.height,
                "num_text_chars": len(page.extract_text() or ""),
                "num_images": len(page.images),
                "num_rects": len(page.rects),
                "num_lines": len(page.lines),
            }
