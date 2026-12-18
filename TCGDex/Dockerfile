FROM python:3.14.10-slim-trixie AS builder

WORKDIR /app

COPY ./requirements.txt ./

RUN --mount=type=cache,mode=0755,target=/root/.cache/pip pip install -r requirements.txt

COPY ./src ./

RUN python -m compileall -q .

ENV IN_TOPIC="tcgdex_in"
ENV OUT_TOPIC="tcgdex_out"
ENV PYTHONUNBUFFERED=1



ENTRYPOINT [ "python", "main.py" ]