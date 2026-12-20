SELECT
    store_id,
    store_name,
    city,
    region,
    postal_code,
    store_format,
    cast(area_sqm as integer) as area_sqm,
    cast(opened_date as date) as opened_date
from {{ source('silver', 'stores') }}