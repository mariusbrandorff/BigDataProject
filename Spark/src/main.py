from pyspark.sql import SparkSession

from Spark.src.infrastructure.data_loader import fetch_assets


def main():
    spark = SparkSession.builder.appName("VolatilityAnalysis").getOrCreate()
    topic = "biquote"
    asset_id = "NVDA"
    assets = fetch_assets(spark, topic, asset_id)
    assets.show()

if __name__ == "__main__":
    main()