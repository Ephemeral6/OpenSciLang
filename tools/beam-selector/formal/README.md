# Exact model-selection boundary

## Mathematical contract

A straight, uniform, linearly elastic cantilever with constant section and a
nonzero tip point load is modeled in small deflection. The clamp constrains
displacement and section rotation; the free end has no applied couple.
Take positive magnitudes: tip load P > 0, span L > 0, Young modulus E > 0,
second moment I > 0, shear modulus G > 0, area A > 0, and shear correction
factor k = k_num/k_den > 0, in consistent units. The two reference predictions are

- EB: dE = P L^3 / (3 E I).
- Timoshenko: dT = dE + P L/(k G A).

The tolerance is p/q with q > 0 and 0 <= p < q. The error is relative to dT,
not relative to dE and not relative to physical measurements. This contract
does not validate whether either beam model is physically valid.

Set X = 3 E I k_den and Y = k_num G A L^2. Cancelling the common positive
factors gives (dT-dE)/dT = X/(X+Y). The denominator q(X+Y) is strictly positive;
multiplying the tolerance gap by it gives p(X+Y)-qX exactly. Therefore
qX <= p(X+Y) if and only if the EB error is within budget. Ties select EB.
Otherwise EB exceeds budget and using the exact dT gives zero error, within
the nonnegative budget. When reporting an approximate dT, numerical rounding
needs a separate budget; this theorem does not cover it. P cancels out of
the decision, but P = 0 is excluded because relative error would be 0/0.
As a sanity check, with X:Y = 1:4, the error is exactly 1/5: budget 1/5
accepts EB and budget 19/100 rejects it.

## Executable verification

Run `python formal/verify_boundary.py` with Python 3 and SymPy 1.14.0.
The script independently constructs the reference formulas, checks two
rational-function identities exactly, and checks the denominator positivity
certificate (all monomial coefficients positive, variables positive). The
sign equivalence follows from multiplication by a positive number. It also
compares the executable integer selector with Fraction evaluation on 8,748
cases including exact boundary ties, plus five invalid inputs. These checks
passed. This is symbolic verification with SymPy plus regression tests, not
a proof checked by AnTT and not a certification of a compiled binary.

The executable selector uses positive integer parameters in consistent units;
the symbolic theorem is valid over positive rationals as well. An exact
rational front end may represent each input as a numerator/denominator pair
and clear all positive denominators: if X=a/b, Y=c/d, compare
q*a*d <= p*(a*d + c*b). Do not approximate arbitrary rational inputs by
rounding the physical parameters to integers.

## Proposed OpenSciLang integration (not built)

Target the upstream Rattle revision already pinned by OpenSciLang:
`3237c1496bb7566637d2bacf51c67d8c984d4e56` (see upstream repository's
OpenSciLang `kernel/README.md`). Follow its existing implementation/spec/
proof split. Keep the spec on natural numbers and introduce the boolean
comparison with exactly the same input contract. For a version-1 ABI, allow
positive u8 values for E,I,G,A,L,k_num,k_den,q and u8 p < q. In Rattle,
validate domain assumptions before decoding the result; widen every operand
to u64 before arithmetic. For valid inputs compute X,Y and compare directly
without subtraction or division, returning the EB / Timoshenko choice.
Report invalid inputs separately, never as automatic fallback.

Proof obligations for the AnTT implementation:
1. Establish X <= 3*255^3 and Y <= 255^5 by monotonicity.
2. Use those bounds to show both comparison sides fit u64:
   qX <= 3*255^4 and p(X+Y) <= 3*255^4 + 255^6 < 2^64.
   The partial products and addition also fit since the factors are positive.
3. Show valid inputs cannot enter the invalid branch and that the returned
   comparison agrees with the natural-number spec. State both cases, not
   merely that the EB branch is safe. Keep the reference-relative error
   property equivalent through the integer cross-multiplication lemma;
   no floating-point tolerance is needed.
4. Reproduce the upstream isolated Bazel library build with proof checking,
   reject unresolved obligations, record toolchain revision and build receipt.
   A library receipt by itself does not certify a standalone executable.

No Rattle/AnTT source is represented as compiled or proof-checked here.
Bazel was unavailable in this environment. The candidate refinement uses a
smaller ABI than the Python oracle, so comparisons should test their common
domain rather than treating inputs beyond u8 as supported by that ABI.
