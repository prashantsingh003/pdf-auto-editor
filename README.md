# PDF Auto Editor 📄

A sophisticated PDF text editor that extracts text with full metadata, identifies targets, and replaces them while preserving styling.

## The Mental Model 🧠

**Key insight:** PDFs are rendering formats, not document formats.

Text in PDFs is stored as:
- **Glyphs** positioned at (x, y) coordinates
- **Associated with fonts** (name, size, color)
- Sometimes selectable, sometimes vector outlines, sometimes images

This project handles PDFs in **layers**:

### Strategy-Based Architecture

| PDF Type | Characteristics | Handling |
|----------|-----------------|----------|
| **Text-Based** (Type A) | Selectable text, embedded fonts | ✅ Fully supported |
| **Hybrid** (Type B) | Mixed text + images | 🔧 In progress |
| **Scanned** (Type C) | Image-only, needs OCR | 📋 Planned |

---

## The Three Phases 🔄

### Phase 1: Text Mapping (Read-Only)

Extract all text with complete metadata without modifying anything.

```python
from main import PDFAutoEditor

editor = PDFAutoEditor("input.pdf")
doc = editor.extract_text_mapping()

# Now you have:
# - Text content at each location
# - Font name, size, color
# - Bounding boxes (x0, y0, x1, y1)
# - Page number and confidence scores
```

**Output:** Structured `PDFDocument` with all text boxes

### Phase 2: Target Identification

Define rules for WHAT to replace using configuration:

```yaml
# configs/rules.yaml
rules:
  - match: exact
    find: "Prashant"
    replace_with: "Rahul"

  - match: regex
    find: '\+91\s?\d{10}'
    replace_with: "+91 9876543210"

  - match: below
    find: "Email:"
    replace_with: "newemail@example.com"
    offset_y: 15
```

**Matching strategies:**
- `exact` - Exact text match
- `contains` - Substring match
- `regex` - Regular expression
- `below` - Text positioned below a label
- `near` - Text near a reference point
- `custom` - Custom predicate function

### Phase 3: Replacement Engine

Replace identified text while preserving styling:

```python
from core.replacer import RuleSet

# Load rules
ruleset = RuleSet.from_yaml("configs/rules.yaml")

# Apply to PDF
result = editor.apply_rules(ruleset, "output.pdf")
print(f"✅ Applied {result['num_replacements']} replacements")
```

**How it works:**
1. Redact the original text area (white rectangle)
2. Insert new text at same position
3. Preserve font name, size, and color
4. Save to output PDF

---

## Core Data Models 📊

### `TextBox`
Represents a single text element on a PDF page.

```python
@dataclass
class TextBox:
    text: str                    # "Prashant"
    x0: float                    # 72.1
    y0: float                    # 512.3
    x1: float                    # 120.5
    y1: float                    # 526.1
    font: FontStyle             # Font details
    page: int                   # 0
    confidence: float           # 1.0 (perfect) or <1.0 (OCR'd)
    is_ocr: bool               # Whether OCR'd
```

### `FontStyle`
Font metadata for styling.

```python
@dataclass
class FontStyle:
    name: str                   # "Helvetica-Bold"
    size: float                # 10.0
    color: Tuple              # (0, 0, 0)
    bold: bool                # False
    italic: bool              # False
```

### `PDFDocument`
Entire extracted PDF structure.

```python
@dataclass
class PDFDocument:
    filename: str
    pdf_type: PDFType           # TEXT_BASED | HYBRID | SCANNED
    num_pages: int
    pages: List[PageLayout]     # Text on each page
```

---

## Tools & Dependencies 🛠️

| Tool | Purpose |
|------|---------|
| **pdfplumber** | Text extraction with coordinates & metadata |
| **PyMuPDF (fitz)** | PDF editing (redact + insert text) |
| **pydantic** | Data validation |
| **PyYAML** | Rule configuration files |
| **pytesseract** | OCR (for scanned PDFs, future) |
| **OpenCV** | Image preprocessing (future) |

---

## Project Structure 📁

```
pdf-auto-editor/
│
├── core/
│   ├── __init__.py
│   ├── models.py              # TextBox, FontStyle, PDFDocument
│   ├── loader.py              # PDF type detection
│   └── replacer.py            # Rule matching & target identification
│
├── strategies/
│   ├── __init__.py
│   ├── text_based/            # Text-based PDF handler
│   │   ├── __init__.py
│   │   ├── mapper.py          # Phase 1: Text extraction
│   │   └── editor.py          # Phase 3: Replacement
│   │
│   ├── hybrid/                # Hybrid PDF handler (planned)
│   └── scanned/               # Scanned PDF handler (planned)
│
├── configs/
│   └── example_rules.yaml      # Example replacement rules
│
├── main.py                     # High-level API & CLI
├── requirements.txt
└── README.md
```

---

## Quick Start 🚀

### Installation

```bash
pip install -r requirements.txt
```

### Basic Usage

```python
from main import PDFAutoEditor
from core.replacer import RuleSet

# Initialize
editor = PDFAutoEditor("receipt.pdf")

# Phase 1: Extract text mapping
doc = editor.extract_text_mapping()
print(f"Found {len(doc.get_all_text_boxes())} text boxes")

# Phase 2: Define rules
ruleset = RuleSet()
ruleset.add_exact_replacement("Prashant", "Rahul")
ruleset.add_exact_replacement("₹ 299", "₹ 499")

# Phase 3: Apply and save
result = editor.apply_rules(ruleset, "receipt_edited.pdf")
print(f"✅ {result['num_replacements']} replacements made")
```

### Command Line

```bash
# Extract text mapping to JSON
python main.py input.pdf

# Apply rules and save
python main.py input.pdf --rules configs/example_rules.yaml --output output.pdf

# With custom output path
python main.py input.pdf \
  --rules configs/my_rules.yaml \
  --output results/modified.pdf
```

---

## Rule Configuration 📋

### YAML Format

```yaml
rules:
  # Exact text match
  - match: exact
    find: "Prashant"
    replace_with: "Rahul"
    page: 0                    # Optional: restrict to page

  # Regex pattern
  - match: regex
    find: '\d{10}'
    replace_with: "9876543210"
    case_sensitive: false

  # Substring match
  - match: contains
    find: "email"
    replace_with: "Email"

  # Text below a label
  - match: below
    find: "Customer Name:"
    replace_with: "New Name"
    offset_y: 15               # Distance below label

  # Text near a point
  - match: near
    find: "Price:"
    replace_with: "₹ 500"
    radius: 50                 # Search radius
    offset_x: 100
    offset_y: 0
```

### Programmatic API

```python
from core.replacer import RuleSet, ReplacementRule, MatchType

ruleset = RuleSet()

# Method 1: Using convenience methods
ruleset.add_exact_replacement("Old", "New")
ruleset.add_regex_replacement(r'\$\d+', "$500")

# Method 2: Direct rule creation
rule = ReplacementRule(
    match_type=MatchType.BELOW,
    find_pattern="Email:",
    replace_with="newemail@example.com",
    offset_y=15,
)
ruleset.add_rule(rule)

# Method 3: Custom predicate
def is_long_text(box):
    return len(box.text) > 20

rule = ReplacementRule(
    match_type=MatchType.CUSTOM,
    find_pattern="",
    replace_with="[REDACTED]",
    predicate=is_long_text,
)
ruleset.add_rule(rule)
```

---

## Limitations & Important Notes ⚠️

### What Works Well ✅
- Exact text replacement with preserved styling
- Regex-based pattern matching
- Position-based targeting (below, near)
- Font, size, and color preservation
- Multi-page PDFs
- Mixed character encodings

### What's Challenging ❌
1. **Text length mismatch** → Replacement text longer than original may overflow
   - **Solution:** Auto-shrink font or constrain text length in rules

2. **Complex layouts** → Text wrapping or multi-line replacement
   - **Solution:** Split long replacements or use smaller font

3. **Scanned PDFs** → No selectable text
   - **Solution:** OCR required (PyTesseract) + re-rendering

4. **Embedded fonts** → Some fonts may not be available
   - **Solution:** Falls back to nearest available font

5. **Text rotation/transformation** → Rotated or skewed text
   - **Status:** Currently not supported, may need matrix transforms

---

## Architecture Decisions 🏗️

### Why Strategy Pattern?
Different PDF types need completely different handling:
- Text-based: Extract + redact + insert
- Hybrid: Image detection + OCR fallback
- Scanned: OCR + text layout engine

Strategies keep code modular and extensible.

### Why JSON Mapping Export?
- Debugging: See exactly what was extracted
- Validation: Human review before replacement
- Auditing: Track what changed
- Integration: Other tools can consume the mapping

### Why Redact + Insert (not in-place edit)?
PDFs don't support true "edit in place" for text. The only reliable way is:
1. Redact area (draw white box)
2. Insert new text
3. Save

This works across all PDF types and doesn't corrupt the PDF structure.

---

## Future Enhancements 🔮

- [ ] **Hybrid PDF support** - Handle images + text
- [ ] **Scanned PDF support** - Tesseract OCR + layout reconstruction
- [ ] **Smart text wrapping** - Auto-wrap long replacement text
- [ ] **Font fallback chain** - Better font matching
- [ ] **Batch processing** - Process multiple PDFs with same rules
- [ ] **Template matching** - Match text patterns spatially (e.g., "name below label")
- [ ] **Undo/diff visualization** - See what changed
- [ ] **Web UI** - Upload PDF, preview mappings, apply rules interactively
- [ ] **Format detection** - Auto-detect receipt format (Rapido, Uber, etc.)
- [ ] **Confidence scoring** - Rate how certain we are about matches

---

## Examples 📚

### Example 1: Receipt Text Replacement

```python
from main import PDFAutoEditor
from core.replacer import RuleSet

editor = PDFAutoEditor("rapido_receipt.pdf")
doc = editor.extract_text_mapping()

# Save mapping for inspection
editor.save_mapping("receipt_mapping.json")

# Create rules
ruleset = RuleSet()
ruleset.add_exact_replacement("Prashant Singh", "Rahul Sharma")
ruleset.add_regex_replacement(r'\+91 \d{10}', "+91 9876543210")
ruleset.add_regex_replacement(r'₹\s*\d+\.?\d*', "₹ 450.00")

# Apply
result = editor.apply_rules(ruleset, "receipt_edited.pdf")
print(f"✅ Modified receipt saved with {result['num_replacements']} changes")
```

### Example 2: Form Field Filling

```python
# Define a mapping of field labels to values
replacements = {
    "Name:": "John Doe",
    "Email:": "john@example.com",
    "Date:": "2024-01-30",
}

ruleset = RuleSet()
for label, value in replacements.items():
    ruleset.add_rule(ReplacementRule(
        match_type=MatchType.BELOW,
        find_pattern=label,
        replace_with=value,
        offset_y=10,
    ))

editor.apply_rules(ruleset, "form_filled.pdf")
```

---

## Troubleshooting 🔧

**Q: Replacement text appears in wrong font**
- A: Check the original PDF's font availability. Use `editor.get_statistics()` to see detected fonts.

**Q: Replaced text goes outside bbox**
- A: Make replacement text shorter, or reduce font size in rules (TBD feature).

**Q: No text extracted from PDF**
- A: PDF might be scanned. Check `editor.detect_pdf_type()` output.

**Q: Rules not matching**
- A: Export mapping with `editor.save_mapping()` and inspect the JSON to see exact text.

---

## Contributing 🤝

This is a proof-of-concept. Areas for contribution:
- Hybrid PDF strategy
- Scanned PDF OCR handling
- Better font matching
- Performance optimization for large PDFs
- Web UI

---

## License

MIT

---

**Built with:** Python, pdfplumber, PyMuPDF, love ❤️
