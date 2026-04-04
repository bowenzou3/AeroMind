from pathlib import Path

from aeromind import save_stress_timeline_svg
from aeromind.demo import build_demo_engine


def main() -> None:
    result = build_demo_engine().run()
    output_path = save_stress_timeline_svg(result, str(Path("artifacts") / "stress_timeline.svg"))
    print(f"Wrote stress visualization to {output_path}")


if __name__ == "__main__":
    main()