# Index

- database structure designed to speed up the retrieval of data.

**Without an Index:** The database starts at Row 1 and checks the email. Then Row 2. Then Row 3. It might have to look at all 1,000,000 rows just to find that one person. This is slow and uses a lot of "Disk I/O."

**With an Index:** The database creates a separate, sorted list of emails. Because this list is sorted (usually in a structure called a **B-Tree**), the database can find the email in about 20 "jumps" instead of 1 million checks.
