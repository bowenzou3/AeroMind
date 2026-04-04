from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass(slots=True)
class Airport:
    code: str
    base_processing_delay_min: int = 0
    weather_severity: float = 0.0
    reserve_crews: int = 0


@dataclass(slots=True)
class Crew:
    crew_id: str
    current_airport: str
    available_at: datetime


@dataclass(slots=True)
class Aircraft:
    tail_number: str
    current_airport: str
    available_at: datetime


@dataclass(slots=True)
class Flight:
    flight_id: str
    origin: str
    destination: str
    scheduled_departure: datetime
    scheduled_arrival: datetime
    crew_id: str
    aircraft_id: str
    priority: int = 5
    min_turnaround_min: int = 30


@dataclass(slots=True)
class PassengerConnection:
    connection_id: str
    inbound_flight_id: str
    outbound_flight_id: str
    min_connection_min: int
    passenger_count: int
    max_hold_min: int = 20
    hold_for_passengers: bool = True


@dataclass(slots=True)
class DisruptionEvent:
    airport_code: str
    start_time: datetime
    duration_min: int
    severity: float
    reason: str

    @property
    def end_time(self) -> datetime:
        return self.start_time + timedelta(minutes=self.duration_min)


@dataclass(slots=True)
class FlightOutcome:
    flight_id: str
    origin: str
    destination: str
    actual_departure: datetime
    actual_arrival: datetime
    departure_delay_min: int
    arrival_delay_min: int
    delay_sources: list[str] = field(default_factory=list)
    cancelled: bool = False


@dataclass(slots=True)
class MissedConnection:
    connection_id: str
    airport_code: str
    inbound_flight_id: str
    outbound_flight_id: str
    passenger_count: int
    held_departure_min: int
    missed_by_min: int


@dataclass(slots=True)
class RecoveryAction:
    action_type: str
    target: str
    rationale: str
    estimated_delay_reduction_min: int


@dataclass(slots=True)
class StressSnapshot:
    timestamp: datetime
    airport_stress: dict[str, float]


@dataclass(slots=True)
class SimulationResult:
    flight_outcomes: list[FlightOutcome]
    airport_stress: dict[str, float]
    missed_connections: list[MissedConnection]
    stress_timeline: list[StressSnapshot]
    recovery_actions: list[RecoveryAction]