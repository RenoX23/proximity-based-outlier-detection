"""Generate figures for the presentation: static PNGs and animated GIFs.

Palette is tuned for clear separation (no two roles share a hue):
    brown  = headings/structure      terracotta = primary accent
    amber  = secondary accent        green      = NORMAL data points
    red    = OUTLIER data points (used for nothing else)

The GIFs are in-slide demonstrations that autoplay in PowerPoint slideshow
mode (they loop). Their first frame is meaningful, so they also read as a
static diagram in edit view.

Run:  python make_figures.py   ->  writes into ./assets/
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

CREAM = "#FDF7F0"
INK = "#3A322C"
BROWN = "#5A3A2E"
TERRA = "#E07A4F"
AMBER = "#E3A13A"
GREEN = "#5E8C61"
GREEN_D = "#3F6B44"
RED = "#C0392B"
GREY = "#C9B9A8"
SUBTLE = "#8A7E73"

plt.rcParams["mathtext.fontset"] = "cm"

ASSETS = os.path.join(os.path.dirname(__file__), "assets")


def _fig(w=6.7, h=4.5):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_facecolor(CREAM)
    return fig, ax


def _frame(ax, xlim, ylim):
    ax.clear()
    ax.set_facecolor(CREAM)
    ax.axis("off")
    ax.set_aspect("equal")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)


def _save_png(fig, name):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name + ".png")
    fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.12,
                facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def _save_gif(anim, fig, name, fps=12):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name + ".gif")
    anim.save(path, writer=PillowWriter(fps=fps),
              savefig_kwargs={"facecolor": CREAM})
    plt.close(fig)
    return path


# --------------------------------------------------------------------------- #
# Static: neighbourhood intuition (used on the 'principle' slide)
# --------------------------------------------------------------------------- #
def fig_neighbours():
    rng = np.random.default_rng(11)
    cl = rng.normal([0, 0], [1.0, 0.85], size=(42, 2))
    fig, ax = _fig(6.4, 4.4)
    _frame(ax, (-3.4, 6.4), (-3.2, 4.6))
    ax.scatter(cl[:, 0], cl[:, 1], s=110, c=GREEN, edgecolors="white",
               linewidths=1.2, zorder=3)
    A = np.array([0.2, 0.15])
    for j in np.argsort(np.linalg.norm(cl - A, axis=1))[:4]:
        ax.plot([A[0], cl[j, 0]], [A[1], cl[j, 1]], color=AMBER, lw=2, zorder=2)
    ax.scatter(*A, s=280, c=AMBER, edgecolors="white", linewidths=1.6, zorder=6)
    ax.annotate("dense neighbourhood\n→ normal", xy=A, xytext=(-2.4, -2.4),
                color=GREEN_D, fontsize=13, fontweight="bold", ha="center")
    B = np.array([4.3, 2.5])
    for j in np.argsort(np.linalg.norm(cl - B, axis=1))[:4]:
        ax.plot([B[0], cl[j, 0]], [B[1], cl[j, 1]], color=RED, lw=1.6,
                ls="--", zorder=2)
    ax.scatter(*B, s=300, c=RED, edgecolors="white", linewidths=1.6, zorder=6)
    ax.annotate("sparse neighbourhood\n→ outlier", xy=B, xytext=(4.3, 3.8),
                color=RED, fontsize=13, fontweight="bold", ha="center")
    return _save_png(fig, "neighbours")


# --------------------------------------------------------------------------- #
# GIF 1: k-NN distance — radius grows until it captures k neighbours
# --------------------------------------------------------------------------- #
def gif_knn():
    rng = np.random.default_rng(4)
    cl = rng.normal([0, 0], [1.0, 0.85], size=(45, 2))
    inlier, outlier = np.array([0.1, 0.0]), np.array([4.3, 2.3])

    def kth(p, k=5):
        return np.sort(np.linalg.norm(cl - p, axis=1))[k - 1]

    r_in, r_out = kth(inlier), kth(outlier)
    frames = 60
    fig, ax = _fig(6.7, 4.5)

    def draw(t):
        _frame(ax, (-3.6, 7.6), (-3.6, 5.0))
        grow = min(t / (frames * 0.55), 1.0)
        r = grow * r_out
        ri, ro = min(r, r_in), min(r, r_out)
        ax.scatter(cl[:, 0], cl[:, 1], s=100, c=GREEN, edgecolors="white",
                   linewidths=1.1, zorder=3)
        for p, rr, col in [(inlier, ri, AMBER), (outlier, ro, RED)]:
            cap = np.linalg.norm(cl - p, axis=1) <= rr + 1e-9
            ax.scatter(cl[cap, 0], cl[cap, 1], s=130, c=col, edgecolors="white",
                       linewidths=1.1, zorder=4)
            ax.add_patch(plt.Circle(p, rr, fill=False, ec=col, lw=2.2,
                                    ls="--", zorder=5))
        # continuous pulse: keeps every frame distinct so the result holds
        pulse = 0.10 * (1 + np.sin(t * 0.55))
        ax.add_patch(plt.Circle(outlier, ro + 0.12 + pulse, fill=False, ec=RED,
                                lw=1.5, alpha=0.45, zorder=4))
        ax.scatter(*inlier, s=240, c=AMBER, edgecolors="white", linewidths=1.5,
                   zorder=6)
        ax.scatter(*outlier, s=280, c=RED, edgecolors="white", linewidths=1.5,
                   zorder=6)
        ax.set_title("radius grows until it holds k = 5 neighbours",
                     color=BROWN, fontsize=13, fontweight="bold", pad=8)
        if grow >= 1.0:
            ax.annotate("small k-distance", xy=inlier, xytext=(-0.2, -3.1),
                        color=GREEN_D, fontsize=12, fontweight="bold",
                        ha="center")
            ax.annotate("large k-distance = outlier", xy=outlier,
                        xytext=(4.8, 4.6), color=RED, fontsize=12,
                        fontweight="bold", ha="center")

    ani = FuncAnimation(fig, draw, frames=frames, interval=80)
    return _save_gif(ani, fig, "knn", fps=13)


# --------------------------------------------------------------------------- #
def _varying():
    rng = np.random.default_rng(5)
    dense = rng.normal([0, 0], 0.32, size=(85, 2))
    sparse = rng.normal([5, 3.4], 1.0, size=(22, 2))
    local = np.array([1.7, 0.1])
    return dense, sparse, local


# GIF 2: one global radius can't fit both regions
def gif_limitation():
    dense, sparse, local = _varying()
    sp = sparse[np.argmin(np.abs(sparse[:, 1] - 3.4))]
    R = 1.25
    frames = 64
    fig, ax = _fig(6.9, 4.6)

    def base():
        _frame(ax, (-2.8, 8.6), (-3.4, 6.0))
        ax.scatter(dense[:, 0], dense[:, 1], s=85, c=GREEN, edgecolors="white",
                   linewidths=1.0, zorder=3)
        ax.scatter(sparse[:, 0], sparse[:, 1], s=85, c=GREEN, edgecolors="white",
                   linewidths=1.0, zorder=3)
        ax.scatter(*local, s=330, marker="*", c=RED, edgecolors="white",
                   linewidths=1.3, zorder=6)
        ax.set_title("same radius ε, opposite verdicts", color=BROWN,
                     fontsize=13, fontweight="bold", pad=8)

    def draw(t):
        base()
        pulse = 0.06 * (1 + np.sin(t * 0.5))  # keeps every frame unique
        first = t < frames / 2
        if first:  # probe on a sparse-cluster point
            c = sp
            n = int((np.linalg.norm(sparse - c, axis=1) <= R).sum()) - 1
            ax.add_patch(plt.Circle(c, R + pulse, fill=False, ec=RED, lw=2.2,
                                    zorder=5))
            ax.scatter(*c, s=150, c=GREEN, edgecolors=BROWN, linewidths=1.5,
                       zorder=7)
            ax.annotate(f"normal point, few neighbours in ε ({n})\n→ wrongly flagged",
                        xy=c, xytext=(4.7, 5.2), color=RED, fontsize=11,
                        fontweight="bold", ha="center",
                        arrowprops=dict(arrowstyle="->", color=RED, lw=1.5))
        else:  # probe on the local outlier
            c = local
            n = int((np.linalg.norm(dense - c, axis=1) <= R).sum())
            ax.add_patch(plt.Circle(c, R + pulse, fill=False, ec=GREEN_D, lw=2.2,
                                    zorder=5))
            ax.annotate(f"true outlier, many neighbours in ε ({n})\n→ missed",
                        xy=c, xytext=(2.2, -2.7), color=GREEN_D, fontsize=11,
                        fontweight="bold", ha="center",
                        arrowprops=dict(arrowstyle="->", color=GREEN_D, lw=1.5))

    ani = FuncAnimation(fig, draw, frames=frames, interval=90)
    return _save_gif(ani, fig, "limitation", fps=10)


# GIF 3: LOF compares a point's density to its neighbours'
def gif_lof():
    dense, sparse, local = _varying()
    sp = sparse[np.argmin(np.abs(sparse[:, 1] - 3.4))]
    frames = 70
    fig, ax = _fig(6.9, 4.6)

    def base():
        _frame(ax, (-2.8, 8.6), (-3.4, 6.0))
        ax.scatter(dense[:, 0], dense[:, 1], s=85, c=GREEN, edgecolors="white",
                   linewidths=1.0, zorder=3)
        ax.scatter(sparse[:, 0], sparse[:, 1], s=85, c=GREEN, edgecolors="white",
                   linewidths=1.0, zorder=3)

    def draw(t):
        base()
        if t < frames / 2:  # local outlier vs its dense neighbours
            ax.scatter(*local, s=340, marker="*", c=RED, edgecolors="white",
                       linewidths=1.3, zorder=6)
            ax.add_patch(plt.Circle(local, 0.85 + 0.08 * np.sin(t * 0.5),
                                    fill=False, ec=RED, lw=2.2, ls="--", zorder=5))
            for j in np.argsort(np.linalg.norm(dense - local, axis=1))[:6]:
                ax.add_patch(plt.Circle(dense[j], 0.17, fill=False, ec=AMBER,
                                        lw=1.6, zorder=5))
            ax.set_title("my neighbourhood is far emptier than my neighbours'",
                         color=RED, fontsize=12.5, fontweight="bold", pad=8)
            ax.annotate("LOF ≫ 1  →  outlier", xy=local, xytext=(2.4, -2.7),
                        color=RED, fontsize=13, fontweight="bold", ha="center",
                        arrowprops=dict(arrowstyle="->", color=RED, lw=1.6))
        else:  # a sparse-cluster point vs equally sparse neighbours
            ax.scatter(*sp, s=210, c=GREEN, edgecolors=BROWN, linewidths=1.5,
                       zorder=7)
            ax.add_patch(plt.Circle(sp, 0.55 + 0.08 * np.sin(t * 0.5),
                                    fill=False, ec=GREEN_D, lw=2.2, ls="--",
                                    zorder=5))
            for j in np.argsort(np.linalg.norm(sparse - sp, axis=1))[1:7]:
                ax.add_patch(plt.Circle(sparse[j], 0.5, fill=False, ec=AMBER,
                                        lw=1.5, zorder=5))
            ax.set_title("my neighbourhood matches my neighbours'",
                         color=GREEN_D, fontsize=12.5, fontweight="bold", pad=8)
            ax.annotate("LOF ≈ 1  →  normal", xy=sp, xytext=(5.4, -2.7),
                        color=GREEN_D, fontsize=13, fontweight="bold",
                        ha="center",
                        arrowprops=dict(arrowstyle="->", color=GREEN_D, lw=1.6))

    ani = FuncAnimation(fig, draw, frames=frames, interval=90)
    return _save_gif(ani, fig, "lof", fps=10)


# --------------------------------------------------------------------------- #
# Formula panels (rendered with matplotlib mathtext, not raster screenshots)
# --------------------------------------------------------------------------- #
def fig_formula(name, tex, fontsize=25, w=6.4, h=0.95):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_facecolor(CREAM)
    ax.axis("off")
    ax.text(0.0, 0.5, f"${tex}$", fontsize=fontsize, color=BROWN,
            va="center", ha="left", transform=ax.transAxes)
    return _save_png(fig, name)


def fig_formula_labeled(name, label, tex, fontsize=22, w=6.3, h=1.35):
    """A single self-contained (label above, formula below) image.

    Each formula gets its own fixed-size canvas — far more robust than trying
    to pack several formulas with relative offsets into one tall image, since
    tall elements (stacked fractions, summations) vary in rendered height in a
    way that is hard to predict analytically. Stack these as separate picture
    shapes in the slide instead, with an explicit inch-based gap.
    """
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_facecolor(CREAM)
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.text(0.0, 0.86, label, fontsize=13, color=SUBTLE, ha="left",
            va="top", style="italic")
    ax.text(0.0, 0.36, f"${tex}$", fontsize=fontsize, color=BROWN,
            ha="left", va="center")
    return _save_png(fig, name)


def make_formulas():
    return {
        "f_euclid": fig_formula(
            "f_euclid", r"d(x,y) \;=\; \sqrt{\sum_{i=1}^{n}(x_i-y_i)^2}"),
        "f_kdist": fig_formula_labeled(
            "f_kdist", "$k$-distance of $p$ (distance to its $k$-th nearest neighbour):",
            r"D_k(p) \;=\; d(p,\,o_k)", h=1.15),
        "f_db": fig_formula_labeled(
            "f_db", r"Knorr & Ng (1998): $p$ is a $DB(\varepsilon,\pi)$ outlier if",
            r"\frac{|\{q \in D : d(p,q)\leq\varepsilon\}|}{|D|} \;\leq\; 1-\pi", h=1.25),
        "f_reach": fig_formula_labeled(
            "f_reach", "reachability distance of $p$ from $o$:",
            r"\mathrm{rd}_k(p,o) = \max\left(D_k(o),\, d(p,o)\right)", h=1.15,
            fontsize=20),
        "f_lrd": fig_formula_labeled(
            "f_lrd", "local reachability density of $p$:",
            r"\mathrm{lrd}_k(p) = \left(\frac{1}{|N_k(p)|}\sum_{o\in N_k(p)} \mathrm{rd}_k(p,o)\right)^{-1}",
            h=1.7, fontsize=19),
        "f_lof": fig_formula_labeled(
            "f_lof", "local outlier factor of $p$:",
            r"\mathrm{LOF}_k(p) = \frac{1}{|N_k(p)|}\sum_{o\in N_k(p)} \frac{\mathrm{lrd}_k(o)}{\mathrm{lrd}_k(p)}",
            h=1.55, fontsize=19),
    }


def make_all():
    figs = {
        "neighbours": fig_neighbours(),
        "knn": gif_knn(),
        "limitation": gif_limitation(),
        "lof": gif_lof(),
    }
    figs.update(make_formulas())
    return figs


if __name__ == "__main__":
    for name, path in make_all().items():
        print(f"  {name:12s} -> {os.path.basename(path)}")
