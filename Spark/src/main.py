from pyspark.sql import SparkSession

from infrastructure.data_loader import fetch_assets


def main():
    # Initialize SparkSession and uses Hive v4.1.0
    spark = SparkSession.builder\
                                .appName("VolatilityAnalysis")\
                                .config("spark.hadoop.hive.metastore.uris", "thrift://localhost:9083")\
                                .config("spark.sql.hive.metastore.version", "4.1.0")\
                                .config("spark.sql.hive.metastore.jars", "maven")\
                                .enableHiveSupport()\
                                .getOrCreate()
    asset_id = "NVDA"
    
    assets = fetch_assets(spark, asset_id)
    assets.show()

if __name__ == "__main__":
    main()