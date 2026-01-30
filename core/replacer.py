"""
Target identification for text replacement.

Phase 2: Define rules to identify which text should be replaced.

Supports:
  - Exact text match
  - Regex match
  - Position-based (below, near, etc.)
  - Custom predicates
"""

import re
from dataclasses import dataclass
from typing import Callable, List, Optional
from enum import Enum

from core.models import TextBox, PDFDocument


class MatchType(Enum):
    EXACT = "exact"
    REGEX = "regex"
    CONTAINS = "contains"
    BELOW = "below"
    NEAR = "near"
    CUSTOM = "custom"


@dataclass
class ReplacementRule:
    """
    A rule specifying what text to find and what to replace it with.
    """
    match_type: MatchType
    find_pattern: str  # Text, regex, or reference text
    replace_with: str
    
    # Optional parameters for different match types
    offset_x: Optional[float] = None      # For NEAR/BELOW
    offset_y: Optional[float] = None
    radius: Optional[float] = None         # For NEAR
    predicate: Optional[Callable] = None   # For CUSTOM
    
    case_sensitive: bool = False
    page: Optional[int] = None             # Restrict to specific page

    def find_matches(self, doc: PDFDocument) -> List[TextBox]:
        """Find all TextBox objects matching this rule."""
        candidates = []

        # Filter by page if specified
        if self.page is not None:
            boxes = doc.pages[self.page].text_boxes
        else:
            boxes = doc.get_all_text_boxes()

        if self.match_type == MatchType.EXACT:
            candidates = [
                b for b in boxes
                if self._text_equals(b.text, self.find_pattern)
            ]

        elif self.match_type == MatchType.CONTAINS:
            candidates = [
                b for b in boxes
                if self._text_contains(b.text, self.find_pattern)
            ]

        elif self.match_type == MatchType.REGEX:
            flags = 0 if self.case_sensitive else re.IGNORECASE
            pattern = re.compile(self.find_pattern, flags)
            candidates = [
                b for b in boxes
                if pattern.search(b.text)
            ]

        elif self.match_type == MatchType.BELOW:
            # Find reference text, then text below it
            ref_boxes = [
                b for b in boxes
                if self._text_contains(b.text, self.find_pattern)
            ]
            for ref_box in ref_boxes:
                offset_y = self.offset_y or 15.0
                below_boxes = [
                    b for b in boxes
                    if b.y0 > ref_box.y1 and b.y0 - ref_box.y1 <= offset_y
                ]
                candidates.extend(below_boxes)

        elif self.match_type == MatchType.NEAR:
            # Find reference text, then nearby text
            ref_boxes = [
                b for b in boxes
                if self._text_contains(b.text, self.find_pattern)
            ]
            radius = self.radius or 50.0
            for ref_box in ref_boxes:
                near_boxes = ref_box.get_text_near(
                    ref_box.center_x, ref_box.center_y, radius
                )
                candidates.extend(near_boxes)

        elif self.match_type == MatchType.CUSTOM:
            if self.predicate:
                candidates = [b for b in boxes if self.predicate(b)]

        return candidates

    def _text_equals(self, text1: str, text2: str) -> bool:
        """Compare text, optionally case-insensitive."""
        if self.case_sensitive:
            return text1 == text2
        return text1.lower() == text2.lower()

    def _text_contains(self, haystack: str, needle: str) -> bool:
        """Check if haystack contains needle."""
        if self.case_sensitive:
            return needle in haystack
        return needle.lower() in haystack.lower()


class RuleSet:
    """Collection of replacement rules."""

    def __init__(self, rules: List[ReplacementRule] = None):
        self.rules = rules or []

    def add_rule(self, rule: ReplacementRule):
        """Add a replacement rule."""
        self.rules.append(rule)

    def add_exact_replacement(self, find: str, replace_with: str, page: int = None):
        """Convenience: exact text match."""
        self.add_rule(ReplacementRule(
            match_type=MatchType.EXACT,
            find_pattern=find,
            replace_with=replace_with,
            page=page
        ))

    def add_regex_replacement(self, pattern: str, replace_with: str):
        """Convenience: regex match."""
        self.add_rule(ReplacementRule(
            match_type=MatchType.REGEX,
            find_pattern=pattern,
            replace_with=replace_with,
        ))

    def find_all_targets(self, doc: PDFDocument) -> List[tuple]:
        """
        Find all targets across all rules.
        
        Returns:
            List of (TextBox, rule, replacement_text) tuples
        """
        targets = []
        for rule in self.rules:
            matches = rule.find_matches(doc)
            for match in matches:
                targets.append((match, rule, rule.replace_with))

        return targets

    @classmethod
    def from_yaml(cls, yaml_path: str):
        """Load rules from YAML file."""
        import yaml

        with open(yaml_path) as f:
            data = yaml.safe_load(f)

        ruleset = cls()

        for rule_data in data.get("rules", []):
            match_type = MatchType[rule_data.get("match", "EXACT").upper()]
            
            rule = ReplacementRule(
                match_type=match_type,
                find_pattern=rule_data.get("find"),
                replace_with=rule_data.get("replace_with"),
                offset_x=rule_data.get("offset_x"),
                offset_y=rule_data.get("offset_y"),
                radius=rule_data.get("radius"),
                case_sensitive=rule_data.get("case_sensitive", False),
                page=rule_data.get("page"),
            )
            ruleset.add_rule(rule)

        return ruleset
