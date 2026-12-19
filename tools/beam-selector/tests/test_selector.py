import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import unittest

from beam_selector import select_model

BASE = dict(units='SI', case='cantilever_tip_point_load', L=2, P=3, E=2, I=1,
            kappa=1, G=1, A=2, tol='3/7')


def oracle(d):
    """Integrate unit-load virtual work independently of the selector."""
    L, P, E, I, k, G, A = (F(d[n]) for n in ('L','P','E','I','kappa','G','A'))
    def bending(x):
        return (P * (L-x)) * (L-x) / (E*I)
    # Simpson integrates the quadratic bending-work integrand exactly.
    b = L*(bending(F(0)) + 4*bending(L/2) + bending(L))/6
    # Actual shear P and virtual shear 1 are constant along the beam.
    full = b + sum((L/4)*P/(k*G*A) for _ in range(4))
    return b, full, abs(full-b)/abs(full) if full else F(0)


class SelectorTest(unittest.TestCase):
    def check_case(self, model, **updates):
        case = BASE | updates
        out = select_model(case)
        self.assertEqual(out['status'], 'selected')
        self.assertEqual(out['model'], model)
        observed = tuple(F(out[k]) for k in ('delta_eb_m','delta_t_m','relative_error'))
        self.assertEqual(observed, oracle(case))
        self.assertEqual(F(out['tolerance']), F(case['tol']))
        return out

    def test_exact_boundary_and_neighbors(self):
        self.check_case('euler_bernoulli')
        eps = F(1, 10**25)
        self.check_case('timoshenko', tol=F(3,7)-eps)
        self.check_case('euler_bernoulli', tol=F(3,7)+eps)

    def test_thick_thin_and_metric_mutant(self):
        self.check_case('euler_bernoulli', L=100, tol='0.01')
        self.check_case('timoshenko', L=1, tol='0.01')
        b, t, err = oracle(BASE)
        self.assertLess(err, F(1,2))
        self.assertGreater((t-b)/b, F(1,2))
        self.check_case('euler_bernoulli', tol='1/2')

    def test_same_slenderness_different_isotropic_materials(self):
        # A rectangular section, same b, h, L, load, kappa, and Young's modulus.
        # Both Poisson values are in (-1, 1/2), with G determined by isotropy.
        b, h, E = F(1, 25), F(1, 50), 2_000_000_000
        common = dict(L=F(1, 5), P=1, E=E, A=b*h, I=b*h**3/12,
                      kappa=F(5, 6), tol=F(7, 1000))
        decisions = [(F(0), 'euler_bernoulli'), (F(2, 5), 'timoshenko')]
        for nu, model in decisions:
            with self.subTest(nu=nu):
                d = common | dict(G=E/(2*(1+nu)))
                self.check_case(model, **d)

    def test_geometric_scaling(self):
        orig = self.check_case('euler_bernoulli')
        scaled = self.check_case('euler_bernoulli', L=6, A=18, I=81, P=27)
        self.assertEqual(F(scaled['delta_t_m']), 3*F(orig['delta_t_m']))

    def test_invalid_inputs(self):
        for key, bad in [('L',0),('E',-1),('I','nan'),('A',True),
                         ('G','1/0'),('tol','-0.1'),('kappa',0),
                         ('L', 1.0)]:
            with self.subTest(key=key, bad=bad):
                out = select_model(BASE | {key:bad})
                self.assertEqual(out['status'], 'invalid')
                self.assertIsNone(out['model'])
        missing = dict(BASE)
        missing.pop('L')
        self.assertEqual(select_model(missing)['status'], 'invalid')

    def test_unsupported_assumptions_and_units(self):
        cases = [dict(case='uniform_distributed_load'),
                 dict(assumptions={'small_deflection': False}),
                 dict(assumptions={'ideal_clamp': False})]
        for update in cases:
            with self.subTest(update=update):
                out = select_model(BASE | update)
                self.assertEqual(out['status'], 'unsupported')
                self.assertIsNone(out['model'])
        out = select_model(BASE | {'units':'mm-N-MPa'})
        self.assertIn(out['status'], ('invalid','unsupported'))
        self.assertIsNone(out['model'])

    def test_cli_exact_decimal_lexemes_and_exit_statuses(self):
        path = Path(__file__).resolve().parents[1] / 'beam_selector.py'
        def cli(s):
            p = subprocess.run([sys.executable, str(path)], input=s,
                               capture_output=True, text=True, check=False)
            return p.returncode, json.loads(p.stdout)
        raw = json.dumps(BASE)
        for tol, model in [('0.4285714285714285714285714285', 'timoshenko'),
                           ('0.4285714285714285714285714286', 'euler_bernoulli')]:
            rc, out = cli(raw.replace('"3/7"', tol))
            self.assertEqual((rc,out['model']), (0,model))
            self.assertEqual(F(out['tolerance']), F(tol))
        for update, rc_expected, status in [
            (dict(case='other'),1,'unsupported'),
            (dict(L=0),2,'invalid'),
        ]:
            rc, out = cli(json.dumps(BASE | update))
            self.assertEqual((rc,out['status']), (rc_expected,status))


if __name__ == '__main__':
    unittest.main()
