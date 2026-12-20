select
    sales_item_id,
    transaction_id,
    product_id,
    cast(quantity as integer) as quantity,
    cast(unit_list_price as decimal(10, 2)) as unit_list_price,
    item_promotion_id,
    cast(coalesce(item_discount_amount, 0) as decimal(10, 2)) as item_discount_amount
from {{ source('silver', 'sales_items') }}