_RULES = [
    (("бетон", "кирпич", "цемент", "камень"), "Construction debris"),
    (("дерево", "доска", "опилки", "фанера"), "Wood waste"),
    (("металл", "арматур", "сталь", "желез"), "Metal scrap"),
    (("пластик", "полиэтилен", "упаков"), "Plastic & packaging"),
    (("краск", "раствор", "хим", "масло"), "Hazardous / chemicals"),
    (("стекл", "окно"), "Glass"),
]

def suggest_category(text: str) -> str:
    # Lightweight AI helper - keyword-based category suggestion (prototype)
    t = (text or "").strip().lower()
    if not t:
        return "Other / unknown"

    for keys, category in _RULES:
        if any(k in t for k in keys):
            return category

    return "Other / unknown"