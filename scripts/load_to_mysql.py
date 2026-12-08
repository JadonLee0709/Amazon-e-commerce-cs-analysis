"""CSV -> MySQL orders 테이블 적재.

먼저 sql/01_schema.sql로 테이블을 만든 뒤 실행한다.
    mysql -u root -p < sql/01_schema.sql
    python scripts/load_to_mysql.py
"""
import time

from sqlalchemy import text

from db_config import CSV_PATH, get_engine, read_orders_csv

CHUNK_SIZE = 20_000


def main():
    start = time.time()
    df = read_orders_csv()
    print("CSV 읽기 완료: {} ({:,}행)".format(CSV_PATH, len(df)))
    print("날짜 변환 실패(NULL) 개수:", df["purchase_date"].isna().sum())

    engine = get_engine()
    with engine.begin() as conn:
        # 다시 실행해도 데이터가 두 번 들어가지 않도록 비우고 시작
        conn.execute(text("TRUNCATE TABLE orders"))

    df.to_sql("orders", engine, if_exists="append", index=False,
              chunksize=CHUNK_SIZE, method="multi")

    with engine.connect() as conn:
        db_rows = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar()

    print("적재 완료: MySQL {:,}행 / CSV {:,}행 ({:.1f}초)".format(db_rows, len(df), time.time() - start))
    if db_rows != len(df):
        raise SystemExit("행 수가 다릅니다. 적재를 확인하세요.")


if __name__ == "__main__":
    main()
