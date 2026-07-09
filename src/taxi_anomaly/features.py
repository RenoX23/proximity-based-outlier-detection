"""Feature engineering for taxi trips.

Derived features are what make anomalies *separable* in feature space, so they
are computed in one place and reused for both the generated dataset and any
real CSV a user uploads -- the detectors then treat both identically.
"""

import numpy as np
import pandas as pd

# The raw columns a valid trips table must provide.
BASE_COLUMNS = [
    "pickup_lat", "pickup_lon", "dropoff_lat", "dropoff_lon",
    "trip_distance", "trip_duration", "passenger_count", "fare_amount",
]

# Default features fed to the proximity detectors (standardized before use).
DEFAULT_FEATURES = [
    "trip_distance", "trip_duration", "fare_amount",
    "speed_mph", "fare_per_mile", "coord_distance",
]

# Human-readable labels for the UI.
FEATURE_LABELS = {
    "trip_distance": "Trip distance (mi)",
    "trip_duration": "Trip duration (min)",
    "fare_amount": "Fare amount ($)",
    "passenger_count": "Passengers",
    "speed_mph": "Speed (mph)",
    "fare_per_mile": "Fare per mile ($/mi)",
    "coord_distance": "Straight-line distance (mi)",
}


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance between two lat/lon points, in miles (vectorised)."""
    R = 3958.8  # Earth radius in miles
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlmb = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


def add_derived_features(df):
    """Return a copy of `df` with the engineered features added.

    * ``speed_mph``      -> exposes impossibly fast rides and stuck/slow trips
    * ``fare_per_mile``  -> exposes meter overcharges
    * ``coord_distance`` -> straight-line pickup->dropoff distance; a large gap
                            versus ``trip_distance`` reveals GPS glitches.
    """
    df = df.copy()
    df["coord_distance"] = haversine_miles(
        df["pickup_lat"], df["pickup_lon"], df["dropoff_lat"], df["dropoff_lon"]
    )
    # Guard against divide-by-zero on degenerate trips.
    dur_hours = (df["trip_duration"] / 60.0).replace(0, np.nan)
    df["speed_mph"] = (df["trip_distance"] / dur_hours).fillna(0.0)
    dist_safe = df["trip_distance"].replace(0, np.nan)
    df["fare_per_mile"] = (df["fare_amount"] / dist_safe).fillna(df["fare_amount"])
    return df


def validate_columns(df):
    """Raise a helpful error if an uploaded frame is missing required columns."""
    missing = [c for c in BASE_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            "Uploaded data is missing required columns: "
            + ", ".join(missing)
            + f".\nRequired columns are: {', '.join(BASE_COLUMNS)}"
        )
    return True
