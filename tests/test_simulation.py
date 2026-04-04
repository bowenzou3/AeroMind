import unittest
from datetime import datetime

from aeromind import Aircraft, Airport, Crew, DisruptionEvent, Flight, PassengerConnection, SimulationEngine


class SimulationEngineTests(unittest.TestCase):
    def test_passenger_connections_add_second_cascade(self) -> None:
        day = datetime(2026, 2, 1)
        engine = SimulationEngine(
            airports=[
                Airport(code="AAA", base_processing_delay_min=15, weather_severity=0.0, reserve_crews=0),
                Airport(code="BBB", base_processing_delay_min=0, weather_severity=0.0, reserve_crews=1),
                Airport(code="CCC", base_processing_delay_min=0, weather_severity=0.0, reserve_crews=0),
            ],
            crews=[
                Crew(crew_id="C1", current_airport="AAA", available_at=day.replace(hour=7, minute=0)),
                Crew(crew_id="C2", current_airport="BBB", available_at=day.replace(hour=7, minute=0)),
            ],
            aircraft=[
                Aircraft(tail_number="P1", current_airport="AAA", available_at=day.replace(hour=7, minute=0)),
                Aircraft(tail_number="P2", current_airport="BBB", available_at=day.replace(hour=7, minute=0)),
            ],
            flights=[
                Flight(
                    flight_id="IN1",
                    origin="AAA",
                    destination="BBB",
                    scheduled_departure=day.replace(hour=8, minute=0),
                    scheduled_arrival=day.replace(hour=9, minute=0),
                    crew_id="C1",
                    aircraft_id="P1",
                    priority=9,
                ),
                Flight(
                    flight_id="OUT1",
                    origin="BBB",
                    destination="CCC",
                    scheduled_departure=day.replace(hour=9, minute=30),
                    scheduled_arrival=day.replace(hour=10, minute=30),
                    crew_id="C2",
                    aircraft_id="P2",
                    priority=7,
                ),
            ],
            disruptions=[
                DisruptionEvent(
                    airport_code="AAA",
                    start_time=day.replace(hour=7, minute=30),
                    duration_min=120,
                    severity=0.25,
                    reason="ramp hold",
                )
            ],
            passenger_connections=[
                PassengerConnection(
                    connection_id="CONN1",
                    inbound_flight_id="IN1",
                    outbound_flight_id="OUT1",
                    min_connection_min=45,
                    passenger_count=30,
                    max_hold_min=20,
                )
            ],
        )

        result = engine.run()

        outbound = next(outcome for outcome in result.flight_outcomes if outcome.flight_id == "OUT1")
        self.assertGreaterEqual(outbound.departure_delay_min, 20)
        self.assertIn("connection:CONN1", outbound.delay_sources)
        self.assertEqual(len(result.missed_connections), 1)
        self.assertEqual(result.missed_connections[0].missed_by_min, 20)

    def test_min_cost_flow_prefers_local_reserve_crews(self) -> None:
        day = datetime(2026, 2, 2)
        engine = SimulationEngine(
            airports=[
                Airport(code="ORG", base_processing_delay_min=25, weather_severity=0.7, reserve_crews=0),
                Airport(code="HUB", base_processing_delay_min=5, weather_severity=0.1, reserve_crews=1),
                Airport(code="ALT", base_processing_delay_min=0, weather_severity=0.0, reserve_crews=2),
            ],
            crews=[
                Crew(crew_id="C1", current_airport="ORG", available_at=day.replace(hour=7, minute=0)),
                Crew(crew_id="C2", current_airport="HUB", available_at=day.replace(hour=7, minute=0)),
            ],
            aircraft=[
                Aircraft(tail_number="P1", current_airport="ORG", available_at=day.replace(hour=7, minute=0)),
                Aircraft(tail_number="P2", current_airport="HUB", available_at=day.replace(hour=7, minute=0)),
            ],
            flights=[
                Flight(
                    flight_id="F1",
                    origin="ORG",
                    destination="HUB",
                    scheduled_departure=day.replace(hour=8, minute=0),
                    scheduled_arrival=day.replace(hour=9, minute=0),
                    crew_id="C1",
                    aircraft_id="P1",
                    priority=9,
                ),
                Flight(
                    flight_id="F2",
                    origin="HUB",
                    destination="ALT",
                    scheduled_departure=day.replace(hour=9, minute=20),
                    scheduled_arrival=day.replace(hour=10, minute=20),
                    crew_id="C1",
                    aircraft_id="P1",
                    priority=6,
                ),
            ],
        )

        result = engine.run()

        self.assertTrue(any(action.action_type == "activate_reserve_crew" and action.target == "HUB" for action in result.recovery_actions))
        self.assertEqual(len(result.stress_timeline), 2)


if __name__ == "__main__":
    unittest.main()