from pyspark.sql import SparkSession

def fetch_assets(spark: SparkSession, asset_id):
    assets = spark.sql(f"""
                       SELECT id, timestamp, low, high, bid
                       FROM analytics.events
                       WHERE id = '{asset_id}'
                       ORDER BY timestamp
                       """)
    
    return assets