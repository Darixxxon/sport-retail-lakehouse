from datetime import date
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AnomalyConfig:
    """Configuration for intentional data quality issues injected into raw data."""
    duplicate_rate: float = 0.015
    null_rate: float = 0.02
    invalid_qty_rate: float = 0.01
    orphan_key_rate: float = 0.005
    dirty_string_rate: float = 0.03

@dataclass(frozen=True)
class GeneratorConfig:
    """Main simulation parameters for synthetic ERP, POS, and WMS raw data."""
    seed: int = 42
    start_date: date = date(2024, 1, 1)
    end_date: date = date(2025, 12, 31)

    store_opened_start_date: date = date(2000, 1, 1)
    store_opened_end_date: date = date(2020, 12, 31)

    product_opened_start_date: date = date(2000, 1, 1)
    product_opened_end_date: date = date(2023, 12, 31)

    num_stores: int = 12
    num_unique_products: int = 180
    num_unique_promotions: int = 12
    num_transactions: int = 42_000
    price_change_product_ratio: float = 0.20

    output_dir: Path = Path("data/raw")
    anomalies: AnomalyConfig = field(default_factory=AnomalyConfig)



PRODUCT_COLUMNS: list[str] = [
    "product_id",
    "product_name",
    "sport",
    "category",
    "brand",
    "is_own_brand",
    "base_price",
    "unit_cost",
    "is_discountable",
    "effective_from",
    "effective_to"
]

MODEL_SERIES = ["100", "500", "900", "Pro", "Light", "Ultra", "XT", "Air"]

# Katalog domenowy sportów, kategorii, marek oraz widełek cenowych (PLN)
SPORT_CATALOG: dict[str, dict[str, Any]] = {
    "Turystyka": {
        "categories": ["Namioty", "Plecaki", "Obuwie trekkingowe", "Śpiwory"],
        "own_brands": ["Quechua", "Forclaz"],
        "external_brands": ["Salomon", "The North Face"],
        "price_range": (60.0, 950.0),
    },
    "Rowery": {
        "categories": ["Rowery górskie", "Rowery szosowe", "Kaski", "Akcesoria rowerowe"],
        "own_brands": ["Rockrider", "Van Rysel", "Btwin"],
        "external_brands": ["Shimano", "Giro"],
        "price_range": (45.0, 4500.0),
    },
    "Fitness": {
        "categories": ["Hantle i odważniki", "Odzież fitness", "Maty treningowe", "Sprzęt cardio"],
        "own_brands": ["Domyos", "Nyamba"],
        "external_brands": ["Nike", "Under Armour"],
        "price_range": (30.0, 1800.0),
    },
    "Sporty zimowe": {
        "categories": ["Narty", "Kurtki narciarskie", "Gogle", "Rękawice zimowe"],
        "own_brands": ["Wedze", "Dreamscape"],
        "external_brands": ["Rossignol", "Atomic"],
        "price_range": (50.0, 2400.0),
    },
    "Bieganie": {
        "categories": ["Buty biegowe", "Odzież biegowa", "Zegarki i akcesoria"],
        "own_brands": ["Kiprun", "Kalenji"],
        "external_brands": ["Asics", "Garmin"],
        "price_range": (40.0, 1200.0),
    },
    "Pływanie": {
        "categories": ["Stroje kąpielowe", "Okularki pływackie", "Ręczniki z mikrofibry"],
        "own_brands": ["Nabaiji", "Olaian"],
        "external_brands": ["Arena", "Speedo"],
        "price_range": (25.0, 350.0),
    },
}

# Miesięczne wagi sezonowości (indeks 0 = Styczeń, indeks 11 = Grudzień)
SEASONALITY_WEIGHTS: dict[str, list[float]] = {
    "Turystyka":     [0.4, 0.5, 0.8, 1.2, 1.6, 1.9, 2.0, 1.8, 1.1, 0.7, 0.5, 0.5],
    "Rowery":        [0.3, 0.4, 0.9, 1.5, 1.9, 2.0, 1.8, 1.6, 1.1, 0.6, 0.3, 0.3],
    "Fitness":       [1.8, 1.5, 1.2, 1.0, 0.9, 0.8, 0.7, 0.8, 1.3, 1.2, 1.1, 1.0],
    "Sporty zimowe": [2.0, 1.7, 0.8, 0.2, 0.1, 0.1, 0.1, 0.1, 0.3, 0.8, 1.5, 2.2],
    "Bieganie":      [1.1, 1.1, 1.4, 1.6, 1.5, 1.3, 1.1, 1.2, 1.5, 1.3, 0.9, 0.8],
    "Pływanie":      [0.8, 0.8, 0.9, 1.1, 1.5, 1.9, 2.1, 1.9, 1.0, 0.8, 0.8, 0.8],
}

STORE_COLUMNS: list[str] = [
    "store_id",
    "store_name",
    "city",
    "region",
    "postal_code",
    "store_format",
    "area_sqm",
    "opened_date"
]

# Formaty sklepów: zakres powierzchni (m2) oraz względna waga wolumenu sprzedaży
STORE_FORMATS: dict[str, dict[str, Any]] = {
    "Megastore":   {"area_range": (3500, 6000), "traffic_weight": 3.5},
    "Retail Park": {"area_range": (1800, 3400), "traffic_weight": 2.0},
    "City":        {"area_range": (600, 1200),  "traffic_weight": 1.0},
}

# Polskie lokalizacje sklepów (miasto, region, prefiks kodu pocztowego)
STORE_LOCATIONS: list[tuple[str, str, str]] = [
    ("Warszawa", "Mazowieckie", "02-"),
    ("Gdańsk", "Pomorskie", "80-"),
    ("Gdynia", "Pomorskie", "81-"),
    ("Kraków", "Małopolskie", "31-"),
    ("Wrocław", "Dolnośląskie", "53-"),
    ("Poznań", "Wielkopolskie", "61-"),
    ("Katowice", "Śląskie", "40-"),
    ("Łódź", "Łódzkie", "90-"),
    ("Szczecin", "Zachodniopomorskie", "71-"),
    ("Lublin", "Lubelskie", "20-"),
    ("Bydgoszcz", "Kujawsko-Pomorskie", "85-"),
    ("Białystok", "Podlaskie", "15-"),
]

PROMOTIONS_COLUMNS: list[str] = [
    "promotion_id",
    "promotion_name",
    "promo_scope",
    "discount_type",
    "discount_value",
    "min_basket_amount",
    "start_date",
    "end_date"
]

PROMOTIONS_TYPES: dict[str, list[Any]] = {
    "promo_scope": ["ITEM", "BASKET"],
    "seasonality": ["WINTER", "SPRING", "SUMMER", "AUTUMN"],
    "discount_type": ["PERCENTAGE", "FIXED"],
    "PERCENTAGE_VALUE": [0.1, 0.2, 0.3],
    "PERCENTAGE_MINIMUM": [100, 200, 300],
    "FIXED_VALUE": [10, 20, 30, 40, 50],
    "FIXED_MINIMUM": [100, 200, 300, 400, 500],
}

SALES_HEADERS_COLUMNS: list[str] = [
    "transaction_id",
    "transaction_timestamp",
    "store_id",
    "channel",
    "payment_method",
    "basket_promotion_id"
]

TRANSACTIONS_TYPES: dict[str, list[Any]] = {
    "channel": ["POS", "Online", "Click & Collect"],
    "payment_method": ["Cash", "Card", "BLIK", "Transfer"],
}

SALES_ITEMS_COLUMNS: list[str] = [
    "sales_item_id",
    "transaction_id",
    "product_id",
    "quantity",
    "unit_list_price",
    "item_promotion_id",
    "item_discount_amount"
]

INVENTORY_COLUMNS: list[str] = [
    "snapshot_date",
    "store_id",
    "product_id",
    "stock_on_hand",
    "reorder_threshold",
]