# Text-based PDF strategy
from .mapper import TextExtractor, quick_extract
from .editor import PDFEditor, TextReplacer

__all__ = [
    "TextExtractor",
    "quick_extract",
    "PDFEditor",
    "TextReplacer",
]
