CREATE DATABASE IF NOT EXISTS analytics
LOCATION 'hdfs://namenode:8020/user/hive/warehouse/';

CREATE EXTERNAL TABLE IF NOT EXISTS analytics.events (
  id			STRING,
  `timestamp`	TIMESTAMP,
  bid			DOUBLE,
  high			DOUBLE,
  low			DOUBLE
)
PARTITIONED BY (topic STRING, source STRING, dt STRING)
STORED AS PARQUET
LOCATION 'hdfs://namenode:8020/ingestion/parquet/'
TBLPROPERTIES ('discover.partitions'='true');