select id as payment_id, order_id, lower(trim(payment_method)) as payment_method,
    cast(amount as {{ dbt.type_bigint() }}) as amount_cents
from {{ source('shop', 'payments') }}
