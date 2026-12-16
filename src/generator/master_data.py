from datetime import date, timedelta

import numpy as np
import pandas as pd

from .config import GeneratorConfig, STORE_LOCATIONS, STORE_FORMATS, STORE_COLUMNS, SPORT_CATALOG, MODEL_SERIES, \
    PRODUCT_COLUMNS, PROMOTIONS_COLUMNS, PROMOTIONS_TYPES


def _random_date(
        rng: np.random.Generator,
        start_date: date,
        end_date: date,
) -> date:
    days_range = (end_date - start_date).days + 1
    return start_date + timedelta(days=int(rng.integers(0, days_range)))


def _random_price(
        rng: np.random.Generator,
        min_price: float,
        max_price: float,
):
    return float(rng.uniform(min_price, max_price))


def generate_stores(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    store_formats = tuple(STORE_FORMATS.keys())
    store_records = []

    for store_id in range(config.num_stores):
        city, region, postal_code_prefix = STORE_LOCATIONS[store_id % len(STORE_LOCATIONS)]
        store_format = store_formats[store_id % len(store_formats)]
        min_area_sqm, max_area_sqm = STORE_FORMATS[store_format]["area_range"]

        store_records.append(
            {
                "store_id": f"STR-{store_id + 1:03d}",
                "store_name": f"Sport Retail {city} ({store_format})",
                "city": city,
                "region": region,
                "postal_code": f"{postal_code_prefix}{rng.integers(100, 999)}",
                "store_format": store_format,
                "area_sqm": int(rng.integers(min_area_sqm, max_area_sqm)),
                "opened_date": _random_date(rng, config.store_opened_start_date, config.store_opened_end_date),
            }
        )

    return pd.DataFrame(store_records, columns=STORE_COLUMNS)


def generate_products(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    sport_domains = tuple(SPORT_CATALOG.keys())
    product_records = []

    for product_id in range(config.num_unique_products):
        sport_domain = sport_domains[product_id % len(sport_domains)]
        category = SPORT_CATALOG[sport_domain]["categories"][
            product_id % len(SPORT_CATALOG[sport_domain]["categories"])]
        series = MODEL_SERIES[product_id % len(MODEL_SERIES)]
        is_own_brand, brands = (True, "own_brands") if rng.random() < 0.65 else (False, "external_brands")
        brand = SPORT_CATALOG[sport_domain][brands][product_id % len(SPORT_CATALOG[sport_domain][brands])]
        min_price, max_price = SPORT_CATALOG[sport_domain]["price_range"]
        base_price = round(_random_price(rng, min_price, max_price), 2)
        cost_ratio = rng.uniform(0.40, 0.55) if is_own_brand else rng.uniform(0.60, 0.75)
        unit_cost = round(base_price * cost_ratio, 2)
        is_discountable = rng.random() < 0.9
        outdated = rng.random() < config.price_change_product_ratio
        effective_from = _random_date(rng, config.product_opened_start_date, config.product_opened_end_date)
        effective_to = None if not outdated else _random_date(rng, config.start_date + timedelta(days=60),
                                                              config.end_date - timedelta(days=60))

        product_records.append(
            {
                "product_id": f"PRD-{product_id + 1:04d}",
                "product_name": f"{brand} {category} {series} #{product_id + 1}",
                "sport": sport_domain,
                "category": category,
                "brand": brand,
                "is_own_brand": is_own_brand,
                "base_price": base_price,
                "unit_cost": unit_cost,
                "is_discountable": is_discountable,
                "effective_from": effective_from,
                "effective_to": effective_to,
            }
        )

        if outdated:
            product_records.append(
                {
                    "product_id": f"PRD-{product_id + 1:04d}",
                    "product_name": f"{brand} {category} {series} #{product_id + 1}",
                    "sport": sport_domain,
                    "category": category,
                    "brand": brand,
                    "is_own_brand": is_own_brand,
                    "base_price": round(base_price * 1.15, 2),
                    "unit_cost": round(unit_cost * 1.15, 2),
                    "is_discountable": is_discountable,
                    "effective_from": effective_to + timedelta(days=1),
                    "effective_to": None,
                }
            )

    return pd.DataFrame(product_records, columns=PRODUCT_COLUMNS)


def generate_promotions(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    promotions_records = []

    for promotion_id in range(config.num_unique_promotions):
        promo_scope = str(rng.choice(PROMOTIONS_TYPES["promo_scope"]))
        # Rabaty na pojedynczy produkt (ITEM) robimy jako procentowe, żeby uniknąć ujemnych cen
        discount_type = "PERCENTAGE" if promo_scope == "ITEM" else str(rng.choice(PROMOTIONS_TYPES["discount_type"]))
        season = str(rng.choice(PROMOTIONS_TYPES["seasonality"]))

        value = float(rng.choice(PROMOTIONS_TYPES[f"{discount_type}_VALUE"]))
        minimum = 0.0 if promo_scope == "ITEM" else float(rng.choice(PROMOTIONS_TYPES[f"{discount_type}_MINIMUM"]))

        date_start = _random_date(rng, config.start_date, config.end_date - timedelta(days=90))
        date_end = _random_date(rng, date_start + timedelta(days=30), config.end_date)

        label_val = f"{int(value * 100)}%" if discount_type == "PERCENTAGE" else f"{int(value)} PLN"
        promotions_records.append(
            {
                "promotion_id": f"PRO-{promotion_id + 1:03d}",
                "promotion_name": f"{season} {promo_scope} -{label_val}",
                "promo_scope": promo_scope,
                "discount_type": discount_type,
                "discount_value": value,
                "min_basket_amount": minimum,
                "start_date": date_start,
                "end_date": date_end,
            }
        )

    return pd.DataFrame(promotions_records, columns=PROMOTIONS_COLUMNS)
