"""Native dashboard queries shared by local DuckDB and BigQuery."""


def charts(schema):
    return [
        (
            "Daily completed-order revenue · USD",
            "line",
            f"select order_date, revenue_usd from {schema}.daily_shop_metrics order by order_date",
            {"graph.dimensions": ["order_date"], "graph.metrics": ["revenue_usd"]},
            (0, 0, 15, 6),
        ),
        (
            "Top customers by lifetime revenue · USD",
            "row",
            f"select concat(customer_name, ' #', cast(customer_id as string)) as customer, lifetime_revenue_cents / 100.0 as ltv_usd "
            f"from {schema}.dim_customers order by lifetime_revenue_cents desc, customer_id limit 8",
            {"graph.dimensions": ["customer"], "graph.metrics": ["ltv_usd"]},
            (15, 0, 9, 6),
        ),
        (
            "Share of tender value by method",
            "pie",
            f"select payment_method, sum(amount_usd) as tender_usd from {schema}.fct_payments group by payment_method order by tender_usd desc",
            {"pie.dimension": "payment_method", "pie.metric": "tender_usd"},
            (0, 6, 9, 6),
        ),
        (
            "Cumulative purchasing customers",
            "area",
            f"select order_date, cumulative_customers from {schema}.daily_shop_metrics order by order_date",
            {
                "graph.dimensions": ["order_date"],
                "graph.metrics": ["cumulative_customers"],
            },
            (9, 6, 15, 6),
        ),
    ]
