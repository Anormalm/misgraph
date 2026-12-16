def parse_side(value, valid_names):
    if not isinstance(value, list):
        return set(), False
    found = set()
    valid = True
    for t in value:
        if not (
            isinstance(t, list)
            and len(t) == 3
            and all(type(x) is str and x in valid_names for x in t)
            and len(set(t)) == 3
        ):
            valid = False
            continue
        key = tuple(sorted(t))
        if key in found:
            valid = False
        found.add(key)
    return found, valid


def grade(row, key):
    """Check the signed change, direction and membership of each reported triangle."""
    response = row.get("response")
    obj = response if row["finish"] == "stop" and isinstance(response, dict) else {}
    names = set(key["vertices"])
    gained, valid_gains = parse_side(obj.get("gained"), names)
    lost, valid_losses = parse_side(obj.get("lost"), names)
    true_gains = {tuple(t) for t in key["gained"]}
    true_losses = {tuple(t) for t in key["lost"]}
    well_formed = valid_gains and valid_losses and gained.isdisjoint(lost)
    scalar = obj.get("answer")
    count = type(scalar) is int and scalar == key["answer"]
    valid = well_formed and type(scalar) is int and set(obj) == {"gained", "lost", "answer"}
    exact = well_formed and gained == true_gains and lost == true_losses
    return {
        "count": count,
        "exact": exact,
        "joint": valid and count and exact,
        "valid": valid,
        "cutoff": row["finish"] == "length",
        "gained_missing": sorted(true_gains - gained),
        "lost_missing": sorted(true_losses - lost),
        "gained_extra": sorted(gained - true_gains),
        "lost_extra": sorted(lost - true_losses),
        "tp": len(gained & true_gains) + len(lost & true_losses),
        "fp": len(gained - true_gains) + len(lost - true_losses),
        "fn": len(true_gains - gained) + len(true_losses - lost),
        "predicted_delta": scalar if type(scalar) is int else None,
    }
