<style>
r { color: Red }
o { color: Orange }
g { color: Green }
b { color: Blue}
</style>

## To run

To run this the Kafka image must be running:\
```
docker run -d --name kafka -p 9092:9092 apache/kafka:4.4.0
```

Without this Kafka will not work

Command, beause someone keep forgetting how to do this and it's so much easier to just copy from here:\
```
python OpenSkin/src/main.py -b localhost:9092 -i openskin_in -o openskin_out
```



## Testing: OpenSkinHandler publishing Avro messages to Kafka
For this test, the following item has been used: AK-47 | Crane Flight (Field-Tested)
(4 Terminals have been used høhø)

1. Start Kafka 
```
docker run -d \
  --name kafka \
  -p 9092:9092 \
  apache/kafka:4.4.0
```
Result: Kafka container is running on port 9092 

2. Start OpenskinHandler
`cd OpenSkin`

```
python src/main.py \
  -b localhost:9092 \
  -i openskin_in \
  -o openskin_out
```
Keep this terminal running :3

3. Send the skin to Kafka
New terminal
```
docker exec -it kafka \
  /opt/kafka/bin/kafka-console-producer.sh \
  --bootstrap-server localhost:9092 \
  --topic openskin_in
```
Expected output: **Received new skin: AK-47 | Crane Flight (Field-Tested)**

4. Check whether the output topic revieved the skin
On new terminal: 
```
docker exec -it kafka \
  /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic openskin_out \
  --from-beginning \
  --max-messages 1
````
Yay, hopefully the skin was sent, and ur Avro message arrived :P

# ToDo
- Make it compatible with the config when it's done. We don't want all data so we have to update that too
- Fix reciving tracked skins from the DB
- Make sure it all works
- Complete `upload_skin_to_hdfs`
<br><br>
- ~~Get OpenSkinHandler working correctly.~~
- ~~Verify that an Avro message actually arrives in your Kafka output topic.~~
- Connect that topic to your teammate's Transformer.
- Verify that Parquet files are written to HDFS.
- Connect Hive to the resulting HDFS data.
<br><br>

# The procejt
**Hvad vi har fra tidligere PR:**
- <g>✅ fetching data from the OpenSkin API and serializing it using Avro.</g>

**Vores Big Data Pipeline ud fra diagrammet?**
1. **Hive – Retrieve tracked skins**
- Retrieve all previously tracked skins when the application starts from HDFS
2. **CS2 Requester / OpenSkinHandler – Fetch skin information**
- Receive Skin IDs from Kafka (KAFKA INPUT TOPIC?) or the tracking mechanism (HIVE?)
- Request skin information from the OpenSkin API.
- Fetch information only for tracked skins.
- Retrieve live updates periodically.
3. **Kafka – Publish ingested data**
- Serialize the retrieved skin information using Avro.
- Publish the Avro messages to the appropriate Kafka topic (KAFKA OUTPUT TOPIC).
- Make the ingested data available to downstream consumers.
4. <b>**Transformer – Process ingested data** (Drengenes del)
- Consume ingestion messages from Kafka.
- Transform the data into Parquet format.
- Separate historical data by ingestion source.
</b>
5. <b>**HDFS – Store historical data** (Drengenes del)
- Store the resulting Parquet files in HDFS.
- Organize the data by ingestion source.
- Make historical data available for further processing and querying.
</b>
6. **Hive – Query stored data**
- Provide access to data stored in HDFS.
- Allow SQL-based querying of historical data.
- Support retrieval of tracked skins when the application starts.
 
## Extra noter

Hvordan vores Big Data pipeline skal virke? 
1. **Kafka – Input topic:** Receives Skin IDs that you want to track
2. **OpenSkinHandler – Ingestion: **Consumes Skin IDs, calls OpenSkin API, retrieves skin information and serializes it into Avro
3. **Kafka – Output topic:** Publishes Avro-serialized skin data

Integration checklist
1. OpenSkin → Kafka
- Does your existing OpenSkinHandler successfully publish Avro messages to Kafka?

2. Kafka → Transformer
- Does your teammate's Transformer consume the topic where your OpenSkinHandler publishes its data?

3. Transformer → HDFS
- Does the Transformer successfully convert the Avro data into Parquet and store it in HDFS?

4. HDFS → Hive
- Can Hive read and query the stored data?