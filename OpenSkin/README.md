## To run

To run this the Kafka image must be running:\
`docker run -d --name kafka -p 9092:9092 apache/kafka:4.4.0`

Without this Kafka will not work

Command, beause someone keep forgetting how to do this and it's so much easier to just copy from here:\
`python OpenSkin/src/main.py -b localhost:9092 -i openskin_in -o openskin_out`

# ToDo
Make it compatible with the config when it's done. We don't want all data so we have to update that too
Fix reciving tracked skins from the DB
Make sure it all works
Complete upload_skin_to_hdfs