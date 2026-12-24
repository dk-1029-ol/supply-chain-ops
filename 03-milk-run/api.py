import csv, math
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

app = FastAPI(title="Milk-Run Route API")

class Drop(BaseModel):
    id: int
    x: float
    y: float
    load: int = Field(ge=0)
    start: int = Field(ge=0, le=480)
    end: int = Field(ge=0, le=480)

    @model_validator(mode="after")
    def check_window(self):
        if self.start > self.end:
            raise ValueError("start must not be after end")
        return self

class Request(BaseModel):
    vehicles: int = Field(4, ge=1, le=20)
    capacity: int = Field(800, ge=1)
    drops: list[Drop] | None = Field(None, max_length=50)

def sample_drops():
    with open(Path(__file__).parent / "drops.csv") as f:
        return [Drop(**r) for r in csv.DictReader(f) if r["id"] != "0"]

@app.get("/")
def home():
    return {"status": "ok", "docs": "/docs"}

@app.post("/solve")
def solve(req: Request):
    drops = req.drops or sample_drops()
    points = [(0, 0)] + [(d.x, d.y) for d in drops]
    loads = [0] + [d.load for d in drops]
    manager = pywrapcp.RoutingIndexManager(len(points), req.vehicles, 0)
    routing = pywrapcp.RoutingModel(manager)

    def travel(i, j):
        a, b = manager.IndexToNode(i), manager.IndexToNode(j)
        return round(math.dist(points[a], points[b]) * 2) + (10 if a else 0)

    time_cb = routing.RegisterTransitCallback(travel)
    routing.SetArcCostEvaluatorOfAllVehicles(time_cb)
    load_cb = routing.RegisterUnaryTransitCallback(
        lambda i: loads[manager.IndexToNode(i)])
    routing.AddDimensionWithVehicleCapacity(
        load_cb, 0, [req.capacity] * req.vehicles, True, "Load")
    routing.AddDimension(time_cb, 480, 480, False, "Time")
    time = routing.GetDimensionOrDie("Time")
    for node, d in enumerate(drops, start=1):
        idx = manager.NodeToIndex(node)
        time.CumulVar(idx).SetRange(d.start, d.end)
        routing.AddDisjunction([idx], 100000)

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC)
    params.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH)
    params.time_limit.seconds = 5
    solution = routing.SolveWithParameters(params)
    if not solution:
        raise HTTPException(422, "No solution found")

    routes, served = [], set()
    for v in range(req.vehicles):
        idx, stops, load = routing.Start(v), [], 0
        while not routing.IsEnd(idx):
            node = manager.IndexToNode(idx)
            if node:
                stops.append(drops[node - 1].id)
                served.add(drops[node - 1].id)
                load += loads[node]
            idx = solution.Value(routing.NextVar(idx))
        routes.append({"vehicle": v + 1, "stops": stops, "load_kg": load})

    return {"routes": routes,
            "unserved": [d.id for d in drops if d.id not in served]}