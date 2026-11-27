with activity as (
    select customer_id, min(order_date) as first_order_date, count(*) as order_count,
           sum(revenue_cents) as lifetime_revenue_cents
    from {{ ref('fct_orders') }} group by customer_id
),
watermark as (select max(order_date) as last_day from {{ ref('fct_orders') }})
select c.customer_id, concat(c.first_name, ' ', c.last_name) as customer_name,
    a.first_order_date, coalesce(a.order_count, 0) as order_count,
    coalesce(a.lifetime_revenue_cents, 0) as lifetime_revenue_cents,
    case when {{ dbt.datediff('a.first_order_date', 'w.last_day', 'day') }} between 0 and 29
         then true else false end as is_new_customer
from {{ ref('stg_customers') }} c
left join activity a on c.customer_id = a.customer_id
cross join watermark w
