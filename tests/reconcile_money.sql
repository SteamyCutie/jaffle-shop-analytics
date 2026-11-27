-- Compare independent source totals to the reporting layer at integer-cent precision.
with source_orders as (
    select o.id, coalesce(sum(p.amount), 0) as tender_cents,
        case when lower(trim(o.status)) = 'completed' then coalesce(sum(p.amount), 0) else 0 end as revenue_cents
    from {{ source('shop','orders') }} o
    left join {{ source('shop','payments') }} p on p.order_id = o.id
    group by o.id, o.status
)
select coalesce(s.id, f.order_id) as invalid_order
from source_orders s full outer join {{ ref('fct_orders') }} f on s.id = f.order_id
where s.id is null or f.order_id is null or s.tender_cents <> f.tender_cents or s.revenue_cents <> f.revenue_cents
