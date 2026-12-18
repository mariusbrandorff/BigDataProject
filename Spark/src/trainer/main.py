import json
import numpy as np

from src.infrastructure.data_loader import fetch_assets
from pyspark.sql import SparkSession
from src.algorithm.parkison import calculate_parkison_volatility
from pyspark.sql import functions as F
from pyspark.sql import DataFrame
import os
from src.trainer.optimization import fitParameters
from kafka import KafkaProducer

    


def trainModels(
    spark: SparkSession,
    producer: KafkaProducer | None = None,
    output_topic: str = "volatility_model_out",
    topics: list[str] | None = None
):
    owns_producer = producer is None
    # Fallback
    if topics is None:
        topics = ["biquote", "openskin", "tcgdex"]

    if producer is None:
        producer = KafkaProducer(
            bootstrap_servers=os.getenv("BOOTSTRAP_SERVER", "localhost:9092"),
            key_serializer=lambda key: str(key).encode("utf-8"),
            value_serializer=lambda value: json.dumps(value).encode("utf-8")
        )

    try:
        return _train_models(spark, producer, output_topic, topics)
    finally:
        if owns_producer:
            producer.close()


def _train_models(
    spark: SparkSession,
    producer: KafkaProducer,
    output_topic: str,
    topics: list[str]
):
    print("[TRAINER] Fetching historical data", flush=True)

    historicalData = fetch_assets(spark).filter(F.col("topic"))

    observations = aggregrate_fixed_time_windows(historicalData)

    assetIds = historicalData.select("topic","id").distinct().collect()

    trained_models = []

    for row in assetIds:
        asset_id = row["id"]
        topic = row["topic"]

        print(f"[TRAINER] Training asset: {asset_id}", flush=True)

        assetObservations = (
            observations
            .filter((F.col("id") == asset_id) & (F.col("topic") == topic))
            .orderBy("timestamp")
        )

        # Calculate Parkinson variance for each hourly observation
        variance_df = calculate_parkison_volatility(assetObservations)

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
            "id": asset_id,
            "topic": topic,
            "omega": params["omega"],
            "alpha": params["alpha"],
            "beta": params["beta"],
            "persistence": params["persistence"],
            "loss": params["loss"]
        }

        trained_models.append(model)

        print(f"[TRAINER] Model trained: {model}", flush=True)

        print(
            f"[TRAINER] Bootstrap server: "
            f"{producer.config['bootstrap_servers']}",
            flush=True
        )
        
        future = producer.send(output_topic, key=f"{topic}:{asset_id}", value=model)
        future.get(timeout=10)
        print(
            f"[TRAINER] Model published to Kafka topic: {output_topic}",
            flush=True
        )

    print(
        f"[TRAINER] Training completed. "
        f"{len(trained_models)} of {len(assetIds)} assets trained.",
        flush=True
    )

    return trained_models


# Aggregate the data into fixed time windows (e.g., 1 hour) and calculate average low and high prices for each window
def aggregrate_fixed_time_windows(df: DataFrame) -> DataFrame:
    windowDuration = "1 minute"
    return df.groupBy("topic","id", F.window("timestamp", windowDuration)).agg(
        F.max("high").alias("high"),
        F.min("low").alias("low"),
    ).agg(
        F.max("high").alias("high"),
        F.min("low").alias("low")
    ).select(
        "topic",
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
        os.getenv("HIVE_METASTORE_URI", "thrift://localhost:9083")
    )
    .config("spark.sql.hive.metastore.version", "4.1.0")
    .config("spark.sql.hive.metastore.jars", "maven")
    .config("spark.sql.hive.convertMetastoreParquet", "true")
    .enableHiveSupport()
    .getOrCreate()
)
    
    spark.sparkContext.setLogLevel("INFO")

    topics = [
    x.strip()
    for x in os.getenv(
        "TOPICS",
        "biquote,openskin,tcgdex"
    ).split(",")
    if x.strip()
]

    trainModels(
        spark,
        output_topic=os.getenv(
            "MODEL_OUT_TOPIC",
            "volatility_model_out"
        ),
        topics=topics
    )

if __name__ == "__main__":
    main()