"""
Complete end-to-end example workflow.

This script demonstrates all three phases:
  1. Extract text mapping
  2. Define replacement rules
  3. Apply replacements and save
"""

from main import PDFAutoEditor
from core.replacer import RuleSet, ReplacementRule, MatchType
import json


def example_workflow(pdf_path: str):
    """
    Complete workflow example.
    
    Args:
        pdf_path: Path to input PDF
    """
    print("\n" + "="*60)
    print("PDF AUTO EDITOR - COMPLETE WORKFLOW")
    print("="*60 + "\n")

    # ========== PHASE 0: DETECT PDF TYPE ==========
    print("📊 PHASE 0: Analyzing PDF...")
    editor = PDFAutoEditor(pdf_path)
    pdf_type, metadata = editor.detect_pdf_type()
    
    print(f"✓ Detected type: {pdf_type.value}")
    print(f"✓ Metadata:")
    for key, value in metadata.items():
        print(f"  - {key}: {value}")

    # ========== PHASE 1: TEXT MAPPING ==========
    print("\n📍 PHASE 1: Extracting text mapping...")
    doc = editor.extract_text_mapping()
    
    all_boxes = doc.get_all_text_boxes()
    print(f"✓ Extracted {len(all_boxes)} text boxes across {doc.num_pages} pages")

    # Show some examples
    print(f"\n📝 First 5 text boxes:")
    for i, box in enumerate(all_boxes[:5]):
        print(f"  {i+1}. '{box.text[:30]}...' at ({box.x0:.1f}, {box.y0:.1f}) "
              f"[{box.font.name} {box.font.size}pt]")

    # Save mapping for inspection
    mapping_file = editor.save_mapping("output/text_mapping.json")
    print(f"\n💾 Text mapping saved to: {mapping_file}")

    # Show statistics
    stats = editor.get_statistics()
    print(f"\n📈 PDF Statistics:")
    print(f"  - Total text boxes: {stats['total_text_boxes']}")
    print(f"  - Avg boxes per page: {stats['avg_boxes_per_page']:.1f}")
    print(f"  - Unique fonts: {stats['unique_fonts']}")

    # ========== PHASE 2: DEFINE RULES ==========
    print("\n🔍 PHASE 2: Defining replacement rules...")
    
    # Create ruleset programmatically
    ruleset = RuleSet()
    
    # Example rules (adjust to your actual PDF content)
    rules_to_add = [
        {
            "type": "exact",
            "find": "Prashant",
            "replace_with": "Rahul",
            "description": "Replace customer name"
        },
        {
            "type": "regex",
            "find": r"INV-\d{4}",
            "replace_with": "INV-9999",
            "description": "Replace invoice number"
        },
        {
            "type": "contains",
            "find": "Total",
            "replace_with": "Total Amount",
            "description": "Expand label"
        },
    ]
    
    for rule_spec in rules_to_add:
        if rule_spec["type"] == "exact":
            ruleset.add_exact_replacement(
                rule_spec["find"],
                rule_spec["replace_with"]
            )
        elif rule_spec["type"] == "regex":
            ruleset.add_regex_replacement(
                rule_spec["find"],
                rule_spec["replace_with"]
            )
        elif rule_spec["type"] == "contains":
            ruleset.add_rule(ReplacementRule(
                match_type=MatchType.CONTAINS,
                find_pattern=rule_spec["find"],
                replace_with=rule_spec["replace_with"],
            ))
        
        print(f"✓ Added rule: {rule_spec['description']}")

    # Check what will match
    all_targets = ruleset.find_all_targets(doc)
    print(f"\n🎯 Found {len(all_targets)} target(s) for replacement:")
    
    for i, (text_box, rule, replacement) in enumerate(all_targets[:10]):
        print(f"  {i+1}. '{text_box.text}' → '{replacement}' (page {text_box.page})")

    if len(all_targets) > 10:
        print(f"  ... and {len(all_targets) - 10} more")

    # ========== PHASE 3: APPLY REPLACEMENTS ==========
    print("\n✏️  PHASE 3: Applying replacements...")
    
    if all_targets:
        output_pdf = "output/edited.pdf"
        result = editor.apply_rules(ruleset, output_pdf)
        
        print(f"✓ Applied {result['num_replacements']} replacement(s)")
        print(f"✓ Modified {result['pages_affected']} page(s)")
        print(f"✓ Saved to: {result['output_file']}")
    else:
        print("⚠️  No matches found. No replacements made.")
        print("💡 Hint: Check the mapping JSON to see actual text content")

    print("\n" + "="*60)
    print("✅ WORKFLOW COMPLETE")
    print("="*60 + "\n")


def example_yaml_loading():
    """Example of loading rules from YAML."""
    print("\n" + "="*60)
    print("EXAMPLE: Loading rules from YAML")
    print("="*60 + "\n")

    # This would normally load from configs/example_rules.yaml
    # ruleset = RuleSet.from_yaml("configs/example_rules.yaml")
    
    print("✓ To use YAML rules:")
    print("  1. Create configs/my_rules.yaml")
    print("  2. Define rules in YAML format")
    print("  3. Load with: ruleset = RuleSet.from_yaml('configs/my_rules.yaml')")
    print("  4. Apply with: editor.apply_rules(ruleset, 'output.pdf')")


def example_search_and_replace():
    """Example of searching and showing matching text."""
    print("\n" + "="*60)
    print("EXAMPLE: Search & Replace Workflow")
    print("="*60 + "\n")

    print("✓ Workflow steps:")
    print("  1. Extract text: doc = editor.extract_text_mapping()")
    print("  2. Search: matches = doc.find_text('search_term')")
    print("  3. Review matches in text_mapping.json")
    print("  4. Create rules based on findings")
    print("  5. Apply rules")


if __name__ == "__main__":
    import sys
    from pathlib import Path
    
    # Create output directory
    Path("output").mkdir(exist_ok=True)

    if len(sys.argv) > 1:
        pdf_file = sys.argv[1]
        print(f"Processing PDF: {pdf_file}")
        try:
            example_workflow(pdf_file)
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("\nUsage: python example.py <path_to_pdf>")
    else:
        print("\n" + "="*60)
        print("PDF AUTO EDITOR - EXAMPLES")
        print("="*60 + "\n")
        
        print("Usage: python example.py <path_to_pdf>\n")
        
        print("Examples of what you can do:\n")
        
        print("1️⃣  Extract and inspect text mapping:")
        print("   python example.py invoice.pdf\n")
        
        print("2️⃣  Use programmatic rules:")
        print("   - See code in example_workflow() function\n")
        
        print("3️⃣  Use YAML rules:")
        print("   python main.py invoice.pdf --rules configs/example_rules.yaml --output output.pdf\n")
        
        print("4️⃣  Search for text:")
        print("   editor = PDFAutoEditor('invoice.pdf')")
        print("   doc = editor.extract_text_mapping()")
        print("   matches = doc.find_text('customer')\n")
