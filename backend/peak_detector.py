import numpy as np
from scipy.signal import find_peaks

def parse_spectrum_data(raw_text: str) -> tuple[list, list]:
    """Parse CSV or whitespace-separated x,y spectrum data."""
    x_vals, y_vals = [], []
    for line in raw_text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.replace(",", " ").split()
        if len(parts) >= 2:
            try:
                x_vals.append(float(parts[0]))
                y_vals.append(float(parts[1]))
            except ValueError:
                continue
    return x_vals, y_vals


def detect_peaks(x_vals: list, y_vals: list, spectrum_type: str) -> list[dict]:
    """
    Detect peaks in spectrum data.
    Returns list of {position, intensity, label}
    """
    if not x_vals or not y_vals:
        return []

    y = np.array(y_vals)
    
    # Normalize intensity to 0-1
    y_min, y_max = y.min(), y.max()
    if y_max - y_min > 0:
        y_norm = (y - y_min) / (y_max - y_min)
    else:
        y_norm = y

    # For IR, invert if transmittance (peaks go down)
    if spectrum_type == "IR":
        y_for_peaks = 1 - y_norm  # flip transmittance -> absorbance
    else:
        y_for_peaks = y_norm

    peak_indices, properties = find_peaks(
        y_for_peaks,
        height=0.1,
        prominence=0.05,
        distance=5
    )

    peaks = []
    for idx in peak_indices:
        pos = x_vals[idx]
        intensity = float(y_for_peaks[idx])
        
        if spectrum_type == "IR":
            label = f"{pos:.0f} cm⁻¹"
        elif spectrum_type == "NMR":
            label = f"{pos:.2f} ppm"
        elif spectrum_type == "MS":
            label = f"m/z {pos:.1f}"
        elif spectrum_type == "UV-Vis":
            label = f"{pos:.0f} nm"
        else:
            label = f"{pos:.2f}"

        peaks.append({
            "position": float(pos),
            "intensity": round(intensity, 3),
            "label": label
        })

    # Sort by intensity descending, return top 10
    peaks.sort(key=lambda p: p["intensity"], reverse=True)
    return peaks[:10]