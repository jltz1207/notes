# Embedding Pipeline Management

## Embedding Function

- The engine under the hood.
- If you don't choose one, Chroma uses a basic local model (`all-MiniLM-L6-v2`).
- While convenient, professional applications often need more "intelligence" (OpenAI) or "privacy" (local HuggingFace models).

### Swapping the "Engine"

- Chroma provides a utility module to easily swap models. When you change the embedding function, you are changing how the database "understands" language.

#### Model A - OpenAI

- High intelligence, paid.

![][image26]

#### Model B - Local Models

- Privacy, free.

![][image27]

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

![][image28]

### Example - CLIP (Contrastive Language-Image Pre-training)

- Trained on millions of pairs of images and their captions.

- **Two Encoders:** CLIP has an "Image Brain" and a "Text Brain."
- **The Bridge:** During training, it learns to make the output of both brains identical when they are looking at the same thing.

#### Two Encoders

1. **Image Encoder**: (e.g., a Vision Transformer) turns a 2D grid of pixels into a vector of 512 numbers.
2. **Text Encoder**: (e.g., a Transformer) turns a string of text into a vector of 512 numbers.

To find the best match (image to the text):

- It calculates the mathematical difference between the text vector and the image vector.

### The "Pipeline"

![][image29]

### Implementation

![][image30]

[image26]: ../images/image26.png
[image27]: ../images/image27.png
[image28]: ../images/image28.png
[image29]: ../images/image29.png
[image30]: ../images/image30.png
