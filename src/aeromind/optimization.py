from __future__ import annotations

import math
from collections import defaultdict, deque
from dataclasses import dataclass

from .models import Airport, Flight, FlightOutcome, RecoveryAction


@dataclass(slots=True)
class _Edge:
    to: int
    rev: int
    capacity: int
    cost: int
    original_capacity: int


class _MinCostFlowNetwork:
    def __init__(self, node_count: int) -> None:
        self.graph: list[list[_Edge]] = [[] for _ in range(node_count)]

    def add_edge(self, source: int, target: int, capacity: int, cost: int) -> _Edge:
        forward = _Edge(
            to=target,
            rev=len(self.graph[target]),
            capacity=capacity,
            cost=cost,
            original_capacity=capacity,
        )
        backward = _Edge(
            to=source,
            rev=len(self.graph[source]),
            capacity=0,
            cost=-cost,
            original_capacity=0,
        )
        self.graph[source].append(forward)
        self.graph[target].append(backward)
        return forward

    def min_cost_flow(self, source: int, sink: int, requested_flow: int) -> tuple[int, int]:
        total_flow = 0
        total_cost = 0

        while total_flow < requested_flow:
            distance = [float("inf")] * len(self.graph)
            parent_node = [-1] * len(self.graph)
            parent_edge = [-1] * len(self.graph)
            queue = deque([source])
            in_queue = [False] * len(self.graph)
            in_queue[source] = True
            distance[source] = 0

            while queue:
                node = queue.popleft()
                in_queue[node] = False
                for edge_index, edge in enumerate(self.graph[node]):
                    if edge.capacity <= 0:
                        continue
                    candidate = distance[node] + edge.cost
                    if candidate >= distance[edge.to]:
                        continue
                    distance[edge.to] = candidate
                    parent_node[edge.to] = node
                    parent_edge[edge.to] = edge_index
                    if not in_queue[edge.to]:
                        queue.append(edge.to)
                        in_queue[edge.to] = True

            if distance[sink] == float("inf"):
                break

            augment = requested_flow - total_flow
            node = sink
            while node != source:
                previous = parent_node[node]
                edge = self.graph[previous][parent_edge[node]]
                augment = min(augment, edge.capacity)
                node = previous

            node = sink
            while node != source:
                previous = parent_node[node]
                edge = self.graph[previous][parent_edge[node]]
                edge.capacity -= augment
                self.graph[node][edge.rev].capacity += augment
                node = previous

            total_flow += augment
            total_cost += augment * int(distance[sink])

        return total_flow, total_cost


def optimize_crew_recovery(
    airports: dict[str, Airport],
    flights: list[Flight],
    outcomes: list[FlightOutcome],
    airport_stress: dict[str, float],
) -> list[RecoveryAction]:
    crew_delay_minutes = defaultdict(int)
    for outcome in outcomes:
        if any(source.startswith("crew:") for source in outcome.delay_sources):
            crew_delay_minutes[outcome.origin] += outcome.departure_delay_min

    crew_demand: dict[str, int] = {}
    for airport_code, stress in airport_stress.items():
        delay_minutes = crew_delay_minutes[airport_code]
        if delay_minutes == 0 and stress < 45:
            continue
        demand_score = delay_minutes + max(0, int(stress - 35)) * 6
        crew_demand[airport_code] = max(1, math.ceil(demand_score / 90))

    crew_supply = {code: airport.reserve_crews for code, airport in airports.items() if airport.reserve_crews > 0}
    if not crew_supply or not crew_demand:
        return []

    route_graph = _build_route_graph(flights)
    supply_codes = sorted(crew_supply)
    demand_codes = sorted(crew_demand)
    supply_offset = 1
    demand_offset = supply_offset + len(supply_codes)
    sink = demand_offset + len(demand_codes)
    network = _MinCostFlowNetwork(sink + 1)
    allocation_edges: list[tuple[str, str, _Edge]] = []

    for index, airport_code in enumerate(supply_codes):
        network.add_edge(0, supply_offset + index, crew_supply[airport_code], 0)

    for supply_index, supply_code in enumerate(supply_codes):
        for demand_index, demand_code in enumerate(demand_codes):
            reposition_cost = _reposition_cost(supply_code, demand_code, airport_stress, route_graph)
            edge = network.add_edge(
                supply_offset + supply_index,
                demand_offset + demand_index,
                crew_supply[supply_code],
                reposition_cost,
            )
            allocation_edges.append((supply_code, demand_code, edge))

    total_demand = 0
    for index, airport_code in enumerate(demand_codes):
        demand = crew_demand[airport_code]
        total_demand += demand
        network.add_edge(demand_offset + index, sink, demand, 0)

    network.min_cost_flow(0, sink, total_demand)

    actions: list[RecoveryAction] = []
    for supply_code, demand_code, edge in allocation_edges:
        allocated = edge.original_capacity - edge.capacity
        if allocated <= 0:
            continue
        delay_reduction = allocated * 25 + int(airport_stress.get(demand_code, 0) // 4)
        if supply_code == demand_code:
            actions.append(
                RecoveryAction(
                    action_type="activate_reserve_crew",
                    target=demand_code,
                    rationale="Minimum-cost flow selected local reserve crews as the cheapest way to cut crew-driven delays.",
                    estimated_delay_reduction_min=delay_reduction,
                )
            )
            continue
        actions.append(
            RecoveryAction(
                action_type="reposition_crew",
                target=f"{supply_code}->{demand_code}",
                rationale="Minimum-cost flow selected this crew move as the lowest-cost network recovery action.",
                estimated_delay_reduction_min=delay_reduction,
            )
        )

    return sorted(actions, key=lambda action: action.estimated_delay_reduction_min, reverse=True)


def _build_route_graph(flights: list[Flight]) -> dict[str, set[str]]:
    route_graph = defaultdict(set)
    for flight in flights:
        route_graph[flight.origin].add(flight.destination)
        route_graph[flight.destination].add(flight.origin)
    return route_graph


def _reposition_cost(
    supply_code: str,
    demand_code: str,
    airport_stress: dict[str, float],
    route_graph: dict[str, set[str]],
) -> int:
    if supply_code == demand_code:
        return 1

    distance = _airport_hops(supply_code, demand_code, route_graph)
    supply_penalty = max(0, int(airport_stress.get(supply_code, 0) - 20))
    return distance * 12 + supply_penalty


def _airport_hops(source: str, target: str, route_graph: dict[str, set[str]]) -> int:
    if source == target:
        return 0

    queue = deque([(source, 0)])
    seen = {source}
    while queue:
        current, distance = queue.popleft()
        for neighbor in route_graph.get(current, set()):
            if neighbor == target:
                return distance + 1
            if neighbor in seen:
                continue
            seen.add(neighbor)
            queue.append((neighbor, distance + 1))
    return 4