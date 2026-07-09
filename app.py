"""NYC Taxi Trip Anomaly Detective -- Streamlit dashboard.

Proximity-based outlier detection demonstrated on NYC taxi trips.
Run with:  streamlit run app.py
"""

import numpy as np
import pandas as pd
import plotly.express as px
import pydeck as pdk
import streamlit as st

from taxi_anomaly import detectors as D
from taxi_anomaly import evaluation as E
from taxi_anomaly.data_generator import default_csv_path, generate_dataset
from taxi_anomaly.features import (
    DEFAULT_FEATURES,
    FEATURE_LABELS,
    add_derived_features,
    validate_columns,
)

# --------------------------------------------------------------------------- #
# Page setup
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="NYC Taxi Anomaly Detective",
    page_icon="🚕",
    layout="wide",
)

NORMAL_RGBA = [58, 130, 210, 140]
OUTLIER_RGBA = [230, 60, 60, 230]


# --------------------------------------------------------------------------- #
# Data loading (cached)
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False)
def load_sample():
    try:
        return pd.read_csv(default_csv_path())
    except FileNotFoundError:
        return generate_dataset()


@st.cache_data(show_spinner=False)
def make_sample(seed):
    return generate_dataset(seed=seed)


def load_uploaded(file):
    df = pd.read_csv(file)
    validate_columns(df)
    return add_derived_features(df)


def add_reasons(out, features):
    """Attach the single feature that most explains why each trip is flagged."""
    cols = out[features].astype(float)
    z = (cols - cols.mean()) / cols.std(ddof=0).replace(0, np.nan)
    z = z.fillna(0.0)
    top = z.abs().idxmax(axis=1)
    out = out.copy()
    out["top_factor"] = [FEATURE_LABELS.get(f, f) for f in top]
    out["top_factor_z"] = [z.loc[i, top.loc[i]] for i in out.index]
    return out


# --------------------------------------------------------------------------- #
# Sidebar controls
# --------------------------------------------------------------------------- #
st.sidebar.title("🚕 Controls")

source = st.sidebar.radio(
    "Data source",
    ["Sample dataset", "Regenerate sample", "Upload CSV"],
)

if source == "Sample dataset":
    df = load_sample()
elif source == "Regenerate sample":
    seed = st.sidebar.number_input("Random seed", 0, 9999, 42, step=1)
    df = make_sample(int(seed))
else:
    up = st.sidebar.file_uploader("Upload a taxi CSV", type="csv")
    if up is None:
        st.info("⬆️ Upload a CSV with columns: pickup/dropoff lat & lon, "
                "trip_distance, trip_duration, passenger_count, fare_amount.")
        st.stop()
    try:
        df = load_uploaded(up)
    except ValueError as err:
        st.error(str(err))
        st.stop()

has_labels = "is_anomaly" in df.columns

st.sidebar.divider()
method = st.sidebar.selectbox(
    "Detection method",
    list(D.METHODS),
    format_func=lambda m: f"{D.METHODS[m][0]}  ·  {D.METHODS[m][1]}",
    index=list(D.METHODS).index("lof"),
)
k = st.sidebar.slider("Neighbours (k)", 5, 60, 20, step=1)
contamination = st.sidebar.slider(
    "Contamination (fraction flagged)", 0.005, 0.15, 0.03, step=0.005,
    format="%.3f",
)

available_features = [f for f in DEFAULT_FEATURES if f in df.columns]
features = st.sidebar.multiselect(
    "Features used for detection",
    available_features,
    default=available_features,
    format_func=lambda f: FEATURE_LABELS.get(f, f),
)
if len(features) < 2:
    st.sidebar.error("Pick at least two features.")
    st.stop()

show_basemap = st.sidebar.checkbox("Show base map (needs internet)", value=True)

# --------------------------------------------------------------------------- #
# Run detection
# --------------------------------------------------------------------------- #
out, threshold = D.detect(df, features, method=method, k=k,
                          contamination=contamination)
out = add_reasons(out, features)
n_flagged = int(out["is_outlier"].sum())

# --------------------------------------------------------------------------- #
# Header + headline metrics
# --------------------------------------------------------------------------- #
st.title("🚕 NYC Taxi Trip Anomaly Detective")
st.caption(
    "Proximity-based outlier detection · a trip is anomalous when it sits far "
    "from its neighbours (distance-based) or in a low-density region (LOF)."
)

cols = st.columns(4 if has_labels else 2)
cols[0].metric("Trips analysed", f"{len(out):,}")
cols[1].metric("Flagged as anomalies", f"{n_flagged:,}")
if has_labels:
    metrics = E.evaluate(out["is_anomaly"], out["is_outlier"], out["outlier_score"])
    cols[2].metric("Precision", f"{metrics['precision']:.0%}")
    cols[3].metric("Recall", f"{metrics['recall']:.0%}")

tab_map, tab_analysis, tab_eval, tab_lof = st.tabs(
    ["🗺️ Map", "📊 Analysis", "🎯 Evaluation", "🧠 Why LOF?"]
)

# --------------------------------------------------------------------------- #
# Tab 1 -- Map
# --------------------------------------------------------------------------- #
with tab_map:
    st.subheader("Where are the anomalous trips?")
    st.write(
        "Blue = normal pickup · **red = flagged trip**. Red arcs run from the "
        "pickup to the dropoff — watch GPS glitches shoot out of the city."
    )

    plot_df = out.copy()
    plot_df["color"] = plot_df["is_outlier"].map(
        {0: NORMAL_RGBA, 1: OUTLIER_RGBA}
    )
    plot_df["radius"] = plot_df["is_outlier"].map({0: 45, 1: 130})
    normals = plot_df[plot_df["is_outlier"] == 0]
    outliers = plot_df[plot_df["is_outlier"] == 1]

    layers = [
        pdk.Layer(
            "ScatterplotLayer", data=normals,
            get_position=["pickup_lon", "pickup_lat"],
            get_fill_color="color", get_radius="radius",
            radius_min_pixels=2, pickable=True, opacity=0.5,
        ),
        pdk.Layer(
            "ArcLayer", data=outliers,
            get_source_position=["pickup_lon", "pickup_lat"],
            get_target_position=["dropoff_lon", "dropoff_lat"],
            get_source_color=[230, 60, 60], get_target_color=[255, 190, 0],
            get_width=2, pickable=False,
        ),
        pdk.Layer(
            "ScatterplotLayer", data=outliers,
            get_position=["pickup_lon", "pickup_lat"],
            get_fill_color="color", get_radius="radius",
            radius_min_pixels=5, pickable=True, opacity=0.9,
        ),
    ]
    tooltip = {
        "html": "<b>Fare:</b> ${fare_amount} &nbsp; <b>Dist:</b> {trip_distance} mi<br/>"
                "<b>Duration:</b> {trip_duration} min &nbsp; <b>Speed:</b> {speed_mph} mph<br/>"
                "<b>Outlier score:</b> {outlier_score}",
        "style": {"backgroundColor": "#1c1c1c", "color": "white",
                  "fontSize": "12px"},
    }
    deck = pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(
            latitude=40.758, longitude=-73.978, zoom=10.6, pitch=35),
        map_style="dark" if show_basemap else None,
        tooltip=tooltip,
    )
    st.pydeck_chart(deck, use_container_width=True)

# --------------------------------------------------------------------------- #
# Tab 2 -- Analysis
# --------------------------------------------------------------------------- #
with tab_analysis:
    st.subheader("Feature space & scores")
    c1, c2 = st.columns(2)
    axis_opts = [f for f in features]
    xcol = c1.selectbox("X axis", axis_opts,
                        index=axis_opts.index("trip_distance")
                        if "trip_distance" in axis_opts else 0,
                        format_func=lambda f: FEATURE_LABELS.get(f, f))
    ycol = c2.selectbox("Y axis", axis_opts,
                        index=axis_opts.index("fare_amount")
                        if "fare_amount" in axis_opts else 1,
                        format_func=lambda f: FEATURE_LABELS.get(f, f))

    scatter_df = out.copy()
    scatter_df["Flagged"] = scatter_df["is_outlier"].map({0: "Normal", 1: "Anomaly"})
    fig = px.scatter(
        scatter_df, x=xcol, y=ycol, color="Flagged",
        color_discrete_map={"Normal": "#3a82d2", "Anomaly": "#e63c3c"},
        opacity=0.6, hover_data=["fare_amount", "trip_distance", "speed_mph"],
        labels={xcol: FEATURE_LABELS.get(xcol, xcol),
                ycol: FEATURE_LABELS.get(ycol, ycol)},
    )
    fig.update_layout(height=430, legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)

    hist = px.histogram(out, x="outlier_score", nbins=60,
                        color_discrete_sequence=["#3a82d2"])
    hist.add_vline(x=threshold, line_dash="dash", line_color="#e63c3c",
                   annotation_text="threshold")
    hist.update_layout(height=260, title="Distribution of outlier scores")
    st.plotly_chart(hist, use_container_width=True)

    st.subheader("Most suspicious trips")
    table_cols = ["outlier_score", "top_factor", "trip_distance",
                  "trip_duration", "fare_amount", "speed_mph",
                  "fare_per_mile", "coord_distance"]
    if "anomaly_type" in out.columns:
        table_cols = ["anomaly_type"] + table_cols
    top = (out[out["is_outlier"] == 1]
           .sort_values("outlier_score", ascending=False)
           .head(20)[table_cols]
           .round(2))
    st.dataframe(top, use_container_width=True, hide_index=True)

# --------------------------------------------------------------------------- #
# Tab 3 -- Evaluation
# --------------------------------------------------------------------------- #
with tab_eval:
    st.subheader("Does it actually work?")
    if not has_labels:
        st.info("This dataset has no ground-truth labels, so precision/recall "
                "cannot be computed. Use the sample dataset to see the "
                "validation metrics.")
    else:
        metrics = E.evaluate(out["is_anomaly"], out["is_outlier"],
                             out["outlier_score"])
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Precision", f"{metrics['precision']:.0%}")
        m2.metric("Recall", f"{metrics['recall']:.0%}")
        m3.metric("F1", f"{metrics['f1']:.2f}")
        m4.metric("ROC-AUC", f"{metrics.get('roc_auc', float('nan')):.2f}")

        left, right = st.columns(2)
        with left:
            st.markdown("**Confusion matrix**")
            st.dataframe(E.confusion_frame(out["is_anomaly"], out["is_outlier"]),
                         use_container_width=True)
        with right:
            st.markdown("**Recall by anomaly type**")
            rbt = E.recall_by_type(out)
            bar = px.bar(rbt, x="anomaly_type", y="recall",
                         range_y=[0, 1], color_discrete_sequence=["#2ca58d"],
                         text="caught")
            bar.update_layout(height=300, xaxis_title="", yaxis_title="recall")
            st.plotly_chart(bar, use_container_width=True)

        st.caption(
            f"Method: **{D.METHODS[method][0]}** ({D.METHODS[method][1]}), "
            f"k={k}, contamination={contamination:.1%}. "
            "ROC-AUC is threshold-free: it measures how well the score ranks "
            "anomalies above normal trips."
        )

# --------------------------------------------------------------------------- #
# Tab 4 -- Why LOF?
# --------------------------------------------------------------------------- #
with tab_lof:
    st.subheader("Why density (LOF) beats plain distance")
    st.write(
        "Two clusters of **different density**. The ⭐ *local outlier* sits "
        "just outside the tight dense cluster. Its absolute distance to "
        "neighbours is small — smaller than normal spacing inside the sparse "
        "cluster — so **global k-NN distance misses it** and instead flags "
        "ordinary sparse points. **LOF** compares each point to its neighbours' "
        "density and catches it. The far-away *global outlier* is caught by both."
    )

    demo = D.local_vs_global_demo()
    Xd = demo[["x", "y"]].to_numpy()
    demo["knn"] = D.compute_scores(Xd, "knn_avg", k=20)
    demo["lof"] = D.compute_scores(Xd, "lof", k=20)

    lc, rc = st.columns(2)
    for container, scorecol, title in [
        (lc, "knn", "k-NN average distance (global)"),
        (rc, "lof", "Local Outlier Factor (local)"),
    ]:
        fig = px.scatter(demo, x="x", y="y", color=scorecol,
                         color_continuous_scale="Turbo", height=430,
                         title=title)
        # mark the two special points
        special = demo[demo["kind"].isin(["local outlier", "global outlier"])]
        fig.add_scatter(x=special["x"], y=special["y"], mode="markers+text",
                        text=["★ " + k for k in special["kind"]],
                        textposition="top center",
                        marker=dict(size=14, color="black", symbol="star"),
                        showlegend=False)
        container.plotly_chart(fig, use_container_width=True)

    # ranks of the local outlier under each method (1 = most outlying)
    lo_idx = demo.index[demo["kind"] == "local outlier"][0]
    knn_rank = int((demo["knn"] > demo.loc[lo_idx, "knn"]).sum()) + 1
    lof_rank = int((demo["lof"] > demo.loc[lo_idx, "lof"]).sum()) + 1
    st.info(
        f"**Local outlier's rank** (1 = most outlying of {len(demo)} points): "
        f"k-NN distance ranks it **#{knn_rank}** (buried among normal points), "
        f"while LOF ranks it **#{lof_rank}** — near the very top."
    )
