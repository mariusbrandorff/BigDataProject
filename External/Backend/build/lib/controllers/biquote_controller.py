from litestar import Controller, get

class BiquoteController(Controller):
    path = "/stocks"

    @get("/{name:str}")
    async def greet(self, name: str) -> dict[str, str]:
        return {"message": f"Hello, {name}!"}
