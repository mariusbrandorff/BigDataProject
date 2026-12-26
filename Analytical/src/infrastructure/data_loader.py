'''
parquet_path = (
        "hdfs://namenode:8020/ingestion/parquet/"
        "topic=biquote/source=Broker 1"
    )

    print(f"[DATA LOADER] Reading: {parquet_path}", flush=True)

    assets = (
        spark.read
        .format("parquet")
        .load(parquet_path)
        .withColumn("topic", F.lit("biquote"))
        .withColumn("source", F.lit("Broker 1"))
        .select(
            "id",
            "timestamp",
            "bid",
            "high",
            "low",
            "topic",
            "source"
        )
    )

    print(
        f"[DATA LOADER] Loaded {assets.count()} records",
        flush=True
    )

'''

from pyspark.sql import SparkSession


#TODO: make it fetch one day at a time
def fetch_assets(spark: SparkSession):
    assets = spark.sql("""
                       SELECT *
                       FROM analytics.events
                       """)
    return assets