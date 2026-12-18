FROM python:3.14.10-slim-trixie

WORKDIR /app

# Install Java for PySpark
RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-21-jre-headless && \
    rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
ENV PATH="${JAVA_HOME}/bin:${PATH}"

COPY requirements.txt ./

RUN --mount=type=cache,mode=0755,target=/root/.cache/pip \
    pip install -r requirements.txt

COPY ./src ./

RUN python -m compileall -q .

ENV IN_TOPIC="biquote_out_parquet"
ENV OUT_TOPIC="volatility_model_out"

ENTRYPOINT ["python", "main.py"]