FROM python:3.14.10-slim-trixie
WORKDIR /app

COPY ./pyproject.toml ./

# Caches pip dependencies, so that upon change of 1 dependency all pip dependencies don't have to be re-downloaded
RUN --mount=type=cache,mode=0755,target=/root/.cache/pip pip install .

# Copy src after requirements, as src can change without requirements. (Lets docker cache properly)
COPY ./src ./src/
COPY ./alembic.ini ./
COPY ./__main__.py ./

RUN python -m compileall -q .

CMD [ "python", "." ]