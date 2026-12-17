import os

from Spark.src.algorithm.parkison import calculate_parkison_volatility
from Spark.src.analyzer.streaming import get_price_data_from_kafka
from pyspark.sql import SparkSession

from infrastructure.data_loader import fetch_assets


BOOTSTRAP_SERVER = os.environ["BOOTSTRAP_SERVER"]

TOPICS = [os.environ["IN_TOPIC"], os.environ["OUT_TOPIC"]]

def main():
    # Initialize SparkSession and uses Hive v4.1.0
    spark = SparkSession.builder\
                                    .appName("VolatilityAnalysis")\
                                    .config("spark.hadoop.hive.metastore.uris", "thrift://localhost:9083")\
                                    .config("spark.sql.hive.metastore.version", "4.1.0")\
                                    .config("spark.sql.hive.metastore.jars", "maven")\
                                    .enableHiveSupport()\
                                    .getOrCreate()
    
    spark.sparkContext.setLogLevel("WARN")

    try:
        # Read live prices from Kafka
        prices = get_price_data_from_kafka(spark, BOOTSTRAP_SERVER) # read prices in streaming

        # Calculate volatility
        volatility = calculate_parkison_volatility(prices) # algorithm to calculate volatility should be replaced by GARCH

        #TODO: Publish results to kafka topic volatility_out

    finally:
        spark.stop()

if __name__ == "__main__":
    main()