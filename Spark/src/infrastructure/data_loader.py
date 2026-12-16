from pyspark.sql import SparkSession

def fetch_assets(spark: SparkSession, topic, asset_id):
    # HARD CODED PATH FOR NOW, NEED TO CHANGE LATER 
    path = f"hdfs://localhost:8020/ingestion/parquet/topic={topic}/"

    df = spark.read.parquet(path)
    df.createOrReplaceTempView("biquote")
    assets = spark.sql(f"SELECT id, low, high FROM biquote WHERE id = '{asset_id}'")
    return assets