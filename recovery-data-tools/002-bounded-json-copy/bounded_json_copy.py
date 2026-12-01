"""Bounded structural copy of stable, exact Python JSON data trees."""
import math


class CopyRejected(ValueError):
    """Input or configured limit is outside the admitted contract."""


def copy_json(value, *, max_depth=64, max_items=100_000,
              max_scalar_cost=8_388_608):
    """Return a detached tree; reject cycles, unsupported types and excess cost.

    Root depth is zero. Items include containers, keys and values, counted per
    occurrence. Scalar cost is a conservative accounting unit, not a memory or
    encoded-size guarantee. Input must remain stable throughout the operation.
    """
    for setting, ceiling in ((max_depth, 64), (max_items, 100_000),
                             (max_scalar_cost, 8_388_608)):
        if type(setting) is not int or not 0 <= setting <= ceiling:
            raise CopyRejected("invalid limit")
    active = set()
    remaining_items = max_items
    remaining_cost = max_scalar_cost

    def visit(item, depth):
        nonlocal remaining_items, remaining_cost
        remaining_items -= 1
        if remaining_items < 0 or depth > max_depth:
            raise CopyRejected("item or depth limit exceeded")
        cls = type(item)
        if cls is str:
            cost = 12 * len(item) + 2
        elif cls is int:
            cost = item.bit_length() + 2
        elif cls is float:
            if not math.isfinite(item):
                raise CopyRejected("non-finite number")
            cost = 32
        elif cls is bool or item is None:
            cost = 5
        elif cls is list or cls is dict:
            cost = 2
        else:
            raise CopyRejected("unsupported type")
        remaining_cost -= cost
        if remaining_cost < 0:
            raise CopyRejected("scalar cost limit exceeded")
        if cls is not list and cls is not dict:
            return item
        identity = id(item)
        if identity in active:
            raise CopyRejected("cycle detected")
        active.add(identity)
        try:
            if cls is list:
                return [visit(child, depth + 1) for child in item]
            result = {}
            for key, child in item.items():
                if type(key) is not str:
                    raise CopyRejected("non-string key")
                copied_key = visit(key, depth + 1)
                result[copied_key] = visit(child, depth + 1)
            return result
        finally:
            active.remove(identity)

    return visit(value, 0)
