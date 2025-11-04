import os
import sys
import pandas as pd
import matplotlib
matplotlib.use("Qt5Agg")
import matplotlib.pyplot as plt
plt.style.use('default')
matplotlib.rcdefaults()

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QGroupBox, QRadioButton, QButtonGroup, QSpinBox, QMessageBox,
    QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import mplcursors

# ===================== CONFIG =====================
SEP = ';'
NUM_PINS = 11
ZOOM_HEIGHT = 15
HEIGHT_LIMITS = (5150, 5200)
UNITS = {"X": "mm", "Y": "mm", "Height": "µm"}
CUSTOM_LIMITS = {
    1: {"X": (5200 - 225, 5200 + 225), "Y": (750 - 225, 750 + 225), "Height": (6300, 6700)},
    2: {"X": (5200 - 225, 5200 + 225), "Y": (-750 - 225, -750 + 225), "Height": (6300, 6700)},
    3: {"X": (3400 - 225, 3400 + 225), "Y": (750 - 225, 750 + 225), "Height": (6300, 6700)},
    4: {"X": (3400 - 225, 3400 + 225), "Y": (-750 - 225, -750 + 225), "Height": (6300, 6700)},
    5: {"X": (1600 - 225, 1600 + 225), "Y": (750 - 225, 750 + 225), "Height": (6300, 6700)},
    6: {"X": (1600 - 225, 1600 + 225), "Y": (-750 - 225, -750 + 225), "Height": (6300, 6700)},
    7: {"X": (-200 - 225, -200 + 225), "Y": (750 - 225, 750 + 225), "Height": (6300, 6700)},
    8: {"X": (-200 - 225, -200 + 225), "Y": (-750 - 225, -750 + 225), "Height": (6300, 6700)},
    9: {"X": (-2000 - 225, -2000 + 225), "Y": (750 - 225, 750 + 225), "Height": (6300, 6700)},
    10: {"X": (-2000 - 225, -2000 + 225), "Y": (-750 - 225, -750 + 225), "Height": (6300, 6700)},
    11: {"X": (9480, 10680), "Y": (10850, 20050), "Height": (0, 1500)}
}
# ==================================================


class PinPlotterQt(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pin Plotter — CSV Inspector")
        self.resize(1280, 800)

        self.df = None
        self.cursor = None
        self.metric_map = {"Height": "Height", "X": "X", "Y": "Y",
                           "FMK3": "Height", "FMK1": "X", "FMK2": "Y"}

        # === MAIN LAYOUT ===
        main_layout = QVBoxLayout(self)

        # === TOP BAR (File open + path) ===
        top_bar = QHBoxLayout()
        self.btn_open = QPushButton("Open CSV…")
        self.btn_open.setFixedWidth(120)
        self.btn_open.clicked.connect(self.choose_csv)
        self.lbl_path = QLabel("No file selected")
        self.lbl_path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        top_bar.addWidget(self.btn_open)
        top_bar.addWidget(self.lbl_path, 1)
        main_layout.addLayout(top_bar)

        # === CONTROLS FRAME ===
        controls_frame = QFrame()
        controls_frame.setFrameShape(QFrame.StyledPanel)
        controls_layout = QHBoxLayout(controls_frame)

        # Metric group
        self.grp_metric = self._make_radio_group("Metric", ["Height", "X", "Y"])
        self.rb_height, self.rb_x, self.rb_y = self.grp_metric.findChildren(QRadioButton)
        self.rb_height.setChecked(True)
        self.metric_group = QButtonGroup(self)
        for rb in (self.rb_height, self.rb_x, self.rb_y):
            self.metric_group.addButton(rb)
            rb.toggled.connect(self.update_plot)

        # Show group
        self.grp_show = self._make_radio_group("Show", ["All", "Fail"])
        self.rb_all, self.rb_fail = self.grp_show.findChildren(QRadioButton)
        self.rb_all.setChecked(True)
        self.show_group = QButtonGroup(self)
        for rb in (self.rb_all, self.rb_fail):
            self.show_group.addButton(rb)
            rb.toggled.connect(self.update_plot)

        # Pin group
        self.grp_pin = QGroupBox("Pin")
        pin_layout = QHBoxLayout()
        self.pin_spin = QSpinBox()
        self.pin_spin.setRange(1, NUM_PINS)
        self.pin_spin.setValue(1)
        self.pin_spin.valueChanged.connect(self.on_pin_changed)
        pin_layout.addWidget(self.pin_spin)
        self.grp_pin.setLayout(pin_layout)

        # Add all to controls row
        controls_layout.addWidget(self.grp_metric)
        controls_layout.addWidget(self.grp_show)
        controls_layout.addWidget(self.grp_pin)
        controls_layout.addStretch(1)
        main_layout.addWidget(controls_frame, stretch=1)   # ~20% height

        # === MATPLOTLIB CANVAS ===
        self.fig = Figure(figsize=(8, 5))
        self.canvas = FigureCanvas(self.fig)
        self.ax = self.fig.add_subplot(111)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        main_layout.addWidget(self.canvas, stretch=4)       # ~80% height

        # === INIT ===
        self.update_metric_labels()
        self.blank_state()

    # ---------- GUI utility ----------
    def _make_radio_group(self, title, labels):
        grp = QGroupBox(title)
        lay = QVBoxLayout()
        for lbl in labels:
            rb = QRadioButton(lbl)
            lay.addWidget(rb)
        grp.setLayout(lay)
        return grp

    def choose_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select CSV/Text", os.path.expanduser("~"),
            "CSV/Text Files (*.csv *.txt);;All Files (*)"
        )
        if not path:
            return
        try:
            self.df = pd.read_csv(path, sep=SEP, header=None)
        except Exception as e:
            QMessageBox.critical(self, "Load error", f"Could not read file:\n{e}")
            return
        self.lbl_path.setText(path)
        self.update_metric_labels()
        self.update_plot()

    def current_metric_text(self):
        if self.rb_height.isChecked():
            return "Height"
        if self.rb_x.isChecked():
            return "X"
        return "Y"

    def current_show_mode(self):
        return "Fail" if self.rb_fail.isChecked() else "All"

    def on_pin_changed(self, *_):
        self.update_metric_labels()
        self.update_plot()

    def update_metric_labels(self):
        pin = self.pin_spin.value()
        if pin == 11:
            self.grp_metric.setTitle("Metric (FMK)")
            self.rb_height.setText("FMK3")
            self.rb_x.setText("FMK1")
            self.rb_y.setText("FMK2")
        else:
            self.grp_metric.setTitle("Metric")
            self.rb_height.setText("Height")
            self.rb_x.setText("X")
            self.rb_y.setText("Y")

    def blank_state(self):
        self.ax.clear()
        self.ax.text(0.5, 0.5, "Open a CSV to begin",
                     ha="center", va="center", transform=self.ax.transAxes,
                     fontsize=12, color="gray")
        self.canvas.draw_idle()

    # ---------- Data helpers ----------
    def col_for(self, pin: int, metric: str) -> int:
        metric_offsets = {'X': 0, 'Y': 1, 'Height': 2}
        if pin != 11:
            return 3 + 3 * (pin - 1) + metric_offsets[metric]
        if metric == "X":
            return self.df.columns[-3]
        if metric == "Y":
            return self.df.columns[-2]
        return self.df.columns[-1]

    def series_for(self, pin: int, metric: str):
        col = self.col_for(pin, metric)
        s = pd.to_numeric(self.df.iloc[:, col], errors='coerce')
        return s.dropna().reset_index(drop=True)

    def sn_series_for(self, pin: int, metric: str):
        col = self.col_for(pin, metric)
        mask = pd.to_numeric(self.df.iloc[:, col], errors='coerce').notna()
        return self.df.loc[mask, 2].reset_index(drop=True)

    def effective_limits(self, pin: int, metric: str):
        metric = {"height": "Height", "x": "X", "y": "Y"}.get(metric.lower(), metric)
        lim = CUSTOM_LIMITS.get(pin, {}).get(metric)
        if lim is not None:
            try:
                return tuple(sorted(map(float, lim)))
            except Exception:
                pass
        if metric == 'Height' and HEIGHT_LIMITS:
            return tuple(sorted(map(float, HEIGHT_LIMITS)))
        return None

    # ---------- Plot logic ----------
    def update_plot(self):
        if self.df is None:
            self.blank_state()
            return

        pin = int(self.pin_spin.value())
        metric = self.metric_map.get(self.current_metric_text(), "Height")
        show_mode = self.current_show_mode()

        s_full = self.series_for(pin, metric)
        limits = self.effective_limits(pin, metric)
        avg_full = s_full.mean()

        # Filter mode
        if limits and show_mode == 'Fail':
            lower, upper = limits
            keep_mask = (s_full < lower) | (s_full > upper)
        else:
            keep_mask = pd.Series(True, index=s_full.index)

        kept_idx = s_full[keep_mask].index.to_list()
        s = s_full[keep_mask].reset_index(drop=True)

        # Colors
        if limits:
            lower, upper = limits
            colors = ['tomato' if (val < lower or val > upper) else 'skyblue' for val in s]
            oos_count = int(((s < lower) | (s > upper)).sum())
        else:
            colors = ['skyblue'] * len(s)
            oos_count = 0
        total_count = int(len(s_full))

        # --- Plot ---
        self.ax.clear()
        y = list(range(len(s)))
        bars = self.ax.barh(y, list(s), color=colors, edgecolor='none', height=0.85, zorder=3)

        # Limits lines
        if limits:
            self.ax.axvline(lower, color='red', linewidth=1.2, zorder=5)
            self.ax.axvline(upper, color='orange', linewidth=1.2, zorder=5)
            nominal = (lower + upper) / 2
            self.ax.axvline(nominal, color='gray', linestyle='--', linewidth=1.0, zorder=5)

        # Axis smart range
        def _pad(lo, hi, frac=0.1, min_pad=50):
            span = max(hi - lo, 1.0)
            pad = max(span * frac, min_pad)
            return lo - pad, hi + pad

        if len(s) == 0:
            if limits:
                left_edge, right_edge = _pad(limits[0], limits[1], 0.2, 50)
            else:
                left_edge, right_edge = -1, 1
            self.ax.text(0.5, 0.5, "No out-of-spec values", ha='center', va='center',
                         transform=self.ax.transAxes, fontsize=12, color='gray')
        else:
            dmin, dmax = float(s.min()), float(s.max())
            if limits and show_mode != 'Fail':
                left_edge = min(dmin, limits[0], avg_full - ZOOM_HEIGHT)
                right_edge = max(dmax, limits[1], avg_full + 100)
                span = limits[1] - limits[0]
                if (right_edge - left_edge) > 10 * max(span, 1.0):
                    left_edge = limits[0] - 0.2 * span
                    right_edge = limits[1] + 0.2 * span
                left_edge, right_edge = _pad(left_edge, right_edge, 0.05, 50)
            else:
                left_edge, right_edge = _pad(dmin, dmax, 0.1, 50)
        self.ax.set_xlim(left_edge, right_edge)

        # Titles
        title_pin = f"Pin {pin}" if pin != 11 else {"X": "FMK1", "Y": "FMK2", "Height": "FMK3"}[metric]
        unit = UNITS.get(metric, "units")
        mode_tag = "Fail" if (limits and show_mode == 'Fail') else "All"
        color = 'tomato' if (limits and oos_count > 0 and mode_tag == "All") else 'black'
        self.ax.set_title(f"{title_pin} — {metric}  |  {mode_tag}  |  Fail: {oos_count}/{total_count}",
                          fontsize=13, color=color)
        self.ax.set_xlabel(f"{metric} ({unit})")
        self.ax.set_ylabel("Measurement Index")
        self.ax.grid(axis='x', linestyle='--', alpha=0.5, zorder=0)

        # Hover
        full_sn = self.sn_series_for(pin, metric)
        sn_series = full_sn.iloc[kept_idx].reset_index(drop=True)
        try:
            if self.cursor:
                self.cursor.remove()
        except Exception:
            pass
        self.cursor = mplcursors.cursor(bars.patches, hover=True)

        @self.cursor.connect("add")
        def _on_add(sel):
            idx = bars.patches.index(sel.artist)
            sn = sn_series.iloc[idx] if idx < len(sn_series) else "N/A"
            val = s.iloc[idx]
            sel.annotation.set_text(f"SN: {sn}\nVal: {val:.2f}")

        self.canvas.draw_idle()


def main():
    app = QApplication(sys.argv)
    win = PinPlotterQt()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
