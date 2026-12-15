from litestar import Controller, get

class TCGDexController(Controller):
    path = "/pokemon"

    @get("/{name:str}")
    async def greet(self, name: str) -> dict[str, str]:
        return {"message": f"Hello, {name}!"}
