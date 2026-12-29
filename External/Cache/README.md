# Running

Arguments can be passed via environment variables or command line arguments. The following environment variables are available:
```bash
export HIVE_HOST=your_hive_host # host:port of the Hive server. Not including the protocol (e.g., hive://). Example: localhost:10000
export CACHE_HOST=your_cache_host # host:port of the PostgreSQL server. Not including the protocol (e.g., postgresql://). Example: localhost:5432
export SCHEDULE="*/5 * * * *"  # Cron expression for scheduling the job
```

# Database
Currently it assumes the dev and prod databases are using a user with postgres:postgres. And that the database name is analytics and exists.

## Migrations
### Auto generate migrations
```bash
alembic revision --autogenerate -m "Your message here"
```
### Apply migrations
Applies all migrations to the database.
```bash
alembic upgrade head
```