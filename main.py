"""
Main entry point for PDF auto-editor.

This is the high-level API users interact with.
"""

from pathlib import Path
from typing import Optional

from core.loader import PDFLoader
from core.models import PDFType, PDFDocument
from core.replacer import RuleSet
from strategies.text_based.mapper import TextExtractor
from strategies.text_based.editor import TextReplacer


class PDFAutoEditor:
    """
    High-level interface for PDF text editing.
    
    Usage:
        editor = PDFAutoEditor("input.pdf")
        doc = editor.extract_text_mapping()  # Phase 1
        editor.save_mapping("output.json")
        
        ruleset = RuleSet.from_yaml("rules.yaml")  # Phase 2
        editor.apply_rules(ruleset, "output.pdf")  # Phase 3
    """

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")
        
        self.pdf_type = None
        self.pdf_metadata = None
        self.extracted_doc: Optional[PDFDocument] = None

    def detect_pdf_type(self) -> tuple:
        """
        Detect the type of PDF (text-based, hybrid, scanned).
        
        Returns:
            (PDFType, metadata dict)
        """
        self.pdf_type, self.pdf_metadata = PDFLoader.detect_type(str(self.pdf_path))
        return self.pdf_type, self.pdf_metadata

    def extract_text_mapping(self) -> PDFDocument:
        """
        Phase 1: Extract all text with coordinates, fonts, colors, etc.
        
        This builds a complete map without modifying anything.
        
        Returns:
            PDFDocument with extracted text structure
        """
        # Auto-detect type if not done yet
        if self.pdf_type is None:
            self.detect_pdf_type()

        # For now, only support text-based PDFs
        # TODO: Add hybrid and scanned strategies
        if self.pdf_type == PDFType.SCANNED:
            raise NotImplementedError(
                "Scanned PDFs require OCR. Not yet implemented."
            )

        # Extract using text-based strategy
        extractor = TextExtractor(str(self.pdf_path))
        self.extracted_doc = extractor.extract_all_pages()
        
        return self.extracted_doc

    def save_mapping(self, output_path: str = None) -> str:
        """
        Save the extracted text mapping to JSON for inspection.
        
        Useful for debugging and understanding PDF structure.
        
        Args:
            output_path: Where to save. If None, uses PDF name with .mapping.json
        
        Returns:
            Path to saved file
        """
        if self.extracted_doc is None:
            self.extract_text_mapping()

        extractor = TextExtractor(str(self.pdf_path))
        return extractor.save_mapping_json(output_path)

    def apply_rules(
        self,
        ruleset: RuleSet,
        output_path: str,
    ) -> dict:
        """
        Phase 3: Apply replacement rules and save modified PDF.
        
        Args:
            ruleset: RuleSet defining what to replace
            output_path: Where to save the modified PDF
        
        Returns:
            Summary dict with statistics
        """
        if self.extracted_doc is None:
            self.extract_text_mapping()

        replacer = TextReplacer(str(self.pdf_path))
        return replacer.replace_by_rules(ruleset, self.extracted_doc, output_path)

    def get_statistics(self) -> dict:
        """Get statistics about the PDF."""
        if self.extracted_doc is None:
            self.extract_text_mapping()

        all_boxes = self.extracted_doc.get_all_text_boxes()
        
        return {
            "filename": self.extracted_doc.filename,
            "pdf_type": self.extracted_doc.pdf_type.value,
            "num_pages": self.extracted_doc.num_pages,
            "total_text_boxes": len(all_boxes),
            "avg_boxes_per_page": len(all_boxes) / self.extracted_doc.num_pages if self.extracted_doc.num_pages > 0 else 0,
            "unique_fonts": len(set(b.font.name for b in all_boxes)),
            "metadata": self.pdf_metadata,
        }


def main():
    """Example usage."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python main.py <pdf_file> [--rules <rules.yaml>] [--output <output.pdf>]")
        sys.exit(1)

    pdf_file = sys.argv[1]
    rules_file = None
    output_file = None

    # Parse arguments
    for i, arg in enumerate(sys.argv[2:], 2):
        if arg == "--rules" and i + 1 < len(sys.argv):
            rules_file = sys.argv[i + 1]
        elif arg == "--output" and i + 1 < len(sys.argv):
            output_file = sys.argv[i + 1]

    # Initialize editor
    editor = PDFAutoEditor(pdf_file)
    
    # Detect type
    pdf_type, metadata = editor.detect_pdf_type()
    print(f"\n📄 PDF Type: {pdf_type.value}")
    print(f"📊 Metadata: {metadata}\n")

    # Extract text mapping
    print("📍 Extracting text mapping...")
    doc = editor.extract_text_mapping()
    print(f"✅ Extracted {len(doc.get_all_text_boxes())} text boxes\n")

    # Save mapping for inspection
    mapping_path = editor.save_mapping()
    print(f"💾 Text mapping saved to: {mapping_path}\n")

    # Show statistics
    stats = editor.get_statistics()
    print(f"📈 Statistics:\n{stats}\n")

    # Apply rules if provided
    if rules_file:
        print(f"🔄 Applying rules from {rules_file}...")
        ruleset = RuleSet.from_yaml(rules_file)
        
        if output_file is None:
            output_file = Path(pdf_file).stem + "_edited.pdf"
        
        result = editor.apply_rules(ruleset, output_file)
        print(f"✅ Applied {result['num_replacements']} replacements")
        print(f"💾 Saved to: {result['output_file']}\n")


if __name__ == "__main__":
    main()
