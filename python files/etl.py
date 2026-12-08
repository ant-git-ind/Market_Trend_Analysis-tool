
import mysql.connector
from pathlib import Path
from getpass import getpass
from main import clean_data

path = Path(__file__).resolve().parent

tables = {
    "olist_customers_dataset.csv": "customers",
    "olist_sellers_dataset.csv": "sellers",
    "olist_products_dataset.csv": "products",
    "product_category_name_translation.csv": "category_translation",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "payments",
    "olist_order_reviews_dataset.csv": "reviews",
    "olist_geolocation_dataset.csv": "geolocation"
}


# ---------------- Data loading ----------------

def load_data(filename, table, cursor):

    df = clean_data(filename)

    cursor.execute(
        f"SELECT COUNT(*) FROM `{table}`"
    )

    count = cursor.fetchone()[0]

    if count != 0:

        print("\nTable:", table)
        print("Existing records:", count)
        print("Cleaned CSV records:", len(df))
        print("Skipping existing table")

        return

    columns = ", ".join(
        f"`{i}`" for i in df.columns
    )

    values = ", ".join(
        ["%s"] * len(df.columns)
    )

    query = (
        f"INSERT INTO `{table}` "
        f"({columns}) VALUES ({values})"
    )

    for i in range(0, len(df), 2000):

        batch = df.iloc[i:i + 2000]

        records = list(
            batch.itertuples(index=False, name=None)
        )

        cursor.executemany(query, records)

        print(
            table,
            min(i + 2000, len(df)),
            "/",
            len(df)
        )

    print(table, "loaded successfully")


# ---------------- Database connection ----------------

def main():

    connection = None
    cursor = None

    try:

        for filename in tables:

            if not (path / filename).is_file():

                raise FileNotFoundError(filename)

        connection = mysql.connector.connect(
            host="127.0.0.1",
            port=3306,
            user="root",
            password=getpass("Enter MySQL password: "),
            database="olist_analytics"
        )

        cursor = connection.cursor()
        print("\nConnected to MySQL")

        for filename, table in tables.items():

            load_data(filename, table, cursor)

        connection.commit()

        print("\nDatabase processing completed")

        print("\n----- Database Summary -----")

        for table in tables.values():

            cursor.execute(
                f"SELECT COUNT(*) FROM `{table}`"
            )

            count = cursor.fetchone()[0]

            print(table, ":", count)

    except Exception as e:

        if connection is not None:

            connection.rollback()

        print("Error:", e)

    finally:

        if cursor is not None:

            cursor.close()

        if connection is not None:

            connection.close()


if __name__ == "__main__":

    main()
