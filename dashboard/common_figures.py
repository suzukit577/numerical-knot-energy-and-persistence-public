"""Share Plotly settings and plotting coordinates for closed polygons.

Each view builds its own figures. Data access lives in a separate module.
"""

import numpy as np
import pandas as pd


def closed_polygon(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Repeat the first labeled vertex at the end of the plotting array."""
    ordered = frame.sort_values("vertex")
    # Plotly draws open polylines. Repeat the first vertex to show the closing edge.
    # Only the display array changes. The stored trajectory stays intact.
    x = np.append(ordered["x"].to_numpy(), ordered["x"].iloc[0])
    y = np.append(ordered["y"].to_numpy(), ordered["y"].iloc[0])
    z = np.append(ordered["z"].to_numpy(), ordered["z"].iloc[0])
    return x, y, z
