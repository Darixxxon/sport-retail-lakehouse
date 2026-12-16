import numpy as np

from src.generator.anomalies import inject_anomalies
from src.generator.config import GeneratorConfig
from src.generator.master_data import generate_stores, generate_products, generate_promotions
from src.generator.transactions import generate_sales, generate_inventory


def main():
    config = GeneratorConfig()
    rng = np.random.default_rng(config.seed)

    stores_df = generate_stores(config, rng)
    products_df = generate_products(config, rng)
    promotions_df = generate_promotions(config, rng)
    sales_headers_df, sales_items_df = generate_sales(config, rng, stores_df, products_df, promotions_df)
    inventory_df = generate_inventory(config, rng, stores_df, products_df, sales_headers_df, sales_items_df)
    print("Data generation completed.")

    a_config = config.anomalies
    stores_df, products_df, sales_headers_df, sales_items_df = inject_anomalies(a_config, rng, stores_df, products_df, sales_headers_df, sales_items_df)
    print("Anomalies injected.")

    config.output_dir.mkdir(parents=True, exist_ok=True)
    stores_df.to_csv(config.output_dir / "raw_stores.csv", index=False)
    print(f"Stores saved to {config.output_dir / 'raw_stores.csv'} with {stores_df.shape[0]} rows.")
    products_df.to_csv(config.output_dir / "raw_products.csv", index=False)
    print(f"Products saved to {config.output_dir / 'raw_products.csv'} with {products_df.shape[0]} rows.")
    promotions_df.to_csv(config.output_dir / "raw_promotions.csv", index=False)
    print(f"Promotions saved to {config.output_dir / 'raw_promotions.csv'} with {promotions_df.shape[0]} rows.")
    sales_headers_df.to_csv(config.output_dir / "raw_sales_headers.csv", index=False)
    print(f"Sales headers saved to {config.output_dir / 'raw_sales_headers.csv'} with {sales_headers_df.shape[0]} rows.")
    sales_items_df.to_csv(config.output_dir / "raw_sales_items.csv", index=False)
    print(f"Sales items saved to {config.output_dir / 'raw_sales_items.csv'} with {sales_items_df.shape[0]} rows.")
    inventory_df.to_csv(config.output_dir / "raw_wms_inventory.csv", index=False)
    print(f"Inventory saved to {config.output_dir / 'raw_wms_inventory.csv'} with {inventory_df.shape[0]} rows.")
    print("Data saved to CSV.")


if __name__ == "__main__":
    main()