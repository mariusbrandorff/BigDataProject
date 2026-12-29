from datetime import datetime
import io
import json
import os
from typing import cast


from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyarrow import parquet as pq
from kafka.admin import KafkaAdminClient, NewTopic

from src.analyser.modelStore import ModelStore, VolatilityModel

latest_prices = {}
analyser = ModelStore()

from pyspark.sql.types import (
    ArrayType,
    StructType,
    StructField,
    StringType,
    TimestampType,
    DoubleType
)

# connect to kafka and get the price data
try:
    TOPICS = [x.strip() for x in (os.environ["TOPICS"]).split(",")]
except Exception as e:
    print("Environment variable 'TOPICS' needs to be set")
    raise e

PRICE_TOPICS = [f"{x}_out_parquet" for x in TOPICS]
# PRICE_TOPICS = ["biquote_out_parquet", "openskin_out_parquet", "tcgdex_out_parquet"]
MODEL_TOPIC = ["volatility_model_out"]

OUTPUT_TOPICS = [f"{x}_out_volatility" for x in TOPICS]

def create_topics(bootstrap_server: str):
    admin = KafkaAdminClient(
        bootstrap_servers=bootstrap_server
    )
    try:
        existing_topics = set(admin.list_topics())
        required_topics = PRICE_TOPICS + MODEL_TOPIC + OUTPUT_TOPICS

        new_topics = [
            NewTopic(
                name=topic,
                num_partitions=3,
                replication_factor=1
            )
            for topic in required_topics
            if topic not in existing_topics
        ]

        if new_topics:
            admin.create_topics(new_topics=new_topics)
            print(
                f"[ANALYSER] Requested creation of topics: "
                f"{[topic.name for topic in new_topics]}",
                flush=True
            )

        else:
            print("[ANALYSER] All required topics already exist")

    finally:
        admin.close()
        

def get_price_data_from_kafka(
    spark: SparkSession,
    bootstrap_server: str
) -> DataFrame:
    create_topics(bootstrap_server)
    stream = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", bootstrap_server)
        .option("subscribe",",".join(PRICE_TOPICS + MODEL_TOPIC))
        .option("startingOffsets", "earliest")
        .load()
    )
    return stream

PRICE_SCHEMA = ArrayType(
    StructType([
        StructField("id", StringType()),
        StructField("timestamp", TimestampType()),
        StructField("low", DoubleType()),
        StructField("high", DoubleType()),
        StructField("bid", DoubleType())
    ])
)
    
@F.udf(returnType=PRICE_SCHEMA)
def decode_parquet(value: bytes):
    table = pq.ParquetFile(io.BytesIO(value)).read()
    return table.to_pylist()

# Convert the kafka stream to a DataFrame with the decoded price data
def decode_price_data(stream: DataFrame) -> DataFrame:
    return (
        stream
        .withColumn("data", decode_parquet(F.col("value")))
        .select("topic", F.explode("data").alias("asset"))
        .select("topic", "asset.*")
    )
    
def process_batch(batch: DataFrame, batch_id: int):

    results = []
    
    model_data = (
        batch
        .filter(F.col("topic") == MODEL_TOPIC[0])
        .select(
            "partition",
            "offset",
            F.col("value").cast("string").alias("value")
        )
        .orderBy("partition", "offset")
    )
    
    
    
    # Load models from the batch and update the analyser
    for row in model_data.toLocalIterator():
        if row.value is None:
            continue
        
        data = json.loads(row.value)
        
        required_fields = {"id", "omega", "alpha", "beta"}

        missing_fields = required_fields - data.keys()

        if missing_fields:
            print(
                f"[ANALYSER] Skipping invalid model. "
                f"Missing fields: {missing_fields}. "
                f"Received: {data}",
                flush=True
            )
            continue
        
        model = VolatilityModel(
            omega=data["omega"],
            alpha=data["alpha"],
            beta=data["beta"]
        )
        
        analyser.update_model(data["topic"], data["id"], model)
        print(f"Loaded model for {data['id']}")

        key = (data["topic"], data["id"])
        cached = latest_prices.get(key)

        if cached is not None:
            result = analyser.analyse_model(
                topic=data["topic"],
                asset_id=data["id"],
                high=cached["high"],
                low=cached["low"]
            )
            if result is not None:
                result["timestamp"] = cached["timestamp"].isoformat()
                results.append((
                    f"{data['topic']}_out_volatility",
                    data["id"],
                    json.dumps(result)
                ))
        
    price_data = (
        batch.filter(
            F.col("topic").isin(PRICE_TOPICS)
        )
    )
    
    prices = decode_price_data(price_data)
    prices.groupBy("id").count().show(truncate=False)
    
    prices = prices.orderBy("id", "timestamp")
    
    rows = list(prices.toLocalIterator())
    for row in rows:
        if row.high is None or row.low is None:
            continue
        
        
        
        # print(row.asDict(), flush=True)
        topic = row.topic.removesuffix("_out_parquet")
        key = (topic, row.id)

        latest_prices[key] = {
            "high": row.high,
            "low": row.low,
            "timestamp": row.timestamp
        }
        
        result = analyser.analyse_model(
            topic=topic,
            asset_id=row.id,
            high=row.high,
            low=row.low
        )
        
        if result is None:
            continue
        
        result["timestamp"] = row.timestamp.isoformat()
        
        output_topic = f"{topic}_out_volatility"
        results.append((output_topic, row.id, json.dumps(result)))
        
        
    # Kafka writer
    if results:
        output = batch.sparkSession.createDataFrame(results, schema=["topic","key", "value"])
        (
            output.write
            .format("kafka")
            .option("kafka.bootstrap.servers", os.environ.get("BOOTSTRAP_SERVERS") or "localhost:9092")
            .save()
        )
    # Write to hdfs
    
    path = os.environ.get("HDFS_PATH") or "./tmp/spark"

    value_schema = """
        id STRING,
        topic STRING,
        observed_variance DOUBLE,
        predicted_variance DOUBLE,
        predicted_volatility DOUBLE,
        timestamp TIMESTAMP
    """

    if results:
        output = (
            batch.sparkSession
            .createDataFrame(results, schema=["topic", "key", "value"])
            .select(F.from_json("value", value_schema).alias("v"))
            .select("v.*")
            .withColumn("dt", F.date_format("timestamp", "yyyy-MM-dd"))
        )
        (
            output.write
            .format("parquet")
            .mode("append")
            .partitionBy("topic", "dt", "id")
            .option("path", path)
            .option("compression", "zstd")
            .save()
        )
        

    print(f"Predictions ready: {len(results)}")
    print(f"Loaded models: {len(analyser.models)}")
    print(f"Available models: {analyser.models}")
            
    
    
    