# useful sql

## get all enum type

SELECT n.nspname AS schema\_name,

       t.typname AS enum\_name

FROM pg\_type t

JOIN pg\_catalog.pg\_namespace n ON n.oid \= t.typnamespace

WHERE t.typtype \= 'e';

\- \- \- \- \- \- \- \- \-

## Checking Values in an Existing Enum 

SELECT enumlabel FROM pg\_enum WHERE enumtypid \= 'status\_enum'::regtype ORDER BY enumsortorder; 

\- \- \- \- \- \- \- \- \-

## Removing or Changing Values (Migration Pattern) 

\-- Step 1: Create a new ENUM type with the desired values

CREATE TYPE status\_enum\_new AS ENUM ('pending', 'active', 'completed');

\-- Step 2: Update table columns to use the new type (casting existing data)

ALTER TABLE orders 

  ALTER COLUMN status TYPE status\_enum\_new 

  USING status::text::status\_enum\_new;

\-- Step 3: Drop the old ENUM type

DROP TYPE status\_enum;

\-- Step 4: Rename the new ENUM type to the original name

ALTER TYPE status\_enum\_new RENAME TO status\_enum;
