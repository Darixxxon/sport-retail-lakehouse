select
    cast(strftime(inv.snapshot_date, '%Y%m%d') as integer) as date_key,
    p.product_sk,
    s.store_key,
    inv.stock_quantity,
    inv.reorder_point,
    inv.is_stockout
from {{ ref('stg_inventory') }} inv
inner join {{ ref('dim_products') }} p
    on inv.product_id = p.product_id
    and inv.snapshot_date between p.valid_from and p.valid_to
inner join {{ ref('dim_stores') }} s
    on inv.store_id = s.store_id