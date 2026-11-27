select d.customer_id
from {{ ref('dim_customers') }} d
left join {{ ref('fct_orders') }} f on f.customer_id = d.customer_id
group by d.customer_id, d.order_count, d.lifetime_revenue_cents
having count(f.order_id) <> d.order_count or coalesce(sum(f.revenue_cents), 0) <> d.lifetime_revenue_cents
