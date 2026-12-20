with promo_list as (
    select
        row_number() over (order by promotion_id) as promotion_key,
        promotion_id,
        promotion_name,
        promo_scope,
        discount_type,
        discount_value,
        min_basket_amount,
        start_date,
        end_date
    from {{ ref('stg_promotions') }}
),

no_promo as (
    select
        0 as promotion_key,
        'NO_PROMO' as promotion_id,
        'No Promotion' as promotion_name,
        'None' as promo_scope,
        'None' as discount_type,
        cast(0 as decimal(10, 2)) as discount_value,
        cast(0 as decimal(10, 2)) as min_basket_amount,
        date '1900-01-01' as start_date,
        date '2099-12-31' as end_date
)

select * from no_promo
union all
select * from promo_list