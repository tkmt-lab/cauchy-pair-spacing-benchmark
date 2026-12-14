"""Integrate the location Fisher information on five fixed width sections."""
import csv
import io
import math
from decimal import Decimal as D, localcontext
from fractions import Fraction

PI = D("3.141592653589793238462643383279502884197169399375105820974944592307816406")
WIDTHS = ("-0.01", "-0.005", "0", "0.005", "0.01")
WEIGHTS = (D("0.4"), D("0.6"))
FIELDS = ("epsilon", "digits", "nodes_per_panel", "candidate", "d", "I_2/5",
          "I_3/5", "dI_dd_2/5", "dI_dd_3/5", "maximizing_p", "maximum", "minimum")
# Arithmetic digits, Gauss order, decimal places of root representative, comparison tolerance.
RUNS = ((32, 24, 21, D("1e-18")), (52, 40, 36, D("1e-33")))


def legendre(n, t):
    prev, cur = D(1), t
    for j in range(2, n + 1):
        prev, cur = cur, ((2*j-1)*t*cur - (j-1)*prev)/j
    return cur, n*(prev-t*cur)/(1-t*t)


def quadrature(n, digits):
    # Eight equal panels in u, each half-line mapped as x = +/-u/(1-u).
    nodes = []
    for k in range(1, n//2 + 1):
        t = D(str(math.cos(math.pi*(k-0.25)/(n+0.5))))
        for _ in range(12):
            val, slope = legendre(n, t)
            step = val/slope
            t -= step
            if abs(step) < D(10)**(2-digits):
                break
        else:
            raise ValueError("quadrature: Gauss node failed to converge")
        _, slope = legendre(n, t)
        weight = 2/((1-t*t)*slope*slope)
        for panel in range(8):
            for sign in (-1, 1):
                u = (2*panel+1+sign*t)/16
                x, w = u/(1-u), weight/(16*(1-u)**2*PI)
                nodes.extend(((x, w), (-x, w)))
    return nodes


def fisher(nodes, epsilon, d, p):
    # Use pi*f throughout. The two opposite centres give opposite d-derivatives.
    a, b = 1+epsilon, 1-epsilon
    info, deriv = D(0), D(0)
    for x, weight in nodes:
        r, l = x-d, x+d
        qr, ql = 1/(r*r+a*a), 1/(l*l+b*b)
        right, left = p*a*qr, (1-p)*b*ql
        rx, lx = -2*r*right*qr, -2*l*left*ql
        rxx = right*qr*(8*r*r*qr-2)
        lxx = left*ql*(8*l*l*ql-2)
        score = (rx+lx)/(right+left)
        info += weight*score*(rx+lx)
        deriv += weight*score*(2*(lxx-rxx)-score*(lx-rx))
    return info, deriv


def stationary(nodes, epsilon, p, places):
    def slope(d):
        return fisher(nodes, epsilon, d, p)[1]
    a, b = D("0.85"), D("1.10")
    fa, fb = slope(a), slope(b)
    if not fa < 0 < fb:
        raise ValueError(f"epsilon={epsilon} p={p}: stationary bracket failed")
    for _ in range(20):
        if fb == fa:
            raise ValueError(f"epsilon={epsilon} p={p}: duplicate secant slopes")
        c = b - fb*(b-a)/(fb-fa)
        if not D("0.85") < c < D("1.10"):
            raise ValueError(f"epsilon={epsilon} p={p}: step outside initial bracket")
        if abs(c-b) < D(10)**(-places-2):
            return c.quantize(D(10)**(-places))
        a, fa, b, fb = b, fb, c, slope(c)
    raise ValueError(f"epsilon={epsilon} p={p}: stationary search failed")


def section(nodes, epsilon, digits, order, places, tolerance):
    roots = [stationary(nodes, epsilon, p, places) for p in WEIGHTS]
    candidates = (("boundary0", D(0)), ("boundary2", D(2)),
                  ("stationary40_1", roots[0]), ("stationary60_1", roots[1]))
    rows = []
    for index, (label, d) in enumerate(candidates):
        (i4, deriv4), (i6, deriv6) = [fisher(nodes, epsilon, d, p) for p in WEIGHTS]
        if index >= 2 and abs((deriv4, deriv6)[index-2]) > tolerance:
            raise ValueError(f"epsilon={epsilon} {label}: derivative residual")
        if abs(i6-i4) <= tolerance:
            if epsilon != 0:
                raise ValueError(f"epsilon={epsilon} {label}: unresolved endpoint order")
            winner = "[2/5,3/5]" if d == 0 else "{2/5,3/5}"
        else:
            if epsilon == 0:
                raise ValueError(f"epsilon={epsilon} {label}: equal-width reflection failed")
            winner = "2/5" if i4 > i6 else "3/5"
        rows.append(dict(zip(FIELDS, (str(Fraction(epsilon)), digits, order, label, d, i4, i6,
                                      deriv4, deriv6, winner, max(i4, i6)))))
    best = min(row["maximum"] for row in rows)
    for row in rows:
        row["minimum"] = int(row["maximum"]-best <= tolerance)
        for name in ("I_2/5", "I_3/5", "maximum"):
            row[name] = f"{row[name]:.{places}f}"
        for name in ("dI_dd_2/5", "dI_dd_3/5"):
            row[name] = "0" if abs(row[name]) < D(10)**(4-digits) else f"{row[name]:.6E}"
    return rows


def reproduce():
    out = io.StringIO()
    writer = csv.DictWriter(out, FIELDS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    for digits, order, places, tolerance in RUNS:
        with localcontext() as ctx:
            ctx.prec = digits
            nodes = quadrature(order, digits)
            for width in WIDTHS:
                writer.writerows(section(nodes, D(width), digits, order, places, tolerance))
    return out.getvalue().encode("utf-8")
