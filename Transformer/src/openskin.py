import json
from datetime import datetime, timezone
from atransformer import ATransformer, PrunedParquet

class OpenSkinTransformer(ATransformer):
    """docstring for OpenSkinTransformer."""

    def __init__(self, in_topic: str, bootstrap_servers: str, hive_host: str):
        super().__init__(in_topic, bootstrap_servers, hive_host)
        self.seen = set()


    def group_parquet(self, v: list[dict]) -> dict[str, list[dict]]:
        groups: dict[str, list[dict]] = {}

        for record in v:
            item = record["item"]
            prices = json.loads(record["prices"])
             
            for source, price in prices.items():
                timestamp = price.get("updated_at")
                if timestamp is None: continue 

                key = (item, source, timestamp)
                if key in self.seen: continue
                self.seen.add(key)

                bid = price.get("bid") 
                high = price.get("max_ask", price.get("ask"))
                low = price.get("ask")

                highestbid = price.get("highest_bid")

                if bid is None: 
                    bid = highestbid ##csfloat har highest bid

                if bid is None and highestbid is None:
                     bid = (high + low) /2 ##fallback  

                groups.setdefault(source, []).append({
                    "id": item,
                    "bid": bid,
                    "high": high,
                    "low": low,
                    "timestamp": timestamp,
                    } 
                )
        return groups;

    def prune_parquet(self, v: dict) -> PrunedParquet:
        updated_at = v["timestamp"]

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
           "id": v["id"],
           "bid": v["bid"],
           "high": v["high"],
           "low": v["low"],
           "timestamp": updated_at,
        }
        #return super().prune_parquet(v)