with sales as (
    select order_date, count(*) as orders, sum(revenue_cents) as revenue_cents
    from {{ ref('fct_orders') }} group by order_date
),
acquisitions as (
    select first_order_date, count(*) as new_customers
    from {{ ref('dim_customers') }} where first_order_date is not null group by first_order_date
)
select s.order_date, s.orders, {{ dollars('s.revenue_cents') }} as revenue_usd,
    coalesce(a.new_customers, 0) as new_customers,
    sum(coalesce(a.new_customers, 0)) over (order by s.order_date rows unbounded preceding) as cumulative_customers
from sales s left join acquisitions a on s.order_date = a.first_order_date
