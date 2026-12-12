"""Small Tk editor. Works offline; USB upload requires our installed firmware."""
import colorsys
from pathlib import Path
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from .model import EFFECTS, defaults, load, save, validate

LABELS = ("Statisch", "Atmen", "Regenbogen-Zyklus", "Regenbogen horizontal",
          "Regenbogen vertikal", "Regenbogen-Pfeile", "Tastenreaktion", "Heatmap")


class Editor:
    def __init__(self, root, filename):
        self.root, self.filename = root, Path(filename)
        self.config = load(self.filename) if self.filename.exists() else defaults()
        self.current, self.hsv, self.devices = 0, [0, 0, 255], []
        root.title("HE Lighting Profiles · Experimenteller Editor")
        root.geometry("800x510")
        shell = ttk.Frame(root, padding=16)
        shell.pack(fill="both", expand=True)
        ttk.Label(shell, text="Farbprofile", font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w")
        self.listbox = tk.Listbox(shell, height=10, exportselection=False)
        self.listbox.grid(row=1, column=0, rowspan=7, sticky="nsew", padx=(0, 18))
        self.listbox.bind("<<ListboxSelect>>", self.select)
        self.name, self.effect = tk.StringVar(), tk.StringVar()
        self.enabled = tk.BooleanVar()
        self.brightness, self.speed = tk.DoubleVar(), tk.DoubleVar()
        ttk.Label(shell, text="Name (max. 15 UTF-8-Bytes)").grid(row=1, column=1, sticky="w")
        ttk.Entry(shell, textvariable=self.name).grid(row=1, column=2, sticky="ew")
        ttk.Label(shell, text="Effekt").grid(row=2, column=1, sticky="w")
        ttk.Combobox(shell, values=LABELS, textvariable=self.effect, state="readonly").grid(row=2, column=2, sticky="ew")
        ttk.Button(shell, text="Farbe wählen", command=self.color).grid(row=3, column=1, sticky="w")
        self.swatch = tk.Label(shell, width=20, text="Vorschau der Grundfarbe")
        self.swatch.grid(row=3, column=2, sticky="ew")
        for row, label, var in [(4, "Helligkeit", self.brightness), (5, "Geschwindigkeit", self.speed)]:
            ttk.Label(shell, text=label).grid(row=row, column=1, sticky="w")
            ttk.Scale(shell, from_=0, to=100, variable=var).grid(row=row, column=2, sticky="ew")
        ttk.Checkbutton(shell, text="Beleuchtung aktiv", variable=self.enabled).grid(row=6, column=2, sticky="w")
        ttk.Button(shell, text="Profil übernehmen", command=self.apply).grid(row=7, column=2, sticky="ew")
        controls = ttk.Frame(shell)
        controls.grid(row=8, column=0, sticky="ew", pady=8)
        ttk.Button(controls, text="Neu", command=self.add).pack(side="left")
        ttk.Button(controls, text="Entfernen", command=self.delete).pack(side="left")
        self.bindings = [tk.StringVar() for _ in range(3)]
        self.binding_boxes = []
        for i, var in enumerate(self.bindings):
            ttk.Label(shell, text=f"HE-Profil {i+1}").grid(row=9+i, column=1, sticky="w", pady=3)
            box = ttk.Combobox(shell, textvariable=var, state="readonly")
            box.grid(row=9+i, column=2, sticky="ew")
            self.binding_boxes.append(box)
            var.set(self.config["bindings"][str(i+1)])
        files = ttk.Frame(shell)
        files.grid(row=12, column=0, columnspan=3, sticky="ew", pady=12)
        ttk.Button(files, text="JSON öffnen", command=self.open).pack(side="left")
        ttk.Button(files, text="JSON speichern", command=self.save).pack(side="left", padx=5)
        ttk.Button(files, text="USB-Geräte suchen", command=self.scan).pack(side="left", padx=5)
        self.device_choice = ttk.Combobox(files, state="readonly", width=20)
        self.device_choice.pack(side="left")
        ttk.Button(files, text="Auf Tastatur speichern", command=self.upload).pack(side="left", padx=5)
        self.status = tk.StringVar(value="Offline-Editor bereit. Kein Flashen; USB benötigt bereits installierte Projekt-Firmware.")
        ttk.Label(shell, textvariable=self.status, wraplength=740).grid(row=13, column=0, columnspan=3, sticky="w")
        shell.columnconfigure(0, weight=1)
        shell.columnconfigure(2, weight=2)
        self.refresh()
        self.show(0)

    def refresh(self):
        names = [p["name"] for p in self.config["profiles"]]
        self.listbox.delete(0, tk.END)
        for name in names:
            self.listbox.insert(tk.END, name)
        for box in self.binding_boxes:
            box["values"] = names
        self.listbox.selection_set(self.current)

    def show(self, index):
        self.current = index
        p = self.config["profiles"][index]
        self.name.set(p["name"])
        self.effect.set(LABELS[EFFECTS.index(p["effect"])])
        self.hsv = p["hsv"][:]
        self.enabled.set(p["enabled"])
        self.brightness.set(p["brightness"] * 100 / 255)
        self.speed.set(p["speed"] * 100 / 255)
        self.show_color()

    def select(self, event=None):
        selection = self.listbox.curselection()
        if selection and selection[0] != self.current:
            # Editing is explicit: apply a profile before selecting another one.
            self.show(selection[0])

    def show_color(self):
        rgb = colorsys.hsv_to_rgb(*(v / 255 for v in self.hsv))
        hex_color = "#" + "".join(f"{round(v*255):02x}" for v in rgb)
        self.swatch.configure(bg=hex_color)

    def color(self):
        result = colorchooser.askcolor(parent=self.root)
        if result[0]:
            self.hsv = [round(v*255) for v in colorsys.rgb_to_hsv(*(c/255 for c in result[0]))]
            self.show_color()

    def apply(self):
        try:
            old = self.config["profiles"][self.current]["name"]
            profile = dict(name=self.name.get(), effect=EFFECTS[LABELS.index(self.effect.get())],
                           hsv=self.hsv[:], brightness=round(self.brightness.get()*255/100),
                           speed=round(self.speed.get()*255/100), enabled=self.enabled.get())
            import copy
            candidate = copy.deepcopy(self.config)
            candidate["profiles"][self.current] = profile
            candidate["bindings"] = {str(i+1): (profile["name"] if var.get() == old else var.get())
                                     for i, var in enumerate(self.bindings)}
            validate(candidate)
            self.config = candidate
            for i, var in enumerate(self.bindings):
                var.set(candidate["bindings"][str(i+1)])
            self.refresh()
            self.status.set("Profil übernommen. Zum dauerhaften Speichern JSON oder Tastatur wählen.")
            return True
        except (ValueError, KeyError) as error:
            messagebox.showerror("Ungültiges Profil", str(error), parent=self.root)
            return False

    def add(self):
        if len(self.config["profiles"]) >= 8:
            messagebox.showinfo("Profilspeicher", "Maximal acht Profile.", parent=self.root)
            return
        names = {p["name"] for p in self.config["profiles"]}
        number = 1
        while f"Profil {number}" in names:
            number += 1
        p = defaults()["profiles"][0]
        p["name"] = f"Profil {number}"
        self.config["profiles"].append(p)
        self.current = len(self.config["profiles"])-1
        self.refresh()
        self.show(self.current)

    def delete(self):
        if len(self.config["profiles"]) == 1:
            return
        old = self.config["profiles"].pop(self.current)["name"]
        replacement = self.config["profiles"][0]["name"]
        for i, var in enumerate(self.bindings):
            if var.get() == old:
                var.set(replacement)
            self.config["bindings"][str(i+1)] = var.get()
        self.current = 0
        self.refresh()
        self.show(0)

    def save(self):
        if not self.apply():
            return
        filename = filedialog.asksaveasfilename(parent=self.root, initialfile=self.filename.name,
                                               defaultextension=".json", filetypes=[("JSON", "*.json")])
        if filename:
            try:
                save(filename, self.config)
                self.filename = Path(filename)
                self.status.set(f"Gespeichert: {self.filename.name}")
            except OSError as error:
                messagebox.showerror("Speichern", str(error), parent=self.root)

    def open(self):
        filename = filedialog.askopenfilename(parent=self.root, filetypes=[("JSON", "*.json")])
        if filename:
            try:
                config = load(filename)
                self.config, self.filename, self.current = config, Path(filename), 0
                for i, var in enumerate(self.bindings):
                    var.set(config["bindings"][str(i+1)])
                self.refresh()
                self.show(0)
            except (ValueError, OSError) as error:
                messagebox.showerror("Öffnen", str(error), parent=self.root)

    def scan(self):
        try:
            from .device import Device
            self.devices = Device.enumerate()
            self.device_choice["values"] = [f"{d.get('product_string') or 'Keychron'} ({d['product_id']:04X})" for d in self.devices]
            if self.devices:
                self.device_choice.current(0)
            self.status.set(f"{len(self.devices)} USB-Schnittstelle(n) gefunden; Firmware noch nicht geprüft.")
        except (ImportError, OSError) as error:
            messagebox.showerror("USB", f"{error}\nFür USB: pip install -e .[device]", parent=self.root)

    def upload(self):
        if not self.apply():
            return
        device = None
        try:
            from .device import Device
            index = self.device_choice.current()
            if index < 0 or index >= len(self.devices):
                raise ValueError("Zuerst ein USB-Gerät auswählen")
            device = Device(self.devices[index]["path"])
            device.upload(self.config)
            self.status.set("Farbprofile und HE-Zuordnungen auf der Tastatur gespeichert.")
        except (ValueError, RuntimeError, OSError, ImportError) as error:
            messagebox.showerror("Übertragen", str(error), parent=self.root)
        finally:
            if device:
                device.close()


def launch(filename):
    root = tk.Tk()
    Editor(root, filename)
    root.mainloop()
