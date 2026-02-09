import sys
import pathlib
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import tkinter.font as tkfont
import csv
from datetime import datetime

# plotting
try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
except Exception:
    Figure = None
    FigureCanvasTkAgg = None

# ensure src package imports work when running from project root
SRC_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SRC_DIR))

from sentiment.analyzer import SentimentAnalyzer

try:
    from sentiment.utils import load_data
except Exception:
    load_data = None

analyzer = SentimentAnalyzer()

# store results in-memory for plotting/export
results = []  # list of dicts: {"text":..., "compound":..., "label":..."}

# --- visual constants & tooltip helper ------------------------------------
# muted colors (less vibrant)
ACCENT = "#486b9a"        # muted blue
SUCCESS = "#2e8b57"       # muted green
DANGER = "#a84b4b"        # muted red
WARN = "#a67c2a"          # muted amber
BTN_FONT = ("Segoe UI", 10, "bold")

class Tooltip:
    """Simple tooltip for a widget."""
    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._id = None
        self._tip = None
        widget.bind("<Enter>", self._schedule)
        widget.bind("<Leave>", self._hide)
        widget.bind("<ButtonPress>", self._hide)

    def _schedule(self, event=None):
        self._id = self.widget.after(self.delay, self._show)

    def _show(self):
        if self._tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self._tip = tk.Toplevel(self.widget)
        self._tip.wm_overrideredirect(True)
        self._tip.wm_geometry(f"+{x}+{y}")
        label = tk.Label(self._tip, text=self.text, bg="#333", fg="white",
                         font=("Segoe UI", 9), bd=1, relief="solid", padx=6, pady=3)
        label.pack()

    def _hide(self, event=None):
        if self._id:
            self.widget.after_cancel(self._id)
            self._id = None
        if self._tip:
            try:
                self._tip.destroy()
            finally:
                self._tip = None

def _hover_effect(btn, enter_bg, leave_bg):
    def on_enter(e): btn.configure(bg=enter_bg)
    def on_leave(e): btn.configure(bg=leave_bg)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)

# --- UI helpers / logic ----------------------------------------------------
def analyze_text(text: str):
    compound, label = analyzer.analyze_sentiment(text)
    return compound, label

def set_status(msg: str):
    status_var.set(msg)
    root.update_idletasks()

# --- plotting helpers -----------------------------------------------------
def ensure_matplotlib():
    if Figure is None or FigureCanvasTkAgg is None:
        messagebox.showerror("Missing dependency", "matplotlib is required for charts. Install: pip install matplotlib")
        return False
    return True

def draw_summary():
    if not ensure_matplotlib():
        return
    # compute counts and compound list
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    compounds = []
    for r in results:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
        compounds.append(r["compound"])
    total = sum(counts.values())
    # clear figure
    fig.clear()
    ax_bar = fig.add_subplot(121)
    ax_hist = fig.add_subplot(122)

    labels = ["positive", "neutral", "negative"]
    colors = ["#2ecc71", "#f1c40f", "#e74c3c"]
    vals = [counts[l] for l in labels]

    # Bar chart: counts (or percentages)
    if total > 0:
        perc = [v / total * 100 for v in vals]
        ax_bar.bar(labels, perc, color=colors, edgecolor="#222", alpha=0.9)
        for i, p in enumerate(perc):
            ax_bar.text(i, p + 1, f"{vals[i]} ({p:.0f}%)", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax_bar.set_ylim(0, max(20, max(perc) + 10))
        ax_bar.set_ylabel("Percent")
        ax_bar.set_title("Sentiment distribution")
    else:
        ax_bar.text(0.5, 0.5, "No data", ha="center", va="center", fontsize=12)
        ax_bar.set_title("Sentiment distribution")
        ax_bar.set_xticks([])

    # Histogram of compound scores
    if compounds:
        ax_hist.hist(compounds, bins=10, color="#3498db", edgecolor="#222", alpha=0.9)
        ax_hist.set_title("Compound score distribution")
        ax_hist.set_xlabel("Compound")
        ax_hist.set_xlim(-1, 1)
    else:
        ax_hist.text(0.5, 0.5, "No data", ha="center", va="center", fontsize=12)
        ax_hist.set_xticks([])

    fig.tight_layout()
    canvas.draw_idle()

# --- callbacks ------------------------------------------------------------
def add_result_row_internal(text, score, label):
    # insert to main Treeview and results list, update chart
    tree.insert("", "end", values=(text, f"{score:.4f}", label))
    results.append({"text": text, "compound": score, "label": label})
    # color tag for row
    iid = tree.get_children()[-1]
    tree.item(iid, tags=(label,))

    # also add to history with timestamp (left pane)
    try:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        snippet = (text[:140] + "...") if len(text) > 140 else text
        history_tree.insert("", "end", values=(ts, snippet, f"{score:.4f}", label))
    except Exception:
        # ignore if history widget not present
        pass

    draw_summary()

def on_analyze():
    text = input_box.get("1.0", "end").strip()
    if not text:
        messagebox.showinfo("No input", "Please enter some text to analyze.")
        return
    score, label = analyze_text(text)
    add_result_row_internal(text, score, label)
    set_status("Analyzed single text")

def on_load_csv():
    if load_data is None:
        messagebox.showerror("Missing utility", "CSV loader (load_data) is not available.")
        return
    path = filedialog.askopenfilename(title="Open CSV", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
    if not path:
        return
    try:
        df = load_data(path)
    except Exception as e:
        messagebox.showerror("Load error", f"Failed to load CSV:\n{e}")
        return

    if hasattr(df, "columns") and "text" in df.columns:
        texts = df["text"].astype(str).tolist()
    else:
        try:
            texts = [str(x) for x in df]
        except Exception:
            messagebox.showerror("Format error", "CSV must contain a 'text' column or be iterable.")
            return

    on_clear(suppress_status=True)
    for i, t in enumerate(texts, start=1):
        c, lab = analyze_text(t)
        add_result_row_internal(t, c, lab)
    set_status(f"Loaded {len(texts)} rows from CSV")

def on_export():
    if not results:
        messagebox.showinfo("No results", "There are no results to export.")
        return
    path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
    if not path:
        return
    try:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["text", "compound", "label"])
            for r in results:
                writer.writerow([r["text"], f"{r['compound']:.4f}", r["label"]])
        set_status(f"Exported results to {path}")
        messagebox.showinfo("Exported", f"Results saved to\n{path}")
    except Exception as e:
        messagebox.showerror("Export error", str(e))

def on_clear(suppress_status=False):
    for i in tree.get_children():
        tree.delete(i)
    results.clear()
    draw_summary()
    input_box.delete("1.0", "end")
    # also clear history if present
    if 'history_tree' in globals():
        try:
            for i in history_tree.get_children():
                history_tree.delete(i)
        except Exception:
            pass
    if not suppress_status:
        set_status("Cleared input, results and history")

def on_about():
    messagebox.showinfo("About", "VADER Sentiment GUI\nModernized UI with charts")

def on_toggle_theme():
    global dark
    dark = not dark
    apply_theme()

# --- result management ----------------------------------------------------
def add_result_row(text, score, label):
    # kept for compatibility, wraps internal
    add_result_row_internal(text, score, label)

def clear_results():
    on_clear()

# --- Styling / Theme ------------------------------------------------------
def apply_theme():
    style = ttk.Style(root)
    # prefer clam for consistent appearance
    style.theme_use("clam")
    if dark:
        bg = "#26292d"
        fg = "#d1d5db"    # softer light text
        accent = "#6f99c8"
    else:
        bg = "#f4f6f8"
        fg = "#374151"    # softer dark text (gray)
        accent = ACCENT

    style.configure("TFrame", background=bg)
    style.configure("TLabel", background=bg, foreground=fg)
    style.configure("TButton", background=bg, foreground=fg, relief="flat")
    style.configure("Treeview", rowheight=26, fieldbackground="#ffffff")
    root.configure(bg=bg)

    # configure input box if created
    if 'input_box' in globals():
        try:
            input_box.configure(background="#ffffff" if not dark else "#1f2328",
                                foreground=fg, insertbackground=fg)
        except Exception:
            pass

    # configure optional results_box (may have been removed in favor of history)
    if 'results_box' in globals():
        try:
            results_box.configure(background="#ffffff" if not dark else "#1f2328",
                                  foreground=fg)
        except Exception:
            pass

# --- Build UI -------------------------------------------------------------
root = tk.Tk()
root.title("VADER Sentiment GUI — Modern")
# start maximized and enable fullscreen toggle (F11) / exit (Esc)
try:
    root.state('zoomed')
except Exception:
    try:
        root.attributes('-zoomed', True)
    except Exception:
        pass

root.minsize(900, 600)

# fullscreen toggle helpers
_fullscreen = False
def _toggle_fullscreen(event=None):
    global _fullscreen
    _fullscreen = not _fullscreen
    root.attributes('-fullscreen', _fullscreen)

def _exit_fullscreen(event=None):
    global _fullscreen
    _fullscreen = False
    root.attributes('-fullscreen', False)

root.bind('<F11>', _toggle_fullscreen)
root.bind('<Escape>', _exit_fullscreen)

# fonts
header_font = tkfont.Font(family="Segoe UI", size=11, weight="bold")
mono_font = tkfont.Font(family="Consolas", size=10)

mainframe = ttk.Frame(root, padding="12")
mainframe.pack(fill="both", expand=True)

# Menu (minimal)
menubar = tk.Menu(root)
filemenu = tk.Menu(menubar, tearoff=0)
filemenu.add_command(label="Load CSV...", command=on_load_csv)
filemenu.add_command(label="Export Results...", command=on_export)
filemenu.add_separator()
filemenu.add_command(label="Exit", command=root.quit)
menubar.add_cascade(label="File", menu=filemenu)
helpmenu = tk.Menu(menubar, tearoff=0)
helpmenu.add_command(label="About", command=on_about)
menubar.add_cascade(label="Help", menu=helpmenu)
root.config(menu=menubar)

# Toolbar
toolbar = ttk.Frame(mainframe)
toolbar.pack(fill="x", pady=(0,8))

# Use tk.Button for stronger visual control (bg color, hover)
analyze_btn = tk.Button(toolbar, text="Analyze Text", command=on_analyze,
                        bg=ACCENT, fg="white", font=BTN_FONT, bd=0, padx=14, pady=8)
analyze_btn.pack(side="left", padx=(0,8))
_hover_effect(analyze_btn, "#3b82f6", ACCENT)
Tooltip(analyze_btn, "Analyze the text in the input box")

load_btn = tk.Button(toolbar, text="Load CSV", command=on_load_csv,
                     bg=ACCENT, fg="white", font=BTN_FONT, bd=0, padx=12, pady=8)
load_btn.pack(side="left", padx=(0,8))
_hover_effect(load_btn, "#3b82f6", ACCENT)
Tooltip(load_btn, "Load a CSV file (expects 'text' column)")

export_btn = tk.Button(toolbar, text="Export", command=on_export,
                       bg=SUCCESS, fg="white", font=BTN_FONT, bd=0, padx=12, pady=8)
export_btn.pack(side="left", padx=(0,8))
_hover_effect(export_btn, "#22c55e", SUCCESS)
Tooltip(export_btn, "Export results to CSV")

clear_btn = tk.Button(toolbar, text="Clear", command=on_clear,
                      bg=DANGER, fg="white", font=BTN_FONT, bd=0, padx=12, pady=8)
clear_btn.pack(side="left", padx=(0,8))
_hover_effect(clear_btn, "#ef4444", DANGER)
Tooltip(clear_btn, "Clear input and results")

# New: Clear History button (clears the history list only)
def on_clear_history():
    if 'history_tree' not in globals():
        set_status("No history available")
        return
    if not history_tree.get_children():
        set_status("History already empty")
        return
    try:
        for i in history_tree.get_children():
            history_tree.delete(i)
        set_status("Cleared history")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to clear history:\n{e}")

clear_history_btn = tk.Button(toolbar, text="Clear History", command=on_clear_history,
                              bg= WARN, fg="white", font=BTN_FONT, bd=0, padx=12, pady=8)
clear_history_btn.pack(side="left", padx=(0,8))
_hover_effect(clear_history_btn, "#c99a3c", WARN)
Tooltip(clear_history_btn, "Clear the analysis history (timestamps)")

# Right-aligned theme toggle as a distinct pill button
theme_text = tk.StringVar(value="Theme")
def _update_theme_text():
    theme_text.set("Dark" if not dark else "Light")

theme_btn = tk.Button(toolbar, textvariable=theme_text, command=lambda: [on_toggle_theme(), _update_theme_text()],
                      bg="#6b7280", fg="white", font=BTN_FONT, bd=0, padx=10, pady=8)
theme_btn.pack(side="right", padx=(8,0))
_hover_effect(theme_btn, "#9ca3af", "#6b7280")
Tooltip(theme_btn, "Toggle Light / Dark theme")

# Main content: left input, right results + charts
content = ttk.Panedwindow(mainframe, orient="horizontal")
content.pack(fill="both", expand=True)

# left pane (input)
left = ttk.Frame(content, width=420)
content.add(left, weight=1)

ttk.Label(left, text="Enter text to analyze:", font=header_font).pack(anchor="w", pady=(0,6))
input_box = scrolledtext.ScrolledText(left, height=10, wrap="word", font=mono_font)
input_box.pack(fill="both", expand=True, pady=(0,8))

# left pane: make sample and analyze-lines visually prominent
btn_row = ttk.Frame(left)
btn_row.pack(fill="x", pady=(4,8))

sample_btn = tk.Button(btn_row, text="Sample", command=lambda: input_box.insert("end", "I love this product!\n"),
                       bg=SUCCESS, fg="white", font=BTN_FONT, bd=0, padx=10, pady=6)
sample_btn.pack(side="left", padx=(0,6))
_hover_effect(sample_btn, "#34d399", SUCCESS)
Tooltip(sample_btn, "Insert sample text into the input")

multi_btn = tk.Button(btn_row, text="Analyze lines", command=lambda: [add_result_row_internal(line, *analyze_text(line)) for line in input_box.get("1.0","end").splitlines() if line.strip()],
                      bg=ACCENT, fg="white", font=BTN_FONT, bd=0, padx=10, pady=6)
multi_btn.pack(side="left", padx=(0,6))
_hover_effect(multi_btn, "#3b82f6", ACCENT)
Tooltip(multi_btn, "Analyze each non-empty line separately")

# left pane: history of analyses with timestamps (replaces Notes block)
ttk.Label(left, text="Analysis history:", font=header_font).pack(anchor="w")
history_frame = ttk.Frame(left)
history_frame.pack(fill="both", expand=False, pady=(4,0))

history_cols = ("time", "text", "compound", "label")
history_tree = ttk.Treeview(history_frame, columns=history_cols, show="headings", height=6)
history_tree.heading("time", text="Time")
history_tree.heading("text", text="Text (snippet)")
history_tree.heading("compound", text="Compound")
history_tree.heading("label", text="Label")
history_tree.column("time", width=130, anchor="center")
history_tree.column("text", width=300, anchor="w")
history_tree.column("compound", width=80, anchor="center")
history_tree.column("label", width=80, anchor="center")
history_tree.pack(side="left", fill="both", expand=True)

# add vertical scrollbar to history
hist_scroll = ttk.Scrollbar(history_frame, orient="vertical", command=history_tree.yview)
history_tree.configure(yscrollcommand=hist_scroll.set)
hist_scroll.pack(side="right", fill="y")

# enable double-click on history to load into input
def on_history_double(event):
    sel = history_tree.selection()
    if not sel:
        return
    text = history_tree.item(sel[0], "values")[1]
    input_box.delete("1.0", "end")
    input_box.insert("1.0", text)
    set_status("Loaded history item into input")

history_tree.bind("<Double-1>", on_history_double)

# right pane (results + charts)
right = ttk.Frame(content)
content.add(right, weight=2)

top_right = ttk.Frame(right)
top_right.pack(fill="both", expand=True)

# results table
ttk.Label(top_right, text="Results:", font=header_font).pack(anchor="w")
cols = ("text", "compound", "label")
tree = ttk.Treeview(top_right, columns=cols, show="headings", selectmode="browse", height=12)
tree.heading("text", text="Text")
tree.heading("compound", text="Compound")
tree.heading("label", text="Label")
tree.column("text", width=520, anchor="w")
tree.column("compound", width=100, anchor="center")
tree.column("label", width=100, anchor="center")
tree.pack(fill="both", expand=True, pady=(4,6))

# chart area
chart_frame = ttk.Frame(right)
chart_frame.pack(fill="both", expand=True, pady=(6,0))

if ensure_matplotlib():
    fig = Figure(figsize=(6, 3), dpi=100)
    canvas = FigureCanvasTkAgg(fig, master=chart_frame)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.pack(fill="both", expand=True)
else:
    fig = None
    canvas = None
    ttk.Label(chart_frame, text="Install matplotlib to enable charts.", foreground="#a00").pack(padx=10, pady=10)

# Status bar
status_var = tk.StringVar(value="Ready")
status = ttk.Label(root, textvariable=status_var, anchor="w")
status.pack(side="bottom", fill="x")

# initial theme
dark = False
apply_theme()

# tag colors for tree
tree.tag_configure("positive", background="#e6ffed")
tree.tag_configure("negative", background="#ffecec")
tree.tag_configure("neutral", background="#fff8e6")

# bind double-click to copy row text to input
def on_tree_double(event):
    sel = tree.selection()
    if not sel:
        return
    text = tree.item(sel[0], "values")[0]
    input_box.delete("1.0", "end")
    input_box.insert("1.0", text)
    set_status("Loaded selected result into input")

tree.bind("<Double-1>", on_tree_double)

# Start the UI
root.mainloop()