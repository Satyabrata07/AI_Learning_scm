
import re
from difflib import SequenceMatcher


# Known alternative names for common SupplyIQ fields
FIELD_ALIASES = {
    "supplier_id": ["vendor code", "vendor id", "supplier number"],
    "supplier": ["supplier name", "vendor name", "vendor"],
    "po_id": [
        "po id",
        "purchase order id",
        "purchase order number",
        "order number"
    ],
    "product_id": ["item code", "material code", "product code"],
    "amount": ["po amount", "order value", "total amount"],
    "date": ["po date", "order date", "purchase date"],
    "status": ["po status", "order status"],
}


def normalize_name(name):
    """Convert a column heading into a comparable format."""
    name = str(name).strip().lower()
    name = re.sub(r"[_\-]+", " ", name)
    name = re.sub(r"\s+", " ", name)
    return name


def get_confidence_tier(score):
    """Convert a match score into a readable category."""
    if score >= 0.85:
        return "High"
    elif score >= 0.60:
        return "Medium"
    return "Low"


def calculate_mapping_score(
    source_column,
    target_column,
    source_data_type=None,
    target_data_type=None
):
    """
    Calculate a mapping score using:
    1. Exact column-name match
    2. Known aliases
    3. Similarity between column names
    4. Data-type compatibility
    """

    source = normalize_name(source_column)
    target = normalize_name(target_column)

    reasons = []

    # Exact match
    if source == target:
        return 1.0, ["Exact column name match"]

    # Alias match
    aliases = FIELD_ALIASES.get(
        target.replace(" ", "_"), []
    )

    normalized_aliases = [
        normalize_name(alias) for alias in aliases
    ]

    if source in normalized_aliases:
        return 0.95, ["Known column alias match"]

    # Name similarity
    similarity = SequenceMatcher(
        None, source, target
    ).ratio()

    score = similarity * 0.75

    reasons.append(
        f"Column name similarity: {similarity:.0%}"
    )

    # Data-type compatibility
    if source_data_type and target_data_type:
        source_type = source_data_type.lower()
        target_type = target_data_type.lower()

        numeric_types = {
            "integer", "whole number", "number",
            "decimal", "currency", "float"
        }

        if source_type == target_type:
            score += 0.25
            reasons.append("Data types match")

        elif (
            source_type in numeric_types
            and target_type in numeric_types
        ):
            score += 0.15
            reasons.append("Compatible numeric data types")

        else:
            reasons.append("Data types may not be compatible")

    return min(score, 1.0), reasons


def generate_mapping_suggestions(
    source_columns,
    target_fields,
    source_data_types=None,
    target_data_types=None
):
    """
    Generate mapping suggestions for source columns.

    Each target field can only be assigned once.
    """

    source_data_types = source_data_types or {}
    target_data_types = target_data_types or {}

    suggestions = []

    for source_column in source_columns:

        candidates = []

        for target_column in target_fields:

            score, reasons = calculate_mapping_score(
                source_column,
                target_column,
                source_data_types.get(source_column),
                target_data_types.get(target_column)
            )

            candidates.append({
                "target_column": target_column,
                "confidence_score": round(score, 2),
                "confidence_level": get_confidence_tier(score),
                "reasons": reasons
            })

        candidates.sort(
            key=lambda item: item["confidence_score"],
            reverse=True
        )

        suggestions.append({
            "source_column": source_column,
            "candidates": candidates
        })

    # Assign the strongest unique matches first.
    all_candidates = []

    for suggestion in suggestions:
        if suggestion["candidates"]:
            best = suggestion["candidates"][0]

            all_candidates.append({
                "source_column": suggestion["source_column"],
                **best
            })

    all_candidates.sort(
        key=lambda item: item["confidence_score"],
        reverse=True
    )

    assigned_targets = set()
    final_mappings = {}

    for candidate in all_candidates:

        source = candidate["source_column"]
        target = candidate["target_column"]

        if (
            candidate["confidence_score"] >= 0.60
            and target not in assigned_targets
        ):
            assigned_targets.add(target)

            final_mappings[source] = {
                "target_column": target,
                "confidence_score": candidate["confidence_score"],
                "confidence_level": candidate["confidence_level"],
                "reasons": candidate["reasons"],
                "status": "suggested"
            }

        else:
            final_mappings[source] = {
                "target_column": None,
                "confidence_score": candidate["confidence_score"],
                "confidence_level": candidate["confidence_level"],
                "reasons": candidate["reasons"],
                "status": "unmapped"
            }

    return final_mappings
