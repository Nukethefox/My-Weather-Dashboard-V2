import numpy as np


def three_hour_precipitation(current, previous, current_hour, previous_hour):
    """Derive a three-hour amount from consecutive cumulative totals in mm."""
    if current_hour == 3 and previous is None:
        previous = np.zeros_like(current)
        previous_hour = 0
    if previous is None or previous_hour != current_hour - 3:
        raise ValueError(f"Falta el acumulado anterior a +{current_hour}h.")
    current = np.asarray(current)
    previous = np.asarray(previous)
    if current.shape != previous.shape:
        raise ValueError("Ha cambiado la rejilla de precipitación.")
    difference = current - previous
    if not np.all(np.isfinite(difference)):
        raise ValueError("El acumulado de precipitación contiene valores no finitos.")
    if np.any(difference < -0.1):
        raise ValueError("El acumulado de precipitación ha disminuido.")
    return np.maximum(difference, 0)
