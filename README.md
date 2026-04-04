# AeroMind

AeroMind is a graph-based airline disruption simulator. It models how delays spread across an airport network, how crew, aircraft, and passenger connection dependencies amplify those delays, and how optimization-driven recovery actions can reduce network stress.

## Problem Model

The system treats the airline as an interconnected network:

- Nodes: airports
- Edges: flights between airports
- Resources: crews and aircraft assigned to flights
- Passenger layer: connecting itineraries that can miss or hold onward flights
- External pressure: weather severity and airport processing delays

This lets the simulator capture cascade effects such as:

1. A storm disrupts a hub airport.
2. Departures leave late from that hub.
3. Aircraft and crews arrive late at downstream airports.
4. Subsequent flights inherit those delays.
5. Network pressure shifts and grows across multiple airports.

## Current Starter Implementation

The current codebase includes:

- Core dataclasses for airports, flights, crews, aircraft, and disruption events
- A simulation engine that propagates delays through flight dependencies
- Passenger connection modeling so missed or held connections create a second cascade layer
- Airport stress scoring based on accumulated disruption pressure
- Stress snapshots over time for visualization
- Minimum-cost flow crew recovery recommendations plus rerouting and strategic cancellation suggestions
- A runnable example scenario showing a weather-driven hub disruption

## Delay Propagation Logic

Each flight's departure is constrained by:

- Origin airport delay pressure
- Weather severity at the origin airport
- Aircraft turnaround readiness
- Crew readiness
- Passenger connection holds from disrupted inbound traffic

The simulator computes an effective departure delay and applies it to arrival time, which then increases downstream pressure at the destination airport. Flights are processed in schedule order so earlier disruptions influence later ones.

When a disrupted inbound flight feeds a passenger connection, the system can:

- Hold the outbound flight for a limited amount of time
- Mark the remaining passengers as missed connections
- Increase airport pressure from rebooking and gate congestion

That creates the second chain effect you asked for: flight delays now spread through passenger itineraries, not just through crew and aircraft reuse.

## Recovery Optimization

The recovery layer now uses minimum-cost flow for reserve crew allocation:

- Supply nodes: airports with reserve crews
- Demand nodes: stressed airports with crew-driven disruption
- Edge costs: repositioning effort plus the cost of pulling crews out of already stressed airports

On top of the optimized crew moves, the engine still recommends:

- Rerouting away from the most stressed airport
- Strategic cancellation or merge of heavily delayed, lower-priority flights

This gives the project both an explainable optimization core and practical operational recommendations.

## Visualization

Each run records airport stress snapshots over time. You can export that timeline as an SVG chart to see how pressure moves across the network.

## Project Layout

```text
src/aeromind/
	__init__.py
	demo.py
	engine.py
	models.py
	optimization.py
	visualization.py
examples/
	basic_simulation.py
	generate_stress_visualization.py
tests/
	test_simulation.py
```

## Run The Example

From the repository root:

```bash
PYTHONPATH=src python examples/basic_simulation.py
```

To generate the stress timeline visualization:

```bash
PYTHONPATH=src python examples/generate_stress_visualization.py
```

To run the automated tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

## Suggested Next Steps

1. Load real schedules and airport data from CSV so the disruption graph is larger and more realistic.
2. Add aircraft maintenance and gate constraints as new resource bottlenecks.
3. Replace strategic cancellation scoring with a full integer program over action candidates.
4. Add a web UI to animate the stress timeline and recovery decisions.
