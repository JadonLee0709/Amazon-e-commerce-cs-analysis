"""MySQL 집계 결과와 pandas 집계 결과를 비교하는 교차검증 스크립트.

sql/ 폴더의 각 쿼리("-- name:" 이름)를 MySQL에서 실행하고,
같은 계산을 pandas로 해서 값이 같은지 PASS / FAIL로 보여준다.
    python scripts/cross_check.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import text

from db_config import get_engine, read_orders_csv

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
SQL_FILES = ["02_return_analysis.sql", "03_sales_analysis.sql"]


def load_queries():
    """SQL 파일에서 '-- name: 이름' 단위로 쿼리를 잘라 dict로 만든다."""
    queries = {}
    for file_name in SQL_FILES:
        content = (SQL_DIR / file_name).read_text(encoding="utf-8")
        for block in re.split(r"^-- name: ", content, flags=re.M)[1:]:
            name, body = block.split("\n", 1)
            sql = "\n".join(line for line in body.splitlines() if not line.strip().startswith("--"))
            queries[name.strip()] = sql.strip().rstrip(";")
    return queries


def rate(s):
    return round(s.mean() * 100, 2)


# 각 쿼리와 같은 계산을 pandas로 (main.py의 분석 로직과 같은 방식)
def pandas_results(df):
    r = {}

    r["status_vs_return"] = (
        pd.crosstab(df["delivery_status"], df["is_returned"])
        .reindex(columns=[0, 1], fill_value=0)
        .set_axis(["not_returned", "returned"], axis=1)
        .reset_index()
    )

    r["avg_by_return"] = df.groupby("is_returned").agg(
        orders=("is_returned", "size"),
        avg_shipping_days=("shipping_time_days", "mean"),
        avg_rating=("rating", "mean"),
        avg_seller_rating=("seller_rating", "mean"),
    ).reset_index()

    r["return_rate_by_shipping"] = df.groupby("shipping_time_days").agg(
        orders=("is_returned", "size"), return_rate=("is_returned", rate)).reset_index()

    r["return_rate_by_rating_floor"] = df.groupby(np.floor(df["rating"]).rename("rating_floor")).agg(
        orders=("is_returned", "size"), return_rate=("is_returned", rate)).reset_index()

    r["return_rate_by_category"] = df.groupby("category").agg(
        orders=("is_returned", "size"), return_rate=("is_returned", rate)).reset_index()

    r["brand_orders"] = df["brand"].value_counts().rename_axis("brand").reset_index(name="orders")

    dated = df.dropna(subset=["purchase_date"])
    order_month = pd.to_datetime(dated["purchase_date"]).dt.strftime("%Y-%m")
    monthly = dated.groupby([order_month.rename("order_month"), "category"]).size().unstack(fill_value=0)
    r["monthly_top_category"] = pd.DataFrame({
        "order_month": monthly.index,
        "top_category": monthly.idxmax(axis=1).values,
        "orders": monthly.max(axis=1).values,
    })
    r["monthly_orders"] = monthly.sum(axis=1).rename("orders").reset_index()

    bins = pd.cut(df["seller_rating"], bins=5)
    seller = df.groupby(bins, observed=True).agg(
        orders=("is_returned", "size"), return_rate=("is_returned", rate)).reset_index(drop=True)
    seller.insert(0, "seller_rating_bin", ["(2.5, 3.0]", "(3.0, 3.5]", "(3.5, 4.0]", "(4.0, 4.5]", "(4.5, 5.0]"][:len(seller)])
    r["seller_rating_bins"] = seller

    r["location_orders"] = df["location"].value_counts().rename_axis("location").reset_index(name="orders")

    loc_brand = pd.crosstab(df["location"], df["brand"])
    r["location_top_brand"] = pd.DataFrame({
        "location": loc_brand.index,
        "top_brand": loc_brand.idxmax(axis=1).values,
        "orders": loc_brand.max(axis=1).values,
    })

    r["category_discount"] = df.groupby("category").agg(
        avg_discount=("discount", lambda s: round(s.mean(), 2)),
        orders=("is_returned", "size"),
        return_rate=("is_returned", rate),
    ).reset_index()
    return r


def same_result(sql_df, pd_df, atol=0.011):
    """정렬 순서 차이는 무시하고, 숫자는 반올림 오차(atol)까지 허용해서 비교."""
    if list(sql_df.columns) != list(pd_df.columns) or len(sql_df) != len(pd_df):
        return False, "열 또는 행 수가 다름"
    key = sql_df.columns[0]
    a = sql_df.astype({key: str}).sort_values(key).reset_index(drop=True)
    b = pd_df.astype({key: str}).sort_values(key).reset_index(drop=True)
    for col in a.columns:
        x = pd.to_numeric(a[col], errors="coerce")
        y = pd.to_numeric(b[col], errors="coerce")
        if x.notna().all() and y.notna().all():
            if not np.allclose(x.astype(float), y.astype(float), atol=atol):
                return False, "{} 값이 다름".format(col)
        elif (a[col].astype(str) != b[col].astype(str)).any():
            return False, "{} 값이 다름".format(col)
    return True, ""


def main():
    queries = load_queries()
    df = read_orders_csv()
    expected = pandas_results(df)
    engine = get_engine()

    passed = 0
    with engine.connect() as conn:
        for name, sql in queries.items():
            sql_df = pd.read_sql(text(sql), conn)
            ok, reason = same_result(sql_df, expected[name])
            passed += ok
            print("[{}] {}{}".format("PASS" if ok else "FAIL", name, "" if ok else " - " + reason))
            if not ok:
                print("  MySQL:\n", sql_df.head(10).to_string())
                print("  pandas:\n", expected[name].head(10).to_string())
    print("\n{}/{} 쿼리가 pandas 결과와 일치".format(passed, len(queries)))
    if passed != len(queries):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
