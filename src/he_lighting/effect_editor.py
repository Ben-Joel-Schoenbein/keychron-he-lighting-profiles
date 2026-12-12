"""Visual, offline editor for the data-driven onboard RGB timeline player."""
from __future__ import annotations

import copy
import time
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk

from .animation import sample
from .keyboard import GROUPS, KEYS
from .model import MAX_FRAMES, MAX_ZONES, validate


def hex_colour(rgb):
    return "#" + "".join(f"{v:02x}" for v in rgb)


class KeyboardCanvas(tk.Canvas):
    def __init__(self, master, on_select=None, **kwargs):
        super().__init__(master, width=950, height=266, background="#111827", highlightthickness=0, **kwargs)
        self.on_select, self.selected, self.pixels, self.shapes = on_select, set(), [(20, 28, 44)]*105, {}
        self.bind("<Configure>", lambda event: self.draw())
        self.bind("<Button-1>", self.click)
        self.draw()

    def draw(self):
        self.delete("all")
        self.shapes.clear()
        canvas_width = self.winfo_width() if self.winfo_width() > 1 else 950
        scale = max(16, min(canvas_width/22.7, 36))
        margin = max(5, (canvas_width-22.5*scale)/2)
        for key in KEYS:
            index = key["id"]
            x, y = margin+key["x"]*scale, 5+key["y"]*scale
            w, h = key.get("w", 1)*scale-3, key.get("h", 1)*scale-3
            # ISO Enter has a notch: avoid overlapping the +/# keys.
            if key["matrix"] == [2, 13]:
                outline = [x, y, x+w, y, x+w, y+h, x-.25*scale, y+h,
                           x-.25*scale, y+scale, x, y+scale]
                shape = self.create_polygon(outline, fill=hex_colour(self.pixels[index]),
                    outline="#fbbf24" if index in self.selected else "#475569", width=2)
            else:
                shape = self.create_rectangle(x, y, x+w, y+h, fill=hex_colour(self.pixels[index]),
                    outline="#fbbf24" if index in self.selected else "#475569", width=2)
            rgb = self.pixels[index]
            foreground = "#111827" if sum(rgb) > 400 else "#f8fafc"
            label = self.create_text(x+w/2, y+h/2, text=key["label"], fill=foreground,
                                     font=("Arial", 8 if len(key["label"]) > 4 else 9))
            self.shapes[index] = (shape, label)
        self.configure(height=round(6.5*scale))

    def paint(self, pixels):
        self.pixels = pixels
        for index, (shape, label) in self.shapes.items():
            rgb = pixels[index]
            self.itemconfigure(shape, fill=hex_colour(rgb),
                               outline="#fbbf24" if index in self.selected else "#475569")
            self.itemconfigure(label, fill="#111827" if sum(rgb) > 400 else "#f8fafc")

    def click(self, event):
        if self.on_select:
            overlapping = set(self.find_overlapping(event.x, event.y, event.x, event.y))
            for index, items in self.shapes.items():
                if overlapping.intersection(items):
                    self.on_select(index)
                    return


class EffectEditor:
    def __init__(self, parent, config, index, on_save):
        self.config, self.index, self.on_save = copy.deepcopy(config), index, on_save
        self.animation = self.config["animations"][index]
        self.zone_index = self.frame_index = 0
        self.loading, self.playing, self.elapsed, self.after_id = False, False, 0, None
        self.window = tk.Toplevel(parent)
        self.window.title("Eigener Effekt · Tasten und Zeitleiste")
        self.window.geometry("1060x820")
        self.window.minsize(1000, 780)
        self.window.transient(parent)
        self.window.grab_set()
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        shell = ttk.Frame(self.window, padding=12)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x")
        self.name = tk.StringVar(value=self.animation["name"])
        self.duration = tk.StringVar(value=str(self.animation["duration_ms"]))
        self.loop = tk.BooleanVar(value=self.animation["loop"])
        ttk.Label(header, text="Effektname").pack(side="left")
        ttk.Entry(header, textvariable=self.name, width=20).pack(side="left", padx=6)
        ttk.Label(header, text="Dauer (ms)").pack(side="left", padx=(14, 0))
        ttk.Spinbox(header, from_=100, to=60000, increment=10, textvariable=self.duration, width=8).pack(side="left", padx=6)
        ttk.Checkbutton(header, text="Wiederholen", variable=self.loop).pack(side="left", padx=6)
        ttk.Button(header, text="Dauer übernehmen", command=self.set_duration).pack(side="left", padx=8)
        ttk.Label(shell, text="Tasten anklicken: Auswahl für den aktiven Bereich. Gelber Rand = ausgewählt.").pack(anchor="w", pady=(10, 4))
        self.keyboard = KeyboardCanvas(shell, self.toggle_key)
        self.keyboard.pack(fill="x")
        groups = ttk.Frame(shell)
        groups.pack(fill="x", pady=5)
        for label in GROUPS:
            ttk.Button(groups, text=label, command=lambda label=label: self.choose_group(label)).pack(side="left", padx=2)
        ttk.Button(groups, text="Auswahl leeren", command=lambda: self.set_keys([])).pack(side="left", padx=2)
        ttk.Button(groups, text="Auswahl umkehren", command=self.invert_keys).pack(side="left", padx=2)
        body = ttk.Frame(shell)
        body.pack(fill="both", expand=True, pady=8)
        zone_panel = ttk.LabelFrame(body, text="Bereiche (spätere überdecken frühere)", padding=8)
        zone_panel.pack(side="left", fill="y", padx=(0, 12))
        self.zones = tk.Listbox(zone_panel, width=25, height=7, exportselection=False)
        self.zones.pack(fill="x")
        self.zones.bind("<<ListboxSelect>>", self.select_zone)
        zone_buttons = ttk.Frame(zone_panel)
        zone_buttons.pack(fill="x", pady=5)
        ttk.Button(zone_buttons, text="+ Bereich", command=self.add_zone).pack(side="left")
        ttk.Button(zone_buttons, text="Entfernen", command=self.delete_zone).pack(side="left", padx=4)
        reorder = ttk.Frame(zone_panel)
        reorder.pack(fill="x")
        ttk.Button(reorder, text="Hoch", command=lambda: self.move_zone(-1)).pack(side="left")
        ttk.Button(reorder, text="Runter", command=lambda: self.move_zone(1)).pack(side="left", padx=4)
        self.key_count = tk.StringVar()
        ttk.Label(zone_panel, textvariable=self.key_count, wraplength=200).pack(anchor="w", pady=12)
        frames_panel = ttk.LabelFrame(body, text="Zeitpunkte des ausgewählten Bereichs", padding=8)
        frames_panel.pack(side="left", fill="both", expand=True)
        self.frames = ttk.Treeview(frames_panel, columns=("time", "colour", "transition"), show="headings", height=4, selectmode="browse")
        for column, title in (("time", "Zeit (ms)"), ("colour", "Farbe"), ("transition", "Übergang zum nächsten")):
            self.frames.heading(column, text=title)
            self.frames.column(column, width=130)
        self.frames.pack(fill="x")
        self.frames.bind("<<TreeviewSelect>>", self.select_frame)
        frame_controls = ttk.Frame(frames_panel)
        frame_controls.pack(fill="x", pady=6)
        self.at = tk.StringVar()
        self.colour = tk.StringVar()
        self.transition = tk.StringVar()
        ttk.Label(frame_controls, text="ms").pack(side="left")
        ttk.Spinbox(frame_controls, from_=0, to=60000, increment=10, width=7, textvariable=self.at).pack(side="left", padx=4)
        ttk.Entry(frame_controls, textvariable=self.colour, width=9).pack(side="left", padx=4)
        ttk.Button(frame_controls, text="Farbe…", command=self.pick_colour).pack(side="left", padx=4)
        ttk.Combobox(frame_controls, textvariable=self.transition, values=("Weich", "Halten"), state="readonly", width=8).pack(side="left", padx=4)
        actions = ttk.Frame(frames_panel)
        actions.pack(fill="x")
        ttk.Button(actions, text="Zeitpunkt übernehmen", command=self.apply_frame).pack(side="left")
        ttk.Button(actions, text="+ Zeitpunkt", command=self.add_frame).pack(side="left", padx=5)
        ttk.Button(actions, text="Entfernen", command=self.delete_frame).pack(side="left")
        preview = ttk.LabelFrame(shell, text="Vorschau der gespeicherten Zeitpunkte", padding=8)
        preview.pack(fill="x", pady=5)
        self.timeline = tk.DoubleVar()
        self.scale = ttk.Scale(preview, from_=0, to=self.animation["duration_ms"], variable=self.timeline, command=self.scrub)
        self.scale.pack(fill="x")
        playback = ttk.Frame(preview)
        playback.pack(fill="x", pady=3)
        self.play_button = ttk.Button(playback, text="▶ Abspielen", command=self.play)
        self.play_button.pack(side="left")
        ttk.Button(playback, text="Zurück auf 0", command=self.reset).pack(side="left", padx=5)
        self.time_label = tk.StringVar()
        ttk.Label(playback, textvariable=self.time_label).pack(side="left", padx=10)
        footer = ttk.Frame(shell)
        footer.pack(fill="x", pady=(8, 0))
        ttk.Label(footer, text="Nicht ausgewählte Tasten bleiben schwarz. Zum Behalten „Effekt übernehmen“ wählen.").pack(side="left")
        ttk.Button(footer, text="Effekt übernehmen", command=self.commit).pack(side="right")
        ttk.Button(footer, text="Abbrechen", command=self.close).pack(side="right", padx=6)
        self.refresh_zones()
        self.show_zone()
        self.redraw()

    @property
    def zone(self):
        return self.animation["zones"][self.zone_index]

    def error(self, error):
        messagebox.showerror("Effekt prüfen", str(error), parent=self.window)

    def refresh_zones(self):
        self.loading = True
        self.zones.delete(0, tk.END)
        for i, zone in enumerate(self.animation["zones"]):
            self.zones.insert(tk.END, f"Bereich {i+1} · {len(zone['keys'])} Tasten")
        self.zones.selection_set(self.zone_index)
        self.loading = False

    def show_zone(self):
        self.loading = True
        for item in self.frames.get_children():
            self.frames.delete(item)
        for i, frame in enumerate(self.zone["keyframes"]):
            self.frames.insert("", "end", iid=str(i), values=(frame["time_ms"], hex_colour(frame["rgb"]),
                "Weich" if frame["transition"] == "linear" else "Halten"))
        self.frame_index = min(self.frame_index, len(self.zone["keyframes"])-1)
        self.frames.selection_set(str(self.frame_index))
        self.loading = False
        self.show_frame()
        self.keyboard.selected = set(self.zone["keys"])
        self.key_count.set(f"{len(self.zone['keys'])} von 105 Tasten ausgewählt")
        self.redraw()

    def show_frame(self):
        frame = self.zone["keyframes"][self.frame_index]
        self.at.set(str(frame["time_ms"]))
        self.colour.set(hex_colour(frame["rgb"]))
        self.transition.set("Weich" if frame["transition"] == "linear" else "Halten")

    def select_zone(self, event=None):
        selected = self.zones.curselection()
        if not self.loading and selected and selected[0] != self.zone_index:
            target = selected[0]
            if not self.apply_frame(refresh=False):
                self.zones.selection_clear(0, tk.END)
                self.zones.selection_set(self.zone_index)
                return
            self.zone_index, self.frame_index = target, 0
            self.show_zone()

    def select_frame(self, event=None):
        selected = self.frames.selection()
        if not self.loading and selected and int(selected[0]) != self.frame_index:
            target = self.zone["keyframes"][int(selected[0])]
            if not self.apply_frame(refresh=False):
                self.frames.selection_set(str(self.frame_index))
                return
            self.frame_index = next(i for i, frame in enumerate(self.zone["keyframes"]) if frame is target)
            self.show_zone()

    def set_keys(self, keys):
        if not self.apply_frame(refresh=False):
            return
        self.zone["keys"] = sorted(set(keys))
        self.refresh_zones()
        self.show_zone()

    def toggle_key(self, key):
        keys = set(self.zone["keys"])
        keys.symmetric_difference_update({key})
        self.set_keys(keys)

    def choose_group(self, label):
        self.set_keys(GROUPS[label])

    def invert_keys(self):
        self.set_keys(set(range(105))-set(self.zone["keys"]))

    def add_zone(self):
        if not self.apply_frame(refresh=False):
            return
        if len(self.animation["zones"]) >= MAX_ZONES:
            return self.error("Maximal vier Bereiche pro Effekt.")
        self.animation["zones"].append(dict(keys=[], keyframes=[dict(time_ms=0, rgb=[255, 0, 0], transition="linear")]))
        self.zone_index, self.frame_index = len(self.animation["zones"])-1, 0
        self.refresh_zones()
        self.show_zone()

    def delete_zone(self):
        if len(self.animation["zones"]) <= 1:
            return
        self.animation["zones"].pop(self.zone_index)
        self.zone_index = self.frame_index = 0
        self.refresh_zones()
        self.show_zone()

    def move_zone(self, direction):
        if not self.apply_frame(refresh=False):
            return
        other = self.zone_index+direction
        if 0 <= other < len(self.animation["zones"]):
            zones = self.animation["zones"]
            zones[other], zones[self.zone_index] = zones[self.zone_index], zones[other]
            self.zone_index = other
            self.refresh_zones()
            self.show_zone()

    def set_duration(self):
        try:
            duration = int(self.duration.get())
            if not 100 <= duration <= 60000 or duration % 10:
                raise ValueError("Dauer: 100–60000 ms in 10-ms-Schritten.")
            if any(f["time_ms"] > duration for z in self.animation["zones"] for f in z["keyframes"]):
                raise ValueError("Vor dem Kürzen spätere Zeitpunkte verschieben oder entfernen.")
            self.animation["duration_ms"] = duration
            self.scale.configure(to=duration)
            self.elapsed = min(self.elapsed, duration)
            self.redraw()
            return True
        except ValueError as error:
            self.error(error)
            return False

    def pick_colour(self):
        try:
            self.window.winfo_rgb(self.colour.get())
            initial = self.colour.get()
        except tk.TclError:
            initial = "#ffffff"
        result = colorchooser.askcolor(color=initial, parent=self.window)
        if result[1]:
            self.colour.set(result[1])

    def apply_frame(self, refresh=True):
        try:
            at = int(self.at.get())
            if not 0 <= at <= self.animation["duration_ms"] or at % 10:
                raise ValueError("Zeit muss innerhalb der Dauer liegen, in 10-ms-Schritten.")
            text = self.colour.get()
            if len(text) != 7 or not text.startswith("#"):
                raise ValueError("Farbe als #RRGGBB eingeben.")
            rgb = [int(text[i:i+2], 16) for i in (1, 3, 5)]
            frames = self.zone["keyframes"]
            if (self.frame_index == 0 and at != 0) or any(i != self.frame_index and f["time_ms"] == at for i, f in enumerate(frames)):
                raise ValueError("Der erste Zeitpunkt bleibt bei 0; Zeiten müssen eindeutig sein.")
            frames[self.frame_index].update(time_ms=at, rgb=rgb,
                transition="linear" if self.transition.get() == "Weich" else "hold")
            frames.sort(key=lambda f: f["time_ms"])
            self.frame_index = next(i for i, f in enumerate(frames) if f["time_ms"] == at)
            if refresh:
                self.elapsed = at
                self.show_zone()
                self.redraw()
            return True
        except ValueError as error:
            self.error(error)
            return False

    def add_frame(self):
        if not self.apply_frame(refresh=False):
            return
        frames = self.zone["keyframes"]
        if len(frames) >= MAX_FRAMES:
            return self.error("Maximal sechs Zeitpunkte pro Bereich.")
        occupied = {f["time_ms"] for f in frames}
        at = next((v for v in range(10, self.animation["duration_ms"]+1, 10) if v not in occupied), None)
        if at is None:
            return
        # Place new frames into the largest open interval, including the end.
        points = sorted(occupied | {self.animation["duration_ms"]})
        gaps = [(b-a, a, b) for a, b in zip(points, points[1:]) if b-a >= 20]
        if self.animation["duration_ms"] not in occupied:
            at = self.animation["duration_ms"]
        elif gaps:
            _, a, b = max(gaps)
            at = ((a+b)//20)*10
        frames.append(dict(time_ms=at, rgb=[255, 255, 255], transition="linear"))
        frames.sort(key=lambda f: f["time_ms"])
        self.frame_index = next(i for i, f in enumerate(frames) if f["time_ms"] == at)
        self.show_zone()

    def delete_frame(self):
        if self.frame_index == 0:
            return self.error("Der Zeitpunkt bei 0 ist erforderlich. Seine Farbe kann geändert werden.")
        self.zone["keyframes"].pop(self.frame_index)
        self.frame_index -= 1
        self.show_zone()

    def redraw(self):
        self.animation["loop"] = self.loop.get()
        # Show the final endpoint when scrubbing, even for looping effects.
        preview = dict(self.animation, loop=False)
        self.keyboard.paint(sample(preview, self.elapsed))
        self.timeline.set(self.elapsed)
        self.time_label.set(f"{int(self.elapsed)} / {self.animation['duration_ms']} ms")

    def scrub(self, value):
        if not self.playing:
            self.elapsed = round(float(value)/10)*10
            self.redraw()

    def play(self):
        if self.playing:
            self.stop()
            return
        if not self.set_duration() or not self.apply_frame(refresh=False):
            return
        if self.elapsed >= self.animation["duration_ms"]:
            self.elapsed = 0
        self.playing = True
        self.started = time.monotonic()-self.elapsed/1000
        self.play_button.configure(text="Ⅱ Pause")
        self.tick()

    def tick(self):
        if not self.playing:
            return
        elapsed = (time.monotonic()-self.started)*1000
        duration = self.animation["duration_ms"]
        if elapsed >= duration and not self.loop.get():
            self.elapsed = duration
            self.stop()
        else:
            self.elapsed = elapsed % duration
            self.after_id = self.window.after(33, self.tick)
        self.redraw()

    def stop(self):
        self.playing = False
        self.play_button.configure(text="▶ Abspielen")
        if self.after_id:
            self.window.after_cancel(self.after_id)
            self.after_id = None

    def reset(self):
        self.stop()
        self.elapsed = 0
        self.redraw()

    def commit(self):
        # Commit text edits too, so pressing the final button cannot lose a frame edit.
        if not self.set_duration() or not self.apply_frame():
            return
        try:
            candidate = copy.deepcopy(self.config)
            old = self.animation["name"]
            candidate["animations"][self.index]["name"] = self.name.get()
            candidate["animations"][self.index]["loop"] = self.loop.get()
            for profile in candidate["profiles"]:
                if profile.get("animation") == old:
                    profile["animation"] = self.name.get()
            validate(candidate)
            self.on_save(candidate)
            self.close()
        except ValueError as error:
            self.error(error)

    def close(self):
        self.stop()
        self.window.destroy()
