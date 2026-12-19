with date_bounds as (
    select
        least(
            (select min(transaction_date) from {{ ref('stg_sales_headers') }}),
            (select min(snapshot_date) from {{ ref('stg_inventory') }})
        ) as min_date,
        greatest(
            (select max(transaction_date) from {{ ref('stg_sales_headers') }}),
            (select max(snapshot_date) from {{ ref('stg_inventory') }})
        ) as max_date
),

date_spine as (
    select
        cast(unnest(generate_series(min_date, max_date, interval 1 day)) as date) as full_date
    from date_bounds
)

select
    cast(strftime(full_date, '%Y%m%d') as integer) as date_key,
    full_date,
    extract(year from full_date)::integer as year,
    extract(quarter from full_date)::integer as quarter,
    extract(month from full_date)::integer as month,
    strftime(full_date, '%B') as month_name,
    extract(week from full_date)::integer as week_of_year,
    extract(isodow from full_date)::integer as day_of_week,
    case when extract(isodow from full_date) in (6, 7) then true else false end as is_weekend,
    case
        when extract(month from full_date) in (12, 1, 2) then 'Winter'
        when extract(month from full_date) in (3, 4, 5) then 'Spring'
        when extract(month from full_date) in (6, 7, 8) then 'Summer'
        else 'Autumn'
    end as season
from date_spine