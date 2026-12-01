import psycopg
from pyspark.sql import SparkSession
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    IntegerType,
    LongType,
    DoubleType,
    ArrayType
)
from pyspark.sql import functions as F



item_schema = StructType([
    StructField("ItemId", IntegerType(), True),
    StructField("Name", StringType(), True),
    StructField("Price", DoubleType(), True),
    StructField("Quantity", IntegerType(), True),
    StructField("Sum", DoubleType(), True),
    StructField("ProductType", StringType(), True)
])



receipt_schema = StructType([
    StructField("Id", LongType(), True),
    StructField("User", LongType(), True),
    StructField("OrganizationId", IntegerType(), True),
    StructField("Organization", StringType(), True),
    StructField("LegalForm", StringType(), True),
    StructField("InvoiceId", LongType(), True),
    StructField("InvoiceType", IntegerType(), True),
    StructField("InvoiceSum", DoubleType(), True),
    StructField("PaymentType", StringType(), True),
    StructField("CheckSum", DoubleType(), True),
    StructField("CreatedAt", StringType(), True),
    StructField("Items", ArrayType(item_schema), True)
])


def process_batch(batch_df, batch_id):

    if batch_df.isEmpty():
        return

    print("\n===================================")
    print(f"АНАЛИТИКА. ПАКЕТ № {batch_id}")
    print("===================================")


    sales = batch_df.agg(
        F.sum("check_sum").alias("total_revenue"),
        F.count("*").alias("receipt_count"),
        F.avg("check_sum").alias("average_receipt"),
        F.countDistinct("user_id").alias("unique_customers")
    ).first()

    total_revenue = float(sales["total_revenue"] or 0)


    organization_stats = (
        batch_df
        .groupBy("organization")
        .agg(
            F.sum("check_sum").alias("total_revenue"),
            F.count("*").alias("receipt_count"),
            F.avg("check_sum").alias("average_receipt")
        )
        .collect()
    )


    payment_stats = (
        batch_df
        .groupBy("payment_type")
        .agg(
            F.sum("check_sum").alias("revenue"),
            F.count("*").alias("receipt_count")
        )
        .withColumn(
            "turnover_percent",
            F.when(
                F.lit(total_revenue) > 0,
                F.round(
                    F.col("revenue") / F.lit(total_revenue) * 100,
                    2
                )
            ).otherwise(0)
        )
        .collect()
    )


    items = batch_df.select(
        F.explode("items").alias("item")
    )


    category_stats = (
        items
        .groupBy(F.col("item.ProductType").alias("category"))
        .agg(
            F.sum("item.Sum").alias("revenue"),
            F.sum("item.Quantity").alias("quantity")
        )
        .collect()
    )

    product_stats = (
        items
        .groupBy(F.col("item.Name").alias("product_name"))
        .agg(
            F.sum("item.Quantity").alias("quantity_sold"),
            F.sum("item.Sum").alias("revenue")
        )
        .collect()
    )


    print("\nОБЩАЯ СТАТИСТИКА")
    batch_df.agg(
        F.sum("check_sum").alias("total_revenue"),
        F.count("*").alias("receipt_count"),
        F.avg("check_sum").alias("average_receipt"),
        F.countDistinct("user_id").alias("unique_customers")
    ).show(truncate=False)

    print("\nСТАТИСТИКА ПО СПОСОБАМ ОПЛАТЫ")
    batch_df.groupBy("payment_type").agg(
        F.sum("check_sum").alias("revenue"),
        F.count("*").alias("receipt_count")
    ).show(truncate=False)

    print("\nПРОДАЖИ ПО КАТЕГОРИЯМ")
    items.groupBy(F.col("item.ProductType").alias("category")).agg(
        F.sum("item.Sum").alias("revenue"),
        F.sum("item.Quantity").alias("quantity")
    ).show(truncate=False)

    print("\nТОП ТОВАРОВ")
    items.groupBy(F.col("item.Name").alias("product")).agg(
        F.sum("item.Quantity").alias("quantity_sold"),
        F.sum("item.Sum").alias("revenue")
    ).orderBy(F.desc("quantity_sold")).show(10, truncate=False)


    try:
        with psycopg.connect(
            host="localhost",
            port=55555,
            dbname="kkt_analytics",
            user="kkt_user",
            password="kkt_password"
        ) as connection:

            with connection.cursor() as cursor:


                cursor.execute("""
                    INSERT INTO sales_statistics (
                        batch_id,
                        total_revenue,
                        receipt_count,
                        average_receipt,
                        unique_customers
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (batch_id) DO UPDATE SET
                        total_revenue = EXCLUDED.total_revenue,
                        receipt_count = EXCLUDED.receipt_count,
                        average_receipt = EXCLUDED.average_receipt,
                        unique_customers = EXCLUDED.unique_customers,
                        processed_at = CURRENT_TIMESTAMP
                """, (
                    batch_id,
                    total_revenue,
                    sales["receipt_count"],
                    sales["average_receipt"],
                    sales["unique_customers"]
                ))


                for table in (
                    "organization_sales_statistics",
                    "category_statistics",
                    "payment_statistics",
                    "product_statistics"
                ):
                    cursor.execute(
                        f"DELETE FROM {table} WHERE batch_id = %s",
                        (batch_id,)
                    )


                cursor.executemany("""
                    INSERT INTO organization_sales_statistics (
                        batch_id, organization, total_revenue,
                        receipt_count, average_receipt
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """, [
                    (
                        batch_id,
                        row["organization"],
                        row["total_revenue"],
                        row["receipt_count"],
                        row["average_receipt"]
                    )
                    for row in organization_stats
                ])


                cursor.executemany("""
                    INSERT INTO category_statistics (
                        batch_id, category, revenue, quantity
                    )
                    VALUES (%s, %s, %s, %s)
                """, [
                    (
                        batch_id,
                        row["category"],
                        row["revenue"],
                        row["quantity"]
                    )
                    for row in category_stats
                ])


                cursor.executemany("""
                    INSERT INTO payment_statistics (
                        batch_id, payment_type, revenue,
                        receipt_count, turnover_percent
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """, [
                    (
                        batch_id,
                        row["payment_type"],
                        row["revenue"],
                        row["receipt_count"],
                        row["turnover_percent"]
                    )
                    for row in payment_stats
                ])


                cursor.executemany("""
                    INSERT INTO product_statistics (
                        batch_id, product_name, quantity_sold, revenue
                    )
                    VALUES (%s, %s, %s, %s)
                """, [
                    (
                        batch_id,
                        row["product_name"],
                        row["quantity_sold"],
                        row["revenue"]
                    )
                    for row in product_stats
                ])

        print("\nРезультаты аналитики сохранены в PostgreSQL")

    except Exception as error:
        print(f"\nОшибка сохранения аналитики: {error}")
        raise


def save_window_batch(batch_df, batch_id):

    if batch_df.isEmpty():
        return

    try:
        with psycopg.connect(
            host="localhost",
            port=55555,
            dbname="kkt_analytics",
            user="kkt_user",
            password="kkt_password"
        ) as connection:

            with connection.cursor() as cursor:

                for row in batch_df.collect():

                    cursor.execute("""
                        INSERT INTO window_sales_statistics (
                            window_start,
                            window_end,
                            total_revenue,
                            receipt_count,
                            average_receipt,
                            unique_customers
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (window_start, window_end)
                        DO UPDATE SET
                            total_revenue = EXCLUDED.total_revenue,
                            receipt_count = EXCLUDED.receipt_count,
                            average_receipt = EXCLUDED.average_receipt,
                            unique_customers = EXCLUDED.unique_customers,
                            processed_at = CURRENT_TIMESTAMP
                    """, (
                        row["window"].start,
                        row["window"].end,
                        float(row["total_revenue"] or 0),
                        row["receipt_count"],
                        float(row["average_receipt"]) if row["average_receipt"] is not None else None,
                        row["unique_customers"]
                    ))

        print("Скользящая аналитика сохранена в PostgreSQL")

    except Exception as error:
        print(f"Ошибка сохранения скользящей аналитики: {error}")
        raise

def main():

    spark = (
        SparkSession.builder
        .appName("KKT-Analytics")
        .master("local[2]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.ui.enabled", "false")
        .config(
            "spark.jars.packages",
            "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.10"
        )
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    print("Spark запущен")
    print("Ожидание чеков из Kafka...")


    kafka_stream = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", "localhost:9092")
        .option("subscribe", "receipts-topic")
        .option("startingOffsets", "latest")
        .option("maxOffsetsPerTrigger", 100)
        .load()
    )


    parsed_stream = (
        kafka_stream
        .select(
            F.from_json(
                F.col("value").cast("string"),
                receipt_schema
            ).alias("receipt")
        )
        .filter(F.col("receipt").isNotNull())
    )


    valid_items = F.expr("""
        forall(
            receipt.Items,
            item ->
                item.Price > 0
                AND item.Quantity > 0
                AND item.Sum > 0
                AND abs(item.Sum - item.Price * item.Quantity) < 0.01
        )
    """)


    items_total = F.expr("""
        aggregate(
            receipt.Items,
            CAST(0.0 AS DOUBLE),
            (total, item) -> total + item.Sum
        )
    """)


    valid_receipts = parsed_stream.filter(
        F.col("receipt.Id").isNotNull()
        & F.col("receipt.User").isNotNull()
        & F.col("receipt.CreatedAt").isNotNull()
        & F.col("receipt.CheckSum").isNotNull()
        & F.col("receipt.PaymentType").isNotNull()
        & F.col("receipt.Items").isNotNull()
        & (F.size(F.col("receipt.Items")) > 0)
        & (F.col("receipt.CheckSum") > 0)
        & valid_items
        & (F.abs(F.col("receipt.CheckSum") - items_total) < 0.01)
    )


    result = valid_receipts.select(
        F.col("receipt.Id").alias("receipt_id"),
        F.col("receipt.User").alias("user_id"),
        F.col("receipt.Organization").alias("organization"),
        F.col("receipt.PaymentType").alias("payment_type"),
        F.col("receipt.CheckSum").alias("check_sum"),
        F.to_timestamp(
            F.col("receipt.CreatedAt")
        ).alias("created_at"),
        F.col("receipt.Items").alias("items")
    )




    window_result = (
    result
    .withWatermark("created_at", "2 hours")
    .groupBy(
        F.window(
            F.col("created_at"),
            "1 hour",
            "5 minutes"
        )
    )
    .agg(
        F.sum("check_sum").alias("total_revenue"),
        F.count("*").alias("receipt_count"),
        F.avg("check_sum").alias("average_receipt"),
        F.approx_count_distinct("user_id").alias("unique_customers")
    )
    )


    checkpoint_path = "file:///C:/spark-checkpoints/receipts"
    window_checkpoint_path = "file:///C:/spark-checkpoints/windows"




    query = (
        result.writeStream
        .foreachBatch(process_batch)
        .option("checkpointLocation", checkpoint_path)
        .trigger(processingTime="5 seconds")
        .start()
    )


    window_query = (
        window_result.writeStream
        .outputMode("update")
        .foreachBatch(save_window_batch)
        .option("checkpointLocation", window_checkpoint_path)
        .trigger(processingTime="5 seconds")
        .start()
    )

    try:
        query.awaitTermination()

    except KeyboardInterrupt:
        print("Остановка Spark...")

    finally:
        query.stop()
        window_query.stop()
        spark.stop()



if __name__ == "__main__":
    main()
