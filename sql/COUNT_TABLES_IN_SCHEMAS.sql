SELECT table_schema, COUNT(*) AS table_count
FROM information_schema.tables
WHERE table_schema ~ '^(kgs|isos|result)_[0-9]{2}$'
GROUP BY table_schema
HAVING COUNT(*) > 0
ORDER BY table_schema;
