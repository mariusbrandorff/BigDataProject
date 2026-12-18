#!/usr/bin/env bash
# Builds the ConfigMaps straight from the repo's real compose config files,
# so Kubernetes and docker compose always use identical configuration.
set -euo pipefail
cd "$(dirname "$0")/.."   # repo root

mk() { kubectl create configmap "$@" --dry-run=client -o yaml | kubectl apply -f -; }

mk hadoop-conf   --from-file=conf/core-site.xml --from-file=conf/hdfs-site.xml
mk hive-conf     --from-file=conf/hive-site.xml
mk postgres-init --from-file=init.sql=postgres/init.sql
mk hive-init-sql --from-file=init.sql=hive/init.sql
