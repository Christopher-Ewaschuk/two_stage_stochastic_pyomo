# -*- coding: utf-8 -*-
"""
Title: 2_Stage_Stochastic (Abstract Model)
Author: Chris Ewaschuk
Date: 5/25/2026
Purpose: Convert 2-stage stochastic optimization to an AbstractModel
Version: 2.0
"""

from pyomo.environ import *

#%% Abstract Model Declaration

model = AbstractModel()

# 1. Sets
model.Scenarios = Set()

# 2. Parameters (Symbolic placeholders for data)
model.capacity_cost = Param(within=NonNegativeReals)
model.production_cost = Param(within=NonNegativeReals)
model.selling_price = Param(within=NonNegativeReals)

# Scenario-indexed parameters
model.prob = Param(model.Scenarios, within=NonNegativeReals)
model.demand = Param(model.Scenarios, within=NonNegativeReals)

# 3. Decision Variables
model.x = Var(domain=NonNegativeReals) # Capacity to build (Stage 1)
model.y = Var(model.Scenarios, domain=NonNegativeReals) # Production amount (Stage 2)

# 4. Objective Function Rule
def obj_expression(m):
    # Stage 1 cost
    stage1_cost = m.capacity_cost * m.x
    
    # Expected Stage 2 net revenue
    expected_stage2_profit = sum(
        m.prob[s] * (m.selling_price * m.y[s] - m.production_cost * m.y[s])
        for s in m.Scenarios
    )
    
    return expected_stage2_profit - stage1_cost

model.Objective = Objective(rule=obj_expression, sense=maximize)

# 5. Constraint Rules
def capacity_limit_rule(m, s):
    """Constraint A: Production cannot exceed capacity built"""
    return m.y[s] <= m.x

model.CapacityConstraint = Constraint(model.Scenarios, rule=capacity_limit_rule)

def demand_limit_rule(m, s):
    """Constraint B: Production cannot exceed scenario demand"""
    return m.y[s] <= m.demand[s]

model.DemandConstraint = Constraint(model.Scenarios, rule=demand_limit_rule)


#%% Data Mapping & Instantiation

# Define the dataset dictionary to bind to the AbstractModel
data = {
    None: {
        'Scenarios': {None: ['Low', 'Medium', 'High']},
        'capacity_cost': {None: 10},
        'production_cost': {None: 5},
        'selling_price': {None: 25},
        'prob': {'Low': 0.3, 'Medium': 0.5, 'High': 0.2},
        'demand': {'Low': 50, 'Medium': 100, 'High': 150},
    }
}

# Instantiate the concrete problem from abstract structure + data
instance = model.create_instance(data)


#%% Solve and Display Results

solver = SolverFactory('appsi_highs')
results = solver.solve(instance, tee=True)

# Safety check and output using the concrete 'instance' object
if (results.solver.status == SolverStatus.ok) and (results.solver.termination_condition == TerminationCondition.optimal):
    print("\n" + "="*40)
    print("      OPTIMAL SOLUTION FOUND")
    print("="*40)
    print(f"Optimal Stage 1 Capacity to build (x): {value(instance.x):.2f}")
    print("\nStage 2 Decisions:")
    for w in instance.Scenarios:
        print(f"  Scenario {w} (Prob: {value(instance.prob[w])}): Produce {value(instance.y[w]):.2f} units")
    print(f"\nExpected Total Profit: ${value(instance.Objective):.2f}")
else:
    print("Solver did not find an optimal solution.")