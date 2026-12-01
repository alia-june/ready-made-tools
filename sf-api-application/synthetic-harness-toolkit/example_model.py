"""Finite token accounting example; not an actual authorization mechanism."""
def debit(remaining, cost):
    if type(remaining) is not int or type(cost) is not int or not 0 <= remaining <= 8 or not 1 <= cost <= 8:
        return None
    if cost > remaining:
        return None
    return remaining-cost
