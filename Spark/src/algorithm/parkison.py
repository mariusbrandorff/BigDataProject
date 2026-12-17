from pyspark.sql import functions as F
from pyspark.sql import SparkSession
import math



def calculate_parkison_volatility(df):
    parkison = F.sqrt(
        F.avg(
            F.pow(F.log(F.col("high") / F.col("low")), 2)
        ) / (4 * math.log(2))
    )
    
    return df.agg(parkison.alias("volatility"))
