CREATE ROLE analyst LOGIN PASSWORD 'analyst';

-- GRANT CONNECT ON DATABASE hive TO analyst;
GRANT USAGE ON SCHEMA public TO analyst;

CREATE DATABASE analytics OWNER analyst;