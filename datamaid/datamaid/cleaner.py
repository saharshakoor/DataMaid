"""
DataMaid - cleaner.py
======================
Handles all dataset cleaning operations.
Each step is modular — easy to add/remove/tweak.

Returns:
  - cleaned DataFrame
  - cleaning_log: list of human-readable messages describing what changed
"""

import pandas as pd


def clean_dataset(filepath: str) -> tuple[pd.DataFrame, list[str]]:
    """
    Master cleaning function.
    Calls each sub-step in order and collects a log.

    Args:
        filepath: path to the uploaded CSV file

    Returns:
        (cleaned_df, cleaning_log)
    """
    log = []

    # ── Load ───────────────────────────────────────────────────────────────────
    df = pd.read_csv(filepath)
    original_shape = df.shape
    log.append(f"📂 Loaded file: {original_shape[0]} rows × {original_shape[1]} columns")

    # ── Run cleaning steps ─────────────────────────────────────────────────────
    df, msg = _strip_whitespace_columns(df)
    log.append(msg)

    df, msg = _remove_duplicates(df)
    log.append(msg)

    df, msg = _remove_empty_rows(df)
    log.append(msg)

    df, msg = _fill_missing_numerics(df)
    log.append(msg)

    df, msg = _fill_missing_categoricals(df)
    log.append(msg)

    df, msg = _strip_string_values(df)
    log.append(msg)

    df, msg = _fix_column_names(df)
    log.append(msg)

    # ── Summary ────────────────────────────────────────────────────────────────
    final_shape = df.shape
    rows_removed = original_shape[0] - final_shape[0]
    log.append(f"✅ Done: {final_shape[0]} rows × {final_shape[1]} columns remain ({rows_removed} rows removed)")

    return df, log


# ── Individual Cleaning Steps ──────────────────────────────────────────────────

def _strip_whitespace_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Remove leading/trailing spaces from column names."""
    original = list(df.columns)
    df.columns = df.columns.str.strip()
    changed = [o for o, n in zip(original, df.columns) if o != n]
    if changed:
        return df, f"🏷️  Stripped whitespace from {len(changed)} column name(s): {changed}"
    return df, "🏷️  Column names: no whitespace issues found"


def _remove_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Drop fully duplicate rows."""
    before = len(df)
    df = df.drop_duplicates()
    removed = before - len(df)
    return df, f"🔁 Duplicates removed: {removed} row(s)"


def _remove_empty_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Drop rows where ALL values are NaN."""
    before = len(df)
    df = df.dropna(how="all")
    removed = before - len(df)
    return df, f"🗑️  Fully empty rows removed: {removed}"


def _fill_missing_numerics(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """
    Fill missing numeric values with column median.
    Median is used instead of mean — it's more robust to outliers.
    """
    numeric_cols = df.select_dtypes(include="number").columns
    filled = []
    for col in numeric_cols:
        missing = df[col].isna().sum()
        if missing > 0:
            df[col] = df[col].fillna(df[col].median())
            filled.append(f"{col} ({missing} cells)")

    if filled:
        return df, f"🔢 Numeric NaNs filled with median → {', '.join(filled)}"
    return df, "🔢 Numeric columns: no missing values"


def _fill_missing_categoricals(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Fill missing text/object values with 'Unknown'."""
    obj_cols = df.select_dtypes(include="object").columns
    filled = []
    for col in obj_cols:
        missing = df[col].isna().sum()
        if missing > 0:
            df[col] = df[col].fillna("Unknown")
            filled.append(f"{col} ({missing} cells)")

    if filled:
        return df, f"🔤 Text NaNs filled with 'Unknown' → {', '.join(filled)}"
    return df, "🔤 Text columns: no missing values"


def _strip_string_values(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Strip leading/trailing whitespace from all string cell values."""
    obj_cols = df.select_dtypes(include="object").columns
    for col in obj_cols:
        df[col] = df[col].astype(str).str.strip()
    return df, f"✂️  Stripped string whitespace in {len(obj_cols)} text column(s)"


def _fix_column_names(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """
    Normalize column names:
    - lowercase
    - replace spaces/special chars with underscores
    """
    original = list(df.columns)
    df.columns = (
        df.columns
        .str.lower()
        .str.replace(r"[^\w]", "_", regex=True)
        .str.replace(r"_+", "_", regex=True)
        .str.strip("_")
    )
    changed = [o for o, n in zip(original, df.columns) if o != n]
    if changed:
        return df, f"🔧 Normalized {len(changed)} column name(s) to snake_case"
    return df, "🔧 Column names: already clean"
