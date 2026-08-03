# Postgres

# basis

## Database URL Format

```
postgresql://[user][:password]@[host][:port]/[dbname][?param1=value1&...]
```

### Example (Local)

postgresql://postgres:password@localhost:5432/my\_db 

### Example (Prod)

postgresql://admin:secret\_key@db-instance.cluster-xyz.us-east-1.rds.amazonaws.com:5432/production\_db?sslmode=verify-full   
---
