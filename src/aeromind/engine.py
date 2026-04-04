from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from .optimization import optimize_crew_recovery
from .models import (
    Aircraft,
    Airport,
    Crew,
    DisruptionEvent,
    Flight,
    FlightOutcome,
    MissedConnection,
    PassengerConnection,
    RecoveryAction,
    SimulationResult,
    StressSnapshot,
)


class SimulationEngine:
    def __init__(
        self,
        airports: list[Airport],
        flights: list[Flight],
        crews: list[Crew],
        aircraft: list[Aircraft],
        disruptions: list[DisruptionEvent] | None = None,
        passenger_connections: list[PassengerConnection] | None = None,
    ) -> None:
        self.airports = {airport.code: airport for airport in airports}
        self.flights = sorted(flights, key=lambda flight: flight.scheduled_departure)
        self.flight_lookup = {flight.flight_id: flight for flight in flights}
        self.crews = {crew.crew_id: crew for crew in crews}
        self.aircraft = {plane.tail_number: plane for plane in aircraft}
        self.disruptions = disruptions or []
        self.passenger_connections = passenger_connections or []
        self.connections_by_inbound: dict[str, list[PassengerConnection]] = defaultdict(list)
        for connection in self.passenger_connections:
            self.connections_by_inbound[connection.inbound_flight_id].append(connection)

    def run(self) -> SimulationResult:
        airport_pressure = defaultdict(float)
        outcomes: list[FlightOutcome] = []
        missed_connections: list[MissedConnection] = []
        stress_timeline: list[StressSnapshot] = []
        flight_delay_adjustments = defaultdict(int)
        flight_delay_sources: dict[str, list[str]] = defaultdict(list)

        for flight in self.flights:
            outcome = self._simulate_flight(
                flight,
                airport_pressure,
                extra_delay_min=flight_delay_adjustments[flight.flight_id],
                extra_delay_sources=flight_delay_sources[flight.flight_id],
            )
            outcomes.append(outcome)
            missed_connections.extend(
                self._process_passenger_connections(
                    flight,
                    outcome,
                    airport_pressure,
                    flight_delay_adjustments,
                    flight_delay_sources,
                )
            )
            stress_timeline.append(
                StressSnapshot(
                    timestamp=outcome.actual_arrival,
                    airport_stress=self._compute_airport_stress(airport_pressure),
                )
            )

        airport_stress = self._compute_airport_stress(airport_pressure)
        recovery_actions = self._recommend_recovery_actions(outcomes, airport_stress, missed_connections)

        return SimulationResult(
            flight_outcomes=outcomes,
            airport_stress=airport_stress,
            missed_connections=missed_connections,
            stress_timeline=stress_timeline,
            recovery_actions=recovery_actions,
        )

    def _simulate_flight(
        self,
        flight: Flight,
        airport_pressure: defaultdict[str, float],
        extra_delay_min: int = 0,
        extra_delay_sources: list[str] | None = None,
    ) -> FlightOutcome:
        origin = self.airports[flight.origin]
        crew = self.crews[flight.crew_id]
        plane = self.aircraft[flight.aircraft_id]

        delay_sources = list(extra_delay_sources or [])
        departure_ready_at = flight.scheduled_departure

        if extra_delay_min > 0:
            departure_ready_at += timedelta(minutes=extra_delay_min)

        airport_delay = self._airport_delay_minutes(origin, flight.scheduled_departure, airport_pressure)
        if airport_delay > 0:
            departure_ready_at += timedelta(minutes=airport_delay)
            delay_sources.append(f"airport:{origin.code}")

        crew_ready_at = max(crew.available_at, flight.scheduled_departure)
        if crew_ready_at > departure_ready_at:
            departure_ready_at = crew_ready_at
            delay_sources.append(f"crew:{crew.crew_id}")

        aircraft_ready_at = max(plane.available_at, flight.scheduled_departure)
        if aircraft_ready_at > departure_ready_at:
            departure_ready_at = aircraft_ready_at
            delay_sources.append(f"aircraft:{plane.tail_number}")

        departure_delay_min = max(
            0,
            int((departure_ready_at - flight.scheduled_departure).total_seconds() // 60),
        )
        scheduled_duration = flight.scheduled_arrival - flight.scheduled_departure
        actual_departure = flight.scheduled_departure + timedelta(minutes=departure_delay_min)
        actual_arrival = actual_departure + scheduled_duration
        arrival_delay_min = max(
            0,
            int((actual_arrival - flight.scheduled_arrival).total_seconds() // 60),
        )

        turnaround = timedelta(minutes=flight.min_turnaround_min)
        crew.current_airport = flight.destination
        crew.available_at = actual_arrival + turnaround
        plane.current_airport = flight.destination
        plane.available_at = actual_arrival + turnaround

        airport_pressure[flight.origin] += departure_delay_min * 0.35
        airport_pressure[flight.destination] += arrival_delay_min * 0.6

        return FlightOutcome(
            flight_id=flight.flight_id,
            origin=flight.origin,
            destination=flight.destination,
            actual_departure=actual_departure,
            actual_arrival=actual_arrival,
            departure_delay_min=departure_delay_min,
            arrival_delay_min=arrival_delay_min,
            delay_sources=delay_sources,
        )

    def _process_passenger_connections(
        self,
        flight: Flight,
        outcome: FlightOutcome,
        airport_pressure: defaultdict[str, float],
        flight_delay_adjustments: defaultdict[str, int],
        flight_delay_sources: dict[str, list[str]],
    ) -> list[MissedConnection]:
        disruptions: list[MissedConnection] = []

        for connection in self.connections_by_inbound.get(flight.flight_id, []):
            outbound = self.flight_lookup[connection.outbound_flight_id]
            connection_window = int(
                (outbound.scheduled_departure - outcome.actual_arrival).total_seconds() // 60
            )
            shortfall = connection.min_connection_min - connection_window
            if shortfall <= 0:
                continue

            held_departure = 0
            if connection.hold_for_passengers and outbound.scheduled_departure >= outcome.actual_arrival:
                held_departure = min(shortfall, connection.max_hold_min)
                if held_departure > flight_delay_adjustments[outbound.flight_id]:
                    flight_delay_adjustments[outbound.flight_id] = held_departure
                if held_departure > 0 and f"connection:{connection.connection_id}" not in flight_delay_sources[outbound.flight_id]:
                    flight_delay_sources[outbound.flight_id].append(f"connection:{connection.connection_id}")

            missed_by = max(0, shortfall - held_departure)
            airport_pressure[outbound.origin] += connection.passenger_count * 0.08 + missed_by * 0.4
            if held_departure > 0:
                airport_pressure[outbound.origin] += held_departure * 0.2

            if missed_by > 0:
                disruptions.append(
                    MissedConnection(
                        connection_id=connection.connection_id,
                        airport_code=outbound.origin,
                        inbound_flight_id=connection.inbound_flight_id,
                        outbound_flight_id=connection.outbound_flight_id,
                        passenger_count=connection.passenger_count,
                        held_departure_min=held_departure,
                        missed_by_min=missed_by,
                    )
                )

        return disruptions

    def _airport_delay_minutes(
        self,
        airport: Airport,
        timestamp: datetime,
        airport_pressure: defaultdict[str, float],
    ) -> int:
        delay = airport.base_processing_delay_min
        delay += round(airport.weather_severity * 25)
        delay += round(airport_pressure[airport.code] * 0.2)

        for event in self.disruptions:
            if event.airport_code != airport.code:
                continue
            if event.start_time <= timestamp <= event.end_time:
                delay += round(event.severity * 40)

        return delay

    def _compute_airport_stress(
        self,
        airport_pressure: defaultdict[str, float],
    ) -> dict[str, float]:
        stress: dict[str, float] = {}

        for code, airport in self.airports.items():
            stress[code] = round(
                airport_pressure[code]
                + airport.weather_severity * 20
                + airport.base_processing_delay_min * 0.5,
                2,
            )

        return dict(sorted(stress.items(), key=lambda item: item[1], reverse=True))

    def _recommend_recovery_actions(
        self,
        outcomes: list[FlightOutcome],
        airport_stress: dict[str, float],
        missed_connections: list[MissedConnection],
    ) -> list[RecoveryAction]:
        actions = optimize_crew_recovery(self.airports, self.flights, outcomes, airport_stress)

        if airport_stress:
            worst_airport, worst_score = next(iter(airport_stress.items()))
            if worst_score >= 40:
                missed_at_worst = sum(
                    connection.passenger_count
                    for connection in missed_connections
                    if connection.airport_code == worst_airport
                )
                actions.append(
                    RecoveryAction(
                        action_type="reroute",
                        target=worst_airport,
                        rationale="Reroute inbound flights around the most stressed airport to reduce downstream delay and missed connection pressure.",
                        estimated_delay_reduction_min=30 + missed_at_worst // 10,
                    )
                )

        ranked_outcomes = sorted(
            outcomes,
            key=lambda item: item.departure_delay_min * (11 - self.flight_lookup[item.flight_id].priority),
            reverse=True,
        )
        for outcome in ranked_outcomes:
            priority = self.flight_lookup[outcome.flight_id].priority
            if outcome.departure_delay_min < 75 or priority >= 8:
                break
            actions.append(
                RecoveryAction(
                    action_type="cancel_or_merge",
                    target=outcome.flight_id,
                    rationale="Cancel or merge a low-priority, heavily delayed flight to protect higher-value parts of the network.",
                    estimated_delay_reduction_min=min(outcome.departure_delay_min // 2, 60),
                )
            )
            if len(actions) >= 5:
                break

        deduplicated: list[RecoveryAction] = []
        seen = set()
        for action in sorted(actions, key=lambda item: item.estimated_delay_reduction_min, reverse=True):
            key = (action.action_type, action.target)
            if key in seen:
                continue
            seen.add(key)
            deduplicated.append(action)
            if len(deduplicated) == 5:
                break

        return deduplicated