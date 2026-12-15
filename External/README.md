# Components
This app is composed of pokemon card price data, stock price data, and CS skin price data.

The general intend is to track all of them in one place.

## Kafka
Kafka keeps track of the ingestion as well as what new sources are used.

The topics are split for ingress with:  
(biquote, openskin, tcgdex)  
with _in being what they should listen to in real time, send as an id or a stock tick through the backend when a user wants to watch another stock or asset.  
_out being the serialized avro data.
## Hive

### The SQL for setup
```sql
CREATE EXTERNAL TABLE IF NOT EXISTS analytics.events (
  id			STRING,
  `timestamp`	TIMESTAMP,
  bid			FLOAT,
  high			FLOAT,
  low			FLOAT
)
PARTITIONED BY (topic STRING, source STRING)
STORED AS PARQUET
LOCATION 'hdfs://namenode:8020/ingestion/parquet/'
TBLPROPERTIES ('discover.partitions'='true');
```

<!-- The full component of cache  -->
## Cache
Cache keeps the frequently used requests like the last 100 days of data or the general trend for popular stocks/assets and in general it is just to avoid always calling hive which will be a performance dump.
### Cache Updater
Cache updater is what takes the cache and writes it to the db at regular intervals
### DB
the database should be a relational database that the backend can call for getting the cached data
## Backend
The backend should be able to get live data about assets that the frontend tells us to listen to, while taking more historical data from the cache, if the cache does not have the data it should request it from hive while keeping a log so it has its own small cache and can alert us whenever it fetches from hive in case it is something that happens often and should be put in the cache module.
## Frontend
Not made by this

# Key requirements
## Backend
- Should be able to change the topics it listens to through env
- Should generate or contain an openapi spec
## Cache Updater
- Should be a lightweight program, something easy to modify like adding a single method to a list makes it keep a cache of more thing
- ORM ?


# Diagram of Components
```mermaid
flowchart LR
	Kafka
	subgraph Hive
		HDFS
	end

	Kafka -->|Spark Volatility & Live data| Backend
	Hive --> Cache

	subgraph Cache
		direction LR
		CUpdater[Cache Updater]
		DB
		CUpdater --> DB
	end
	Cache -.-> Backend
	
	Backend --> Frontend

    Hive -->| Requested Data | Backend
    Backend -->| Data not in cache | Hive
```