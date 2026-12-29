import requests
from .topic_controller import TopicController

class BiquoteController(TopicController):
    path = "/stocks"
    topic = "biquote"

    def subscribe_valid(self, id: str) -> bool:
        # https://biquote.io/api/symbols/{TICKER}
        request = requests.get(f"https://biquote.io/api/symbols/{id}")
        return request.status_code == 200
