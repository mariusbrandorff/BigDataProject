from Spark.src.infrastructure.data_loader import fetch_assets
from pyspark.sql import SparkSession
from Spark.src.algorithm.parkison import calculate_parkison_volatility
from pyspark.sql import functions as F
from pyspark.sql import DataFrame



def trainModels(spark: SparkSession):

    historicalData = fetch_assets(spark) # retrive hdfs sorted by timestamp

    assetGroups = historicalData.groupBy("id").count().collect()

    for asset in assetGroups:

        observations = aggregrateFixedTimeWindows(asset) #TODO
        observations = sortByTimeStamp(observations) #TODO

        observed_variances = calculate_parkison_volatility(observations)

        omega, alpha, beta = fitParameters(observed_variances)

        model = {
            asset.id,
            omega: omega,
            alpha: alpha,
            beta: beta
        }

        publishToKafka("volatility_out", asset.id, model) # change to it publishes to biquote_volatility_out, tcgDex_volatility_out, openSkin_volatility_out

    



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