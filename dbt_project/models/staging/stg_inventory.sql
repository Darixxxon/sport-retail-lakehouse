select
    cast(snapshot_date as date) as snapshot_date,
    store_id,
    product_id,
    cast(stock_on_hand as integer) as stock_quantity,
    cast(reorder_threshold as integer) as reorder_point,
    case
        when cast(stock_on_hand as integer) <= 0 then true
        else false
    end as is_stockout
from {{ source('silver', 'inventory') }}