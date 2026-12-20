select
    transaction_id,
    cast(transaction_timestamp as timestamp) as transaction_timestamp,
    cast(transaction_timestamp as date) as transaction_date,
    store_id,
    channel as channel_name,
    payment_method,
    basket_promotion_id
from {{ source('silver', 'sales_headers') }}