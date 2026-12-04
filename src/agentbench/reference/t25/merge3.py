"""Reference three-way JSON merge for task t25."""


def eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return set(a) == set(b) and all(eq(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(eq(x, y) for x, y in zip(a, b))
    return a == b


class _Missing:
    def __repr__(self):
        return "<missing>"


MISSING = _Missing()


def merge(base, ours, theirs, path="", conflicts=None):
    if conflicts is None:
        conflicts = []
    if eq(ours, theirs):
        return ours
    if eq(ours, base):
        return theirs
    if eq(theirs, base):
        return ours
    if isinstance(ours, dict) and isinstance(theirs, dict):
        b = base if isinstance(base, dict) else {}
        out = {}
        for key in sorted(set(b) | set(ours) | set(theirs)):
            child = f"{path}.{key}" if path else key
            bv = b.get(key, MISSING)
            ov = ours.get(key, MISSING)
            tv = theirs.get(key, MISSING)
            if eq(ov, tv):
                if ov is not MISSING:
                    out[key] = ov
                continue
            if eq(ov, bv):
                if tv is not MISSING:
                    out[key] = tv
                continue
            if eq(tv, bv):
                if ov is not MISSING:
                    out[key] = ov
                continue
            if ov is MISSING or tv is MISSING:
                conflicts.append(child)
                continue
            if isinstance(ov, dict) and isinstance(tv, dict):
                sub = merge(bv if isinstance(bv, dict) else {}, ov, tv, child, conflicts)
                out[key] = sub
                continue
            conflicts.append(child)
        return out
    if isinstance(ours, list) and isinstance(theirs, list) and isinstance(base, list):
        if len(ours) == len(theirs) == len(base):
            return [merge(base[i], ours[i], theirs[i], f"{path}[{i}]", conflicts)
                    for i in range(len(base))]
        conflicts.append(path or "$")
        return ours
    conflicts.append(path or "$")
    return ours


def merge3(base, ours, theirs):
    conflicts = []
    merged = merge(base, ours, theirs, "", conflicts)
    return {"merged": merged, "conflicts": sorted(set(conflicts))}
