from pyspark.sql import SparkSession


#TODO: make it fetch one day at a time
def fetch_assets(spark: SparkSession):
    assets = spark.sql(f"""
                       SELECT id, timestamp, low, high, bid
                       FROM analytics.events
                       ORDER BY timestamp
                       """)
    
    return assets