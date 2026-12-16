import numpy as np
import pandas as pd

from src.generator.config import AnomalyConfig


def _duplicate_rows(
        df: pd.DataFrame,
        duplicate_rate: float,
        rng: np.random.Generator,
) -> pd.DataFrame:
    if df.empty or duplicate_rate <= 0:
        return df.copy()

    to_duplicate = rng.random(len(df)) < duplicate_rate
    duplicated_df = df.loc[to_duplicate]
    combined = pd.concat([df, duplicated_df], axis=0, ignore_index=True)

    shuffled_indices = rng.permutation(len(combined))
    return combined.iloc[shuffled_indices].reset_index(drop=True)


def _invalid_quantity(
        s: pd.Series,
        invalid_rate: float,
        rng: np.random.Generator,
) -> pd.Series:
    if s.empty or invalid_rate <= 0:
        return s.copy()

    to_invalidate = rng.random(len(s)) < invalid_rate
    invalid_values = rng.choice([0, -1], size=to_invalidate.sum(), p=[0.7, 0.3])
    s_invalidated = s.copy()
    s_invalidated.loc[to_invalidate] = invalid_values
    return s_invalidated


def _orphan_keys(
        s: pd.Series,
        invalid_rate: float,
        rng: np.random.Generator,
        prefix: str = "PRD",
) -> pd.Series:
    if s.empty or invalid_rate <= 0:
        return s.copy()

    to_orphan = rng.random(len(s)) < invalid_rate
    num_orphans = int(to_orphan.sum())
    if num_orphans == 0:
        return s.copy()

    fake_ids = rng.integers(9000, 10000, size=num_orphans)
    s_orphaned = s.copy()
    s_orphaned.loc[to_orphan] = [f"{prefix}-{fid:04d}" for fid in fake_ids]
    return s_orphaned


def _null_values(
        s: pd.Series,
        invalid_rate: float,
        rng: np.random.Generator
) -> pd.Series:
    if s.empty or invalid_rate <= 0:
        return s.copy()

    to_null = rng.random(len(s)) < invalid_rate
    s_nullified = s.copy()
    s_nullified.loc[to_null] = np.nan
    return s_nullified


def _dirty_strings(
        s: pd.Series,
        invalid_rate: float,
        rng: np.random.Generator
) -> pd.Series:
    if s.empty or invalid_rate <= 0:
        return s.copy()

    to_dirty = rng.random(len(s)) < invalid_rate
    num_dirty = int(to_dirty.sum())
    if num_dirty == 0:
        return s.copy()

    s_dirty = s.copy()
    target = s_dirty.loc[to_dirty].astype(str)

    # Połowa na małe litery ze spacjami, połowa na WIELKIE litery ze spacjami
    lower_mask = rng.random(num_dirty) < 0.5
    transformed = np.where(
        lower_mask,
        "  " + target.str.lower() + " ",
        target.str.upper() + "  ",
    )
    s_dirty.loc[to_dirty] = transformed
    return s_dirty


def inject_anomalies(
        config: AnomalyConfig,
        rng: np.random.Generator,
        stores_df: pd.DataFrame,
        products_df: pd.DataFrame,
        sales_headers_df: pd.DataFrame,
        sales_items_df: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Inject intentional data quality issues into the raw data."""
    stores_df = stores_df.copy()
    products_df = products_df.copy()
    sales_headers_df = sales_headers_df.copy()
    sales_items_df = sales_items_df.copy()

    stores_df["region"] = _null_values(stores_df["region"], config.null_rate, rng)
    products_df["category"] = _dirty_strings(products_df["category"], config.dirty_string_rate, rng)
    sales_headers_df["payment_method"] = _null_values(sales_headers_df["payment_method"], config.null_rate, rng)
    sales_headers_df["channel"] = _dirty_strings(sales_headers_df["channel"], config.dirty_string_rate, rng)
    sales_items_df["quantity"] = _invalid_quantity(sales_items_df["quantity"], config.invalid_qty_rate, rng)
    sales_items_df["product_id"] = _orphan_keys(sales_items_df["product_id"], config.orphan_key_rate, rng)
    sales_items_df = _duplicate_rows(sales_items_df, config.duplicate_rate, rng)
    return stores_df, products_df, sales_headers_df, sales_items_df