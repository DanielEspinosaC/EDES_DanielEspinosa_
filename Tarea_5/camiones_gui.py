import math
import os
import sys
import threading
import time
try:
    from camiones import camion, caja
except Exception as e:
    raise ImportError("No se puede importar 'camiones'. Asegúrate de que camiones.py está en el mismo directorio\n" + str(e))

import tkinter as tk
from tkinter import ttk, messagebox

# Intentar importar pygame para sonido (claxon)
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except Exception:
    PYGAME_AVAILABLE = False


class Animacion:
    def __init__(self, tick=0.03):
        self.tick = tick  # segundos
        self._running = False
        self._callbacks = []

    def start(self):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._running = False

    def _loop(self):
        last = time.time()
        while self._running:
            now = time.time()
            dt = now - last
            last = now
            for cb in list(self._callbacks):
                try:
                    cb(dt)
                except Exception:
                    pass
            time.sleep(self.tick)

    def on_tick(self, cb):
        self._callbacks.append(cb)


# Conversión: velocidad (km/h) -> pixels por segundo
# Ajusta SCALE para cambiar la velocidad visual
KMH_TO_PPS = 100.0  # 1 km/h -> 100 pixels/s (valor elegido para que el movimiento sea visible)


class CamionSprite:
    RADIUS = 12

    def __init__(self, camion_obj, x=100, y=100, color="blue"):
        self.truck = camion_obj
        self.x = x
        self.y = y
        self.color = color
        self.canvas_id = None

    def step(self, dt):
        speed_kmh = float(self.truck.velocidad)
        # pixels per second
        pps = speed_kmh * KMH_TO_PPS / 100.0
        dist = pps * dt
        # rumbo en grados, 0 = east, 90 = south? En el fichero original parece usar grados. Aquí 0 apunta a la derecha, y aumenta en sentido horario
        rad = math.radians(self.truck.rumbo)
        dx = math.cos(rad) * dist
        dy = math.sin(rad) * dist
        self.x += dx
        self.y += dy


class App:
    def __init__(self, root):
        self.root = root
        root.title("Simulación de camiones")
        self.vibe = Animacion(tick=0.03)
        self.canvas_w = 900
        self.canvas_h = 600

        # Lista de sprites
        self.sprites = []
        self.active_sprite = None

        # Cargar sonido de claxon si existe
        self.horn_sound = None
        if PYGAME_AVAILABLE:
            if os.path.exists("horn.wav"):
                try:
                    self.horn_sound = pygame.mixer.Sound("horn.wav")
                except Exception as e:
                    print("No se pudo cargar horn.wav:", e)
            else:
                print("Aviso: horn.wav no encontrado en el directorio actual. Claxon silenciado.")
        else:
            print("pygame no disponible: para claxon instala pygame con 'pip install pygame'")

        self._build_ui()
        self._bind_events()

        # Añadir unos camiones iniciales a partir de camiones.py si existen en el módulo
        self._load_example_camiones()

        # Registrar tick
        self.vibe.on_tick(self._tick)
        self.vibe.start()

    def _build_ui(self):
        left = ttk.Frame(self.root)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=6, pady=6)

        # Canvas
        self.canvas = tk.Canvas(self.root, width=self.canvas_w, height=self.canvas_h, bg="#f8f8f8")
        self.canvas.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)

        # Controls: lista de camiones
        ttk.Label(left, text="Camiones:").pack(anchor=tk.W)
        self.truck_list = tk.Listbox(left, width=36, height=10)
        self.truck_list.pack()
        self.truck_list.bind("<<ListboxSelect>>", self.on_select_list)

        # Info
        ttk.Label(left, text="Información del camión activo:").pack(anchor=tk.W, pady=(8,0))
        self.info_text = tk.Text(left, width=36, height=10)
        self.info_text.pack()

        # Controls para velocidad y rumbo
        frm = ttk.Frame(left)
        frm.pack(pady=6)
        ttk.Label(frm, text="Velocidad (km/h):").grid(row=0, column=0, sticky=tk.W)
        self.vel_spin = tk.Spinbox(frm, from_=0, to=500, width=8, command=self.on_change_speed)
        self.vel_spin.grid(row=0, column=1, sticky=tk.W)
        ttk.Label(frm, text="Rumbo (°):").grid(row=1, column=0, sticky=tk.W)
        self.rumbo_spin = tk.Spinbox(frm, from_=0, to=359, width=8, command=self.on_change_rumbo)
        self.rumbo_spin.grid(row=1, column=1, sticky=tk.W)

        # Botones: añadir caja, crear camión, claxon
        ttk.Button(left, text="Añadir caja al activo", command=self.add_caja_dialog).pack(fill=tk.X, pady=(6,0))
        ttk.Button(left, text="Crear nuevo camión", command=self.create_camion_dialog).pack(fill=tk.X, pady=(4,0))
        ttk.Button(left, text="Tocar claxon (botón)", command=self.honk_active).pack(fill=tk.X, pady=(4,0))

        ttk.Label(left, text="(También puedes hacer click derecho sobre el canvas para tocar el claxon del camión activo)").pack(pady=(8,0))

    def _bind_events(self):
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        # botón secundario para claxon
        self.canvas.bind("<Button-3>", lambda e: self.honk_active())
        self.canvas.bind("<Configure>", lambda e: self.redraw())

    def _load_example_camiones(self):
        # Si en el módulo camiones había objetos creados (en __main__) no estarán disponibles. En su lugar, creamos algunos por defecto.
        try:
            # Creamos 2 camiones de ejemplo
            c1 = camion("AKW234DA", "Manolo", 400, "Textil", 180, 50)
            c2 = camion("DAW129GG", "Paco", 300, "Carne", 20, 70)
            s1 = CamionSprite(c1, x=120, y=120, color="#2b83ba")
            s2 = CamionSprite(c2, x=400, y=220, color="#d7191c")
            self._add_sprite(s1)
            self._add_sprite(s2)
        except Exception as e:
            print("Error creando camiones de ejemplo:", e)

    def _add_sprite(self, sprite):
        self.sprites.append(sprite)
        self.truck_list.insert(tk.END, sprite.truck.matricula)
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        for sp in self.sprites:
            x, y = sp.x, sp.y
            r = CamionSprite.RADIUS
            # rectángulo/círculo
            sp.canvas_id = self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=sp.color, outline="black")
            # matrícula
            self.canvas.create_text(x, y - r - 8, text=sp.truck.matricula, font=(None, 9))
            # si es activo, dibujar anillo
            if sp is self.active_sprite:
                self.canvas.create_oval(x-r-4, y-r-4, x+r+4, y+r+4, outline="gold", width=2)

    def _tick(self, dt):
        # actualizar posiciones
        for sp in self.sprites:
            sp.step(dt)
            # envolver en bordes
            if sp.x < -50: sp.x = self.canvas_w + 50
            if sp.x > self.canvas_w + 50: sp.x = -50
            if sp.y < -50: sp.y = self.canvas_h + 50
            if sp.y > self.canvas_h + 50: sp.y = -50
        # redibujar en hilo principal
        self.root.after(0, self.redraw)
        # actualizar info si hay activo
        self.root.after(0, self._update_info_periodic)

    def _update_info_periodic(self):
        if self.active_sprite:
            self._show_info(self.active_sprite)

    def on_canvas_click(self, event):
        # seleccionar sprite más cercano dentro del radio
        x, y = event.x, event.y
        found = None
        for sp in self.sprites:
            dx = sp.x - x
            dy = sp.y - y
            d = math.hypot(dx, dy)
            if d <= CamionSprite.RADIUS + 6:
                found = sp
                break
        if found:
            self.set_active(found)

    def on_select_list(self, ev):
        sel = self.truck_list.curselection()
        if sel:
            idx = sel[0]
            self.set_active(self.sprites[idx])

    def set_active(self, sprite):
        self.active_sprite = sprite
        # seleccionar en la listbox
        try:
            idx = self.sprites.index(sprite)
            self.truck_list.selection_clear(0, tk.END)
            self.truck_list.selection_set(idx)
            self.truck_list.see(idx)
        except ValueError:
            pass
        # actualizar controles
        self.vel_spin.delete(0, tk.END)
        self.vel_spin.insert(0, str(sprite.truck.velocidad))
        self.rumbo_spin.delete(0, tk.END)
        self.rumbo_spin.insert(0, str(sprite.truck.rumbo))
        self._show_info(sprite)
        self.redraw()

    def _show_info(self, sprite):
        self.info_text.delete("1.0", tk.END)
        s = str(sprite.truck)
        s += f"Peso total: {sprite.truck.pesoTotal()} kg\n"
        s += f"Número de cajas: {len(sprite.truck.carga)}\n"
        self.info_text.insert(tk.END, s)

    def on_change_speed(self):
        if not self.active_sprite:
            return
        try:
            v = int(self.vel_spin.get())
        except Exception:
            return
        self.active_sprite.truck.setVelocidad(v)

    def on_change_rumbo(self):
        if not self.active_sprite:
            return
        try:
            r = int(self.rumbo_spin.get())
        except Exception:
            return
        self.active_sprite.truck.setRumbo(r)

    def add_caja_dialog(self):
        if not self.active_sprite:
            messagebox.showinfo("Info", "Selecciona primero un camión activo")
            return
        dlg = tk.Toplevel(self.root)
        dlg.title("Añadir caja")

        labels = ["Descripción", "Peso (kg)", "Código", "Largo", "Ancho", "Altura"]
        entries = {}
        for i, lab in enumerate(labels):
            ttk.Label(dlg, text=lab).grid(row=i, column=0, sticky=tk.W, padx=6, pady=4)
            e = ttk.Entry(dlg)
            e.grid(row=i, column=1, padx=6, pady=4)
            entries[lab] = e

        def on_ok():
            try:
                desc = entries["Descripción"].get()
                peso = float(entries["Peso (kg)"].get())
                codigo = entries["Código"].get()
                largo = float(entries["Largo"].get())
                ancho = float(entries["Ancho"].get())
                altura = float(entries["Altura"].get())
            except Exception:
                messagebox.showerror("Error", "Revisa los datos de la caja")
                return
            c = caja(desc, peso, codigo, largo, ancho, altura)
            self.active_sprite.truck.addCaja(c)
            dlg.destroy()
            self._show_info(self.active_sprite)

        ttk.Button(dlg, text="Añadir", command=on_ok).grid(row=len(labels), column=0, columnspan=2, pady=8)

    def create_camion_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Crear nuevo camión")

        labels = [("Matrícula", ""), ("Conductor", ""), ("Capacidad (kg)", ""), ("Descripción carga", ""), ("Rumbo (°)", "0"), ("Velocidad (km/h)", "0")]
        entries = {}
        for i, (lab, defval) in enumerate(labels):
            ttk.Label(dlg, text=lab).grid(row=i, column=0, sticky=tk.W, padx=6, pady=4)
            e = ttk.Entry(dlg)
            e.insert(0, defval)
            e.grid(row=i, column=1, padx=6, pady=4)
            entries[lab] = e

        def on_ok():
            try:
                mat = entries["Matrícula"].get()
                cond = entries["Conductor"].get()
                cap = float(entries["Capacidad (kg)"].get())
                desc = entries["Descripción carga"].get()
                rum = int(entries["Rumbo (°)"].get())
                vel = int(entries["Velocidad (km/h)"].get())
            except Exception:
                messagebox.showerror("Error", "Revisa los datos del camión")
                return
            c = camion(mat, cond, cap, desc, rum, vel)
            sp = CamionSprite(c, x=100 + len(self.sprites)*30, y=80 + len(self.sprites)*20)
            self._add_sprite(sp)
            dlg.destroy()

        ttk.Button(dlg, text="Crear", command=on_ok).grid(row=len(labels), column=0, columnspan=2, pady=8)

    def honk_active(self):
        if not self.active_sprite:
            messagebox.showinfo("Info", "Selecciona un camión activo para tocar el claxon")
            return
        # Llamada al método claxon (devuelve string en la implementación original)
        try:
            res = self.active_sprite.truck.claxon()
        except Exception:
            res = None
        # reproducir sonido si está disponible
        if self.horn_sound:
            try:
                self.horn_sound.play()
            except Exception as e:
                print("Error al reproducir claxon:", e)
        else:
            # mostrar mensaje visual
            messagebox.showinfo("Claxon", res if res else "Piii!")


if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.vibe.stop(), root.destroy()))
    root.mainloop()
