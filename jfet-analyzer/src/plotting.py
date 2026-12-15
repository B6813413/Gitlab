"""Transfer-curve plot helper (matplotlib Agg backend, no GUI)."""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

XLABEL = "VGS (V)"
YLABEL = "ID (mA)"


def save_transfer_plot(
    samples: list[tuple[float, float]], out_path: str
) -> "matplotlib.figure.Figure":
    """Save ID (mA) vs VGS (V) and return the Figure for label inspection."""
    parent = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(parent, exist_ok=True)

    vgs_values = [sample[0] for sample in samples]
    id_values = [sample[1] for sample in samples]

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(vgs_values, id_values, "o-", color="#07766e", linewidth=2, markersize=3)
    ax.set_xlabel(XLABEL)
    ax.set_ylabel(YLABEL)
    ax.set_title("JFET Transfer Characteristic (N-channel)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    return fig
