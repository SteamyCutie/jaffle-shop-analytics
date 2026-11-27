with receipts as (
    select order_id, sum(amount_cents) as tender_cents
    from {{ ref('fct_payments') }}
    group by order_id
)
select o.order_id, o.customer_id, o.order_date, o.status,
    coalesce(r.tender_cents, 0) as tender_cents,
    case when o.status = 'completed' then coalesce(r.tender_cents, 0) else 0 end as revenue_cents
from {{ ref('stg_orders') }} o
left join receipts r on o.order_id = r.order_id
