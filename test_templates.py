"""
Test templates for PDF Auto Editor.

These are example test cases. Run with: pytest test_*.py
"""

# NOTE: This is a template showing what tests should look like.
# To run actual tests, install pytest: pip install pytest pytest-cov

import pytest
from pathlib import Path
from core.models import TextBox, FontStyle, PDFType, PDFDocument, PageLayout
from core.replacer import ReplacementRule, RuleSet, MatchType


class TestTextBox:
    """Test TextBox model."""

    def test_textbox_creation(self):
        """Can create a TextBox."""
        font = FontStyle(name="Helvetica", size=12.0)
        box = TextBox(
            text="Test",
            x0=10, y0=20, x1=50, y1=30,
            font=font,
            page=0
        )
        assert box.text == "Test"
        assert box.width == 40
        assert box.height == 10

    def test_textbox_center(self):
        """TextBox can calculate center."""
        font = FontStyle(name="Helvetica", size=12.0)
        box = TextBox(
            text="Test",
            x0=0, y0=0, x1=10, y1=10,
            font=font,
            page=0
        )
        assert box.center_x == 5
        assert box.center_y == 5

    def test_textbox_distance(self):
        """TextBox can calculate distance."""
        font = FontStyle(name="Helvetica", size=12.0)
        box1 = TextBox(
            text="Test1",
            x0=0, y0=0, x1=10, y1=10,
            font=font,
            page=0
        )
        box2 = TextBox(
            text="Test2",
            x0=3, y0=4, x1=13, y1=14,
            font=font,
            page=0
        )
        # Distance between centers: (5, 5) to (8, 9) = sqrt(9+16) = 5
        assert box1.distance_to(box2) == 5.0


class TestReplacementRule:
    """Test ReplacementRule matching."""

    def test_exact_match(self):
        """Exact match finds text."""
        font = FontStyle(name="Helvetica", size=12.0)
        box1 = TextBox("Hello", 0, 0, 10, 10, font, 0)
        box2 = TextBox("World", 10, 0, 20, 10, font, 0)
        
        page = PageLayout(0, 100, 100, [box1, box2])
        doc = PDFDocument("test.pdf", PDFType.TEXT_BASED, 1, [page])
        
        rule = ReplacementRule(
            match_type=MatchType.EXACT,
            find_pattern="Hello",
            replace_with="Hi"
        )
        
        matches = rule.find_matches(doc)
        assert len(matches) == 1
        assert matches[0].text == "Hello"

    def test_regex_match(self):
        """Regex match works."""
        font = FontStyle(name="Helvetica", size=12.0)
        box1 = TextBox("INV-123", 0, 0, 10, 10, font, 0)
        box2 = TextBox("INV-456", 10, 0, 20, 10, font, 0)
        
        page = PageLayout(0, 100, 100, [box1, box2])
        doc = PDFDocument("test.pdf", PDFType.TEXT_BASED, 1, [page])
        
        rule = ReplacementRule(
            match_type=MatchType.REGEX,
            find_pattern=r"INV-\d+",
            replace_with="INV-999"
        )
        
        matches = rule.find_matches(doc)
        assert len(matches) == 2

    def test_contains_match(self):
        """Contains match works (case-insensitive)."""
        font = FontStyle(name="Helvetica", size=12.0)
        box = TextBox("Hello World", 0, 0, 10, 10, font, 0)
        
        page = PageLayout(0, 100, 100, [box])
        doc = PDFDocument("test.pdf", PDFType.TEXT_BASED, 1, [page])
        
        rule = ReplacementRule(
            match_type=MatchType.CONTAINS,
            find_pattern="WORLD",
            replace_with="World",
            case_sensitive=False
        )
        
        matches = rule.find_matches(doc)
        assert len(matches) == 1


class TestRuleSet:
    """Test RuleSet."""

    def test_add_rule(self):
        """Can add rules to RuleSet."""
        ruleset = RuleSet()
        assert len(ruleset.rules) == 0
        
        ruleset.add_exact_replacement("Old", "New")
        assert len(ruleset.rules) == 1

    def test_find_all_targets(self):
        """RuleSet finds all targets."""
        ruleset = RuleSet()
        ruleset.add_exact_replacement("Find", "Replace")
        
        font = FontStyle(name="Helvetica", size=12.0)
        box1 = TextBox("Find", 0, 0, 10, 10, font, 0)
        box2 = TextBox("Other", 10, 0, 20, 10, font, 0)
        
        page = PageLayout(0, 100, 100, [box1, box2])
        doc = PDFDocument("test.pdf", PDFType.TEXT_BASED, 1, [page])
        
        targets = ruleset.find_all_targets(doc)
        assert len(targets) == 1


# Integration tests (require actual PDFs)

@pytest.mark.integration
class TestIntegration:
    """Integration tests with actual PDF files."""

    @pytest.fixture
    def sample_pdf_path(self):
        """Path to sample PDF for testing."""
        # Replace with actual test PDF path
        return "test_samples/sample.pdf"

    def test_extract_and_replace(self, sample_pdf_path):
        """Test full extraction and replacement flow."""
        if not Path(sample_pdf_path).exists():
            pytest.skip(f"Sample PDF not found: {sample_pdf_path}")

        from main import PDFAutoEditor
        
        editor = PDFAutoEditor(sample_pdf_path)
        
        # Extract
        doc = editor.extract_text_mapping()
        assert doc.num_pages > 0
        assert len(doc.get_all_text_boxes()) > 0
        
        # Create rules
        ruleset = RuleSet()
        ruleset.add_exact_replacement("OldText", "NewText")
        
        # Apply (if text exists)
        targets = ruleset.find_all_targets(doc)
        if targets:
            result = editor.apply_rules(ruleset, "output/test_output.pdf")
            assert Path(result['output_file']).exists()


if __name__ == "__main__":
    print("Run tests with: pytest")
    print("Run specific test: pytest test_*.py::TestClass::test_method")
    print("Run with coverage: pytest --cov=core --cov=strategies")
