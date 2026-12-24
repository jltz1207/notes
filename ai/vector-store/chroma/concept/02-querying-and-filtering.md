# Advanced Querying & Filtering

## 1. Metadata Filtering (where)

Query, returning a dictionary.

---
### Common Operators

- **$eq / $ne**: Equal to / Not equal to
- **$gt / $gte**: Greater than / Greater than or equal to
- **$lt / $lte**: Less than / Less than or equal to

---
### Example 1: Single Filter

```python
results = collection.query(
    query_texts=["How do rockets work?"],
    n_results=5,
    where={"source": "nasa_handbook"}  # Only search within this source
)
```

```python
{
    'ids': [['id_102', 'id_445']],
    'distances': [[0.124, 0.256]],
    'metadatas': [[
        {'source': 'nasa_handbook', 'page': 12},
        {'source': 'nasa_handbook', 'page': 88}
    ]],
    'embeddings': None,
    'documents': [[
        "Rockets operate on Newton's Third Law of Motion...",
        "The combustion of fuel in the engine creates thrust..."
    ]],
    'uris': None,
    'data': None,
    'included': ['metadatas', 'documents', 'distances']
}
```

---
### Example 2: Logical Operators ($and / $or)

```python
results = collection.query(
    query_texts=["How do rockets work?"],
    where={
        "$and": [
            {"year": {"$gte": 2020}},
            {"status": {"$eq": "published"}}
        ]
    }
)
```

```python
{
    'ids': [['id_99', 'id_201']],
    'distances': [[0.098, 0.115]],
    'metadatas': [[
        {'year': 2022, 'status': 'published', 'author': 'Dr. Aris'},
        {'year': 2020, 'status': 'published', 'author': 'NASA Team'}
    ]],
    'documents': [[
        "Recent 2022 developments in ion propulsion suggest...",
        "The 2020 Artemis mission guidelines state that..."
    ]],
    # ... other fields ...
}
```

Example 3: Multi-Level Filter

```python
# The user's attributes (usually from your Auth system/JWT)
current_user_dept = "engineering"
current_user_clearance_levels = ["low", "medium"]  # They can see low AND medium

results = collection.query(
    query_texts=["What are our company goals for the next quarter?"],
    n_results=5,
    where={
        "$and": [
            # Requirement 1: Must be in their department OR be 'general'
            {
                "$or": [
                    {"dept": {"$eq": current_user_dept}},
                    {"dept": {"$eq": "general"}}
                ]
            },
            # Requirement 2: Clearance level must be in their allowed list
            {
                "clearance": {"$in": current_user_clearance_levels}
            }
        ]
    }
)
```

#### Tips for Permission Filters

##### Handling "Public" Data

Always include a "public" or "global" tag in your metadata. It makes your query logic simpler because you can always `$or` the user's specific permissions with `{"is_public": True}`.

##### The "Empty" Result Problem

In a security-first app, if a user has no permissions, your filter will return `None`. You should handle this gracefully in your UI:

```python
if not results['ids'] or len(results['ids'][0]) == 0:
    print("Access Denied: No documents found within your permission level.")
```

---

## Document Content Filtering (where_document)

Sometimes you want to filter based on the **text itself** without doing a full vector search. For example, "Find documents that mention 'Internal Use Only' and then do a vector search within those."

- **$contains:** Returns documents that contain a specific string.
- **$not_contains:** Returns documents that do not contain the string.

```python
results = collection.query(
    query_texts=["security protocols"],
    where_document={"$contains": "confidential"}
)
```

---

## Distance Metrics

You've seen the code `{"hnsw:space": "cosine"}`, but it's important to know *why* the math matters for your query results.

**Cosine Similarity (The Text King)**

- **Focus:** Direction/Orientation.
- **Logic:** It doesn't matter if one document is 100 words and the other is 1,000 words. If they talk about the same topic, the **angle** between their vectors will be small.
- **Best for:** Most NLP and chatbot tasks.

**L2 (Euclidean Distance)**

- **Focus:** Magnitude/Straight-line distance.
- **Logic:** It treats the vectors like points on a map. (0, 0) to (3, 4) is exactly 5 units away.
- **Best for:** Image search or when the "intensity" or "length" of the data is a key feature.

**Inner Product (IP)**

- **Focus:** Projection.
- **Logic:** Often used in recommendation systems (like Netflix or Amazon) where "popularity" or "weight" is baked into the vector itself.

---

## Querying by Vector

Sometimes, you don't have a "text question." You might already have a vector (perhaps from another search or a different model) and you want to find matches directly.

```python
# Instead of query_texts, use query_embeddings
results = collection.query(
    query_embeddings=[[0.1, 0.2, 0.3, ...]],
    n_results=3
)
```
