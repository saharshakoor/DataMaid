"""
DataMaid - describer.py
========================
Generates a human-readable statistical description of a DataFrame.
Keeps it separate from cleaner.py → single responsibility principle.

Returns a dict that the Flask route serializes to JSON.
"""

import pandas as pd


def describe_dataset(df: pd.DataFrame) -> dict:
    """
    Build a full dataset description report.

    Args:
        df: cleaned Pandas DataFrame

    Returns:
        dict with all metadata — serializable to JSON
    """
    total_rows, total_cols = df.shape
    total_cells = total_rows * total_cols

    # Missing value analysis
    missing_per_col = df.isna().sum()
    total_missing = int(missing_per_col.sum())
    completeness = round((1 - total_missing / total_cells) * 100, 2) if total_cells else 100.0

    # Per-column breakdown
    columns_info = []
    for col in df.columns:
        col_data = df[col]
        dtype = str(col_data.dtype)
        missing = int(col_data.isna().sum())
        unique = int(col_data.nunique())

        entry = {
            "name": col,
            "dtype": dtype,
            "missing": missing,
            "unique": unique,
        }

        # Add numeric stats if applicable
        if pd.api.types.is_numeric_dtype(col_data):
            entry["min"] = _fmt(col_data.min())
            entry["max"] = _fmt(col_data.max())
            entry["mean"] = _fmt(col_data.mean())
            entry["median"] = _fmt(col_data.median())
            entry["std"] = _fmt(col_data.std())
        else:
            # For text columns, show the most common value
            mode = col_data.mode()
            entry["top_value"] = str(mode.iloc[0]) if not mode.empty else "N/A"

        columns_info.append(entry)

    # Count column types
    numeric_count = len(df.select_dtypes(include="number").columns)
    text_count = len(df.select_dtypes(include="object").columns)
    other_count = total_cols - numeric_count - text_count

    return {
        "total_rows": total_rows,
        "total_cols": total_cols,
        "total_cells": total_cells,
        "total_missing": total_missing,
        "completeness": completeness,
        "numeric_cols": numeric_count,
        "text_cols": text_count,
        "other_cols": other_count,
        "columns": columns_info,
    }


def _fmt(value) -> str:
    """Format a number nicely — round floats, stringify None."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "N/A"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)
