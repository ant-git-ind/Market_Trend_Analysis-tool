
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from pathlib import Path
from matplotlib.ticker import FuncFormatter

path = Path(__file__).resolve().parent

tables = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv"
]


# ---------------- Data cleaning ----------------

def clean_data(a):
    df = pd.read_csv(path / a)

    df = df.drop_duplicates()
    df = df.astype(object)
    df = df.where(pd.notna(df), None)

    return df


# ---------------- Data source ----------------

def table_details(a):
    df = pd.read_csv(path / a, nrows=0)
    return df.columns.tolist()


def column_data(column, no_of_data):
    data = []

    for table in tables:

        df = clean_data(table)

        if column in df.columns:

            for value in df[column]:

                data.append(value)

                if len(data) >= no_of_data:
                    return data

    return data


def filter(a, y):
    df = clean_data(a)

    print(df.columns.tolist())

    x = int(input("Enter number of rows: "))

    with open(path / (a + "_filtered.txt"),
              "w", encoding="utf-8") as f:

        for i in range(min(x, len(df))):

            value = df.iloc[i, y]
            f.write(str(value) + "\n")

    print("File saved successfully")


# ---------------- Data EDA ----------------

def data_eda(needed):

    for column in needed:

        print("\nColumn:", column)

        for table in tables:

            if column in table_details(table):

                print("Column found in:", table)

                df = clean_data(table)

                print(df[column].describe())


# ---------------- Product data ----------------

def product_data():

    products = clean_data(
        "olist_products_dataset.csv"
    )

    order_items = clean_data(
        "olist_order_items_dataset.csv"
    )

    orders = clean_data(
        "olist_orders_dataset.csv"
    )

    translation = clean_data(
        "product_category_name_translation.csv"
    )

    df = order_items.merge(
        products,
        on="product_id",
        how="left"
    )

    df = df.merge(
        orders,
        on="order_id",
        how="inner"
    )

    df = df.merge(
        translation,
        on="product_category_name",
        how="left"
    )

    df["category"] = (
        df["product_category_name_english"]
        .fillna(df["product_category_name"])
        .fillna("Unknown")
    )

    df["price"] = pd.to_numeric(
        df["price"], errors="coerce"
    )

    df["date"] = pd.to_datetime(
        df["order_purchase_timestamp"],
        errors="coerce"
    )

    df = df[df["order_status"] == "delivered"]

    return df


# ---------------- Product behaviour ----------------

def prod_wise_pricemovement():

    df = product_data()

    print("\nPopular categories:")

    print(
        df["category"]
        .value_counts()
        .head(10)
    )

    target_name = input(
        "\nEnter product category: "
    ).strip().lower()

    filtered_df = df[
        df["category"].str.lower() == target_name
    ].copy()

    if filtered_df.empty:

        print("Product category not found")
        return

    filtered_df = filtered_df.sort_values("date")

    monthly = (
        filtered_df.set_index("date")
        .resample("ME")["price"]
        .agg(
            avg_price="mean",
            median_price="median",
            count="count"
        )
        .dropna()
        .reset_index()
    )

    sns.set_theme(style="whitegrid")

    plt.figure(figsize=(11, 5))

    ax = sns.lineplot(
        data=monthly,
        x="date",
        y="avg_price",
        marker="o",
        label="Monthly Mean Price"
    )

    sns.lineplot(
        data=monthly,
        x="date",
        y="median_price",
        marker="s",
        linestyle="--",
        label="Monthly Median Price"
    )

    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda x, _: f"R$ {x:,.0f}"
        )
    )

    plt.title("Product Behaviour: " + target_name)
    plt.xlabel("Purchase Date")
    plt.ylabel("Price")
    plt.xticks(rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.show()


# ---------------- Customer behaviour ----------------

def customer_behave():

    customers = clean_data(
        "olist_customers_dataset.csv"
    )

    orders = clean_data(
        "olist_orders_dataset.csv"
    )

    payments = clean_data(
        "olist_order_payments_dataset.csv"
    )

    reviews = clean_data(
        "olist_order_reviews_dataset.csv"
    )

    payments["payment_value"] = pd.to_numeric(
        payments["payment_value"],
        errors="coerce"
    )

    payment_total = (
        payments.groupby("order_id")["payment_value"]
        .sum()
        .reset_index()
    )

    df = orders.merge(
        customers,
        on="customer_id",
        how="inner"
    )

    df = df.merge(
        payment_total,
        on="order_id",
        how="inner"
    )

    df = df[df["order_status"] == "delivered"].copy()

    df["date"] = pd.to_datetime(
        df["order_purchase_timestamp"],
        errors="coerce"
    )

    monthly = (
        df.set_index("date")
        .resample("ME")["payment_value"]
        .mean()
        .dropna()
        .reset_index()
    )

    sns.set_theme(style="whitegrid")

    plt.figure(figsize=(11, 5))

    sns.lineplot(
        data=monthly,
        x="date",
        y="payment_value",
        marker="o"
    )

    plt.title("Average Customer Order Value")
    plt.xlabel("Purchase Date")
    plt.ylabel("Payment Value (R$)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

    # Delivery time and customer reviews

    reviews["review_score"] = pd.to_numeric(
        reviews["review_score"],
        errors="coerce"
    )

    review_avg = (
        reviews.groupby("order_id")["review_score"]
        .mean()
        .reset_index()
    )

    df = df.merge(
        review_avg,
        on="order_id",
        how="inner"
    )

    df["delivery_date"] = pd.to_datetime(
        df["order_delivered_customer_date"],
        errors="coerce"
    )

    df["delivery_days"] = (
        df["delivery_date"] - df["date"]
    ).dt.days

    df = df.dropna(
        subset=["delivery_days", "review_score"]
    )

    df = df[df["delivery_days"] >= 0]

    delivery = (
        df.groupby("delivery_days")["review_score"]
        .mean()
        .reset_index()
    )

    plt.figure(figsize=(11, 5))

    sns.lineplot(
        data=delivery,
        x="delivery_days",
        y="review_score",
        marker="o"
    )

    plt.title("Delivery Time vs Customer Review")
    plt.xlabel("Delivery Days")
    plt.ylabel("Average Review Score")
    plt.tight_layout()
    plt.show()


# ---------------- Price analysis ----------------

def map_price_to_product():

    df = product_data()

    product_prices = {}

    for category, price in zip(
        df["category"], df["price"]
    ):

        if category not in product_prices:
            product_prices[category] = []

        product_prices[category].append(price)

    return product_prices


def name_price():

    prices_dict = map_price_to_product()

    target = input(
        "Enter product category: "
    ).strip().lower()

    if target in prices_dict:

        return target, prices_dict[target]

    print("Product not found")

    return target, []


def excecute():

    df = product_data()

    print("\nAvailable popular categories:")

    print(
        df["category"]
        .value_counts()
        .head(10)
    )

    target = input(
        "\nEnter product category: "
    ).strip().lower()

    df = df[
        df["category"].str.lower() == target
    ].copy()

    if df.empty:

        print("Product not found")
        return

    monthly = (
        df.set_index("date")
        .resample("ME")["price"]
        .agg(
            minimum="min",
            maximum="max",
            average="mean"
        )
        .dropna()
        .reset_index()
    )

    sns.set_theme(style="whitegrid")

    plt.figure(figsize=(11, 5))

    plt.plot(
        monthly["date"],
        monthly["maximum"],
        label="Maximum Price"
    )

    plt.plot(
        monthly["date"],
        monthly["minimum"],
        label="Minimum Price"
    )

    plt.plot(
        monthly["date"],
        monthly["average"],
        marker="o",
        label="Average Price"
    )

    plt.title("Price Fluctuations: " + target)
    plt.xlabel("Purchase Date")
    plt.ylabel("Price (R$)")
    plt.xticks(rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.show()


# ---------------- Main menu ----------------

def main():

    print("\n")
    print("--------------------------------------")
    print("     MARKET TREND ANALYSIS SYSTEM")
    print("--------------------------------------")

    print("\n1. See customer behaviour")
    print("\n2. See product behaviour")
    print("\n3. See price fluctuations")
    print("\n4. Exit")

    try:

        x = int(input("\nEnter desired option: "))

        if x == 1:

            print("Analysing customer data...")
            customer_behave()

        elif x == 2:

            prod_wise_pricemovement()

        elif x == 3:

            excecute()

        elif x == 4:

            print("Program closed")

        else:

            print("Enter a valid option")

    except ValueError:

        print("Please enter a number")


if __name__ == "__main__":

    main()
