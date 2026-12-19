select
    promotion_id,
    promotion_name,
    promo_scope,
    discount_type,
    cast(discount_value as decimal(10, 2)) as discount_value,
    cast(min_basket_amount as decimal(10, 2)) as min_basket_amount,
    cast(start_date as date) as start_date,
    cast(end_date as date) as end_date
from {{ source('silver', 'promotions') }}