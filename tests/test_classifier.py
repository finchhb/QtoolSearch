"""
Tests for the category classifier.
"""
import pytest
import yaml
from typing import Dict, Any, List
from src.classifier import classify, ClassificationResult, ConfidenceLevel


def load_test_cases():
    """Load test cases from YAML."""
    import os
    base_path = os.path.join(os.path.dirname(__file__), "..", "data", "classifier")
    with open(os.path.join(base_path, "cases.yaml"), "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["cases"]


def check_result(result: ClassificationResult, expected: Dict[str, Any]) -> List[str]:
    """Check result against expected values. Returns list of errors."""
    errors = []
    
    # Check group
    if "group" in expected:
        if result.group != expected["group"]:
            errors.append(f"group: expected '{expected['group']}', got '{result.group}'")
    
    # Check confidence
    if "confidence" in expected:
        expected_conf = ConfidenceLevel(expected["confidence"])
        if result.confidence != expected_conf:
            errors.append(f"confidence: expected '{expected['confidence']}', got '{result.confidence.value}'")
    
    # Check attributes
    if "attrs_hint" in expected:
        for key, expected_val in expected["attrs_hint"].items():
            actual_val = result.attrs_hint.get(key)
            if actual_val != expected_val:
                errors.append(f"attrs_hint.{key}: expected '{expected_val}', got '{actual_val}'")
    
    # Check specific expected fields
    for key in ["insert_code", "holder_code", "er_code", "thread", "subtype", 
                "construction", "diameter", "width", "material", "purpose", 
                "insert_fit", "taper", "bore", "length", "radius", "coating"]:
        if key in expected:
            actual = result.attrs_hint.get(key)
            expected_val = expected[key]
            if actual != expected_val:
                errors.append(f"{key}: expected '{expected_val}', got '{actual}'")
    
    return errors


@pytest.mark.parametrize("case", load_test_cases())
def test_classifier_case(case):
    """Test each case from cases.yaml."""
    query = case["query"]
    expected = case["expected"]
    
    result = classify(query)
    errors = check_result(result, expected)
    
    if errors:
        print(f"\nQuery: {query}")
        print(f"Result: {result.to_dict()}")
        print(f"Expected: {expected}")
        for err in errors:
            print(f"  ERROR: {err}")
    
    assert not errors, f"Failed for query '{query}': {'; '.join(errors)}"


def test_debug_output():
    """Test that debug output works."""
    result = classify("фреза диаметр 10", debug=True)
    assert result.debug_info is not None
    assert "tokens" in result.debug_info
    assert "segments" in result.debug_info
    assert "head_result" in result.debug_info


if __name__ == "__main__":
    pytest.main([__file__, "-v"])