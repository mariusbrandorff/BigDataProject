import requests
from litestar import Controller, get

from .topic_controller import TopicController

class TCGDexController(TopicController):
    path = "/pokemon"
    topic = "tcgdex"
    
    def subscribe_valid(self, id: str) -> bool:
        # https://api.tcgdex.net/v2/en/cards/{id}
        request = requests.get(f"https://api.tcgdex.net/v2/en/cards/{id}")
        return request.status_code == 200