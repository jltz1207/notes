# Router(API)

## Folder Structure

![][image24]

---

## Key Concept to Master

![][image25]

---

## include\_router()

### app.include\_router()

-  break routes into smaller files and "plug" them into the main application using `app.include_router()`.


(main.py)  
![][image26]

-  import the routers and register them. This is the **Routing Assembly** phase.

(api.py)  
![][image27]

- allows you to take a group of routes defined in a separate file (a sub-router) and plug them into a larger router or the main application.

---

### v1

- **The `v1` Solution:** You keep the old logic at `/v1/users` and put the new, improved logic at `/v2/users`. This gives your users time to migrate without their apps breaking.

---

## Tags and Metadata

They are the tools you use to transform a functional API into a professional, well-documented product. They primarily control how your API is presented in the auto-generated **Swagger UI**

Think of Tags as your "Folder Dividers" and Metadata as the "Labels and Descriptions" that tell users what the folders contain.

### Tags: The Organizer

- group related endpoints together  
- visual difference  
  ![][image28]

![][image29]  
![][image30]

### Metadata: The Detailed Context

- allows adding rich descriptions, summaries, and external links to your API. You can define metadata for the **entire app** or for **specific tags**

**![][image31]**

**Visual Difference:**  
**![][image32]**  
---

[image24]: ../images/image24.png
[image25]: ../images/image25.png
[image26]: ../images/image26.png
[image27]: ../images/image27.png
[image28]: ../images/image28.png
[image29]: ../images/image29.png
[image30]: ../images/image30.png
[image31]: ../images/image31.png
[image32]: ../images/image32.png
