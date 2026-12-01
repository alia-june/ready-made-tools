"""Bounded topology inspection of stable exact Python built-in graphs."""
from collections import deque


class InspectionRejected(ValueError):
    """Graph or limits are outside the admitted contract."""


def inspect_graph(value, *, max_depth=64, max_items=100_000,
                  max_scalar_cost=8_388_608):
    """Return aggregate DFS metrics, not data, addresses or copy authorization."""
    for setting, ceiling in ((max_depth, 64), (max_items, 100_000),
                             (max_scalar_cost, 8_388_608)):
        if type(setting) is not int or not 0 <= setting <= ceiling:
            raise InspectionRejected("invalid limit")
    seen, active = set(), set()
    report = dict(occurrences=0, scalar_occurrences=0, unique_containers=0,
                  mutable_containers=0, immutable_containers=0,
                  alias_edges=0, back_edges=0, max_encounter_depth=0,
                  scalar_cost=0)

    def charge(cost):
        report["scalar_cost"] += cost
        if report["scalar_cost"] > max_scalar_cost:
            raise InspectionRejected("scalar cost limit exceeded")

    def visit(item, depth):
        report["occurrences"] += 1
        if report["occurrences"] > max_items or depth > max_depth:
            raise InspectionRejected("item or depth limit exceeded")
        report["max_encounter_depth"] = max(report["max_encounter_depth"], depth)
        cls = type(item)
        if cls is str:
            cost = 4 * len(item)
        elif cls is bytes:
            cost = len(item)
        elif cls is int:
            cost = (item.bit_length() + 7) // 8
        elif cls is float or cls is bool or item is None or cls is complex:
            cost = 0
        else:
            cost = None
        if cost is not None:
            report["scalar_occurrences"] += 1
            charge(cost)
            return
        mutable = (cls is dict or cls is list or cls is set or
                   cls is deque or cls is bytearray)
        if not mutable and cls is not tuple and cls is not frozenset:
            raise InspectionRejected("unsupported type")
        identity = id(item)
        if identity in active:
            report["back_edges"] += 1
            return
        if identity in seen:
            report["alias_edges"] += 1
            return
        seen.add(identity)
        active.add(identity)
        report["unique_containers"] += 1
        report["mutable_containers" if mutable else "immutable_containers"] += 1
        try:
            if cls is bytearray:
                charge(len(item))
            elif cls is dict:
                for key, child in item.items():
                    visit(key, depth + 1)
                    visit(child, depth + 1)
            else:
                for child in item:
                    visit(child, depth + 1)
        finally:
            active.remove(identity)

    visit(value, 0)
    return report
