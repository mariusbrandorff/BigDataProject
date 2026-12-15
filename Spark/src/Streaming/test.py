from pyspark.sql import functions as F
from pyspark.sql import SparkSession
import math

path = "hdfs://localhost:8020/ingestion/parquet/topic=biquote/"
spark = SparkSession.builder.appName("StreamingApp") \
                            .getOrCreate()

df = spark.read.parquet(path)
df.createOrReplaceTempView("biquote")
assets = spark.sql("SELECT id, low, high FROM biquote WHERE id = 'NVDA'")
assets.show()

parkison = F.sqrt(
    F.avg(
        F.pow(F.log(F.col("high") / F.col("low")), 2)
    ) / (4 * math.log(2))
)

result = assets.agg(parkison.alias("volatility"))
result.show()