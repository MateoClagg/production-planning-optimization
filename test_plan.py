import unittest
import pyomo.environ as pyo
from plan import solve


class PlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.best = solve()
        cls.closed = solve(opened=False)
        cls.opened = solve(opened=True)

    def test_binary_choice_matches_enumeration(self):
        self.assertAlmostEqual(self.best.Net_Worth(), max(self.opened.Net_Worth(),
                                                       self.closed.Net_Worth()), places=4)

    def test_closed_location_has_no_sales(self):
        sales = sum(self.closed.YS["Albuquerque", s, t]()
                    for s in self.closed.ClubSet for t in self.closed.Month)
        self.assertAlmostEqual(sales, 0)

    def test_all_rows_feasible(self):
        for m in (self.closed, self.opened, self.best):
            for row in m.component_data_objects(pyo.Constraint, active=True):
                self.assertGreaterEqual(row.slack(), -1e-6, row.name)
            self.assertAlmostEqual(m.Net_Worth(), m.Assets() - m.Liabilities())

    def test_conditional_shadow_price(self):
        base = self.closed
        actual = solve(opened=False, graphite_extra=1).Net_Worth() - base.Net_Worth()
        self.assertAlmostEqual(actual, base.dual[base.Graphite_Constraint[1]], places=5)
