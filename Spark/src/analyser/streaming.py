import io
import os

from pandas import DataFrame
from pyspark import SparkContext
from pyspark.streaming import StreamingContext
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyarrow import parquet as pq


sc = SparkContext("local[2]", "NetworkWordCount")
ssc = StreamingContext(sc, 1)

# Create a DStream that will connect to hostname:port, like localhost:9999
lines = ssc.socketTextStream("localhost", 9999)

# connect to kafka and get the price data
def get_price_data_from_kafka(
    spark: SparkSession,
    bootstrap_server: str
) -> DataFrame:

    stream = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", bootstrap_server)
        .option("subscribe","biquote_out_parquet")
        .option("startingOffsets", "earliest")
        .load()
    )
    return decode_price_data(stream)
    
@F.udf("""
        array<struct<
            id: string,
            timestamp: timestamp,
            low: double,
            high: double,
            bid: double
        >>
       """)
# Decode parquet to an array of price data
def decode_parquet(value: bytes):
    table = pq.ParquetFile(io.BytesIO(value)).read() 
    return table.to_pylist()

# Convert the kafka stream to a DataFrame with the decoded price data
def decode_price_data(stream: DataFrame) -> DataFrame:
    
    return(
        stream
            .withColumn("data", decode_parquet(F.col("value")))
            .select(F.explode("data").alias("asset"))
            .select("asset.*")
    )
    
    
    
