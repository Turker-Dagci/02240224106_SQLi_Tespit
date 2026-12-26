"""Notebook grafiklerinin ortak görünümü."""
from pathlib import Path

import matplotlib.pyplot as plt

GORSELLER = Path(__file__).resolve().parent.parent / "rapor" / "gorseller"
NORMAL, SALDIRI = "#257de0", "#f47230"
METIN, IKINCIL, IZGARA = "#191919", "#666666", "#e4e4e4"

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 10, "text.color": METIN,
    "axes.titlesize": 12, "axes.titleweight": "semibold", "axes.titlelocation": "left",
    "axes.titlepad": 12, "axes.labelcolor": IKINCIL, "axes.edgecolor": IZGARA,
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "xtick.color": IKINCIL, "ytick.color": METIN, "ytick.left": False, "xtick.bottom": False,
    "grid.color": IZGARA, "grid.linewidth": 0.8, "legend.frameon": False,
    "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def sayi(n):
    return f"{n:,}".replace(",", ".")


def virgul(x, basamak):
    return f"{x:.{basamak}f}".replace(".", ",")


def kaydet(fig, ad):
    GORSELLER.mkdir(parents=True, exist_ok=True)
    fig.savefig(GORSELLER / f"{ad}.png")
    plt.show()
