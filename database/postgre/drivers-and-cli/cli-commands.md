# CLI

1. psql \-U postgres

   ```
   psql: Runs the built-in Postgres terminal command-line tool inside the container.
   -U postgres: Logs you in as the default administrative user named postgres.
   ```

2. Useful Command

   ```
   \l : List all available databases.
   \c <database_name> : Connect/switch to a specific database (e.g., \c loginapi_db).
   \dt : List all tables in the current database (crucial for checking if Alembic migrations actually
   ```

3. Run queries

   ```sql
   -- 1. Check all users
   SELECT * FROM users;

   -- 2. Grab specific columns with a condition
   SELECT id, email, created_at
   FROM users
   WHERE is_active = true
   LIMIT 5;

   -- 3. Check Alembic's internal migration version history table
   SELECT * FROM alembic_version;
   ```

4. Get out

   ```
   \q
   ```
