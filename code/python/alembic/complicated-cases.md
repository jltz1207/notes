# Complicated Case

## Add non-nullable column to existing table

**PROBLEM:**

-  can’t add a column with no value

**SOLUTION:**  
**(A) change the migration upgrade() code**  
![][image43]

**(B) set nullable first**

def upgrade() \-\> None:  
    \# Step 1: add as nullable first — existing rows can't satisfy NOT NULL yet  
    op.add\_column(  
        'AsistantKnowledgeBases',  
        sa.Column('created\_by', sa.String(length=255), nullable=True)  
    )

    \# Step 2: one-time backfill for all existing rows  
    op.execute(  
        "UPDATE \\"AsistantKnowledgeBases\\" SET created\_by \= 'system' WHERE created\_by IS NULL"  
    )

    \# Step 3: now safe to enforce NOT NULL — every row has a value  
    op.alter\_column(  
        'AsistantKnowledgeBases',  
        'created\_by',  
        nullable=False  
    )  
---

## Change database

1. delete migrations/versions folder  
2. change db link in **alembic.ini** and **.env** (db url link)  
- aware encoding

![][image44]

3. migrate again

---

1\. Drop Table with old name   
2\. Create Table with new name (reuse enum)

change the automatic script

- reuse the enum variable inside the postgre

    op.create\_table('AsistantKnowledgeBases',  
    sa.Column(  
            'status',  
            postgresql.ENUM('ACTIVE', 'ARCHIVED', 'DELETED', name\='statusenum', create\_type\=False), \# \<-- CRITICAL  
            nullable\=False  
        ),

---

## To change Enum class 

The reason Alembic generated an empty migration (or didn't explicitly sense the enum variance) is due to a well-known limitation in its core engine: **Alembic's `--autogenerate` feature does not detect internal option updates within an existing Python `Enum` class out of the box.** 

- need to manually write out the raw PostgreSQL execution commands to add your new choices   
  ![][image45]

[image43]: images/image43.png
[image44]: images/image44.png
[image45]: images/image45.png
