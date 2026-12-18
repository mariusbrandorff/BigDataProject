Additional notes for myself (anya), because I might forget all this tmr! :3

So this for testing of whether the:
### OpenSkin pipeline works with HDFS:

1. Start services in Docker Compose **From Project root**
```
docker compose up -d --build
docker compose ps
```
2. Perhaps check for Transformer logs
```
docker compose logs -f transformer
```
(Just to check whether OpenSkinTransformer works, and whether it loads its schema)

3. Send a skin.
In a new terminal, run the producer and send a skin name to the openskin_in Kafka topic like the following example

```
cd OpenSkin

python src/main.py \
  -b localhost:9092 \
  -i openskin_in \
  -o openskin_out
```
Another terminal, send a skin (this example used AK-47 Crane Flight)

```
docker exec -it bigdataproject-broker-1 \
  /opt/kafka/bin/kafka-console-producer.sh \
  --bootstrap-server localhost:9092 \
  --topic openskin_in
```
> AK-47 | Crane Flight (Field-Tested)

4. Check the Kafka Output
```
docker exec bigdataproject-broker-1 \
  /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic openskin_out \
  --from-beginning \
  --timeout-ms 5000
```
Should see the sent skin as an Avro schema message followed with skin data 
5. Check Transformer logs

```
docker compose logs --since=5m transformer
```
Should see someting like
- "Handling ... messages at once for openskin"
- Writing file xxxx KB
Example of what I got:
```
docker compose logs --since=5m transformer
transformer-1  | [INFO] (2026-12-15 20:21:34,752) OpenSkinTransformer: Handling 2 messages at once for openskin (atransformer.py:153)
transformer-1  | [INFO] (2026-12-15 20:21:35,130) OpenSkinTransformer: Writing file 7.87 KB (atransformer.py:277)
```
Nice! Transformer creates Parquet Files :P
6. Verify Parquet files in HDFS
```
docker exec bigdataproject-namenode-1 \
  hdfs dfs -ls -R /ingestion/parquet/topic=openskin
```
We should see Parquet files under /ingestion/parquet/topic=openskin/source=openskin
This was my output:
```
docker exec bigdataproject-namenode-1 \
  hdfs dfs -ls -R /ingestion/parquet/topic=openskin
drwxrwxrwx   - root supergroup          0 2026-12-15 20:09 /ingestion/parquet/topic=openskin/source=openskin
drwxrwxrwx   - root supergroup          0 2026-12-15 20:22 /ingestion/parquet/topic=openskin/source=openskin/dt=2026-12-15
-rwxrwxrwx   1 root supergroup      11331 2026-12-15 20:09 /ingestion/parquet/topic=openskin/source=openskin/dt=2026-12-15/1853ba4e7e49c2e019f8364cac74dbeb0f1628290fb1bc5e00e6839514789b08.parquet
-rwxrwxrwx   1 root supergroup       8063 2026-12-15 20:22 /ingestion/parquet/topic=openskin/source=openskin/dt=2026-12-15/95243b06884adace1013e14a7770d4e1ca800961cbbb301858d512c93ade6300.parquet
-rwxrwxrwx   1 root supergroup      11411 2026-12-15 20:09 /ingestion/parquet/topic=openskin/source=openskin/dt=2026-12-15/b45a087442b4dc15c6ef7de9c29fefb99b698329efc11b2a5ed74e6e2084419a.parquet
```
Yay if so - HDFS stored the Parquet files sent through the transformer, phew

# Current Pipeline
1. **OpenSkin API ingestion** - Fetches skin from the API
2. **Avro Serialization, and then Kafka Publishing** - Serialize the skin data using an Avro Schema, which is then published to Kafka topic *openskin_in*
3. **Schema loading and message consumption** - The transformer loads both the avro schema and the Kafka messages from topic *openskin_out*
4. **OpenSkin transformation** - Parquet file creation of the Kafka messages (with Avro records) 
6. **Parquet storage in HDFS** - The created parquet files are stored 