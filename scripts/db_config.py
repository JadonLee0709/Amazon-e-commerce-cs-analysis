"""CSV 경로와 MySQL 접속 정보를 환경변수에서 읽는다.

맥북 / 맥미니처럼 컴퓨터마다 경로가 다르므로 코드에 경로를 박지 않고 환경변수로 넘긴다.
예)
    export AMAZON_CSV=/users/ihyeonho/Py_project/Amazon_e_commerce/data/amazon_e_commerce.csv
    export MYSQL_PASSWORD=비밀번호
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL

CSV_PATH = os.environ.get("AMAZON_CSV", "data/amazon_e_commerce.csv")

# 분석에 쓰는 열만 읽는다 (원본은 20열)
USE_COLS = [
    "purchase_date", "category", "brand", "location",
    "rating", "seller_rating", "discount",
    "shipping_time_days", "delivery_status", "is_returned",
]


def get_engine():
    url = URL.create(
        "mysql+pymysql",
        username=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        database=os.environ.get("MYSQL_DB", "amazon_cs"),
    )
    return create_engine(url)


def read_orders_csv():
    """CSV를 읽고 MySQL 테이블과 같은 형태로 맞춘다."""
    import pandas as pd

    df = pd.read_csv(CSV_PATH, usecols=USE_COLS)
    df["purchase_date"] = pd.to_datetime(df["purchase_date"], errors="coerce").dt.date
    # True/False 문자열이든 bool이든 0/1로 통일
    df["is_returned"] = df["is_returned"].astype(str).str.lower().isin(["true", "1"]).astype(int)
    return df[USE_COLS]
