# Embedding Pipeline Management

## Embedding Function

- The engine under the hood.
- If you don't choose one, Chroma uses a basic local model (`all-MiniLM-L6-v2`).
- While convenient, professional applications often need more "intelligence" (OpenAI) or "privacy" (local HuggingFace models).

---
### Swapping the "Engine"

- Chroma provides a utility module to easily swap models. When you change the embedding function, you are changing how the database "understands" language.

#### Model A - OpenAI

High intelligence, paid.

```python
from chromadb.utils import embedding_functions

# Define the function
openai_ef = embedding_functions.OpenAIEmbeddingFunction(
                api_key="YOUR_OPENAI_API_KEY",
                model_name="text-embedding-3-small"
            )

# Pass it to the collection
collection = client.get_or_create_collection(
    name="pro_docs",
    embedding_function=openai_ef
)
```

#### Model B - Local Models

Privacy, free.

```python
huggingface_ef = embedding_functions.HuggingFaceEmbeddingFunction(
    api_key="YOUR_HF_TOKEN",
    model_name="sentence-transformers/all-mpnet-base-v2"
)
```

---

## The Dimensionality Lock

- Every model has a specific "dimension".
- **OpenAI small:** 1536 dimensions vs **HuggingFace MiniLM:** 384 dimensions.

**The Pipeline Rule:** If you embed your documents with OpenAI, you **must** also embed your query with OpenAI. If you try to query an OpenAI collection with a HuggingFace vector, the math will fail because the "shapes" don't match.

---

## Multimodal Pipelines (Text + Images)

One of the most powerful features of a professional pipeline is **Multimodal** search. You can use a model like **CLIP** to turn both images and text into the *same* vector space.

**The result:** You can search for an image by typing a text description, or find similar images using an image as a query.

- The "No-Label" workflow — AI can recognise the data (image).

```python
# Conceptualizing a Multimodal Collection
clip_ef = embedding_functions.OpenCLIPEmbeddingFunction()
image_collection = client.get_or_create_collection(
    name="product_photos",
    embedding_function=clip_ef
)
```

---
### Example - CLIP (Contrastive Language-Image Pre-training)

- Trained on millions of pairs of images and their captions.

- **Two Encoders:** CLIP has an "Image Brain" and a "Text Brain."
- **The Bridge:** During training, it learns to make the output of both brains identical when they are looking at the same thing.

#### Two Encoders

1. **Image Encoder**: (e.g., a Vision Transformer) turns a 2D grid of pixels into a vector of 512 numbers.
2. **Text Encoder**: (e.g., a Transformer) turns a string of text into a vector of 512 numbers.

To find the best match (image to the text):

- It calculates the mathematical difference between the text vector and the image vector.

---
### The "Pipeline"

In a professional setting, your pipeline looks like this:

1. **Ingestion:** You feed a folder of images into the **Image Encoder**.
2. **Storage:** You store those vectors in ChromaDB.
3. **Querying:** When a user types "red sports car," you feed that text into the **Text Encoder**.
4. **Retrieval:** Chroma finds the image vectors that are mathematically closest to the "red sports car" text vector.

---
### Implementation

```python
from chromadb.utils.embedding_functions import OpenCLIPEmbeddingFunction
from chromadb.utils.data_loaders import ImageLoader

# 1. Setup the 'Multimodal' brain
embedding_function = OpenCLIPEmbeddingFunction()
data_loader = ImageLoader()  # Helps Chroma read image files

# 2. Create the collection
collection = client.create_collection(
    name="multimodal_gallery",
    embedding_function=embedding_function,
    data_loader=data_loader
)

# 3. Add an image (via its file path)
collection.add(
    ids=["img_001"],
    uris=["./photos/sunrise.jpg"]
)

# 4. Search using TEXT
results = collection.query(
    query_texts=["a bright morning"]
)
```
