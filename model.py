# Mateo Clagg
# December 2026
# MATH 353 Final Project
# Golf-Sport production, distribution, and financial planning

import pandas as pd
import pyomo.environ as pyo
from demo import inputs

def from_workbook(file_path):
    costs = pd.read_excel(file_path, sheet_name="Costs", header=1, nrows=9, index_col=0)
    revenue = pd.read_excel(file_path, sheet_name="Revenue", header=1, nrows=9, index_col=0)
    chandler_prod = pd.read_excel(file_path, sheet_name="Production", header=1, nrows=6, index_col=0)
    tucson_prod = pd.read_excel(file_path, sheet_name="Production", header=11, nrows=6, index_col=0)
    sales = pd.read_excel(file_path, sheet_name="Sales", header=None, skiprows=3, nrows=9, index_col=0)
    assembly = pd.read_excel(file_path, sheet_name="Production", header=21, nrows=2, index_col=0)
    comp_ship = pd.read_excel(file_path, sheet_name="Costs", header=14, nrows=2, index_col=0)
    set_ship = pd.read_excel(file_path, sheet_name="Costs", header=20, nrows=2, index_col=0)
    fin = pd.read_excel(file_path, sheet_name="Finances", header=None)
    escal = {t: fin.iloc[2, t] for t in (1, 2, 3)}
    finance = dict(zip(fin.iloc[6:,0], fin.iloc[6:,1]))
    albq = pd.read_excel(file_path, sheet_name="Sales", header=15, nrows=4, index_col=0)
    return (costs, revenue, chandler_prod, tucson_prod, sales, assembly, comp_ship, set_ship,
            escal, finance, albq)

def build_model(workbook=None):
    data = inputs() if workbook is None else from_workbook(workbook)
    (costs, revenue, chandler_prod, tucson_prod, sales, assembly, comp_ship, set_ship,
     escal, finance, albq) = data
    plants = ["Chandler", "Tucson"]
    months = [1, 2, 3]
    locations = plants + ["Albuquerque"]

    # use column numbers to make it easier to index

    # create components and sets lists
    components = costs.index[:5].tolist()
    club_sets = costs.index[5:].tolist()

    # create dictionaries for pyomo sets
    prod = {"Chandler": chandler_prod, "Tucson": tucson_prod}
    min_col = {"Chandler": 1, "Tucson": 3}

    labor = {}
    packing = {}
    cost = {}
    comp_price = {}
    sales_min = {}
    sales_max = {}
    for p in plants:
        for i, c in enumerate(components):
            labor[p, c] = prod[p]["Labor"].iloc[i]
            packing[p, c] = prod[p]["Packing"].iloc[i]
            cost[p, c] = costs.loc[c, p]
            comp_price[p, c] = revenue.loc[c, p]
            sales_min[p, c] = sales.loc[c, min_col[p]]
            sales_max[p, c] = sales.loc[c, min_col[p] + 1]

    # RHS for constraints
    labor_available = {p: prod[p].loc["Monthly availability", "Labor"] for p in plants}
    packing_available = {p: prod[p].loc["Monthly availability", "Packing"] for p in plants}

    # 500 lbs a month = 8000 oz, and each shaft uses 4 oz
    graphite_available = (500 if workbook is not None else 220) * 16
    graphite_per_shaft = 4

    assembly_time = {p: assembly.loc[p, "Time per set"] for p in plants}
    assembly_available = {p: assembly.loc[p, "Total time available"] for p in plants}

    assembly_cost = {}
    set_max = {}
    for p in plants:
        for s in club_sets:
            assembly_cost[p, s] = costs.loc[s, p]
            set_max[p, s] = sales.loc[s, min_col[p]+1]

    set_price = {}
    for loc in locations:
        for s in club_sets:
            set_price[loc, s] = revenue.loc[s, loc]

    # bill of materials: how many of each part go in one set
    # every set = 13 shafts + 10 iron heads + 3 wood heads
    bom = {}
    for s in club_sets:
        for c in components:
            bom[s, c] = 0
        if "steel" in s:
            bom[s, "Steel shafts"] = 13
        else:
            bom[s, "Graphite shafts"] = 13
        bom[s, "Forged iron heads"] = 10
        if "metal" in s:
            bom[s, "Metal wood heads"] = 3
        else:
            bom[s, "Titanium insert heads"] = 3

    # routes are (from, to) pairs. components only go between the plants,
    # sets can also go to albuquerque later
    routes = [(o, d) for o in plants for d in plants if o != d]
    set_routes = [(o, d) for o in plants for d in locations if o != d]

    comp_ship_cost = {(o, d): comp_ship.loc[o, d] for (o, d) in routes}
    set_ship_cost = {(o, d): set_ship.loc[o, d] for (o, d) in set_routes}

    # money assumptions
    #convert percentages
    finance["Monthly interest rate on line of credit"] = finance["Monthly interest rate on line of credit"] / 100
    finance["Monthly money-market return"] = finance["Monthly money-market return"] / 100

    # holding cost = 8% of the month 1 chandler cost
    value_comp = {c: costs.loc[c, "Chandler"] for c in components}
    value_set = {}
    for s in club_sets:
        # a set is worth parts + assembly
        value_set[s] = sum(bom[s, c] * value_comp[c] for c in components) + costs.loc[s, "Chandler"]
    carry_comp = {c: 0.08 * value_comp[c] for c in components}
    carry_set = {s: 0.08 * value_set[s] for s in club_sets}

    demand_albq = {}
    for s in club_sets:
        for t in months:
            demand_albq[s, t] = albq.loc[s, f"Month {t}"]

    albq_upfront = (finance["Albuquerque start-up cost"] + finance["Albuquerque advertising expenditure"]
                    + finance["Albuquerque operating float"])

    # ---------- model ----------
    model = pyo.ConcreteModel()

    # Sets
    model.Plant = pyo.Set(initialize=plants, doc="Plants")
    model.Component = pyo.Set(initialize=components, doc="Components")
    model.Month = pyo.Set(initialize=months, doc="Months")
    model.ClubSet = pyo.Set(initialize=club_sets, doc="Club_sets")
    model.Location = pyo.Set(initialize=locations, doc="Places_sets_get_sold")
    model.Route = pyo.Set(dimen=2, initialize=routes, doc="Component_routes")
    model.Set_Route = pyo.Set(dimen=2, initialize=set_routes, doc="Set_routes")

    # Parameters
    model.Labor = pyo.Param(model.Plant, model.Component, initialize=labor, doc="Labor_hours_per_unit")
    model.Packing = pyo.Param(model.Plant, model.Component, initialize=packing, doc="Packing_hours_per_unit")
    model.Labor_Available = pyo.Param(model.Plant, initialize=labor_available, doc="Labor_hours_per_month")
    model.Packing_Available = pyo.Param(model.Plant, initialize=packing_available, doc="Packing_hours_per_month")
    model.Cost = pyo.Param(model.Plant, model.Component, initialize=cost, doc="Month_1_cost_to_make")
    model.Comp_Price = pyo.Param(model.Plant, model.Component, initialize=comp_price, doc="Sale_price")
    model.Sales_Min = pyo.Param(model.Plant, model.Component, initialize=sales_min, doc="Min_monthly_sales")
    model.Sales_Max = pyo.Param(model.Plant, model.Component, initialize=sales_max, doc="Max_monthly_sales")
    model.Graphite_Available = pyo.Param(initialize=graphite_available, doc="Graphite_oz_per_month")
    model.BOM = pyo.Param(model.ClubSet, model.Component, initialize=bom, doc="Parts_per_set")
    model.Assembly_Time = pyo.Param(model.Plant, initialize=assembly_time, doc="Assembly_hours_per_set")
    model.Assembly_Available = pyo.Param(model.Plant, initialize=assembly_available, doc="Assembly_hours_per_month")
    model.Assembly_Cost = pyo.Param(model.Plant, model.ClubSet, initialize=assembly_cost, doc="Cost_to_assemble")
    model.Set_Price = pyo.Param(model.Location, model.ClubSet, initialize=set_price, doc="Set_price")
    model.Set_Max = pyo.Param(model.Plant, model.ClubSet, initialize=set_max, doc="Max_set_sales")
    model.Comp_Ship_Cost = pyo.Param(model.Route, initialize=comp_ship_cost, doc="Ship_cost_per_part")
    model.Set_Ship_Cost = pyo.Param(model.Set_Route, initialize=set_ship_cost, doc="Ship_cost_per_set")
    model.Escalation = pyo.Param(model.Month, initialize=escal, doc="Cost_multiplier")
    model.Carry_Comp = pyo.Param(model.Component, initialize=carry_comp, doc="Holding_cost_part")
    model.Carry_Set = pyo.Param(model.ClubSet, initialize=carry_set, doc="Holding_cost_set")
    model.Value_Comp = pyo.Param(model.Component, initialize=value_comp, doc="Value_of_part")
    model.Value_Set = pyo.Param(model.ClubSet, initialize=value_set, doc="Value_of_set")
    model.Initial_Cash = pyo.Param(initialize=finance["Initial cash balance"], doc="Starting_cash")
    model.Min_Cash = pyo.Param(initialize=finance["Minimum monthly cash balance"], doc="Min_cash")
    model.Max_Credit = pyo.Param(initialize=finance["Maximum line-of-credit balance"], doc="Loan_limit")
    model.Loan_Rate = pyo.Param(initialize=finance["Monthly interest rate on line of credit"], doc="Loan_interest_per_month")
    model.MM_Rate = pyo.Param(initialize=finance["Monthly money-market return"], doc="MM_return_per_month")
    model.Demand_Albq = pyo.Param(model.ClubSet, model.Month, initialize=demand_albq, doc="Demand_in_albq")
    model.Albq_Upfront = pyo.Param(initialize=albq_upfront, doc="Upfront_cost_to_open_albq")
    model.Albq_Float = pyo.Param(initialize=finance["Albuquerque operating float"], doc="Float_returned_end_of_month_3")

    # Variables
    model.X = pyo.Var(model.Plant, model.Component, model.Month, domain=pyo.NonNegativeReals,
                      doc="Components_made")
    model.YC = pyo.Var(model.Plant, model.Component, model.Month, domain=pyo.NonNegativeReals,
                       doc="Components_sold_by_themselves")
    model.A = pyo.Var(model.Plant, model.ClubSet, model.Month, domain=pyo.NonNegativeReals,
                          doc="Sets_assembled")
    model.YS = pyo.Var(model.Location, model.ClubSet, model.Month, domain=pyo.NonNegativeReals,
                           doc="Sets_sold")
    model.SC = pyo.Var(model.Route, model.Component, model.Month, domain=pyo.NonNegativeReals,
                       doc="Components_shipped")
    model.SS = pyo.Var(model.Set_Route, model.ClubSet, model.Month, domain=pyo.NonNegativeReals,
                       doc="Sets_shipped")
    model.IC = pyo.Var(model.Plant, model.Component, model.Month, domain=pyo.NonNegativeReals,
                       doc="Component_inventory_end_of_month")
    model.IS = pyo.Var(model.Location, model.ClubSet, model.Month, domain=pyo.NonNegativeReals,
                       doc="Set_inventory_end_of_month")
    model.B = pyo.Var(model.Month, domain=pyo.NonNegativeReals, doc="Borrowed_at_start_of_month_t")
    model.MM = pyo.Var(model.Month, domain=pyo.NonNegativeReals, doc="Put_in_money_market_at_start_of_month_t")
    model.C = pyo.Var(model.Month, domain=pyo.NonNegativeReals, doc="Cash_balance_at_end_of_month_t")
    # Albuquerque binary variable
    model.Y = pyo.Var(domain=pyo.Binary, doc="1_if_albq_opens_0_otherwise")

    # money each month
    def comp_rev_rule(model, t):
        return sum(model.Comp_Price[p, c] * model.YC[p, c, t] for p in model.Plant for c in model.Component)
    model.Comp_Rev = pyo.Expression(model.Month, rule=comp_rev_rule)

    def set_rev_rule(model, t):
        return sum(model.Set_Price[l, s] * model.YS[l, s, t] for l in model.Location for s in model.ClubSet)
    model.Set_Rev = pyo.Expression(model.Month, rule=set_rev_rule)

    def prod_cost_rule(model, t):
        make = sum(model.Cost[p, c] * model.X[p, c, t] for p in model.Plant for c in model.Component)
        assemble = sum(model.Assembly_Cost[p, s] * model.A[p, s, t] for p in model.Plant for s in model.ClubSet)
        return model.Escalation[t] * (make + assemble)
    model.Prod_Cost = pyo.Expression(model.Month, rule=prod_cost_rule)

    def ship_rule(model, t):
        parts = sum(model.Comp_Ship_Cost[o, d] * model.SC[o, d, c, t]
                    for (o, d) in model.Route for c in model.Component)
        sets = sum(model.Set_Ship_Cost[o, d] * model.SS[o, d, s, t]
                   for (o, d) in model.Set_Route for s in model.ClubSet)
        return parts + sets
    model.Ship = pyo.Expression(model.Month, rule=ship_rule)

    def carry_rule(model, t):
        parts = sum(model.Carry_Comp[c] * model.IC[p, c, t] for p in model.Plant for c in model.Component)
        sets = sum(model.Carry_Set[s] * model.IS[l, s, t] for l in model.Location for s in model.ClubSet)
        return parts + sets
    model.Carry = pyo.Expression(model.Month, rule=carry_rule)

    first = months[0]
    second = months[1]
    third = months[2]
    # Objective - net worth = assets - liabilities
    def assets_rule(model):
        cash = model.C[third]
        money_market = (1 + model.MM_Rate) * model.MM[third]
        accounts_receivable = model.Comp_Rev[third]
        inventory = sum(model.Value_Comp[c] * model.IC[p, c, third] for p in model.Plant for c in model.Component) \
                    + sum(model.Value_Set[s] * model.IS[l, s, third] for l in model.Location for s in model.ClubSet)
        float_back = model.Albq_Float * model.Y
        return cash + money_market + accounts_receivable + inventory + float_back
    model.Assets = pyo.Expression(rule=assets_rule, doc="Assets_end_of_horizon")

    def liabilities_rule(model):
        accounts_payable = 0.6 * model.Prod_Cost[third]
        return accounts_payable
    model.Liabilities = pyo.Expression(rule=liabilities_rule, doc="Liabilities_end_of_horizon")

    model.Net_Worth = pyo.Objective(expr=(model.Assets - model.Liabilities), sense=pyo.maximize, doc="Net_worth_end_of_horizon")

    # Constraints

    # component balance: last_month inv + made + shipped in - shipped out = sold by themselves + used in sets + leftover
    def comp_balance_rule(model, p, c, t):
        if t == 1:
            last_month = 0  # start with nothing
        else:
            last_month = model.IC[p, c, t - 1]
        ship_in = sum(model.SC[o, d, c, t] for (o, d) in model.Route if d == p)
        ship_out = sum(model.SC[o, d, c, t] for (o, d) in model.Route if o == p)
        used = sum(model.BOM[s, c] * model.A[p, s, t] for s in model.ClubSet)
        return last_month + model.X[p, c, t] + ship_in - ship_out == model.YC[p, c, t] \
                + used + model.IC[p, c, t]

    model.Component_Balance = pyo.Constraint(model.Plant, model.Component, model.Month,
                                             rule=comp_balance_rule, doc="Component_Balance")

    # set balance: last month inventory + assembled + shipped in - shipped out = sold + leftover
    def set_balance_rule(model, l, s, t):
        if t == 1:
            last_month = 0
        else:
            last_month = model.IS[l, s, t - 1]
        if l in model.Plant:
            made = model.A[l, s, t]
        else:
            made = 0  # albuquerque cant build sets
        ship_in = sum(model.SS[o, d, s, t] for (o, d) in model.Set_Route if d == l)
        ship_out = sum(model.SS[o, d, s, t] for (o, d) in model.Set_Route if o == l)
        return last_month + made + ship_in - ship_out == model.YS[l, s, t] + model.IS[l, s, t]

    model.Set_Balance = pyo.Constraint(model.Location, model.ClubSet, model.Month,
                                       rule=set_balance_rule, doc="Set_balance")

    # Labor
    def labor_rule(model, p, t):
        return sum(model.Labor[p, c] * model.X[p, c, t] for c in model.Component) <= model.Labor_Available[p]

    model.Labor_Constraint = pyo.Constraint(model.Plant, model.Month, rule=labor_rule, doc="Labor_hours")

    def packing_rule(model, p, t):
        return sum(model.Packing[p, c] * model.YC[p, c, t] for c in model.Component) <= model.Packing_Available[p]

    model.Packing_Constraint = pyo.Constraint(model.Plant, model.Month, rule=packing_rule, doc="Packing_hours")

    def sales_min_rule(model, p, c, t):
        return model.YC[p, c, t] >= model.Sales_Min[p, c]

    model.Sales_Min_Constraint = pyo.Constraint(model.Plant, model.Component, model.Month,
                                                rule=sales_min_rule, doc="Min_sales")

    def sales_max_rule(model, p, c, t):
        return model.YC[p, c, t] <= model.Sales_Max[p, c]

    model.Sales_Max_Constraint = pyo.Constraint(model.Plant, model.Component, model.Month,
                                                rule=sales_max_rule, doc="Max_sales")

    def graphite_rule(model, t):
        return sum(graphite_per_shaft * model.X[p, "Graphite shafts", t] for p in model.Plant) <= model.Graphite_Available

    model.Graphite_Constraint = pyo.Constraint(model.Month, rule=graphite_rule, doc="Graphite_avail")

    def assembly_rule(model, p, t):
        return sum(model.Assembly_Time[p] * model.A[p, s, t] for s in model.ClubSet) <= model.Assembly_Available[p]

    model.Assembly_Constraint = pyo.Constraint(model.Plant, model.Month,
                                                rule=assembly_rule, doc="Assembly_hours")

    def set_max_rule(model, p, s, t):
        return model.YS[p, s, t] <= model.Set_Max[p, s]

    model.Set_Max_Constraint = pyo.Constraint(model.Plant, model.ClubSet, model.Month,
                                              rule=set_max_rule, doc="Max_set_sales")

    model.First_Month_Cash = pyo.Constraint(
        expr=model.C[first] == model.Initial_Cash
        - model.Albq_Upfront * model.Y
        + model.B[first]
        - model.MM[first]
        + model.Set_Rev[first]
        - 0.4*model.Prod_Cost[first]
        - model.Ship[first]
        - model.Carry[first]
        - model.Loan_Rate * model.B[first],
        doc="Cash_balance_first_month"
    )

    model.Second_Month_Cash = pyo.Constraint(
        expr=model.C[second] == model.C[first]
        + model.B[second]
        + (1 + model.MM_Rate) * model.MM[first]
        - model.MM[second]
        + model.Comp_Rev[first]
        - 0.6*model.Prod_Cost[first]
        + model.Set_Rev[second]
        - 0.4*model.Prod_Cost[second]
        - model.Ship[second]
        - model.Carry[second]
        - model.Loan_Rate * (model.B[first] + model.B[second]),
        doc="Cash_balance_second_month"
    )

    model.Third_Month_Cash = pyo.Constraint(
        expr=model.C[third] == model.C[second]
        + model.B[third]
        + (1 + model.MM_Rate) * model.MM[second]
        - model.MM[third]
        + model.Comp_Rev[second]
        - 0.6 * model.Prod_Cost[second]
        + model.Set_Rev[third]
        - 0.4 * model.Prod_Cost[third]
        - model.Ship[third]
        - model.Carry[third]
        - (1 + model.Loan_Rate) * sum(model.B[i] for i in model.Month),
        doc="Cash_balance_third_month"
    )

    def credit_rule(model, t):
        return sum(model.B[i] for i in model.Month if i<=t) <= model.Max_Credit
    model.Credit_Limit = pyo.Constraint(model.Month, rule=credit_rule, doc="Credit_line_limit")

    def cash_rule(model, t):
        return model.C[t] >= model.Min_Cash
    model.Cash_Constraint = pyo.Constraint(model.Month, rule=cash_rule, doc="Min_cash")

    # make sure we don't invest money we don't have
    # Also make sure we have money for production and shipping
    def mm_rule(model, t):
        if t == first:
            return model.MM[first] <= model.Initial_Cash + model.B[first] - (model.Albq_Upfront * model.Y) \
                - 0.4 * model.Prod_Cost[first] - model.Ship[first]
        return model.MM[t] <= model.C[t-1] + model.B[t] + (1 + model.MM_Rate) * model.MM[t-1] \
            - 0.4 * model.Prod_Cost[t] - model.Ship[t]

    model.MM_Constraint = pyo.Constraint(model.Month, rule=mm_rule, doc="Only_invest_cash_available")

    # Albuquerque demand
    def albq_demand_rule(model, s, t):
        return model.YS["Albuquerque", s, t] <= model.Demand_Albq[s, t] * model.Y

    model.Albq_Demand_Constraint = pyo.Constraint(model.ClubSet, model.Month, rule=albq_demand_rule, doc="Albq_demand")

    return model

def print_results(model):

    # Results
    # Print the maximal net worth
    print(f"\nMaximal Net Worth: ${pyo.value(model.Net_Worth):,.2f}")
    print(f"Open Albuquerque (Y): {round(pyo.value(model.Y))}")

    # Print the variables
    rows = [(p, t) for p in model.Plant for t in model.Month]

    print("\nComponents produced X[p,c,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.X[p, c, t]) for c in model.Component] for (p, t) in rows],
        index=rows,
        columns=list(model.Component),
    )
    print(solution_table.round(1).to_string())

    print("\nComponents sold YC[p,c,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.YC[p, c, t]) for c in model.Component] for (p, t) in rows],
        index=rows,
        columns=list(model.Component),
    )
    print(solution_table.round(1).to_string())

    print("\nSets assembled A[p,s,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.A[p, s, t]) for s in model.ClubSet] for (p, t) in rows],
        index=rows,
        columns=list(model.ClubSet),
    )
    print(solution_table.round(1).to_string())

    print("\nSets sold YS[l,s,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.YS[l, s, t]) for s in model.ClubSet] for l in model.Location for t in model.Month],
        index=[(l, t) for l in model.Location for t in model.Month],
        columns=list(model.ClubSet),
    )
    print(solution_table.round(1).to_string())

    print("\nComponents shipped SC[o,d,c,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.SC[o, d, c, t]) for c in model.Component] for (o, d) in model.Route for t in model.Month],
        index=[(o, d, t) for (o, d) in model.Route for t in model.Month],
        columns=list(model.Component),
    )
    print(solution_table.round(1).to_string())

    print("\nSets shipped SS[o,d,s,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.SS[o, d, s, t]) for s in model.ClubSet] for (o, d) in model.Set_Route for t in model.Month],
        index=[(o, d, t) for (o, d) in model.Set_Route for t in model.Month],
        columns=list(model.ClubSet),
    )
    print(solution_table.round(1).to_string())

    print("\nComponent inventory IC[p,c,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.IC[p, c, t]) for c in model.Component] for (p, t) in rows],
        index=rows,
        columns=list(model.Component),
    )
    print(solution_table.round(1).to_string())

    print("\nSet inventory IS[l,s,t]:")
    solution_table = pd.DataFrame(
        [[pyo.value(model.IS[l, s, t]) for s in model.ClubSet] for l in model.Location for t in model.Month],
        index=[(l, t) for l in model.Location for t in model.Month],
        columns=list(model.ClubSet),
    )
    print(solution_table.round(1).to_string())

    print("\nFinances:")
    solution_table = pd.DataFrame({
        'Month': list(model.Month),
        'B[t]': [pyo.value(model.B[t]) for t in model.Month],
        'MM[t]': [pyo.value(model.MM[t]) for t in model.Month],
        'C[t]': [pyo.value(model.C[t]) for t in model.Month]
    })
    print(solution_table.round(2).to_string(index=False))

    print(f"\nAssets: ${pyo.value(model.Assets):,.2f}")
    print(f"Liabilities: ${pyo.value(model.Liabilities):,.2f}")

# function for sensitivity analysis
