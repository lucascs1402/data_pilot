from pathlib import Path
import pandas as pd


def prepare_sales_data(raw_path: str, clean_path: str) -> pd.DataFrame:
    raw_file = Path(raw_path)
    clean_file = Path(clean_path)

    df = pd.read_csv(raw_file)

    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df = df.dropna(subset=["order_date"]).copy()

    df["status"] = df["status"].astype(str).str.strip().str.lower()
    df["category"] = df["category"].astype(str).str.strip()
    df["city"] = df["city"].astype(str).str.strip()

    if "order_id" in df.columns:
        df = df.drop_duplicates(subset=["order_id"], keep="first")
    else:
        df = df.drop_duplicates()

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)
    df["revenue"] = df["quantity"] * df["unit_price"]

    clean_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(clean_file, sep=";", decimal=",", index=False)

    return load_clean_sales_data(str(clean_file))


def load_clean_sales_data(clean_path: str) -> pd.DataFrame:
    df = pd.read_csv(clean_path, sep=";", decimal=",")
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    return df