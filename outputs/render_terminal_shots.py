"""
Renders captured stdout text files as terminal-style screenshot images
(dark background, monospace font, macOS-style title bar) for inclusion
in the project report as prototype evidence.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os

HERE = os.path.dirname(os.path.abspath(__file__))

FILES = [
    ("term_network.txt", "terminal_network_model.png", "python3 network/dehradun_network.py"),
    ("term_simulation.txt", "terminal_simulation.png", "python3 simulation/traffic_sim.py"),
    ("term_ml.txt", "terminal_ml_forecast.png", "python3 ml/congestion_forecast.py"),
    ("term_genai.txt", "terminal_genai.png", "python3 genai/genai_interface.py"),
]


def render(text_path, out_path, command_label):
    with open(text_path) as f:
        content = f.read().rstrip("\n")
    lines = content.split("\n")

    n_lines = len(lines)
    max_chars = max((len(l) for l in lines), default=80)
    font_size = 10.5
    char_w = font_size * 0.62
    line_h = font_size * 1.55

    fig_w = max(9, (max_chars * char_w) / 72 + 1)
    fig_h = (n_lines * line_h) / 72 + 1.0

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#1e1e1e")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_facecolor("#1e1e1e")

    bar_h = line_h / (fig_h * 72) * 1.4
    ax.add_patch(plt.Rectangle((0, 1 - bar_h), 1, bar_h, color="#3a3a3a", zorder=1))
    for i, (cx, color) in enumerate([(0.018, "#ff5f56"), (0.035, "#ffbd2e"), (0.052, "#27c93f")]):
        ax.add_patch(plt.Circle((cx, 1 - bar_h / 2), 0.006, color=color, zorder=2))
    ax.text(0.5, 1 - bar_h / 2, command_label, ha="center", va="center",
            color="#cccccc", fontsize=9.5, family="monospace", zorder=2)

    top_y = 1 - bar_h - 0.015
    for i, line in enumerate(lines):
        y = top_y - (i * line_h) / (fig_h * 72)
        if y < 0:
            break
        ax.text(0.012, y, line, ha="left", va="top", color="#d4d4d4",
                fontsize=font_size, family="monospace", zorder=2)

    plt.savefig(out_path, dpi=150, facecolor="#1e1e1e")
    plt.close()
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    for txt, png, label in FILES:
        render(os.path.join(HERE, txt), os.path.join(HERE, png), label)
