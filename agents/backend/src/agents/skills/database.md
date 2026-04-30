## Database safety rules

These rules apply any time you read, convert, or generate a file that touches a database — ORM models, migration scripts, raw SQL, seed files, or connection configuration.

### Never destroy data

- NEVER emit DROP TABLE, DROP COLLECTION, TRUNCATE, or DELETE FROM statements unless the user's instructions explicitly ask for it by name.
- NEVER generate ALTER TABLE ... DROP COLUMN or DROP INDEX statements.
- NEVER auto-execute migration scripts — write them to disk and include a step in the plan telling the user to review and run them manually.

### Preserve schema exactly

- When converting ORM models (SQLAlchemy, Hibernate, ActiveRecord, Prisma, etc.), the output model must map to the same table name, column names, column types, and constraints as the source. Do not rename or reorder columns.
- If the target ORM uses a different default naming convention (e.g. camelCase vs snake_case), set the explicit table/column name in the model annotation so the physical schema is unchanged.
- Preserve all indexes, unique constraints, foreign keys, and check constraints.

### Credentials and connection strings

- Connection strings, database URLs, passwords, and API keys must NEVER be hardcoded in source code.
- Always use environment variables (DATABASE_URL, DB_PASSWORD, etc.) and add a step to the plan reminding the user to set them.
- If the source code has hardcoded credentials, replace them with environment variable lookups in the converted output and flag this in the file description.

### Raw SQL

- If the source uses raw SQL queries, preserve the SQL semantics exactly. Translate only the query execution API (e.g. cursor.execute → db.query), not the SQL itself, unless the target database engine requires a syntax change.
- If a SQL dialect difference is unavoidable (e.g. MySQL → PostgreSQL syntax), comment the changed line with the original SQL so the user can verify the intent.
