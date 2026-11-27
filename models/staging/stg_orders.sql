with orders as (
    select id as order_id, user_id as customer_id,
        cast(order_date as date) as order_date, lower(trim(status)) as status
    from {{ source('shop', 'orders') }}
)
select *, {{ dbt.datediff('order_date', 'current_date', 'day') }} as order_age_days
from orders
