"""Conservative portion parser. Unrecognized ingredients require manual review."""

import re

PORTIONS = {
    "egg": (72, "large egg, no added fat"),
    "bacon": (43, "cooked bacon slice"),
    "coffee": (2, "8 oz black coffee"),
}
COUNTS = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
}
ITEM = re.compile(
    r"(?:(\d+|a|an|one|two|three|four|five|six) )?(?:(?:slices?|strips?|cups?) of )?(?:(?:large|black|cooked) )?(egg|coffee|bacon)s?"
)


def estimate(description, custom=None):
    text = re.sub(r"\s+", " ", description.lower()).strip(" .!")
    text = re.sub(
        r"^(?:log |record )?(?:for )?(?:(?:breakfast|lunch|dinner|snack)[:,]? )?(?:i (?:had|ate) )?",
        "",
        text,
    )
    items = []
    total = 0
    missing = []
    for part in re.split(r"(?:,\s*(?:and )?| and | plus | with )", text):
        name = part.strip()
        if custom and name in custom:
            calories = custom[name]
            if type(calories) is int and 1 <= calories <= 50000:
                total += calories
                items.append(f"{name} ({calories} kcal)")
                continue
        match = ITEM.fullmatch(part.strip())
        if not match:
            missing.append(part or "portion")
            continue
        raw, food = match.groups()
        count = int(raw) if raw and raw.isdigit() else COUNTS.get(raw, 1)
        price, label = PORTIONS[food]
        if (
            not 1 <= count <= 20
            or ("cup" in part and food != "coffee")
            or (("slice" in part or "strip" in part) and food != "bacon")
        ):
            missing.append(part)
            continue
        total += count * price
        items.append(f"{count} × {label} ({count * price} kcal)")
    return {
        "items": items,
        "unknown": missing,
        "calories": None if missing or not items else total,
    }
