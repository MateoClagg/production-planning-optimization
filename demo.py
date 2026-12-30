"""Illustrative inputs built independently of the class workbook."""
import pandas as pd


def inputs():
    plants = ["Chandler", "Tucson"]
    locations = plants + ["Albuquerque"]
    parts = ["Steel shafts", "Graphite shafts", "Forged iron heads",
             "Metal wood heads", "Titanium insert heads"]
    sets = ["steel metal", "steel insert", "graphite metal", "graphite insert"]
    items = parts + sets
    costs = pd.DataFrame({"Chandler": [5, 8, 7, 9, 12, 30, 32, 34, 36],
                          "Tucson": [6, 7, 8, 10, 11, 32, 34, 36, 38]}, index=items)
    revenue = pd.DataFrame({"Chandler": [7, 11, 10, 13, 16, 315, 340, 405, 460],
                            "Tucson": [8, 10, 11, 14, 15, 330, 365, 385, 410],
                            "Albuquerque": [0]*5 + [345, 360, 425, 470]}, index=items)

    def capacity(hours):
        return pd.DataFrame({"Labor": [.05, .06, .08, .09, .1, hours],
                             "Packing": [.02, .02, .02, .05, .04, 100]},
                            index=parts + ["Monthly availability"])

    sales = pd.DataFrame({1: [10]*5+[0]*4, 2: [200]*5+[32]*4,
                          3: [15]*5+[0]*4, 4: [180]*5+[26]*4}, index=items)
    assembly = pd.DataFrame({"Time per set": [.7, .8], "Total time available": [72, 80]},
                            index=plants)
    shipping = pd.DataFrame([[0, .4], [.4, 0]], index=plants, columns=plants)
    freight = pd.DataFrame([[0, 11, 18], [11, 0, 21]], index=plants, columns=locations)
    demand = pd.DataFrame({f"Month {t}": [12, 22, 18, 26] for t in range(1, 4)}, index=sets)
    finance = {"Initial cash balance": 45000, "Minimum monthly cash balance": 9000,
               "Maximum line-of-credit balance": 60000, "Monthly interest rate on line of credit": 1.6,
               "Monthly money-market return": .3, "Albuquerque start-up cost": 14000,
               "Albuquerque advertising expenditure": 2200, "Albuquerque operating float": 3000}
    return (costs, revenue, capacity(180), capacity(162), sales, assembly, shipping, freight,
            {1: 1., 2: 1.015, 3: 1.03}, finance, demand)
