from __future__ import annotations

from pathlib import Path

from .models import SimulationResult


def save_stress_timeline_svg(result: SimulationResult, output_path: str) -> Path:
    if not result.stress_timeline:
        raise ValueError("Simulation result does not contain stress timeline data.")

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    airport_codes = sorted(
        {airport_code for snapshot in result.stress_timeline for airport_code in snapshot.airport_stress}
    )
    colors = ["#0b3c5d", "#328cc1", "#d9b310", "#b33f62", "#3f681c", "#6c757d"]
    width = 960
    height = 560
    margin_left = 80
    margin_right = 40
    margin_top = 50
    margin_bottom = 80
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom
    max_stress = max(
        max(snapshot.airport_stress.values(), default=0.0) for snapshot in result.stress_timeline
    )
    max_stress = max(max_stress, 10.0)

    def x_position(index: int) -> float:
        if len(result.stress_timeline) == 1:
            return margin_left + plot_width / 2
        return margin_left + (index / (len(result.stress_timeline) - 1)) * plot_width

    def y_position(stress: float) -> float:
        normalized = stress / max_stress
        return margin_top + plot_height - normalized * plot_height

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f6f3ea" />',
        '<text x="80" y="30" font-size="22" font-family="Georgia, serif" fill="#0b3c5d">Airport Stress Timeline</text>',
        f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top + plot_height}" stroke="#22333b" stroke-width="2" />',
        f'<line x1="{margin_left}" y1="{margin_top + plot_height}" x2="{margin_left + plot_width}" y2="{margin_top + plot_height}" stroke="#22333b" stroke-width="2" />',
    ]

    for step in range(5):
        value = max_stress * step / 4
        y = y_position(value)
        lines.append(
            f'<line x1="{margin_left}" y1="{y:.2f}" x2="{margin_left + plot_width}" y2="{y:.2f}" stroke="#d7d2cb" stroke-width="1" />'
        )
        lines.append(
            f'<text x="20" y="{y + 5:.2f}" font-size="12" font-family="monospace" fill="#22333b">{value:.0f}</text>'
        )

    for airport_index, airport_code in enumerate(airport_codes):
        points = []
        for snapshot_index, snapshot in enumerate(result.stress_timeline):
            stress = snapshot.airport_stress.get(airport_code, 0.0)
            points.append(f"{x_position(snapshot_index):.2f},{y_position(stress):.2f}")
        color = colors[airport_index % len(colors)]
        lines.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{" ".join(points)}" />'
        )

    for snapshot_index, snapshot in enumerate(result.stress_timeline):
        label = snapshot.timestamp.strftime("%H:%M")
        x = x_position(snapshot_index)
        lines.append(
            f'<text x="{x:.2f}" y="{margin_top + plot_height + 24}" font-size="12" text-anchor="middle" font-family="monospace" fill="#22333b">{label}</text>'
        )

    legend_x = margin_left
    legend_y = height - 28
    for airport_index, airport_code in enumerate(airport_codes):
        color = colors[airport_index % len(colors)]
        x = legend_x + airport_index * 140
        lines.append(f'<rect x="{x}" y="{legend_y - 12}" width="18" height="6" fill="{color}" />')
        lines.append(
            f'<text x="{x + 26}" y="{legend_y}" font-size="12" font-family="monospace" fill="#22333b">{airport_code}</text>'
        )

    lines.append('</svg>')
    path.write_text("\n".join(lines), encoding="utf-8")
    return path