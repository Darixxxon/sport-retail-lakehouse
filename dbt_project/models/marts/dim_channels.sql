select
    row_number() over (order by channel_name, payment_method) as channel_key,
    channel_name,
    payment_method
from (
    select distinct
        channel_name,
        payment_method
    from {{ ref('stg_sales_headers') }}
)