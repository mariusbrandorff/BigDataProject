from litestar import Controller, get

class OpenskinController(Controller):
    path = "/cs"

    @get("/{name:str}")
    async def greet(self, name: str) -> dict[str, str]:
        return {"message": f"Hello, {name}!"}
