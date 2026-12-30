import pandas as pd


COMPLETED_STATUSES = {"concluido", "concluído", "completed", "paid", "delivered"}
CANCELLED_STATUSES = {"cancelado", "cancelled", "canceled"}


def _filter_df(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    out = df.copy()
    if category and category != "Todas":
        out = out[out["category"].str.lower() == category.strip().lower()]
    if start_date:
        out = out[out["order_date"] >= pd.to_datetime(start_date)]
    if end_date:
        out = out[out["order_date"] <= pd.to_datetime(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)]
    return out


def _completed_df(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    filtered = _filter_df(df, category=category, start_date=start_date, end_date=end_date)
    return filtered[filtered["status"].isin(COMPLETED_STATUSES)]


def get_receita_total(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> float:
    completed = _completed_df(df, category=category, start_date=start_date, end_date=end_date)
    return float(completed["revenue"].sum())


def get_total_pedidos(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> int:
    completed = _completed_df(df, category=category, start_date=start_date, end_date=end_date)
    if "order_id" in completed.columns:
        return int(completed["order_id"].nunique())
    return int(len(completed))


def get_ticket_medio(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> float:
    completed = _completed_df(df, category=category, start_date=start_date, end_date=end_date)
    orders = get_total_pedidos(df, category=category, start_date=start_date, end_date=end_date)
    if orders == 0:
        return 0.0
    return float(completed["revenue"].sum() / orders)


def get_clientes_unicos(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> int:
    completed = _completed_df(df, category=category, start_date=start_date, end_date=end_date)
    if "customer_id" not in completed.columns:
        return 0
    return int(completed["customer_id"].nunique())


def get_taxa_cancelamento(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> float:
    filtered = _filter_df(df, category=category, start_date=start_date, end_date=end_date)
    total = len(filtered)
    if total == 0:
        return 0.0
    cancelled = filtered["status"].isin(CANCELLED_STATUSES).sum()
    return float((cancelled / total) * 100.0)


def get_receita_media_por_cliente(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> float:
    revenue = get_receita_total(df, category=category, start_date=start_date, end_date=end_date)
    customers = get_clientes_unicos(df, category=category, start_date=start_date, end_date=end_date)
    if customers == 0:
        return 0.0
    return float(revenue / customers)


def get_receita_por_mes(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    completed = _completed_df(df, category=category, start_date=start_date, end_date=end_date).copy()
    if completed.empty:
        return pd.DataFrame(columns=["month", "revenue"])
    completed["month"] = completed["order_date"].dt.to_period("M").astype(str)
    grouped = (
        completed.groupby("month", as_index=False)["revenue"]
        .sum()
        .sort_values("month")
    )
    return grouped