"""Exact symbolic certificate checks and executable integer decision rule."""
from fractions import Fraction
from itertools import product

def choose(E, I, G, A, L, k_num, k_den, p, q):
    if any(type(n) is not int for n in (E,I,G,A,L,k_num,k_den,p,q)):
        raise TypeError("integer inputs required")
    if min(E,I,G,A,L,k_num,k_den,q) <= 0 or not 0 <= p < q:
        raise ValueError("positive model parameters and 0 <= p < q required")
    x = 3 * E * I * k_den
    y = k_num * G * A * L**2
    return "EB" if q*x <= p*(x+y) else "Timoshenko"

def check_symbolic():
    import sympy as s
    E,I,G,A,L,k_num,k_den,P,p,q = s.symbols(
        "E I G A L k_num k_den P p q", positive=True)
    eb = P*L**3/(3*E*I)
    shear = P*L*k_den/(k_num*G*A)
    total = eb+shear
    x = 3*E*I*k_den
    y = k_num*G*A*L**2
    assert s.cancel((total-eb)/total - x/(x+y)) == 0
    denominator = q*(x+y)
    # Every monomial has positive coefficient; every factor here is positive.
    assert all(c > 0 for c in s.Poly(denominator, E,I,G,A,L,k_num,k_den,q).coeffs())
    assert s.cancel((p/q-(total-eb)/total)*denominator - (p*(x+y)-q*x)) == 0
    assert s.cancel((total-total)/total) == 0

def check_examples():
    cases = 0
    for E,I,G,A,L,kn,kd in product(range(1,4), repeat=7):
        eb = Fraction(L**3,3*E*I)
        total = eb + Fraction(L*kd,kn*G*A)
        error = (total-eb)/total
        for budget in (Fraction(0), Fraction(1,5), error, Fraction(999,1000)):
            result = choose(E,I,G,A,L,kn,kd,budget.numerator,budget.denominator)
            assert (result == "EB") == (error <= budget)
            chosen = eb if result == "EB" else total
            assert (total-chosen)/total <= budget
            cases += 1
    for invalid in [(0,1,1,1,1,1,1,1,2),(1,1,1,1,1,1,1,1,0),
                    (1,1,1,1,1,1,1,3,2),(1,1,1,1,1,1,1,-1,2)]:
        try:
            choose(*invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid inputs accepted")
    return cases

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    check_symbolic()
    print(f"exact symbolic certificate checks passed; {check_examples()} exact rational cases passed")
