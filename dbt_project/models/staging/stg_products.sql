select
    product_id,
    product_name,
    sport,
    category,
    brand,
    cast(is_own_brand as boolean) as is_own_brand,
    cast(base_price as decimal(10, 2)) as base_price,
    cast(unit_cost as decimal(10, 2)) as unit_cost,
    cast(is_discountable as boolean) as is_discountable,
    cast(effective_from as date) as valid_from,
    cast(effective_to as date) as valid_to,
    case
        when cast(effective_to as date) = date '2099-12-31' then true
        else false
    end as is_current
from {{ source('silver', 'products') }}