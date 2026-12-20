select
    row_number() over (order by product_id, valid_from) as product_sk,
    product_id,
    product_name,
    sport,
    category,
    brand,
    is_own_brand,
    base_price,
    unit_cost,
    is_discountable,
    valid_from,
    valid_to,
    is_current
from {{ ref('stg_products') }}