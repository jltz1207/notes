# 2.0 Setup

## Column vs mapped\_column

The core difference is that Column is the legacy syntax used in SQLAlchemy 1.x, while mapped\_column is the modern syntax introduced in SQLAlchemy 2.0 to fully support modern Python type hinting, IDE autocomplete, and strict type checkers like Mypy

### Column (old)

![][image11]

### `mapped_column` (new)![][image12]

[image11]: images/image11.png
[image12]: images/image12.png
