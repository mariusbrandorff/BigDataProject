from pandas import DataFrame
from pyspark import SparkContext
from pyspark.streaming import StreamingContext
from pyspark.sql import SparkSession, DataFrame

from Spark.src.main import TOPICS


sc = SparkContext("local[2]", "NetworkWordCount")
ssc = StreamingContext(sc, 1)

# Create a DStream that will connect to hostname:port, like localhost:9999
lines = ssc.socketTextStream("localhost", 9999)

# connect to kafka and get the price data
def get_price_data_from_kafka(
    spark: SparkSession,
    bootstrap_server: str
) -> DataFrame:

    return (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", bootstrap_server)
        .option("subscribe", ",".join(TOPICS))
        .option("startingOffsets", "latest")
        .load()
    )