"""
Data quality checks for NBA fantasy player datasets.

These functions validate that player projection/stat datasets contain the
columns required by the scoring model before rankings are calculated.
"""

from __future__ import annotations

import pandas as pd


REQUIRED_SCORING_COLUMNS = [
    "player",
    "pts",
    "reb",
    "ast",
    "stl",
    "blk",
    "threes",
    "fg_pct",
    "fga",
    "ft_pct",
    "fta",
    "to",
]

NUMERIC_SCORING_COLUMNS = [
    "pts",
    "reb",
    "ast",
    "stl",
    "blk",
    "threes",
    "fg_pct",
    "fga",
    "ft_pct",
    "fta",
    "to",
]

PERCENTAGE_COLUMNS = [
    "fg_pct",
    "ft_pct",
]

NON_NEGATIVE_COLUMNS = [
    "pts",
    "reb",
    "ast",
    "stl",
    "blk",
    "threes",
    "fga",
    "fta",
    "to",
]


def get_missing_columns(df: pd.DataFrame, required_columns: list[str] | None = None) -> list[str]:
    """
    Return required columns that are missing from a dataframe.
    """
    if required_columns is None:
        required_columns = REQUIRED_SCORING_COLUMNS

    return [col for col in required_columns if col not in df.columns]


def validate_required_columns(
    df: pd.DataFrame,
    required_columns: list[str] | None = None,
) -> None:
    """
    Raise a ValueError if required columns are missing.
    """
    missing_columns = get_missing_columns(df, required_columns)

    if missing_columns:
        missing = ", ".join(missing_columns)
        raise ValueError(f"Missing required columns: {missing}")


def validate_numeric_columns(
    df: pd.DataFrame,
    numeric_columns: list[str] | None = None,
) -> None:
    """
    Raise a TypeError if scoring columns are not numeric.
    """
    if numeric_columns is None:
        numeric_columns = NUMERIC_SCORING_COLUMNS

    invalid_columns = []

    for col in numeric_columns:
        if col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):
            invalid_columns.append(col)

    if invalid_columns:
        invalid = ", ".join(invalid_columns)
        raise TypeError(f"Columns must be numeric: {invalid}")


def validate_no_missing_values(
    df: pd.DataFrame,
    required_columns: list[str] | None = None,
) -> None:
    """
    Raise a ValueError if required scoring columns contain missing values.
    """
    if required_columns is None:
        required_columns = REQUIRED_SCORING_COLUMNS

    columns_to_check = [col for col in required_columns if col in df.columns]
    missing_counts = df[columns_to_check].isna().sum()
    missing_counts = missing_counts[missing_counts > 0]

    if not missing_counts.empty:
        details = ", ".join(
            f"{col}: {count}" for col, count in missing_counts.items()
        )
        raise ValueError(f"Missing values found in required columns: {details}")


def validate_percentage_ranges(
    df: pd.DataFrame,
    percentage_columns: list[str] | None = None,
) -> None:
    """
    Raise a ValueError if fg_pct/ft_pct fall outside the valid 0-1 range.
    """
    if percentage_columns is None:
        percentage_columns = PERCENTAGE_COLUMNS

    invalid_details = []

    for col in percentage_columns:
        if col not in df.columns:
            continue

        out_of_range = df[col].dropna()
        out_of_range = out_of_range[(out_of_range < 0) | (out_of_range > 1)]

        if not out_of_range.empty:
            invalid_details.append(f"{col}: {len(out_of_range)} row(s)")

    if invalid_details:
        details = ", ".join(invalid_details)
        raise ValueError(f"Percentage columns outside 0-1 range: {details}")


def validate_non_negative_stats(
    df: pd.DataFrame,
    non_negative_columns: list[str] | None = None,
) -> None:
    """
    Raise a ValueError if counting/volume stat columns contain negative values.
    """
    if non_negative_columns is None:
        non_negative_columns = NON_NEGATIVE_COLUMNS

    invalid_details = []

    for col in non_negative_columns:
        if col not in df.columns:
            continue

        negative_values = df[col].dropna()
        negative_values = negative_values[negative_values < 0]

        if not negative_values.empty:
            invalid_details.append(f"{col}: {len(negative_values)} row(s)")

    if invalid_details:
        details = ", ".join(invalid_details)
        raise ValueError(f"Negative values found in counting/volume columns: {details}")


def validate_player_scoring_input(df: pd.DataFrame) -> None:
    """
    Run all validation checks needed before scoring players.
    """
    validate_required_columns(df)
    validate_numeric_columns(df)
    validate_no_missing_values(df)
    validate_percentage_ranges(df)
    validate_non_negative_stats(df)