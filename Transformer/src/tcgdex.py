from datetime import datetime, timezone
import json
from atransformer import ATransformer, PrunedParquet


class TCGDexTransformer(ATransformer):
    """docstring for TCGDexTransformer."""

    def __init__(self, in_topic: str, bootstrap_servers: str, hive_host: str):
        super().__init__(in_topic, bootstrap_servers, hive_host)
        self.seen = set()
    
    
    def group_parquet(self, v: list[dict]) -> dict[str, list[dict]]:
        groups: dict[str, list[dict]] = {}
        seen = set()
        source = "tcgplayer"

        for record in v:
            prices = record.get("tcgplayer")

            if not prices:
                continue

            if isinstance(prices, str):
                prices = json.loads(prices)

            timestamp = prices.get("updated") or record["observed_at"]

            for variant, price in prices.items():
                if not isinstance(price, dict):
                    print("Price not a dictionary")
                    continue

                card_id = f"{record['id']}_{variant}"

                key = (card_id, source, timestamp)

                if key in seen:
                    print(f"Key already seen for {card_id}")
                    continue

                seen.add(key)

                groups.setdefault(source, []).append({
                    "id": card_id,
                    "bid": price.get("marketPrice"),
                    "high": price.get("highPrice"),
                    "low": price.get("lowPrice"),
                    "timestamp": timestamp,
                })

        return groups
    
    def prune_parquet(self, v: dict) -> PrunedParquet:
        timestamp = v["timestamp"]

        if isinstance(timestamp, (int, float)):
            timestamp = datetime.fromtimestamp(
                timestamp / 1000,
                tz=timezone.utc
            )

        elif isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )

        return {
            "id": v["id"],
            "bid": v["bid"],
            "high": v["high"],
            "low": v["low"],
            "timestamp": timestamp,
        }