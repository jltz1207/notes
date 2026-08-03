# Enum

## Enum

Because you defined the column using `Enum(StatusEnum)`, SQLAlchemy will create a native **PostgreSQL ENUM type** when you run your database migrations.

Instead of storing the integer values (`1`, `2`, `3`), SQLAlchemy by default uses the **names** of the enum keys as strings for PostgreSQL's custom type.

* In Python: You interact with it as `StatusEnum.ACTIVE`  
* In PostgreSQL: It is stored as a custom enum type containing the labels `'ACTIVE'`, `'ARCHIVED'`, or `'DELETED'`.

![][image27]

![][image28]

[image27]: images/image27.png
[image28]: images/image28.png
