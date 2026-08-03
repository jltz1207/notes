# Document-loader

# concept

| Feature | path | bytes |
| :---- | :---- | :---- |
| **Input Type** | str or pathlib.Path | bytes or io.BytesIO |
| **Source** | Disk / File System | RAM / Memory |
| **I/O Overhead** | Requires disk read operations | No disk I/O needed |
| **Memory Usage** | Lower initial RAM footprint (allows streaming) | Loads the entire file payload into RAM |
| **Common Origin** | Local folders, network drives, mounted volumes | Web uploads, API calls, Cloud buckets (S3, GCS) |

Example Document strucuture (metadata)  
![][image1]

# pdf

# PDF

## Code

- 1 Document object **:** 1 Page

![][image2]

![][image3]

---

## Schema of Document

![][image4]  
![][image5]

# text

# Text

![][image6]

---

## Returned object

![][image7]

- the len(documents) is always  1  
- only one Document exist

# md

![][image8]

[image1]: images/image1.png
[image2]: images/image2.png
[image3]: images/image3.png
[image4]: images/image4.png
[image5]: images/image5.png
[image6]: images/image6.png
[image7]: images/image7.png
[image8]: images/image8.png
