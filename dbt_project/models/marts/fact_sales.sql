with items as (
    select * from {{ ref('stg_sales_items') }}
),

headers as (
    select * from {{ ref('stg_sales_headers') }}
),

products as (
    select * from {{ ref('dim_products') }}
),

stores as (
    select * from {{ ref('dim_stores') }}
),

promotions as (
    select * from {{ ref('dim_promotions') }}
),

channels as (
    select * from {{ ref('dim_channels') }}
)

select
    i.sales_item_id,
    i.transaction_id,
    cast(strftime(h.transaction_date, '%Y%m%d') as integer) as date_key,
    p.product_sk,
    s.store_key,
    coalesce(pr.promotion_key, 0) as promotion_key,
    c.channel_key,
    i.quantity,
    i.unit_list_price,
    p.unit_cost,
    i.item_discount_amount as discount_amount,
    cast((i.quantity * i.unit_list_price) - i.item_discount_amount as decimal(12, 2)) as net_sales_amount,
    cast(((i.quantity * i.unit_list_price) - i.item_discount_amount) - (i.quantity * p.unit_cost) as decimal(12, 2)) as gross_margin_amount
from items i
inner join headers h
    on i.transaction_id = h.transaction_id
inner join products p
    on i.product_id = p.product_id
    and h.transaction_date between p.valid_from and p.valid_to
inner join stores s
    on h.store_id = s.store_id
left join promotions pr
    on coalesce(i.item_promotion_id, h.basket_promotion_id) = pr.promotion_id
inner join channels c
    on h.channel_name = c.channel_name
    and h.payment_method = c.payment_method