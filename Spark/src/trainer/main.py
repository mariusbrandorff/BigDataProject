import numpy as np

from src.infrastructure.data_loader import fetch_assets
from pyspark.sql import SparkSession
from src.algorithm.parkison import calculate_parkison_volatility
from pyspark.sql import functions as F
from pyspark.sql import DataFrame
import os
from src.trainer.optimization import fitParameters

    


def trainModels(spark: SparkSession):
    print("[TRAINER] Fetching historical data", flush=True)

    historicalData = fetch_assets(spark)

    observations = aggregrate_fixed_time_windows(historicalData)

    assetIds = historicalData.select("id").distinct().collect()

    trained_models = []

    for row in assetIds:
        asset_id = row["id"]

        print(f"[TRAINER] Training asset: {asset_id}", flush=True)

        assetObservations = (
            observations
            .filter(F.col("id") == asset_id)
            .orderBy("timestamp")
        )

        # Calculate Parkinson variance for each hourly observation
        variance_df = calculate_parkison_volatility(asset_id)

        # Convert the variance time series to a NumPy array
        variance_values = np.array(
            [
                row["variance"]
                for row in variance_df.select("variance").collect()
            ],
            dtype=float
        )

        # Remove invalid observations
        variance_values = variance_values[
            np.isfinite(variance_values) & (variance_values > 0)
        ]

        print(
            f"[TRAINER] {asset_id}: {len(variance_values)} valid observations",
            flush=True
        )

        if len(variance_values) < 2:
            print(
                f"[TRAINER] Skipping {asset_id}: insufficient observations",
                flush=True
            )
            continue

        # Estimate model parameters
        params = fitParameters(variance_values)

        if params is None:
            print(
                f"[TRAINER] Parameter estimation failed for {asset_id}",
                flush=True
            )
            continue

        model = {
            "asset_id": asset_id,
            "omega": params["omega"],
            "alpha": params["alpha"],
            "beta": params["beta"],
            "persistence": params["persistence"],
            "loss": params["loss"]
        }

        trained_models.append(model)

        print(f"[TRAINER] Model trained: {model}", flush=True)

        # TODO: Publish model to Kafka

    print(
        f"[TRAINER] Training completed. "
        f"{len(trained_models)} of {len(assetIds)} assets trained.",
        flush=True
    )

    return trained_models


# Aggregate the data into fixed time windows (e.g., 1 hour) and calculate average low and high prices for each window
def aggregrate_fixed_time_windows(df: DataFrame) -> DataFrame:
    windowDuration = "1 hour"
    return df.groupBy("id", F.window("timestamp", windowDuration)).agg(
        F.max("high").alias("high"),
        F.min("low").alias("low"),
    ).select(
        "id",
        F.col("window.start").alias("timestamp"),
        "high",
        "low"
    )


def main():
    # Initialize SparkSession and uses Hive v4.1.0
    spark = (
    SparkSession.builder
    .appName("VolatilityTrainer")
    .master(os.getenv("SPARK_MASTER", "local[*]"))
    .config(
        "spark.hadoop.hive.metastore.uris",
        os.getenv("HIVE_METASTORE_URI", "thrift://hive-metastore:9083")
    )
    .config("spark.sql.hive.metastore.version", "4.1.0")
    .config("spark.sql.hive.metastore.jars", "maven")
    .config("spark.sql.hive.convertMetastoreParquet", "true")
    .enableHiveSupport()
    .getOrCreate()
)
    
    spark.sparkContext.setLogLevel("INFO")

    trainModels(spark)

if __name__ == "__main__":
    main()