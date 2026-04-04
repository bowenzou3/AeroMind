from aeromind.demo import build_demo_engine


def main() -> None:
    engine = build_demo_engine()

    result = engine.run()

    print("Flight outcomes")
    for outcome in result.flight_outcomes:
        print(
            f"- {outcome.flight_id}: dep_delay={outcome.departure_delay_min}m "
            f"arr_delay={outcome.arrival_delay_min}m sources={','.join(outcome.delay_sources) or 'none'}"
        )

    print("\nAirport stress")
    for airport_code, stress in result.airport_stress.items():
        print(f"- {airport_code}: {stress}")

    print("\nMissed connections")
    for connection in result.missed_connections:
        print(
            f"- {connection.connection_id}: {connection.inbound_flight_id}->{connection.outbound_flight_id} "
            f"held={connection.held_departure_min}m missed={connection.missed_by_min}m passengers={connection.passenger_count}"
        )
    if not result.missed_connections:
        print("- none")

    print("\nRecovery actions")
    for action in result.recovery_actions:
        print(
            f"- {action.action_type} {action.target}: {action.rationale} "
            f"(~{action.estimated_delay_reduction_min}m)"
        )


if __name__ == "__main__":
    main()