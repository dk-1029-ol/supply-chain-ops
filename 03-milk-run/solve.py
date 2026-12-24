import csv, math
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

with open("drops.csv") as f:
    rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(f)]

VEHICLES, CAPACITY, SHIFT, SERVICE = 4, 800, 480, 10
manager = pywrapcp.RoutingIndexManager(len(rows), VEHICLES, 0)
routing = pywrapcp.RoutingModel(manager)

def travel(i, j):
    a, b = manager.IndexToNode(i), manager.IndexToNode(j)
    km = math.dist((rows[a]["x"], rows[a]["y"]), (rows[b]["x"], rows[b]["y"]))
    return round(km * 2) + (SERVICE if a else 0)  # 30 km/h

time_cb = routing.RegisterTransitCallback(travel)
routing.SetArcCostEvaluatorOfAllVehicles(time_cb)

load_cb = routing.RegisterUnaryTransitCallback(
    lambda i: rows[manager.IndexToNode(i)]["load"])
routing.AddDimensionWithVehicleCapacity(
    load_cb, 0, [CAPACITY] * VEHICLES, True, "Load")

routing.AddDimension(time_cb, SHIFT, SHIFT, False, "Time")
time = routing.GetDimensionOrDie("Time")
for node in range(1, len(rows)):
    idx = manager.NodeToIndex(node)
    time.CumulVar(idx).SetRange(rows[node]["start"], rows[node]["end"])
    routing.AddDisjunction([idx], 100000)  # penalty for skipping a drop

params = pywrapcp.DefaultRoutingSearchParameters()
params.first_solution_strategy = (
    routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC)
params.local_search_metaheuristic = (
    routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH)
params.time_limit.seconds = 5

solution = routing.SolveWithParameters(params)
if not solution:
    raise SystemExit("No solution found")

served = set()
for v in range(VEHICLES):
    idx, route, load = routing.Start(v), [], 0
    while not routing.IsEnd(idx):
        node = manager.IndexToNode(idx)
        served.add(node)
        route.append(node)
        load += rows[node]["load"]
        idx = solution.Value(routing.NextVar(idx))
    print(f"Vehicle {v + 1}: {route + [0]}  load={load} kg")

print("Unserved:", sorted(set(range(1, len(rows))) - served))