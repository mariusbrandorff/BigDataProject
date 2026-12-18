# Kubernetes configs

Converted from the docker compose setup (`docker-compose.yaml` + `TestingTools/docker-compose.yml`).
Service names match the compose hostnames (`broker`, `namenode`, `postgresql`, `hiveserver2`, ...),
so env vars and the `conf/*.xml` files work unchanged.

```
Configs/
├── Secrets/        db credentials (dev defaults)
├── Data/
│   ├── Kafka/      broker (KRaft, single node)
│   ├── HDFS/       namenode, datanode, hdfs-init job
│   ├── Postgres/   shared postgres (hive metastore + analytics)
│   └── Hive/       metastore, hiveserver2, hive-init job
├── Services/       biquote, openskin, tcgdex, transformer, spark (analyser/trainer), cache, backend, frontend
├── Tools/KafkaUI/  kafka-ui
├── create-configmaps.sh
└── kustomization.yaml
```

## Deploy (from repo root)

```bash
# 1. build + push the app images (see comments in Services/*), then set names in kustomization.yaml
# 2. config files -> ConfigMaps
./Configs/create-configmaps.sh
# 3. everything else
kubectl apply -k Configs
```

Access: `kubectl port-forward svc/frontend 3000:3000`, `svc/kafka-ui 8080:8080`, `svc/namenode 9870:9870`.

## Notes
- Init containers wait for TCP ports of their dependencies. Kubernetes cannot natively wait for a Job
  (`hive-init`) to finish, so apps may restart once or twice until the Hive tables exist - that is normal.
- The Hive metastore's Postgres JDBC driver is downloaded by an init container instead of the `./lib/postgresql.jar` mount.
- Replaced old files: Helm `KafkaValues.yaml`, bde2020 Hadoop 3.2.1, `apache/hive:3.1.3`, `rtdl/hive-metastore`.
