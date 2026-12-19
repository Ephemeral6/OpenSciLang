# Cantilever model selector

A reproducible structural-mechanics case for OpenSciLang: decide whether
Euler–Bernoulli is within a requested tip-deflection tolerance relative to
a specified Timoshenko model. This is not a bound on real-world or 3D-model
error, an experiment, or a claim of computational speedup.

## Run

Python 3.11+, standard library only for the selector and independent tests:

```sh
python -B beam_selector.py examples/equality.json
python -B beam_selector.py examples/unsupported.json
python -B -m unittest discover -s tests -v
```

The first command reports `euler_bernoulli` at exact equality. The second
reports `unsupported` because the ideal-clamp assumption is false.
Pass `-` to read JSON from standard input. Exit status: 0 selected,
1 unsupported case, 2 invalid data. See both output displacement models,
the exact reference-relative discrepancy, and the tolerance, as fraction
strings (possibly integers).

## Input contract

Required case: `cantilever_tip_point_load`; `units`: `SI`. Selecting
this case asserts a straight, homogeneous, linearly elastic, prismatic beam
under small static deformation, ideally fixed at one end with a transverse
tip force only. The selector cannot infer these assumptions from numbers.
Optional `assumptions` flags (listed in the code) can record contradictions;
a false flag is refused. Different supports, loads or cases are out of scope.
Positive inputs: `L` in m, `P` as a **nonzero load magnitude** in N,
`E` and `G` in Pa, `I` in m⁴, `A` in m², dimensionless `kappa`.
Choose I and the applicable effective shear factor for the bending plane;
the tool does not infer material, geometry, or a correction coefficient.
The exact dimensionless `tol` is in [0, 1); 0.01 means 1%. Use JSON number
literals, decimal strings, or fraction strings such as "5/6", not
binary floats via the Python API. Zero load is rejected in the executable.

## Why this selection

Under the stated conditions, shear adds to the Euler–Bernoulli bending
compliance. Define `B=L³/(3EI)`, `S=L/(κGA)`. The rule compares
`S/(B+S)` with the requested tolerance. Use EB if it meets the budget,
including equality; otherwise use the Timoshenko reference. A test fixes
`L/h = 10` and changes only material shear response: for one material EB
meets 0.7%, while for another it does not. Consequently a universal
length-to-depth cutoff does not reproduce this decision rule.

See [theory.md](theory.md) for derivation, references and limits. The tests
compare against an independently implemented virtual-work integration
within the same one-dimensional physical assumptions. The separate
[formal notes](formal/README.md) give an exact cross-multiplication proof
and a pinned Rattle/AnTT integration proposal. Optional reproducible
symbolic check (SymPy 1.14.0 already installed in the verification
environment; not a selector dependency):

```sh
python -B formal/verify_boundary.py
```

The Rattle/AnTT proposal has not been built or proof-checked. There is
no physical measurement or independently certified machine-code result.

Prepared for UknownPerson with GPT-6.2 Astra assistance.
