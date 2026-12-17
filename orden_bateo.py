"""
Interfaz gráfica del proyecto: optimización del orden de bateo.

Al ejecutar este archivo se abre una ventana donde puedes:
  - Comparar la escalada, el recocido simulado y la búsqueda informada con el mismo presupuesto.
  - Ver la búsqueda paso a paso (animación de la gráfica).
  - Repetir las pruebas para ver qué algoritmo llega más seguido al óptimo.

Requiere: Python 3 con tkinter (incluido en la instalación de Python en Windows).
La lógica de la IA está en modelo.py (debe estar en la misma carpeta).
"""
import tkinter as tk
from tkinter import ttk

import modelo as m


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Lineup de bateo: búsqueda local vs búsqueda informada")
        self.geometry("980x720")
        self.minsize(820, 640)

        self.optimo, self.orden_optimo = None, None
        self.res_a = None
        self.res_b = None
        self.res_c = None
        self.presupuesto = 3000
        self._animacion_id = None

        self._construir()
        self.lbl_optimo.config(text="Calculando el óptimo exacto (tarda unos 12 segundos)...")
        self.update_idletasks()
        self.optimo, self.orden_optimo = m.optimo_exacto()
        self._mostrar_optimo()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _construir(self):
        # Controles superiores
        barra = ttk.Frame(self, padding=10)
        barra.pack(fill="x")

        ttk.Label(barra, text="Presupuesto (evaluaciones):").pack(side="left")
        self.ent_presupuesto = ttk.Entry(barra, width=8)
        self.ent_presupuesto.insert(0, "3000")
        self.ent_presupuesto.pack(side="left", padx=(4, 12))

        ttk.Label(barra, text="Temperatura inicial (recocido):").pack(side="left")
        self.ent_t0 = ttk.Entry(barra, width=6)
        self.ent_t0.insert(0, "0.5")
        self.ent_t0.pack(side="left", padx=(4, 12))

        ttk.Label(barra, text="Semilla:").pack(side="left")
        self.ent_semilla = ttk.Entry(barra, width=6)
        self.ent_semilla.insert(0, "42")
        self.ent_semilla.pack(side="left", padx=(4, 12))

        ttk.Button(barra, text="Comparar", command=self._comparar).pack(side="left", padx=4)
        ttk.Button(barra, text="Animar búsqueda", command=self._animar).pack(side="left", padx=4)
        ttk.Button(barra, text="Pruebas repetidas (30)", command=self._repetidas).pack(side="left", padx=4)

        # Óptimo de referencia
        self.lbl_optimo = ttk.Label(self, padding=(10, 0), font=("Segoe UI", 10, "bold"))
        self.lbl_optimo.pack(fill="x")

        # Dos paneles, uno por algoritmo
        paneles = ttk.Frame(self, padding=10)
        paneles.pack(fill="x")
        self.panel_a = self._panel(paneles, "Escalada (local)", "#c2410c")
        self.panel_b = self._panel(paneles, "Recocido simulado (local)", "#0f766e")
        self.panel_c = self._panel(paneles, "Mejor primero (informada)", "#1d4ed8")
        self.panel_a["frame"].pack(side="left", fill="both", expand=True, padx=(0, 4))
        self.panel_b["frame"].pack(side="left", fill="both", expand=True, padx=4)
        self.panel_c["frame"].pack(side="left", fill="both", expand=True, padx=(4, 0))

        # Gráfica de convergencia
        marco = ttk.LabelFrame(self, text="Mejor puntuación encontrada por evaluación", padding=6)
        marco.pack(fill="both", expand=True, padx=10, pady=(4, 0))
        self.canvas = tk.Canvas(marco, height=240, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._dibujar_grafica(self.presupuesto))

        leyenda = ttk.Label(marco, text="Naranja: escalada     Verde: recocido simulado     Azul: búsqueda informada     Punteada: óptimo")
        leyenda.pack(anchor="w", pady=(4, 0))

        # Barra de estado y explicación
        self.lbl_estado = ttk.Label(self, padding=10, wraplength=940, justify="left")
        self.lbl_estado.pack(fill="x")
        ttk.Label(
            self, padding=(10, 0, 10, 10), wraplength=940, justify="left",
            text=("Cómo funciona: cada algoritmo prueba lineups de 9 bateadores elegidos entre 20. "
                  "Cambia un bateador por uno de la banca o intercambia dos posiciones, y decide si conservar el cambio. La escalada solo acepta mejoras. La búsqueda informada construye el lineup posición por posición, guiada por una estimación de lo que falta. El recocido también "
                  "acepta cambios malos al principio, para no quedarse atascado. Con el mismo número de "
                  "pruebas (presupuesto), gana quien encuentre el orden más alto."),
        ).pack(fill="x")

    def _panel(self, padre, titulo, color):
        frame = ttk.LabelFrame(padre, text=titulo, padding=10)
        mejor = ttk.Label(frame, text="Mejor puntuación: —")
        mejor.pack(anchor="w")
        porcentaje = ttk.Label(frame, text="Del óptimo: —")
        porcentaje.pack(anchor="w")
        hasta = ttk.Label(frame, text="Evaluaciones hasta el óptimo: —")
        hasta.pack(anchor="w")
        tiempo = ttk.Label(frame, text="Tiempo: —")
        tiempo.pack(anchor="w")
        ttk.Label(frame, text="Lineup final (9 de 20 bateadores):").pack(anchor="w", pady=(6, 2))
        lista = tk.Listbox(frame, height=9, activestyle="none", highlightthickness=0)
        lista.pack(fill="both", expand=True)
        return {"frame": frame, "mejor": mejor, "pct": porcentaje,
                "hasta": hasta, "tiempo": tiempo, "lista": lista, "color": color}

    # ------------------------------------------------------------------
    # Lectura de datos de la interfaz
    # ------------------------------------------------------------------
    def _leer_parametros(self):
        try:
            presupuesto = max(300, int(self.ent_presupuesto.get()))
        except ValueError:
            presupuesto = 3000
        try:
            t0 = float(self.ent_t0.get())
            if t0 <= 0:
                raise ValueError
        except ValueError:
            t0 = 0.5
        try:
            semilla = int(self.ent_semilla.get())
        except ValueError:
            semilla = 42
        return presupuesto, t0, semilla

    # ------------------------------------------------------------------
    # Acciones de los botones
    # ------------------------------------------------------------------
    def _mostrar_optimo(self):
        nombres = " → ".join(m.NOMBRES[i] for i in self.orden_optimo)
        self.lbl_optimo.config(
            text=f"Óptimo de referencia: {self.optimo:.4f} puntos. Orden: {nombres}")

    def _comparar(self):
        self._detener_animacion()
        self.presupuesto, t0, semilla = self._leer_parametros()
        self.res_a = m.escalada(semilla, self.presupuesto)
        self.res_b = m.recocido(semilla + 7, self.presupuesto, t0)
        self.res_c = m.mejor_primero(self.presupuesto)
        self._mostrar_resultados()
        self._dibujar_grafica(self.presupuesto)
        self.lbl_estado.config(
            text=f"Presupuesto: {self.presupuesto} evaluaciones por algoritmo. "
                 "Pulsa \"Animar búsqueda\" para ver cómo avanza cada uno.")

    def _mostrar_resultados(self):
        for panel, res in ((self.panel_a, self.res_a), (self.panel_b, self.res_b), (self.panel_c, self.res_c)):
            hit = next((e for e, s in res["historia"] if s >= self.optimo - m.EPS), None)
            panel["mejor"].config(text=f"Mejor puntuación: {res['mejor']:.4f}")
            panel["pct"].config(text=f"Del óptimo: {100 * res['mejor'] / self.optimo:.2f}%")
            panel["hasta"].config(
                text=f"Evaluaciones hasta el óptimo: {hit if hit is not None else 'no llegó'}")
            extra = f" · {res['reinicios']} reinicios" if res["reinicios"] else ""
            panel["tiempo"].config(text=f"Tiempo: {res['ms']:.1f} ms{extra}")
            panel["lista"].delete(0, tk.END)
            for i in res["orden"]:
                panel["lista"].insert(tk.END, f"{m.NOMBRES[i]}  (OBP {m.OBP[i]:.3f}, SLG {m.SLG[i]:.3f})")

    def _animar(self):
        if self.res_a is None:
            self._comparar()
        self._detener_animacion()
        total = 60
        paso = {"k": 0}

        def siguiente():
            paso["k"] += 1
            hasta = int(self.presupuesto * paso["k"] / total)
            self._dibujar_grafica(hasta)
            self.lbl_estado.config(
                text=f"Evaluaciones: {hasta} de {self.presupuesto}.   "
                     f"Escalada: {self._mejor_hasta(self.res_a, hasta):.4f}   "
                     f"Recocido: {self._mejor_hasta(self.res_b, hasta):.4f}   "
                     f"Informada: {self._mejor_hasta(self.res_c, hasta):.4f}   "
                     f"Óptimo: {self.optimo:.4f}")
            if paso["k"] < total:
                self._animacion_id = self.after(40, siguiente)
            else:
                self._animacion_id = None

        siguiente()

    def _detener_animacion(self):
        if self._animacion_id is not None:
            self.after_cancel(self._animacion_id)
            self._animacion_id = None

    def _repetidas(self):
        _, t0, _ = self._leer_parametros()
        self.presupuesto, _, _ = self._leer_parametros()
        r = m.pruebas_repetidas(30, self.presupuesto, self.optimo, t0)
        self.lbl_estado.config(
            text=(f"Pruebas repetidas (30 corridas, presupuesto {self.presupuesto}):   "
                  f"Escalada llegó al óptimo {r['escalada'][0]}/30 veces "
                  f"(promedio {100 * r['escalada'][1]:.2f}% del óptimo).   "
                  f"Recocido llegó {r['recocido'][0]}/30 veces "
                  f"(promedio {100 * r['recocido'][1]:.2f}%).   "
                  f"Informada llegó {r['informada'][0]}/30 veces "
                  f"(promedio {100 * r['informada'][1]:.2f}%)."))

    # ------------------------------------------------------------------
    # Gráfica
    # ------------------------------------------------------------------
    @staticmethod
    def _mejor_hasta(res, hasta):
        mejor = res["historia"][0][1]
        for e, s in res["historia"]:
            if e <= hasta:
                mejor = s
        return mejor

    def _dibujar_grafica(self, hasta):
        c = self.canvas
        c.delete("all")
        if self.res_a is None:
            return
        W, H = c.winfo_width(), c.winfo_height()
        if W < 50 or H < 50:
            return
        pad_l, pad_r, pad_t, pad_b = 60, 16, 12, 28
        lo = min(self.res_a["historia"][0][1], self.res_b["historia"][0][1], self.res_c["historia"][0][1]) - 0.05
        hi = self.optimo + 0.05

        def X(e):
            return pad_l + e / self.presupuesto * (W - pad_l - pad_r)

        def Y(s):
            return pad_t + (1 - (s - lo) / (hi - lo)) * (H - pad_t - pad_b)

        # Ejes y óptimo
        c.create_line(pad_l, pad_t, pad_l, H - pad_b, fill="#999")
        c.create_line(pad_l, H - pad_b, W - pad_r, H - pad_b, fill="#999")
        c.create_line(pad_l, Y(self.optimo), W - pad_r, Y(self.optimo), fill="#666", dash=(5, 4))
        c.create_text(4, Y(self.optimo), text=f"{self.optimo:.2f}", anchor="w", fill="#666")
        c.create_text(pad_l, H - 8, text="0", anchor="w", fill="#666")
        c.create_text(W - pad_r, H - 8, text=f"{self.presupuesto} evaluaciones", anchor="e", fill="#666")

        def trazar(res, color):
            pts = []
            prev = res["historia"][0][1]
            pts += [X(0), Y(prev)]
            for e, s in res["historia"][1:]:
                if e > hasta:
                    break
                pts += [X(e), Y(prev), X(e), Y(s)]
                prev = s
            pts += [X(hasta), Y(prev)]
            if len(pts) >= 4:
                c.create_line(*pts, fill=color, width=2)

        trazar(self.res_a, "#c2410c")
        trazar(self.res_b, "#0f766e")
        trazar(self.res_c, "#1d4ed8")


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
