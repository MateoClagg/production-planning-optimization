"""Solve the facility decision, then compare conditional linear programs."""
import argparse
import pyomo.environ as pyo
from model import build_model, print_results


def solve(workbook=None, opened=None, graphite_extra=0):
    model = build_model(workbook)
    if opened is not None:
        model.Y.domain = pyo.UnitInterval
        model.Y.fix(int(opened))
        model.dual = pyo.Suffix(direction=pyo.Suffix.IMPORT)
    if graphite_extra:
        row = model.Graphite_Constraint[1]
        row.set_value(row.body <= pyo.value(row.upper) + graphite_extra)
    result = pyo.SolverFactory("highs").solve(model)
    pyo.assert_optimal_termination(result)
    return model


def compare(workbook=None):
    best = solve(workbook)
    closed, opened = [solve(workbook, choice) for choice in (False, True)]
    print("Inputs:", "provided workbook" if workbook else "synthetic demo")
    print(f"Closed: ${closed.Net_Worth():,.2f}   Open: ${opened.Net_Worth():,.2f}")
    print(f"Opening changes terminal net worth by ${opened.Net_Worth()-closed.Net_Worth():,.2f}")
    fixed = opened if best.Y() > .5 else closed
    value = fixed.dual[fixed.Graphite_Constraint[1]]
    check = solve(workbook, best.Y() > .5, graphite_extra=1)
    print(f"First-month graphite dual per ounce: ${value:.4f}")
    print(f"Change after adding one ounce: ${check.Net_Worth()-fixed.Net_Worth():.4f}")
    return best


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", help="Path to the original course workbook")
    parser.add_argument("--schedule", action="store_true")
    args = parser.parse_args()
    optimal = compare(args.workbook)
    if args.schedule:
        print_results(optimal)
