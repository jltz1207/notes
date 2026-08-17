# Advanced Querying & Filtering

## 1. Metadata Filtering (where)

- Query, returning a dictionary.

### Common Operators

![][image16]

### Example 1: Single Filter

![][image17]
![][image18]

### Example 2: Logical Operators ($and / $or)

![][image19]
![][image20]

Example 3: Multi-Level Filter
**![][image21]**

#### Tips for Permission Filters

##### Handling "Public" Data

Always include a "public" or "global" tag in your metadata. It makes your query logic simpler because you can always `$or` the user's specific permissions with `{"is_public": True}`.

##### The "Empty" Result Problem

In a security-first app, if a user has no permissions, your filter will return `None`. You should handle this gracefully in your UI:

![][image22]

---

## Document Content Filtering (where_document)

![][image23]

---

## Distance Metrics

![][image24]

---

## Querying by Vector

![][image25]

[image16]: ../images/image16.png
[image17]: ../images/image17.png
[image18]: ../images/image18.png
[image19]: ../images/image19.png
[image20]: ../images/image20.png
[image21]: ../images/image21.png
[image22]: ../images/image22.png
[image23]: ../images/image23.png
[image24]: ../images/image24.png
[image25]: ../images/image25.png
