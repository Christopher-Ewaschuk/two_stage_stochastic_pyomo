# -*- coding: utf-8 -*-
"""
Title: 2_Stage_Stochastic
Author: Chris Ewaschuk
Date: 5/25/2026
Purpose: Create a 2-stage stochastic optimization
Version: 1.0

pip install pyomo
pip install highspy
    
"""

#%% Import Statements

from pyomo.environ import *
import os

#%% Parameters

# 1. Define the Data
# Scenarios: (Probability, Demand)
scenarios = {
    'Low':    {'prob': 0.3, 'demand': 50},
    'Medium': {'prob': 0.5, 'demand': 100},
    'High':   {'prob': 0.2, 'demand': 150}
}
# Costs and Revenues
capacity_cost = 10     # Cost per unit of capacity built (Stage 1)
production_cost = 5   # Cost per unit produced (Stage 2)
selling_price = 25    # Revenue per unit sold (Stage 2)


#%% Optimization Model


# Initialize the Model
model = ConcreteModel()
	
# Define the Sets
model.Scenarios = Set(initialize=scenarios.keys())
	
# Define the Decision Variables
model.x = Var(domain=NonNegativeReals) # Capacity to build
model.y = Var(model.Scenarios, domain=NonNegativeReals) # Production amount
	
# Define the Objective function
def obj_expression(m):
    # Stage 1 cost
    stage1_cost = capacity_cost * m.x
	    
    # Expected Stage 2 net revenue
    expected_stage2_profit = sum(
        scenarios[s]['prob'] * (selling_price * m.y[s] - production_cost * m.y[s])
        for s in m.Scenarios
	    )
	    
    return expected_stage2_profit - stage1_cost
	
# FIX: Changed 'expr' to 'rule'
model.Objective = Objective(rule=obj_expression, sense=maximize)
	
# Constraints
model.constraints = ConstraintList()
for s in model.Scenarios:
    # Constraint A: Production cannot exceed capacity
    model.constraints.add(model.y[s] <= model.x) 
    # Constraint B: Production cannot exceed scenario demand
    model.constraints.add(model.y[s] <= scenarios[s]['demand']) 
	
# Solve the Model 
# Prepend the bin folder to the Windows PATH variable so Pyomo finds it instantly
#if solver_dir not in os.environ["PATH"]:
#    os.environ["PATH"] = solver_dir + os.pathsep + os.environ["PATH"]

# Call the standard highs wrapper interface
#solver = SolverFactory('highs')

# Solve the model and pipe the solver output to the console
#results = solver.solve(model, tee=True)

# 2. Call the modern HiGHS interface 
solver = SolverFactory('appsi_highs')

# 3. Solve and print results
results = solver.solve(model, tee=True) # tee=True streams the solver output to the console

# Safety check: Ensure the solver found an optimal solution before printing
if (results.solver.status == SolverStatus.ok) and (results.solver.termination_condition == TerminationCondition.optimal):
    print("\n" + "="*40)
    print("      OPTIMAL SOLUTION FOUND")
    print("="*40)
    print(f"Optimal Stage 1 Capacity to build (x): {value(model.x):.2f}")
    print("\nStage 2 Decisions:")
    for w in model.Scenarios:
        print(f"  Scenario {w} (Prob: {scenarios[w]['prob']}): Produce {value(model.y[w]):.2f} units")
    print(f"\nExpected Total Profit: ${value(model.Objective):.2f}")
else:
    print("Solver did not find an optimal solution.")


#%% Display Results
#print(f"Optimal Stage 1 Capacity to build (x): {model.x.value():.2f}")
#print("\nStage 2 Decisions:")
#for w in model.Scenarios:
#    print(f"  Scenario {w} (Prob: {scenarios[w]['prob']}): Produce {model.y[w].value():.2f} units")
