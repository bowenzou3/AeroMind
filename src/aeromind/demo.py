from __future__ import annotations

from datetime import datetime

from .engine import SimulationEngine
from .models import Aircraft, Airport, Crew, DisruptionEvent, Flight, PassengerConnection


def build_demo_engine() -> SimulationEngine:
    day = datetime(2026, 1, 15)

    airports = [
        Airport(code="ORD", base_processing_delay_min=10, weather_severity=0.9, reserve_crews=2),
        Airport(code="JFK", base_processing_delay_min=6, weather_severity=0.2, reserve_crews=1),
        Airport(code="ATL", base_processing_delay_min=4, weather_severity=0.1, reserve_crews=1),
        Airport(code="DFW", base_processing_delay_min=5, weather_severity=0.0, reserve_crews=0),
    ]

    crews = [
        Crew(crew_id="C1", current_airport="ORD", available_at=day.replace(hour=7, minute=0)),
        Crew(crew_id="C2", current_airport="JFK", available_at=day.replace(hour=7, minute=0)),
        Crew(crew_id="C3", current_airport="ATL", available_at=day.replace(hour=7, minute=0)),
    ]

    aircraft = [
        Aircraft(tail_number="N100AM", current_airport="ORD", available_at=day.replace(hour=7, minute=0)),
        Aircraft(tail_number="N200AM", current_airport="JFK", available_at=day.replace(hour=7, minute=0)),
        Aircraft(tail_number="N300AM", current_airport="ATL", available_at=day.replace(hour=7, minute=0)),
    ]

    flights = [
        Flight(
            flight_id="AM101",
            origin="ORD",
            destination="JFK",
            scheduled_departure=day.replace(hour=8, minute=0),
            scheduled_arrival=day.replace(hour=11, minute=0),
            crew_id="C1",
            aircraft_id="N100AM",
            priority=9,
        ),
        Flight(
            flight_id="AM410",
            origin="JFK",
            destination="ORD",
            scheduled_departure=day.replace(hour=9, minute=0),
            scheduled_arrival=day.replace(hour=11, minute=0),
            crew_id="C2",
            aircraft_id="N200AM",
            priority=6,
        ),
        Flight(
            flight_id="AM520",
            origin="ATL",
            destination="JFK",
            scheduled_departure=day.replace(hour=10, minute=30),
            scheduled_arrival=day.replace(hour=13, minute=0),
            crew_id="C3",
            aircraft_id="N300AM",
            priority=5,
        ),
        Flight(
            flight_id="AM205",
            origin="JFK",
            destination="ATL",
            scheduled_departure=day.replace(hour=12, minute=0),
            scheduled_arrival=day.replace(hour=14, minute=30),
            crew_id="C1",
            aircraft_id="N100AM",
            priority=8,
        ),
        Flight(
            flight_id="AM615",
            origin="JFK",
            destination="DFW",
            scheduled_departure=day.replace(hour=12, minute=20),
            scheduled_arrival=day.replace(hour=15, minute=0),
            crew_id="C2",
            aircraft_id="N200AM",
            priority=7,
        ),
        Flight(
            flight_id="AM309",
            origin="ATL",
            destination="DFW",
            scheduled_departure=day.replace(hour=15, minute=30),
            scheduled_arrival=day.replace(hour=17, minute=30),
            crew_id="C1",
            aircraft_id="N100AM",
            priority=7,
        ),
    ]

    passenger_connections = [
        PassengerConnection(
            connection_id="PC1",
            inbound_flight_id="AM101",
            outbound_flight_id="AM615",
            min_connection_min=45,
            passenger_count=36,
            max_hold_min=25,
        )
    ]

    disruptions = [
        DisruptionEvent(
            airport_code="ORD",
            start_time=day.replace(hour=7, minute=30),
            duration_min=240,
            severity=0.95,
            reason="snowstorm",
        )
    ]

    return SimulationEngine(
        airports=airports,
        flights=flights,
        crews=crews,
        aircraft=aircraft,
        disruptions=disruptions,
        passenger_connections=passenger_connections,
    )