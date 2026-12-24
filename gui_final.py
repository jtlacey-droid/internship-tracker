"""Internship Tracker desktop application. Python 3.10+, Tkinter and SQLite."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, timedelta
from collections import Counter
from contextlib import closing
import sqlite3
from tracker import Tracker, STATUSES

BG = "#F1F5F9"
WHITE = "#FFFFFF"
INK = "#14243B"
MUTED = "#51647A"
BLUE = "#2563EB"
BORDER = "#DDE5EE"
ACTIVE = ("Applied", "Interview")


def save_application(tracker, values, application_id=None):
    """Validate and save an application in one database transaction."""
    company, role, location = (values[key].strip() for key in ("company", "role", "location"))
    if not all((company, role, location)):
        raise ValueError("Enter a company, position and location.")
    applied = date.fromisoformat(values["applied_on"]).isoformat()
    status = values["status"]
    if status not in STATUSES:
        raise ValueError("Choose a valid status.")
    follow = values["follow_up"].strip()
    if status in ACTIVE:
        follow = (date.fromisoformat(follow) if follow else
                  (date.fromisoformat(applied) if application_id is None else date.today())
                  + timedelta(days=14)).isoformat()
    else:
        follow = None
    fields = (company, role, location, applied, status, follow)
    with closing(tracker.connect()) as db:
        if application_id is None:
            cursor = db.execute("""INSERT INTO applications
                (company, role, location, applied_on, status, follow_up)
                VALUES (?, ?, ?, ?, ?, ?)""", fields)
            application_id = cursor.lastrowid
        else:
            cursor = db.execute("""UPDATE applications SET company=?, role=?, location=?,
                applied_on=?, status=?, follow_up=? WHERE id=?""", (*fields, application_id))
            if cursor.rowcount != 1:
                raise ValueError("Application no longer exists.")
        db.commit()
    return application_id


class InternshipApp(tk.Tk):
    def __init__(self, tracker=None):
        super().__init__()
        self.tracker = tracker if tracker is not None else Tracker()
        self.title("Internship Tracker")
        self.geometry(f"{min(1200, self.winfo_screenwidth()-70)}x{min(760, self.winfo_screenheight()-100)}")
        self.minsize(760, 490)
        self.configure(bg=BG)
        self.search = tk.StringVar(self)
        self.status = tk.StringVar(self, "All statuses")
        self.due = tk.BooleanVar(self, False)
        self.notice = tk.StringVar(self, "Ready")
        self.count = tk.StringVar(self)
        self.counters = {}
        self.rows = {}
        self.analytics_window = None
        self.styles()
        self.build()
        self.search.trace_add("write", lambda *_: self.refresh())
        self.status.trace_add("write", lambda *_: self.refresh())
        self.refresh()
        self.bind("<Control-n>", lambda _: self.open_form())
        self.bind("<Control-f>", lambda _: self.search_box.focus_set())
        self.bind("<F5>", lambda _: self.refresh())

    def styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TButton", font=("Segoe UI", 10), padding=(12, 8),
                    background=WHITE, foreground=INK, bordercolor=BORDER, relief="flat")
        s.map("TButton", background=[("active", "#E4ECF7")])
        s.configure("Primary.TButton", background=BLUE, foreground=WHITE)
        s.map("Primary.TButton", background=[("active", "#1D4ED8")],
              foreground=[("active", WHITE)])
        s.configure("Danger.TButton", foreground="#B91C1C")
        s.configure("TEntry", padding=7, fieldbackground=WHITE, foreground=INK)
        s.configure("TCombobox", padding=6, fieldbackground=WHITE, foreground=INK)
        s.configure("TCheckbutton", background=WHITE, foreground=INK, font=("Segoe UI", 10))
        s.configure("Treeview", background=WHITE, fieldbackground=WHITE, rowheight=36,
                    foreground=INK, font=("Segoe UI", 10), borderwidth=0)
        s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"),
                    background="#E8EEF6", foreground=INK, padding=8, relief="flat")
        s.map("Treeview", background=[("selected", "#D8E7FF")],
              foreground=[("selected", INK)])
        s.configure("Goal.Horizontal.TProgressbar", troughcolor="#E8EEF6",
                    background=BLUE, bordercolor="#E8EEF6", lightcolor=BLUE, darkcolor=BLUE)

    def label(self, parent, text="", size=10, color=INK, bg=WHITE, bold=False, **kw):
        return tk.Label(parent, text=text, font=("Segoe UI", size, "bold" if bold else "normal"),
                        foreground=color, background=bg, **kw)

    def build(self):
        header = tk.Frame(self, bg=INK, padx=24, pady=18)
        header.pack(fill="x")
        ttk.Button(header, text="Analytics", command=self.open_analytics).pack(side="right")
        self.label(header, "Internship Tracker", 24, WHITE, INK, True).pack(anchor="w")
        self.label(header, "Applications, interviews and follow-ups", 10, "#B9CBE1", INK).pack(anchor="w")

        cards = tk.Frame(self, bg=BG, padx=18, pady=14)
        cards.pack(fill="x")
        for i, (name, color) in enumerate((("Total", INK), ("Applied", BLUE),
                ("Interview", "#0F766E"), ("Offer", "#15803D"), ("Follow-ups due", "#B45309"))):
            cards.columnconfigure(i, weight=1, uniform="cards")
            card = tk.Frame(cards, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
            card.grid(row=0, column=i, sticky="nsew", padx=5)
            tk.Frame(card, bg=color, height=4).pack(fill="x")
            self.label(card, name, color=MUTED).pack(anchor="w", padx=12, pady=(10, 0))
            self.counters[name] = self.label(card, "0", 24, color, bold=True)
            self.counters[name].pack(anchor="w", padx=12, pady=(0, 10))

        panel = tk.Frame(self, bg=WHITE, padx=16, pady=14, highlightbackground=BORDER, highlightthickness=1)
        panel.pack(fill="both", expand=True, padx=23, pady=(0, 12))
        title = tk.Frame(panel, bg=WHITE)
        title.pack(fill="x", pady=(0, 14))
        self.label(title, "Your applications", 17, bold=True).pack(side="left")
        ttk.Button(title, text="+ Add application", style="Primary.TButton",
                   command=self.open_form).pack(side="right")
        ttk.Button(title, text="Export CSV", command=self.export).pack(side="right", padx=8)

        filters = tk.Frame(panel, bg=WHITE)
        filters.pack(fill="x", pady=(0, 12))
        self.label(filters, "Search", color=MUTED).pack(side="left", padx=(0, 7))
        self.search_box = ttk.Entry(filters, textvariable=self.search)
        self.search_box.pack(side="left", fill="x", expand=True)
        ttk.Combobox(filters, textvariable=self.status, values=("All statuses", *STATUSES),
                     state="readonly", width=14).pack(side="left", padx=10)
        ttk.Checkbutton(filters, text="Due only", variable=self.due,
                        command=self.refresh).pack(side="left")
        ttk.Button(filters, text="Clear", command=self.clear_filters).pack(side="left", padx=(8, 0))

        table = tk.Frame(panel, bg=WHITE)
        table.pack(fill="both", expand=True)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        columns = ("company", "role", "location", "status", "applied_on", "follow_up")
        self.tree = ttk.Treeview(table, columns=columns, show="headings", selectmode="browse")
        for key, label, width, minimum in zip(columns,
            ("Company", "Position", "Location", "Status", "Applied", "Follow-up"),
            (235, 225, 175, 125, 112, 112), (165, 155, 120, 100, 100, 100)):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=minimum,
                             stretch=key in ("company", "role", "location"))
        self.tree.grid(row=0, column=0, sticky="nsew")
        y = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        x = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        self.tree.tag_configure("even", background="#F6F8FC")
        self.tree.tag_configure("due", foreground="#A04A0C")
        self.tree.bind("<<TreeviewSelect>>", lambda _: self.selection_changed())
        self.tree.bind("<Double-1>", lambda e: self.edit() if self.tree.identify_row(e.y) else None)
        self.empty = self.label(table, "No matching applications", 11, MUTED)

        actions = tk.Frame(panel, bg=WHITE)
        actions.pack(fill="x", pady=(12, 0))
        self.label(actions, textvariable=self.count, color=MUTED).pack(side="left")
        ttk.Button(actions, text="Refresh", command=self.refresh).pack(side="right")
        self.delete_button = ttk.Button(actions, text="Delete", style="Danger.TButton", command=self.delete)
        self.delete_button.pack(side="right", padx=8)
        self.edit_button = ttk.Button(actions, text="Edit / update status", command=self.edit)
        self.edit_button.pack(side="right")
        self.label(self, textvariable=self.notice, bg=BG, color=MUTED).pack(anchor="w", padx=24, pady=(0, 8))

    def selection_changed(self):
        state = "normal" if self.tree.selection() else "disabled"
        self.edit_button.configure(state=state)
        self.delete_button.configure(state=state)

    def clear_filters(self):
        self.due.set(False)
        self.status.set("All statuses")
        self.search.set("")
        self.refresh()

    def refresh(self, select_id=None):
        selected = self.tree.selection()
        target = str(select_id) if select_id is not None else (selected[0] if selected else None)
        try:
            all_rows = self.tracker.list()
            due_ids = {row["id"] for row in self.tracker.due()}
            totals = Counter(row["status"] for row in all_rows)
            for key, val in (("Total", len(all_rows)), ("Applied", totals["Applied"]),
                             ("Interview", totals["Interview"]), ("Offer", totals["Offer"]),
                             ("Follow-ups due", len(due_ids))):
                self.counters[key].configure(text=str(val))
            status = self.status.get()
            records = self.tracker.list("" if status == "All statuses" else status, self.search.get().strip())
            if self.due.get():
                records = [row for row in records if row["id"] in due_ids]
            self.tree.delete(*self.tree.get_children())
            self.rows = {str(row["id"]): row for row in records}
            for i, row in enumerate(records):
                tags = (("even",) if i % 2 == 0 else ()) + (("due",) if row["id"] in due_ids else ())
                self.tree.insert("", "end", iid=str(row["id"]),
                    values=(row["company"], row["role"], row["location"], row["status"],
                            row["applied_on"], row["follow_up"] or "—"), tags=tags)
            if records:
                self.empty.place_forget()
            else:
                self.empty.place(relx=.5, rely=.45, anchor="center")
            if target in self.rows:
                self.tree.selection_set(target)
                self.tree.see(target)
            self.count.set(f"Showing {len(records)} of {len(all_rows)} applications")
            self.selection_changed()
            if self.analytics_window is not None and self.analytics_window.winfo_exists():
                self.analytics_window.refresh()
        except (sqlite3.Error, ValueError) as error:
            self.notice.set(f"Could not load data: {error}")

    def selected(self):
        ids = self.tree.selection()
        return self.rows.get(ids[0]) if ids else None

    def edit(self):
        row = self.selected()
        if row:
            self.open_form(row)

    def open_form(self, row=None):
        ApplicationForm(self, row)

    def delete(self):
        row = self.selected()
        if row and messagebox.askyesno("Delete application", f"Delete {row['company']}?", parent=self):
            try:
                self.tracker.delete(row["id"])
                self.refresh()
                self.notice.set("Application deleted.")
            except sqlite3.Error as error:
                messagebox.showerror("Could not delete", str(error), parent=self)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv",
                            initialfile="applications.csv", filetypes=[("CSV files", "*.csv")])
        if path:
            try:
                self.tracker.export_csv(path)
                self.notice.set(f"CSV exported: {path}")
            except (OSError, sqlite3.Error) as error:
                messagebox.showerror("Export failed", str(error), parent=self)

    def open_analytics(self):
        if self.analytics_window is not None and self.analytics_window.winfo_exists():
            self.analytics_window.lift()
        else:
            self.analytics_window = AnalyticsWindow(self, self.tracker)


class ApplicationForm(tk.Toplevel):
    def __init__(self, parent, row=None):
        super().__init__(parent)
        self.parent = parent
        self.row = row
        self.title("Edit application" if row else "Add application")
        self.transient(parent)
        self.configure(bg=WHITE, padx=24, pady=16)
        self.resizable(False, False)
        self.variables = {}
        parent.label(self, self.title(), 19, bold=True).pack(anchor="w", pady=(0, 12))
        for key, label, default in (
            ("company", "Company", ""), ("role", "Position", ""),
            ("location", "Location", ""), ("applied_on", "Date applied (YYYY-MM-DD)", date.today().isoformat()),
            ("status", "Status", "Applied"), ("follow_up", "Follow-up date (YYYY-MM-DD)", "")):
            parent.label(self, label, bold=True).pack(anchor="w", pady=(4, 2))
            var = tk.StringVar(self, (row.get(key) or "") if row else default)
            self.variables[key] = var
            entry = (ttk.Combobox(self, textvariable=var, values=STATUSES, state="readonly", width=39)
                     if key == "status" else ttk.Entry(self, textvariable=var, width=42))
            entry.pack(fill="x")
            if key == "company":
                entry.focus_set()
            if key == "follow_up":
                self.follow_entry = entry
        parent.label(self, "Blank follow-up defaults to 14 days for active applications.", 9,
                     MUTED, wraplength=345, justify="left").pack(anchor="w", pady=8)
        self.error = tk.StringVar(self)
        parent.label(self, textvariable=self.error, color="#B91C1C", wraplength=345,
                     justify="left").pack(anchor="w")
        buttons = tk.Frame(self, bg=WHITE)
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Save application", style="Primary.TButton", command=self.save).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right", padx=8)
        self.variables["status"].trace_add("write", self.status_changed)
        self.status_changed()
        self.bind("<Escape>", lambda _: self.destroy())
        self.bind("<Return>", lambda _: self.save())
        self.update_idletasks()
        self.geometry(f"+{max(0, parent.winfo_x()+(parent.winfo_width()-self.winfo_reqwidth())//2)}+{max(0,parent.winfo_y()+(parent.winfo_height()-self.winfo_reqheight())//2)}")
        self.grab_set()

    def status_changed(self, *_):
        self.follow_entry.configure(state="normal" if self.variables["status"].get() in ACTIVE else "disabled")

    def save(self):
        try:
            values = {key: var.get() for key, var in self.variables.items()}
            application_id = save_application(self.parent.tracker, values, self.row["id"] if self.row else None)
        except (ValueError, sqlite3.Error) as error:
            self.error.set(str(error))
            return
        self.parent.refresh(application_id)
        self.parent.notice.set("Application updated." if self.row else "Application added.")
        self.destroy()


STATUS_COLORS = {
    "Applied": "#2563EB", "Interview": "#0F766E", "Offer": "#15803D",
    "Rejected": "#B91C1C", "Withdrawn": "#64748B"
}


def monthly_history(records, months=6, today=None):
    """Count applications by calendar month, including months with no applications."""
    today = today or date.today()
    latest = max([today] + [date.fromisoformat(row["applied_on"]) for row in records])
    counts = Counter(row["applied_on"][:7] for row in records)
    end = latest.year * 12 + latest.month - 1
    points = []
    for index in range(end - months + 1, end + 1):
        year, month_zero = divmod(index, 12)
        month = month_zero + 1
        key = f"{year:04d}-{month:02d}"
        label = date(year, month, 1).strftime("%b %y")
        points.append((label, counts[key]))
    return points


class AnalyticsWindow(tk.Toplevel):
    """A live dashboard drawn with Tkinter Canvas (no packages needed)."""
    def __init__(self, parent, tracker):
        super().__init__(parent)
        self.tracker = tracker
        self.title("Internship Tracker | Analytics")
        self.geometry(f"{min(1000, self.winfo_screenwidth()-80)}x{min(660, self.winfo_screenheight()-100)}")
        self.minsize(700, 460)
        self.configure(bg=BG)
        self.goal = tk.StringVar(self, "50")
        self.summary = tk.StringVar(self)
        self.goal_text = tk.StringVar(self)
        self.stats = {}
        self.history = []
        self.total = 0

        header = tk.Frame(self, bg=INK, padx=20, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="Application analytics", font=("Segoe UI", 20, "bold"),
                 fg=WHITE, bg=INK).pack(anchor="w")
        tk.Label(header, textvariable=self.summary, font=("Segoe UI", 10),
                 fg="#C9D5E6", bg=INK).pack(anchor="w")

        goal_panel = tk.Frame(self, bg=WHITE, padx=16, pady=12,
                              highlightbackground=BORDER, highlightthickness=1)
        goal_panel.pack(fill="x", padx=20, pady=12)
        top = tk.Frame(goal_panel, bg=WHITE)
        top.pack(fill="x")
        tk.Label(top, text="Application goal", bg=WHITE, fg=INK,
                 font=("Segoe UI", 13, "bold")).pack(side="left")
        ttk.Button(top, text="Refresh", command=self.refresh).pack(side="right")
        tk.Label(top, text="Target:", bg=WHITE, fg=MUTED).pack(side="right", padx=(8, 4))
        goal_entry = ttk.Entry(top, textvariable=self.goal, width=5)
        goal_entry.pack(side="right", padx=(8, 0))
        tk.Label(goal_panel, textvariable=self.goal_text, bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(5, 4))
        self.progress = ttk.Progressbar(goal_panel, orient="horizontal", maximum=100, style="Goal.Horizontal.TProgressbar")
        self.progress.pack(fill="x")

        charts = tk.Frame(self, bg=BG)
        charts.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        charts.columnconfigure((0, 1), weight=1, uniform="chart")
        charts.rowconfigure(0, weight=1)
        self.status_canvas = self.chart_panel(charts, 0, "Current application status")
        self.history_canvas = self.chart_panel(charts, 1, "Applications by month")
        self.status_canvas.bind("<Configure>", lambda e: self.draw_status())
        self.history_canvas.bind("<Configure>", lambda e: self.draw_history())
        self.goal.trace_add("write", lambda *_: self.update_goal())
        self.refresh()

    def chart_panel(self, parent, col, title):
        panel = tk.Frame(parent, bg=WHITE, padx=12, pady=12,
                         highlightbackground=BORDER, highlightthickness=1)
        panel.grid(row=0, column=col, sticky="nsew", padx=(0, 6) if col == 0 else (6, 0))
        tk.Label(panel, text=title, bg=WHITE, fg=INK, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        canvas = tk.Canvas(panel, bg=WHITE, highlightthickness=0, width=260, height=220)
        canvas.pack(fill="both", expand=True, pady=(8, 0))
        return canvas

    def refresh(self):
        records = self.tracker.list()
        self.stats = {status: 0 for status in STATUSES}
        for row in records:
            self.stats[row["status"]] += 1
        self.total = len(records)
        self.history = monthly_history(records)
        self.summary.set(f"{self.total} total | {self.stats['Interview']} currently interviewing | {self.stats['Offer']} offers")
        self.update_goal()
        self.draw_status()
        self.draw_history()

    def update_goal(self):
        try:
            target = int(self.goal.get())
            if target <= 0:
                raise ValueError
        except ValueError:
            self.goal_text.set("Enter a positive whole-number goal.")
            self.progress["value"] = 0
            return
        percentage = self.total / target * 100
        remaining = max(0, target - self.total)
        self.progress["value"] = min(100, percentage)
        self.goal_text.set(f"{self.total} / {target} applications  |  {percentage:.0f}% complete  |  {remaining} remaining")

    def draw_status(self):
        c = self.status_canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 150 or h < 95 or not self.stats:
            return
        left, right = 100, w - 35
        usable = max(1, right-left)
        maximum = max(1, self.total)
        band = (h - 12) / len(STATUSES)
        for i, status in enumerate(STATUSES):
            count = self.stats[status]
            y = 6 + band * i + band/2
            c.create_text(3, y, text=status, anchor="w", fill=INK, font=("Segoe UI", 10))
            c.create_rectangle(left, y-9, right, y+9, fill="#EDF1F6", outline="")
            if count:
                c.create_rectangle(left, y-9, left+usable*count/maximum, y+9,
                                   fill=STATUS_COLORS[status], outline="")
            c.create_text(w-5, y, text=str(count), anchor="e", fill=INK, font=("Segoe UI", 10, "bold"))

    def draw_history(self):
        c = self.history_canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 150 or h < 95 or not self.history:
            return
        left, right, top, bottom = 30, w-7, 17, h-35
        chart_height = max(1, bottom-top)
        max_value = max(1, *[count for _, count in self.history])
        step = (right-left) / len(self.history)
        c.create_line(left, bottom, right, bottom, fill=BORDER)
        c.create_text(left-5, bottom, text="0", anchor="e", fill=MUTED, font=("Segoe UI", 8))
        c.create_text(left-5, top, text=str(max_value), anchor="e", fill=MUTED, font=("Segoe UI", 8))
        c.create_line(left, top, right, top, fill=BORDER, dash=(3, 4))
        for i, (label, count) in enumerate(self.history):
            center = left + step * (i + .5)
            bar_top = bottom-chart_height*count/max_value
            if count:
                c.create_rectangle(center-step*.29, bar_top, center+step*.29, bottom,
                                   fill=BLUE, outline="")
            c.create_text(center, bar_top-8, text=str(count), fill=INK, font=("Segoe UI", 9, "bold"))
            # Two lines keep month labels readable on smaller displays.
            c.create_text(center, bottom+4, text=label.replace(" ", "\n"),
                          anchor="n", fill=MUTED, font=("Segoe UI", 8), justify="center")


if __name__ == "__main__":
    InternshipApp().mainloop()
