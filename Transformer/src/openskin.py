from atransformer import ATransformer, PrunedParquet

class OpenSkinTransformer(ATransformer):
    """docstring for OpenSkinTransformer."""

    def __init__(self, in_topic: str, bootstrap_servers: str, hive_host: str):
        super().__init__(in_topic, bootstrap_servers, hive_host)


    def group_parquet(self, v: list[dict]) -> dict[str, list[dict]]:
        return {"openskin": v}

    def prune_parquet(self, v: dict) -> PrunedParquet:
        v['id'] = v['item']
        return super().prune_parquet(v)