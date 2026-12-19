select
    row_number() over (order by store_id) as store_key,
    store_id,
    store_name,
    city,
    region,
    postal_code,
    store_format,
    area_sqm,
    opened_date
from {{ ref('stg_stores') }}