from litestar import Litestar, get
import uvicorn

app  = Litestar()


@get("/health")
async def health():
    return {"status": "ok"}

@get("/suggestion")
async def sugg():
    return "kys"


if __name__ == "__main__":
    uvicorn.run(app)