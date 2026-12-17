from Spark.src.infrastructure.data_loader import fetch_assets
from pyspark.sql import SparkSession
from Spark.src.algorithm.parkison import calculate_parkison_volatility
from pyspark.sql import functions as F
from pyspark.sql import DataFrame


    
def trainModels(spark: SparkSession):

    historicalData = fetch_assets(spark) # retrive hdfs sorted by timestamp
    observations = aggregrate_fixed_time_windows(historicalData)
    assetIds = historicalData.select("id").distinct().collect()

    for id in assetIds:

        # Filter the observations for the current asset ID and order by timestamp/window
        assetObservations = observations.filter(F.col("id") == id["id"]).orderBy("window.start")
        

        observed_variances = calculate_parkison_volatility(assetObservations)

        omega, alpha, beta = fitParameters(observed_variances)

        model = {
            "asset_id": id,
            "omega": omega,
            "alpha": alpha,
            "beta": beta
        }

        publishToKafka("volatility_out", id, model) # change to it publishes to biquote_volatility_out, tcgDex_volatility_out, openSkin_volatility_out

# Aggregate the data into fixed time windows (e.g., 1 hour) and calculate average low and high prices for each window
def aggregrate_fixed_time_windows(df: DataFrame) -> DataFrame:
    windowDuration = "1 hour"
    return df.groupBy("id", F.window("timestamp", windowDuration)).agg(
        F.avg("low").alias("avg_low"),
        F.avg("high").alias("avg_high"),
    ).select(
        "id",
        F.col("window.start").alias("timestamp"),
        "high",
        "low"
    )


def main():
    # Initialize SparkSession and uses Hive v4.1.0
    spark = SparkSession.builder\
                                    .appName("TrainVolatilityAnalysis")\
                                    .config("spark.hadoop.hive.metastore.uris", "thrift://localhost:9083")\
                                    .config("spark.sql.hive.metastore.version", "4.1.0")\
                                    .config("spark.sql.hive.metastore.jars", "maven")\
                                    .enableHiveSupport()\
                                    .getOrCreate()
    
    spark.sparkContext.setLogLevel("WARN")
    trainModels(spark)

if __name__ == "__main__":
    main()