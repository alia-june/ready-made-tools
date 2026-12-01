"""Scoped structural graph copy; stable exact built-in inputs only."""
from collections import deque


class CopyRejected(ValueError):
    pass


def checked_copy(root, *, max_items=100000, max_depth=64, max_cost=8388608):
    for n, cap in ((max_items, 100000), (max_depth, 64), (max_cost, 8388608)):
        if type(n) is not int or not 0 <= n <= cap:
            raise CopyRejected("invalid limit")
    nodes, copies = {}, {}
    count = cost = 0

    def scalar(x):
        t = type(x)
        return any(t is k for k in (type(None), bool, int, float, complex, str, bytes))

    def scan(x, depth):
        nonlocal count, cost
        count += 1
        if count > max_items or depth > max_depth:
            raise CopyRejected("graph limit")
        t = type(x)
        if scalar(x):
            cost += (4 * len(x) if t is str else len(x) if t is bytes else
                     (x.bit_length() + 7) // 8 if t is int else 16)
        elif id(x) not in nodes:
            if not any(t is k for k in (list, dict, tuple, deque, bytearray)):
                raise CopyRejected("unsupported type")
            nodes[id(x)] = x
            if t is bytearray:
                cost += len(x)
                if cost <= max_cost:
                    copies[id(x)] = bytearray(x)
            elif t is list:
                copies[id(x)] = []
            elif t is dict:
                copies[id(x)] = {}
            elif t is deque:
                copies[id(x)] = deque(maxlen=x.maxlen)
            if t is dict:
                for k, v in x.items():
                    if type(k) is not str:
                        raise CopyRejected("non-string key")
                    scan(k, depth + 1)
                    scan(v, depth + 1)
            elif t is not bytearray:
                for v in x:
                    scan(v, depth + 1)
        if cost > max_cost:
            raise CopyRejected("scalar limit")

    scan(root, 0)

    def resolve(x, depth=0):
        if scalar(x):
            return x
        if depth > max_depth:
            raise CopyRejected("immutable resolution depth")
        i = id(x)
        if i not in copies:
            copies[i] = tuple(resolve(v, depth + 1) for v in x)
        return copies[i]

    for x in nodes.values():
        resolve(x)
    for i, x in nodes.items():
        y = copies[i]
        t = type(x)
        if t is dict:
            for k, v in x.items():
                y[k] = resolve(v)
        elif t is list or t is deque:
            y.extend(resolve(v) for v in x)

    # Verify exact edge correspondence and mutable separation before return.
    mutable_ids = {i for i, x in nodes.items() if type(x) is not tuple}
    output_ids = {id(copies[i]) for i in mutable_ids}
    if len(output_ids) != len(mutable_ids) or output_ids & mutable_ids:
        raise CopyRejected("identity postcondition")
    for i, x in nodes.items():
        y = copies[i]
        t = type(x)
        if type(y) is not t or len(x) != len(y):
            raise CopyRejected("shape postcondition")
        if t is bytearray:
            valid = x == y
        elif t is dict:
            valid = all(k is a and resolve(v) is b for (k, v), (a, b) in zip(x.items(), y.items()))
        else:
            valid = all(resolve(v) is w for v, w in zip(x, y))
            if t is deque:
                valid = valid and x.maxlen == y.maxlen
        if not valid:
            raise CopyRejected("edge postcondition")
    return resolve(root)
