from datetime import datetime, time
import numpy as np
import pandas as pd

from src.generator.config import GeneratorConfig, TRANSACTIONS_TYPES, STORE_FORMATS, SEASONALITY_WEIGHTS, \
    SALES_HEADERS_COLUMNS, SALES_ITEMS_COLUMNS, INVENTORY_COLUMNS


def generate_sales(
    config: GeneratorConfig,
    rng: np.random.Generator,
    stores_df: pd.DataFrame,
    products_df: pd.DataFrame,
    promotions_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate realistic POS/E-commerce headers and line items using vectorized NumPy/Pandas."""
    # 1. Generowanie nagłówków paragonów (sales_headers)
    start_dt = datetime.combine(config.start_date, time.min)
    end_dt = datetime.combine(config.end_date, time.max)
    total_seconds = int((end_dt - start_dt).total_seconds()) + 1

    random_seconds = rng.integers(0, total_seconds, size=config.num_transactions)
    timestamps = pd.to_datetime(start_dt) + pd.to_timedelta(random_seconds, unit="s")

    # Wagi ruchu zależne od formatu sklepu (Megastore > Retail Park > City)
    store_weights = stores_df["store_format"].map(
        lambda fmt: STORE_FORMATS[fmt]["traffic_weight"]
    ).to_numpy(dtype=float)
    store_weights = store_weights / store_weights.sum()

    headers_df = pd.DataFrame(
        {
            "transaction_id": [f"TRX-{i + 1:06d}" for i in range(config.num_transactions)],
            "transaction_timestamp": timestamps,
            "store_id": rng.choice(stores_df["store_id"].to_numpy(), size=config.num_transactions, p=store_weights),
            "channel": rng.choice(TRANSACTIONS_TYPES["channel"], size=config.num_transactions, p=[0.65, 0.25, 0.10]),
            "payment_method": rng.choice(TRANSACTIONS_TYPES["payment_method"], size=config.num_transactions, p=[0.50, 0.30, 0.12, 0.08]),
            "basket_promotion_id": None,
        }
    )
    headers_df = headers_df.sort_values("transaction_timestamp").reset_index(drop=True)
    headers_df["transaction_id"] = [f"TRX-{i + 1:06d}" for i in range(len(headers_df))]

    # 2. Rozwinięcie paragonów na pojedyncze pozycje (1..5 sztuk na paragon -> ~126k wierszy)
    items_per_trx = rng.integers(1, 6, size=len(headers_df))
    expanded_headers = headers_df.loc[headers_df.index.repeat(items_per_trx)].reset_index(drop=True)
    expanded_headers["trx_date"] = expanded_headers["transaction_timestamp"].dt.date
    expanded_headers["trx_month"] = expanded_headers["transaction_timestamp"].dt.month

    # 3. Przypisanie produktów z uwzględnieniem sezonowości miesięcznej
    unique_products = products_df[["product_id", "sport"]].drop_duplicates().reset_index(drop=True)
    assigned_product_ids = np.empty(len(expanded_headers), dtype=object)

    for month in range(1, 13):
        month_mask = (expanded_headers["trx_month"] == month).to_numpy()
        count_in_month = int(month_mask.sum())
        if count_in_month == 0:
            continue

        prod_weights = unique_products["sport"].map(
            lambda s: SEASONALITY_WEIGHTS[s][month - 1]
        ).to_numpy(dtype=float)
        prod_weights = prod_weights / prod_weights.sum()

        assigned_product_ids[month_mask] = rng.choice(
            unique_products["product_id"].to_numpy(),
            size=count_in_month,
            p=prod_weights,
        )

    items_work = pd.DataFrame(
        {
            "sales_item_id": [f"ITM-{i + 1:08d}" for i in range(len(expanded_headers))],
            "transaction_id": expanded_headers["transaction_id"],
            "trx_date": expanded_headers["trx_date"],
            "product_id": assigned_product_ids,
            "quantity": rng.choice([1, 2, 3, 4], size=len(expanded_headers), p=[0.65, 0.22, 0.09, 0.04]),
        }
    )

    # 4. Dopasowanie historycznej ceny katalogowej (SCD Type 2) obowiązującej w dniu zakupu
    prod_versions = products_df[
        ["product_id", "base_price", "is_discountable", "effective_from", "effective_to"]
    ].copy()
    prod_versions["effective_to_filled"] = prod_versions["effective_to"].fillna(config.end_date)

    merged_items = items_work.merge(prod_versions, on="product_id", how="left")
    valid_version_mask = (
        (merged_items["trx_date"] >= merged_items["effective_from"])
        & (merged_items["trx_date"] <= merged_items["effective_to_filled"])
    )
    items_work = merged_items[valid_version_mask].drop_duplicates(subset=["sales_item_id"]).reset_index(drop=True)
    items_work = items_work.rename(columns={"base_price": "unit_list_price"})

    # 5. Przypisanie promocji produktowych (ITEM)
    items_work["item_promotion_id"] = None
    items_work["item_discount_amount"] = 0.0

    item_promos = promotions_df[promotions_df["promo_scope"] == "ITEM"]
    for _, promo in item_promos.iterrows():
        eligible_mask = (
            items_work["is_discountable"]
            & items_work["item_promotion_id"].isna()
            & (items_work["trx_date"] >= promo["start_date"])
            & (items_work["trx_date"] <= promo["end_date"])
            & (rng.random(len(items_work)) < 0.25)  # 25% kwalifikujących się pozycji łapie promocję
        )
        items_work.loc[eligible_mask, "item_promotion_id"] = promo["promotion_id"]
        items_work.loc[eligible_mask, "item_discount_amount"] = (
            items_work.loc[eligible_mask, "quantity"]
            * items_work.loc[eligible_mask, "unit_list_price"]
            * promo["discount_value"]
        ).round(2)

    # 6. Przypisanie kuponów koszykowych (BASKET) w headers_df na podstawie wartości koszyka
    items_work["line_after_item_discount"] = (
        items_work["quantity"] * items_work["unit_list_price"] - items_work["item_discount_amount"]
    )
    basket_totals = items_work.groupby("transaction_id")["line_after_item_discount"].sum()

    headers_df["basket_total"] = headers_df["transaction_id"].map(basket_totals).fillna(0.0)
    headers_df["trx_date"] = headers_df["transaction_timestamp"].dt.date

    basket_promos = promotions_df[promotions_df["promo_scope"] == "BASKET"]
    for _, promo in basket_promos.iterrows():
        eligible_trx = (
            headers_df["basket_promotion_id"].isna()
            & (headers_df["trx_date"] >= promo["start_date"])
            & (headers_df["trx_date"] <= promo["end_date"])
            & (headers_df["basket_total"] >= promo["min_basket_amount"])
            & (rng.random(len(headers_df)) < 0.15)  # 15% kwalifikujących się koszyków używa kuponu
        )
        headers_df.loc[eligible_trx, "basket_promotion_id"] = promo["promotion_id"]

    return (
        headers_df[SALES_HEADERS_COLUMNS],
        items_work[SALES_ITEMS_COLUMNS],
    )


def generate_inventory(
    config: GeneratorConfig,
    rng: np.random.Generator,
    stores_df: pd.DataFrame,
    products_df: pd.DataFrame,
    sales_headers_df: pd.DataFrame,
    sales_items_df: pd.DataFrame,
) -> pd.DataFrame:
    """Simulate daily WMS stock levels driven by actual daily sales and restock lead times."""
    all_dates = pd.date_range(config.start_date, config.end_date, freq="D").date
    store_ids = stores_df["store_id"].to_numpy()
    product_ids = products_df["product_id"].drop_duplicates().to_numpy()

    # Wyliczenie dziennej sprzedaży per (data, sklep, produkt)
    sales_with_date = sales_items_df[["transaction_id", "product_id", "quantity"]].merge(
        sales_headers_df[["transaction_id", "store_id", "transaction_timestamp"]],
        on="transaction_id",
        how="inner",
    )
    sales_with_date["snapshot_date"] = sales_with_date["transaction_timestamp"].dt.date
    daily_sold = (
        sales_with_date.groupby(["snapshot_date", "store_id", "product_id"])["quantity"]
        .sum()
        .unstack(fill_value=0)
    )

    num_days = len(all_dates)
    num_pairs = len(store_ids) * len(product_ids)

    # Siatka par (store_id, product_id)
    pair_index = pd.MultiIndex.from_product([store_ids, product_ids], names=["store_id", "product_id"])
    full_grid = pd.MultiIndex.from_product(
        [all_dates, store_ids, product_ids], names=["snapshot_date", "store_id", "product_id"]
    )

    # Macierz dziennej sprzedaży: kształt (num_days, num_pairs)
    sold_series = (
        sales_with_date.groupby(["snapshot_date", "store_id", "product_id"])["quantity"]
        .sum()
        .reindex(full_grid, fill_value=0)
    )
    sold_matrix = sold_series.to_numpy().reshape(num_days, num_pairs)

    # Inicjalizacja stanów magazynowych i progów uzupełnienia (reorder_threshold)
    reorder_thresholds = rng.integers(5, 16, size=num_pairs)
    stock_matrix = np.zeros((num_days, num_pairs), dtype=int)
    current_stock = reorder_thresholds * rng.integers(2, 5, size=num_pairs)
    pending_delivery_day = np.full(num_pairs, -1, dtype=int)
    pending_delivery_qty = np.zeros(num_pairs, dtype=int)

    # Symulacja dzień po dniu na wektorach par (731 iteracji na macierzy ~2160 elementów -> < 0.1s!)
    for day_idx in range(num_days):
        # 1. Przyjęcie zaplanowanych dostaw na dziś
        arriving_mask = pending_delivery_day == day_idx
        current_stock[arriving_mask] += pending_delivery_qty[arriving_mask]
        pending_delivery_day[arriving_mask] = -1
        pending_delivery_qty[arriving_mask] = 0

        # 2. Odjęcie dzisiejszej sprzedaży (nie schodzimy poniżej 0)
        current_stock = np.maximum(0, current_stock - sold_matrix[day_idx])
        stock_matrix[day_idx] = current_stock

        # 3. Zamówienie uzupełnienia, jeśli stan spadł poniżej progu i nie ma dostawy w drodze
        need_restock = (current_stock <= reorder_thresholds) & (pending_delivery_day == -1)
        if np.any(need_restock):
            lead_times = rng.integers(2, 6, size=int(need_restock.sum()))  # 2-5 dni opóźnienia -> tworzy stock-outy!
            pending_delivery_day[need_restock] = day_idx + lead_times
            pending_delivery_qty[need_restock] = reorder_thresholds[need_restock] * 3

    # Złożenie wynikowego DataFrame
    repeated_dates = np.repeat(all_dates, num_pairs)
    tiled_stores = np.tile(pair_index.get_level_values(0).to_numpy(), num_days)
    tiled_products = np.tile(pair_index.get_level_values(1).to_numpy(), num_days)
    tiled_thresholds = np.tile(reorder_thresholds, num_days)

    inventory_df = pd.DataFrame(
        {
            "snapshot_date": repeated_dates,
            "store_id": tiled_stores,
            "product_id": tiled_products,
            "stock_on_hand": stock_matrix.ravel(),
            "reorder_threshold": tiled_thresholds,
        }
    )
    return inventory_df[INVENTORY_COLUMNS]