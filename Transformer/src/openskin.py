from datetime import datetime, timezone
from atransformer import ATransformer, PrunedParquet

class OpenSkinTransformer(ATransformer):
    """docstring for OpenSkinTransformer."""

    def __init__(self, in_topic: str, bootstrap_servers: str, hive_host: str):
        super().__init__(in_topic, bootstrap_servers, hive_host)


    def group_parquet(self, v: list[dict]) -> dict[str, list[dict]]:
        return {"openskin": v}

    def prune_parquet(self, v: dict) -> PrunedParquet:
        updated_at = v['updated_at']

        if isinstance(updated_at, (int, float)):
            updated_at = datetime.fromtimestamp(
                updated_at / 1000,
                tz=timezone.utc
            ) 
        elif isinstance(updated_at, (str)):
                    updated_at = datetime.fromisoformat(
                        updated_at.replace("Z", "+00:00")
            ) 

        return {
           "id": v["item"],
           "icon_url": v["icon_url"],
           "prices": v["prices"],
           "links": v["links"],
           "lowest_ask": v["lowest_ask"],
           "timestamp": updated_at,
        }
        #return super().prune_parquet(v)