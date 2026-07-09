"""Realistic NYC taxi-trip generator with *injected* anomalies.

Why synthetic-but-realistic?
    We model normal trips on the real NYC fare structure, then inject a small
    number of anomalous trips of KNOWN types. Because we know exactly which
    trips are anomalies (ground-truth labels), we can VALIDATE the detector in
    the demo -- i.e. report precision / recall, not just "trust me". Injecting
    known anomalies to benchmark detectors is standard practice in anomaly-
    detection research.

Run as a module to (re)generate the committed sample::

    python -m taxi_anomaly.data_generator
"""

import os

import numpy as np
import pandas as pd

from taxi_anomaly.features import add_derived_features, haversine_miles

# --- NYC (Manhattan-ish) bounding box ---------------------------------------
LAT_MIN, LAT_MAX = 40.70, 40.82
LON_MIN, LON_MAX = -74.02, -73.93

# --- Approximate real NYC yellow-cab fare structure -------------------------
BASE_FARE = 3.00      # initial charge ($)
PER_MILE = 2.50       # $ per mile
PER_MIN = 0.50        # $ per minute (time / traffic charge)

# Anomaly types and how many of each to inject.
ANOMALY_MIX = {
    "gps_glitch": 14,        # dropoff teleports outside the city
    "overcharge": 14,        # fare 4-8x too high
    "stuck_slow": 12,        # long duration, tiny distance (~0 mph)
    "impossible_speed": 12,  # huge distance in a few minutes
    "zero_dist_fare": 10,    # ~0 miles but a real fare charged
}


def generate_normal_trips(n, rng):
    """Generate `n` plausible, well-behaved NYC taxi trips."""
    plat = rng.uniform(LAT_MIN, LAT_MAX, n)
    plon = rng.uniform(LON_MIN, LON_MAX, n)
    # Dropoffs are usually a short hop from the pickup.
    dlat = np.clip(plat + rng.normal(0, 0.012, n), LAT_MIN, LAT_MAX)
    dlon = np.clip(plon + rng.normal(0, 0.012, n), LON_MIN, LON_MAX)

    coord_dist = haversine_miles(plat, plon, dlat, dlon)
    # Road distance is a bit longer than straight-line ("circuity").
    trip_distance = coord_dist * rng.uniform(1.2, 1.6, n) + rng.uniform(0.1, 0.3, n)
    speed = rng.uniform(8, 18, n)                 # city speed, mph
    duration = trip_distance / speed * 60.0       # minutes
    fare = (BASE_FARE + PER_MILE * trip_distance + PER_MIN * duration) \
        * rng.normal(1.0, 0.04, n)                # small metering noise
    passengers = rng.choice([1, 1, 1, 2, 2, 3, 4, 5, 6], n)

    return pd.DataFrame({
        "pickup_lat": plat, "pickup_lon": plon,
        "dropoff_lat": dlat, "dropoff_lon": dlon,
        "trip_distance": trip_distance.round(2),
        "trip_duration": duration.round(1),
        "passenger_count": passengers,
        "fare_amount": fare.round(2),
        "is_anomaly": 0,
        "anomaly_type": "normal",
    })


def inject_anomalies(kind, count, rng):
    """Build `count` anomalous trips of a given `kind`."""
    plat = rng.uniform(LAT_MIN, LAT_MAX, count)
    plon = rng.uniform(LON_MIN, LON_MAX, count)
    dlat = np.clip(plat + rng.normal(0, 0.012, count), LAT_MIN, LAT_MAX)
    dlon = np.clip(plon + rng.normal(0, 0.012, count), LON_MIN, LON_MAX)
    coord_dist = haversine_miles(plat, plon, dlat, dlon)
    trip_distance = coord_dist * rng.uniform(1.2, 1.6, count) + 0.2
    speed = rng.uniform(8, 18, count)
    duration = trip_distance / speed * 60.0
    fare = BASE_FARE + PER_MILE * trip_distance + PER_MIN * duration
    passengers = rng.choice([1, 2, 3, 4], count)

    if kind == "gps_glitch":
        dlat = rng.uniform(40.60, 40.90, count)     # far outside normal box
        dlon = rng.uniform(-74.20, -73.70, count)
    elif kind == "overcharge":
        fare = fare * rng.uniform(4, 8, count)
    elif kind == "stuck_slow":
        trip_distance = rng.uniform(0.2, 0.6, count)
        duration = rng.uniform(70, 120, count)
        fare = BASE_FARE + PER_MILE * trip_distance + PER_MIN * duration
    elif kind == "impossible_speed":
        trip_distance = rng.uniform(20, 40, count)
        duration = rng.uniform(4, 9, count)
        fare = BASE_FARE + PER_MILE * trip_distance + PER_MIN * duration
    elif kind == "zero_dist_fare":
        trip_distance = rng.uniform(0.0, 0.05, count)
        duration = rng.uniform(1, 4, count)
        fare = rng.uniform(25, 60, count)
    else:
        raise ValueError(f"Unknown anomaly kind: {kind}")

    return pd.DataFrame({
        "pickup_lat": plat, "pickup_lon": plon,
        "dropoff_lat": dlat, "dropoff_lon": dlon,
        "trip_distance": np.round(trip_distance, 2),
        "trip_duration": np.round(duration, 1),
        "passenger_count": passengers,
        "fare_amount": np.round(fare, 2),
        "is_anomaly": 1,
        "anomaly_type": kind,
    })


def generate_dataset(n_normal=2400, seed=42):
    """Full labelled dataset: normal trips + a mix of anomaly types (shuffled)."""
    rng = np.random.default_rng(seed)
    parts = [generate_normal_trips(n_normal, rng)]
    for kind, count in ANOMALY_MIX.items():
        parts.append(inject_anomalies(kind, count, rng))

    df = pd.concat(parts, ignore_index=True)
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return add_derived_features(df)


def default_csv_path():
    """Path to the committed sample dataset (repo-root/data/nyc_taxi_sample.csv)."""
    here = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    return os.path.join(here, "data", "nyc_taxi_sample.csv")


def main():
    path = default_csv_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = generate_dataset()
    data.to_csv(path, index=False)
    n_out = int(data["is_anomaly"].sum())
    print(f"Wrote {path}")
    print(f"  {len(data)} trips, {n_out} anomalies ({n_out / len(data):.1%})")
    print(data["anomaly_type"].value_counts().to_string())


if __name__ == "__main__":
    main()
