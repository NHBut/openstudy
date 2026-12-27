import unicodedata


def normalize_vi(text: str) -> str:
    """Fold Vietnamese accents and lowercase text for accent-insensitive search."""
    replaced = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", replaced)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return " ".join(stripped.lower().split())
