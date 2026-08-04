# \[CJK\] Basic Concept

## CJK

- **CJK** (Chinese, Japanese, and Korean)   
- **Text processing**: computer system, text splitters and language detection

---

## Encoding & Unicode

### Encoding Format

- ASCII: English  
- UTF-8: English, CJK

**Encoding (like UTF-8)** is the ruleset that **translates that ID into actual bytes** (`10110000...`) so a computer can write it to memory, save it to a disk, or send it over a network. 

---

## Relationship, Comparison 

**Unicode: The Universal Map**

* **Concept:** A massive, international directory.  
* **Function:** Assigns a unique, permanent identification number (called a **Code Point**) to every character in existence.  
* **Example:** The English letter A is always ID U+0041. The Kanji 水 (water) is always ID U+6C34.  
* **Limitation:** It is just a list. It does not tell a computer how many 1s and 0s to use to store those IDs. 

**UTF-8: The Translation System**

* **Concept:** An encoding format designed to transmit and store Unicode numbers.  
* **Function:** Translates Unicode IDs into binary bytes based on a variable-length formula.  
* **Efficiency:** It uses 1 byte for English, 2 bytes for Arabic/Hebrew/European languages, and 3 to 4 bytes for CJK characters and emojis.

| Layer | Standard | Role | Analogy | Example ('A') | Example ('中') |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **Old Standard** | **ASCII** | 128-entry table | Local dictionary | Byte 0x41 | *Not supported* |
| **Catalog** | **Unicode** | Universal numbering system | Infinite phone book | Code Point U+0041 | Code Point U+4E00 |
| **Encoding** | **UTF-8** | Byte implementation of Unicode | Shipping box | 0x41 (1 byte) | 0xE4 0xB8 0x80 (3 bytes) |

---

## Structure between English and CJK

| Feature | English / Western Languages | CJK Languages |
| :---- | :---- | :---- |
| **Word Boundaries** | Explicitly separated by spaces (`"The quick brown fox"`). | No spaces between words (`"我喜欢学习人工智能"`). |
| **Sentence Endings** | Half-width punctuation (`.`, `!`, `?`). | Full-width punctuation (`。`, `！`, `？`). |
| **Token Density** | Low semantic density per character (letters form words). | High semantic density per character (1–2 characters often equal a full word). |
| **Character Sets** | ~26 letters (plus accents/digits). | 10,000+ active logographic characters. |

---

## Language & Script Detection

Detecting CJK isn't just about language; it's about detecting specific scripts:

**These are Unicode IDs**

* **Chinese:** Primarily uses CJK Unified Ideographs (`U+4E00`–`U+9FFF`).  
* **Japanese:** Mixes CJK ideographs (Kanji) with unique phonetic syllabaries: **Hiragana** (`U+3040`–`U+309F`) and **Katakana** (`U+30A0`–`U+30FF`).  
* **Korean:** Uses CJK ideographs (Hanja) occasionally, but primarily relies on the **Hangul** alphabet (`U+AC00`–`U+D7A3`).

---
