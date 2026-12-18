import requests
from litestar import Controller, get

from .topic_controller import TopicController

class OpenskinController(TopicController):
    path = "/cs"
    topic = "openskin"

    def subscribe_valid(self, id: str) -> bool:
        # https://api.openskin.dev/v1/prices?item={id}
        request = requests.get(f"https://api.openskin.dev/v1/prices?item={id}")
        return request.status_code == 200