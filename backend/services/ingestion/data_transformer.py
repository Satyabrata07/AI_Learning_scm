
import pandas as pd


def transform_dataframe(dataframe, approved_mappings):
    """
    Rename source Excel columns using approved SupplyIQ mappings.

    Only approved or manually confirmed mappings are applied.
    """

    transformed_df = dataframe.copy()

    rename_map = {}

    for mapping in approved_mappings:

        # Support both SQLAlchemy objects and dictionaries
        if isinstance(mapping, dict):
            status = mapping.get("status")
            source_column = mapping.get("source_column")
            target_column = mapping.get("target_column")
        else:
            status = mapping.status
            source_column = mapping.source_column
            target_column = mapping.target_column

        # Ignore mappings that are not approved
        if status not in {"approved", "manual"}:
            continue

        if not source_column or not target_column:
            continue

        # Apply only mappings whose source column exists
        if source_column not in transformed_df.columns:
            continue

        # Prevent two source columns from mapping to one target
        if target_column in rename_map.values():
            raise ValueError(
                f"Multiple source columns map to '{target_column}'."
            )

        rename_map[source_column] = target_column

    # Rename columns
    transformed_df = transformed_df.rename(columns=rename_map)

    return transformed_df
