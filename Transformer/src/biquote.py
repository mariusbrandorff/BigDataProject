from datetime import datetime

from atransformer import ATransformer, PrunedParquet

class BiquoteTransformer(ATransformer):
    """docstring for BiquoteTransformer."""
    
    def __init__(self, in_topic: str, bootstrap_servers: str, hive_host: str):
        super().__init__(in_topic, bootstrap_servers, hive_host)
    
    # def avro_name(self, value: list[dict]) -> str:
    #     print(value)
    #     return f"{value['symbol']}-{value['timestamp'].isoformat()}.avro"

    def group_parquet(self, v: list[dict]) -> dict[str, list[dict]]:
        groups: dict[str, list[dict]] = {}
        for _v in v:
            source = _v['source']
            if source not in groups: groups[source] = []
            groups[source].append(_v)
        return groups

    def prune_parquet(self, v: dict) -> PrunedParquet:
        v['id'] = v['symbol']
        return super().prune_parquet(v)