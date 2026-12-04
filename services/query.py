"""Evaluate a Notion-style filter dict against a row's plain values (used by the vault and the test fake)."""


def match(flt, v):
    if "or" in flt:
        return any(match(f, v) for f in flt["or"])
    if "and" in flt:
        return all(match(f, v) for f in flt["and"])
    value = v.get(flt["property"])
    cond = next(iter(x for k, x in flt.items() if k != "property"))
    if "equals" in cond:
        return value == cond["equals"]
    if "is_not_empty" in cond:
        return bool(value)
    if "is_empty" in cond:
        return not value
    if "contains" in cond:
        return cond["contains"] in (value or [])
    if "on_or_after" in cond:
        return bool(value) and value >= cond["on_or_after"]
    if "on_or_before" in cond:
        return bool(value) and value <= cond["on_or_before"]
    raise NotImplementedError(cond)
