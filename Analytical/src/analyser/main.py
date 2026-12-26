from argparse import ArgumentParser

from src.envdefault import EnvDefault
from src.analyser.streaming import get_price_data_from_kafka, process_batch
from pyspark.sql import SparkSession
import os


def main():
    parser = ArgumentParser()

    parser.add_argument(
        "--bootstrap-servers",
        dest="bootstrap_servers",
        action=EnvDefault,
        envvar="BOOTSTRAP_SERVERS",
        help="Specify the hostname for kafkas bootstrap servers (can also be specified using BOOTSTRAP_SERVERS environment variable)"
    )

    args = parser.parse_args()

    # Initialize SparkSession and uses Hive v4.1.0
    spark = SparkSession.builder\
                        .appName("VolatilityAnalysis")\
                        .master(os.getenv("SPARK_MASTER", "local[*]"))\
                        .config("spark.jars.packages", "org.apache.spark:spark-sql-kafka-0-10_2.13:4.3.0")\
                        .config("spark.sql.shuffle.partitions", "4")\
                        .getOrCreate()
                            

    spark.sparkContext.setLogLevel("WARN")
    
    # Read live prices from Kafka
    stream = get_price_data_from_kafka(spark, args.bootstrap_servers) # read prices in streaming
    
    query = (
        stream.writeStream \
        .foreachBatch(process_batch) \
        .option("checkpointLocation", "./checkpoints/volatility/") \
        .trigger(processingTime="5 seconds") \
        .start()
    )
    
    query.awaitTermination() # wait for the streaming to finish

if __name__ == "__main__":
    main()