select p.payment_id, p.order_id, o.customer_id, o.order_date,
    p.payment_method, p.amount_cents, {{ dollars('p.amount_cents') }} as amount_usd
from {{ ref('stg_payments') }} p
join {{ ref('stg_orders') }} o on p.order_id = o.order_id
