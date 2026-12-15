# Testing tools
These testing tools are just a consumer and a producer.

## Setup
```bash
python -m venv venv
```

### Then active the venv
(you should know how, but in case you don't)
```bash
# Powershell
venv\Scripts\Activate.ps1
```
```bash
# Bash
source venv/bin/activate
```
```bash
# Fish
source venv/Scripts/activate.fish
```
(naming differe depending on OS for some reason??)

### Install requirements

```bash
pip install -r requirements.txt
```

### Start Kafka
```bash
docker compose up -d
```

### Run
```bash
python ./main.py -i ${IN_TOPIC} -o ${OUT_TOPIC}
```

### Enjoy
???


# New Docker compose¨
If the `lib` folder is already there with the `postgresql.jar`, delete it and run this:
```
mkdir lib
```
```
curl -fL -o lib/postgresql.jar https://jdbc.postgresql.org/download/postgresql-42.7.4.jar
```
```
docker compose up -d
```