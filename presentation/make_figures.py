"""Generate warm-styled infographic figures for the presentation.

All figures share the deck's palette (cream background, sage = normal,
red = outlier, terracotta / amber accents) so they blend into the slides.
Run:  python make_figures.py   ->  writes PNGs into ./assets/
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

CREAM = "#FDF7F0"
INK = "#34302C"
SAGE = "#6E8B6E"
SAGE_D = "#557055"
RED = "#CE424C"
TERRA = "#E07A5F"
AMBER = "#E9B44C"
GREY = "#C9B9A8"

ASSETS = os.path.join(os.path.dirname(__file__), "assets")


def _canvas(w, h, equal=False):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    ax.axis("off")
    if equal:
        ax.set_aspect("equal")
    return fig, ax


def _save(fig, name):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name + ".png")
    fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.12,
                facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def _dots(ax, pts, color=SAGE, s=120, z=3):
    ax.scatter(pts[:, 0], pts[:, 1], s=s, c=color, edgecolors="white",
               linewidths=1.3, alpha=0.95, zorder=z)


# --------------------------------------------------------------------------- #
def fig_intro():
    """One stranger in the crowd (title + 'what is an outlier')."""
    rng = np.random.default_rng(7)
    cluster = rng.normal([0, 0], [1.05, 0.8], size=(65, 2))
    fig, ax = _canvas(6.2, 4.3)
    _dots(ax, cluster)
    ox, oy = 3.7, 2.4
    ax.scatter([ox], [oy], s=560, facecolors="none", edgecolors=RED,
               linewidths=2, alpha=0.45, zorder=4)
    ax.scatter([ox], [oy], s=300, c=RED, edgecolors="white", linewidths=1.6,
               zorder=5)
    ax.annotate("the outlier", xy=(ox, oy), xytext=(ox - 0.1, oy + 1.25),
                ha="center", color=RED, fontsize=15, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.8))
    ax.set_xlim(-3, 5.4)
    ax.set_ylim(-3, 4.3)
    return _save(fig, "intro")


def fig_title_motif():
    """A slim decorative band of points with one red, for the title slide."""
    rng = np.random.default_rng(21)
    pts = np.column_stack([rng.uniform(0, 12, 90), rng.normal(0, 0.5, 90)])
    fig, ax = _canvas(9.5, 1.7)
    _dots(ax, pts, s=70)
    ax.scatter([7.4], [1.15], s=190, c=RED, edgecolors="white", linewidths=1.4,
               zorder=6)
    ax.set_xlim(-0.3, 12.3)
    ax.set_ylim(-2, 2)
    return _save(fig, "title_motif")


def fig_neighbours():
    """Near vs far: a point among close neighbours vs a lonely one."""
    rng = np.random.default_rng(11)
    cl = rng.normal([0, 0], [1.0, 0.85], size=(42, 2))
    fig, ax = _canvas(6.4, 4.3, equal=True)
    _dots(ax, cl)

    A = np.array([0.2, 0.15])
    for j in np.argsort(np.linalg.norm(cl - A, axis=1))[:4]:
        ax.plot([A[0], cl[j, 0]], [A[1], cl[j, 1]], color=AMBER, lw=2, zorder=2)
    ax.scatter(*A, s=280, c=AMBER, edgecolors="white", linewidths=1.6, zorder=6)
    ax.annotate("close neighbours\n= normal", xy=A, xytext=(-2.6, -2.2),
                color=SAGE_D, fontsize=13, fontweight="bold", ha="center")

    B = np.array([4.3, 2.5])
    for j in np.argsort(np.linalg.norm(cl - B, axis=1))[:4]:
        ax.plot([B[0], cl[j, 0]], [B[1], cl[j, 1]], color=RED, lw=1.6,
                ls="--", zorder=2)
    ax.scatter(*B, s=300, c=RED, edgecolors="white", linewidths=1.6, zorder=6)
    ax.annotate("distant neighbours\n= outlier", xy=B, xytext=(4.3, 3.7),
                color=RED, fontsize=13, fontweight="bold", ha="center")
    ax.set_xlim(-3.2, 6.2)
    ax.set_ylim(-3, 4.4)
    return _save(fig, "neighbours")


def fig_knn():
    """k-NN distance: small enclosing circle (inlier) vs large one (outlier)."""
    rng = np.random.default_rng(4)
    cl = rng.normal([0, 0], [1.0, 0.85], size=(45, 2))
    fig, ax = _canvas(6.6, 4.3, equal=True)
    _dots(ax, cl)

    def kth_radius(p, k=4):
        return np.sort(np.linalg.norm(cl - p, axis=1))[k - 1]

    A = np.array([0.1, 0.0])
    rA = kth_radius(A)
    ax.add_patch(plt.Circle(A, rA, fill=False, ec=AMBER, lw=2.2, ls="--"))
    ax.scatter(*A, s=240, c=AMBER, edgecolors="white", linewidths=1.5, zorder=6)
    ax.annotate("small distance", xy=A, xytext=(0.1, -2.7), ha="center",
                color=SAGE_D, fontsize=12, fontweight="bold")

    B = np.array([4.2, 2.3])
    rB = kth_radius(B)
    ax.add_patch(plt.Circle(B, rB, fill=False, ec=RED, lw=2.2, ls="--"))
    ax.scatter(*B, s=280, c=RED, edgecolors="white", linewidths=1.5, zorder=6)
    ax.annotate("large distance\nto k-th neighbour", xy=B, xytext=(4.4, 4.0),
                ha="center", color=RED, fontsize=12, fontweight="bold")
    ax.set_xlim(-3.4, 7.2)
    ax.set_ylim(-3.2, 4.7)
    return _save(fig, "knn")


def _varying_points():
    rng = np.random.default_rng(5)
    dense = rng.normal([0, 0], 0.32, size=(85, 2))
    sparse = rng.normal([5, 3.6], 1.0, size=(22, 2))
    local = np.array([[1.7, 0.1]])
    return dense, sparse, local


def fig_varying():
    """Varying density: a local outlier that global distance overlooks."""
    dense, sparse, local = _varying_points()
    fig, ax = _canvas(6.6, 4.3, equal=True)
    _dots(ax, dense)
    _dots(ax, sparse)
    ax.scatter(local[:, 0], local[:, 1], s=360, c=RED, marker="*",
               edgecolors="white", linewidths=1.4, zorder=6)
    ax.annotate("close by distance,\nbut clearly out of place",
                xy=(local[0, 0], local[0, 1]), xytext=(2.1, -2.3), ha="center",
                color=RED, fontsize=12, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.6))
    ax.annotate("dense", xy=(0, 0), xytext=(-2.2, 1.6), color=SAGE_D,
                fontsize=12, fontweight="bold")
    ax.annotate("sparse", xy=(5, 3.6), xytext=(5.4, 4.6), color=SAGE_D,
                fontsize=12, fontweight="bold")
    ax.set_xlim(-2.8, 8.2)
    ax.set_ylim(-3.0, 5.6)
    return _save(fig, "varying")


def fig_lof():
    """LOF's view: it flags the local star, not the naturally-sparse cluster."""
    dense, sparse, local = _varying_points()
    fig, ax = _canvas(6.6, 4.3, equal=True)
    _dots(ax, dense)
    _dots(ax, sparse)
    ax.scatter(local[:, 0], local[:, 1], s=620, facecolors="none",
               edgecolors=RED, linewidths=2, alpha=0.4, zorder=5)
    ax.scatter(local[:, 0], local[:, 1], s=360, c=RED, marker="*",
               edgecolors="white", linewidths=1.4, zorder=6)
    ax.annotate("LOF ≈ 1\n(fits its area)", xy=(5, 3.6), xytext=(5.6, 4.6),
                color=SAGE_D, fontsize=12, fontweight="bold")
    ax.annotate("LOF ≫ 1\n(emptier than its neighbours)",
                xy=(local[0, 0], local[0, 1]), xytext=(2.0, -2.4), ha="center",
                color=RED, fontsize=12, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.6))
    ax.set_xlim(-2.8, 8.2)
    ax.set_ylim(-3.0, 5.6)
    return _save(fig, "lof")


def make_all():
    paths = {
        "intro": fig_intro(),
        "title_motif": fig_title_motif(),
        "neighbours": fig_neighbours(),
        "knn": fig_knn(),
        "varying": fig_varying(),
        "lof": fig_lof(),
    }
    return paths


if __name__ == "__main__":
    for name, path in make_all().items():
        print(f"  {name:14s} -> {path}")
