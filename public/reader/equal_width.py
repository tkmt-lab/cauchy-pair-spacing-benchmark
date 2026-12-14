"""Rational bounds and fixed points for the equal-width endpoint branch."""
from fractions import Fraction
from math import isqrt


def endpoint_results():
    # Endpoints p = 2/5 and 3/5 have the same k. The only positive root
    # of P gives the minimum in the equal-width design interval.
    k = Fraction(24, 25)

    def polynomial(v):
        return (7*k*k + (8*k*k-10*k)*v + (2*k*k-31*k)*v**2
                - (25*k+4)*v**3 - (6*k+4)*v**4 - v**5)

    def squared_distance(v):
        return v*(v+2)/k

    def numerator(v):
        return k*v*(v*(v+2) + k*(4*v+7))

    def denominator(v):
        return 2*(v+2)*(v*(v+2)+k)**2

    lo, hi = Fraction(0), Fraction(1)
    if polynomial(lo) <= 0 or polynomial(hi) >= 0:
        raise ValueError("endpoint polynomial: no sign bracket")
    for _ in range(64):
        mid = (lo + hi) / 2
        if polynomial(mid) > 0:
            lo = mid
        else:
            hi = mid
    scale = 10**9
    # Integer square roots of the scaled bounds round outwards. The upper
    # endpoint is increased by one even when its square root is integral.
    lower = isqrt(int(squared_distance(lo) * scale**2))
    upper = isqrt(int(squared_distance(hi) * scale**2)) + 1
    value_lo = Fraction(1, 2) - numerator(hi)/denominator(lo)
    value_hi = Fraction(1, 2) - numerator(lo)/denominator(hi)
    rows = [
        ("d_min", Fraction(lower, scale), Fraction(upper, scale)),
        ("I_min", Fraction((value_lo*scale)//1, scale), Fraction(-((-value_hi*scale)//1), scale)),
    ]
    for d, v in ((0, Fraction(0)), (1, Fraction(2, 5)), (2, Fraction(6, 5))):
        if squared_distance(v) != d**2:
            raise ValueError("endpoint coordinate mismatch")
        value = Fraction(1, 2) - numerator(v) / denominator(v)
        rows.append((f"I_at_d={d}", value, value))
    return "quantity\tlower\tupper\n" + "".join(f"{key}\t{a}\t{b}\n" for key, a, b in rows)
