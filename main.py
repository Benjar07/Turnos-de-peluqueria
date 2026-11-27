"""Turnero para peluquería - Tkinter + SQLite."""
import tkinter as tk
from datetime import datetime, date
from tkinter import ttk, messagebox

import sqlite3

import db

HORARIOS = [f"{h:02d}:{m:02d}" for h in range(9, 20) for m in (0, 30)]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Turnos - Peluquería")
        self.geometry("860x520")
        self.minsize(760, 460)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_turnos = ttk.Frame(nb)
        self.tab_clientes = ttk.Frame(nb)
        self.tab_servicios = ttk.Frame(nb)
        nb.add(self.tab_turnos, text="Turnos")
        nb.add(self.tab_clientes, text="Clientes")
        nb.add(self.tab_servicios, text="Servicios")

        self._armar_turnos()
        self._armar_clientes()
        self._armar_servicios()
        self.refrescar_todo()

    # ---------- utilidades ----------
    def _tabla(self, parent, columnas):
        frame = ttk.Frame(parent)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columnas], show="headings", height=12)
        for clave, titulo, ancho in columnas:
            tree.heading(clave, text=titulo)
            tree.column(clave, width=ancho, anchor="w")
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return frame, tree

    def _seguro(self, funcion, *args):
        """Ejecuta una operación de BD mostrando errores en un cuadro de diálogo."""
        try:
            return funcion(*args)
        except ValueError as e:
            messagebox.showwarning("Atención", str(e))
        except sqlite3.Error as e:
            messagebox.showerror("Error de base de datos", str(e))

    # ---------- pestaña turnos ----------
    def _armar_turnos(self):
        f = self.tab_turnos
        form = ttk.LabelFrame(f, text="Nuevo turno")
        form.pack(fill="x", padx=8, pady=8)

        ttk.Label(form, text="Cliente").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.cb_cliente = ttk.Combobox(form, state="readonly", width=24)
        self.cb_cliente.grid(row=0, column=1, padx=5)

        ttk.Label(form, text="Servicio").grid(row=0, column=2, padx=5, sticky="w")
        self.cb_servicio = ttk.Combobox(form, state="readonly", width=24)
        self.cb_servicio.grid(row=0, column=3, padx=5)

        ttk.Label(form, text="Fecha (AAAA-MM-DD)").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.var_fecha = tk.StringVar(value=date.today().isoformat())
        ttk.Entry(form, textvariable=self.var_fecha, width=26).grid(row=1, column=1, padx=5)

        ttk.Label(form, text="Hora").grid(row=1, column=2, padx=5, sticky="w")
        self.cb_hora = ttk.Combobox(form, values=HORARIOS, state="readonly", width=24)
        self.cb_hora.grid(row=1, column=3, padx=5)

        ttk.Button(form, text="Agendar turno", command=self.agendar).grid(row=0, column=4, rowspan=2, padx=10)

        filtro = ttk.Frame(f)
        filtro.pack(fill="x", padx=8)
        ttk.Label(filtro, text="Filtrar por fecha:").pack(side="left")
        self.var_filtro = tk.StringVar()
        ttk.Entry(filtro, textvariable=self.var_filtro, width=14).pack(side="left", padx=5)
        ttk.Button(filtro, text="Filtrar", command=self.refrescar_turnos).pack(side="left")
        ttk.Button(filtro, text="Ver todos", command=self._ver_todos).pack(side="left", padx=5)

        frame, self.tree_turnos = self._tabla(f, [
            ("id", "ID", 40), ("fecha", "Fecha", 100), ("hora", "Hora", 60),
            ("cliente", "Cliente", 200), ("servicio", "Servicio", 180), ("estado", "Estado", 100),
        ])
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        botones = ttk.Frame(f)
        botones.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(botones, text="Marcar atendido", command=lambda: self.cambiar_estado("atendido")).pack(side="left")
        ttk.Button(botones, text="Cancelar turno", command=lambda: self.cambiar_estado("cancelado")).pack(side="left", padx=5)

    def _ver_todos(self):
        self.var_filtro.set("")
        self.refrescar_turnos()

    def agendar(self):
        if not self.cb_cliente.get() or not self.cb_servicio.get() or not self.cb_hora.get():
            messagebox.showwarning("Atención", "Completá cliente, servicio y hora.")
            return
        try:
            fecha = datetime.strptime(self.var_fecha.get().strip(), "%Y-%m-%d").date()
        except ValueError:
            messagebox.showwarning("Atención", "La fecha debe tener formato AAAA-MM-DD.")
            return
        if fecha < date.today():
            messagebox.showwarning("Atención", "No se pueden agendar turnos en fechas pasadas.")
            return
        cliente_id = self.clientes_ids[self.cb_cliente.current()]
        servicio_id = self.servicios_ids[self.cb_servicio.current()]
        if self._seguro(db.agendar_turno, cliente_id, servicio_id, fecha.isoformat(), self.cb_hora.get()) is not None:
            messagebox.showinfo("Listo", "Turno agendado.")
            self.refrescar_turnos()

    def cambiar_estado(self, estado):
        sel = self.tree_turnos.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un turno.")
            return
        turno_id = self.tree_turnos.item(sel[0])["values"][0]
        self._seguro(db.cambiar_estado, turno_id, estado)
        self.refrescar_turnos()

    def refrescar_turnos(self):
        filtro = self.var_filtro.get().strip() or None
        if filtro:
            try:
                datetime.strptime(filtro, "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning("Atención", "El filtro debe tener formato AAAA-MM-DD.")
                return
        filas = self._seguro(db.listar_turnos, filtro) or []
        self.tree_turnos.delete(*self.tree_turnos.get_children())
        for t in filas:
            self.tree_turnos.insert("", "end", values=(t["id"], t["fecha"], t["hora"], t["cliente"], t["servicio"], t["estado"]))

    # ---------- pestaña clientes ----------
    def _armar_clientes(self):
        f = self.tab_clientes
        form = ttk.LabelFrame(f, text="Nuevo cliente")
        form.pack(fill="x", padx=8, pady=8)
        self.var_cnombre, self.var_ctel = tk.StringVar(), tk.StringVar()
        ttk.Label(form, text="Nombre").grid(row=0, column=0, padx=5, pady=5)
        ttk.Entry(form, textvariable=self.var_cnombre, width=28).grid(row=0, column=1)
        ttk.Label(form, text="Teléfono").grid(row=0, column=2, padx=5)
        ttk.Entry(form, textvariable=self.var_ctel, width=20).grid(row=0, column=3)
        ttk.Button(form, text="Agregar", command=self.agregar_cliente).grid(row=0, column=4, padx=10)

        frame, self.tree_clientes = self._tabla(f, [("id", "ID", 40), ("nombre", "Nombre", 300), ("telefono", "Teléfono", 160)])
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(f, text="Eliminar seleccionado", command=self.eliminar_cliente).pack(anchor="w", padx=8, pady=(0, 8))

    def agregar_cliente(self):
        nombre, tel = self.var_cnombre.get().strip(), self.var_ctel.get().strip()
        if not nombre or not tel:
            messagebox.showwarning("Atención", "Completá nombre y teléfono.")
            return
        if self._seguro(db.agregar_cliente, nombre, tel) is not None:
            self.var_cnombre.set("")
            self.var_ctel.set("")
            self.refrescar_clientes()

    def eliminar_cliente(self):
        sel = self.tree_clientes.selection()
        if not sel:
            return
        cid = self.tree_clientes.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirmar", "¿Eliminar el cliente seleccionado?"):
            self._seguro(db.eliminar_cliente, cid)
            self.refrescar_clientes()

    def refrescar_clientes(self):
        filas = self._seguro(db.listar_clientes) or []
        self.tree_clientes.delete(*self.tree_clientes.get_children())
        for c in filas:
            self.tree_clientes.insert("", "end", values=(c["id"], c["nombre"], c["telefono"]))
        self.clientes_ids = [c["id"] for c in filas]
        self.cb_cliente["values"] = [c["nombre"] for c in filas]

    # ---------- pestaña servicios ----------
    def _armar_servicios(self):
        f = self.tab_servicios
        form = ttk.LabelFrame(f, text="Nuevo servicio")
        form.pack(fill="x", padx=8, pady=8)
        self.var_snombre, self.var_sdur, self.var_sprecio = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(form, text="Nombre").grid(row=0, column=0, padx=5, pady=5)
        ttk.Entry(form, textvariable=self.var_snombre, width=24).grid(row=0, column=1)
        ttk.Label(form, text="Duración (min)").grid(row=0, column=2, padx=5)
        ttk.Entry(form, textvariable=self.var_sdur, width=8).grid(row=0, column=3)
        ttk.Label(form, text="Precio").grid(row=0, column=4, padx=5)
        ttk.Entry(form, textvariable=self.var_sprecio, width=10).grid(row=0, column=5)
        ttk.Button(form, text="Agregar", command=self.agregar_servicio).grid(row=0, column=6, padx=10)

        frame, self.tree_servicios = self._tabla(f, [
            ("id", "ID", 40), ("nombre", "Nombre", 260), ("duracion", "Duración (min)", 120), ("precio", "Precio", 100)])
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(f, text="Eliminar seleccionado", command=self.eliminar_servicio).pack(anchor="w", padx=8, pady=(0, 8))

    def agregar_servicio(self):
        nombre = self.var_snombre.get().strip()
        try:
            dur = int(self.var_sdur.get())
            precio = float(self.var_sprecio.get())
            if not nombre or dur <= 0 or precio < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Atención", "Revisá nombre, duración (entero > 0) y precio (número).")
            return
        if self._seguro(db.agregar_servicio, nombre, dur, precio) is not None:
            for v in (self.var_snombre, self.var_sdur, self.var_sprecio):
                v.set("")
            self.refrescar_servicios()

    def eliminar_servicio(self):
        sel = self.tree_servicios.selection()
        if not sel:
            return
        sid = self.tree_servicios.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirmar", "¿Eliminar el servicio seleccionado?"):
            self._seguro(db.eliminar_servicio, sid)
            self.refrescar_servicios()

    def refrescar_servicios(self):
        filas = self._seguro(db.listar_servicios) or []
        self.tree_servicios.delete(*self.tree_servicios.get_children())
        for s in filas:
            self.tree_servicios.insert("", "end", values=(s["id"], s["nombre"], s["duracion_min"], f'{s["precio"]:.2f}'))
        self.servicios_ids = [s["id"] for s in filas]
        self.cb_servicio["values"] = [s["nombre"] for s in filas]

    def refrescar_todo(self):
        self.clientes_ids, self.servicios_ids = [], []
        self.refrescar_clientes()
        self.refrescar_servicios()
        self.refrescar_turnos()


if __name__ == "__main__":
    db.inicializar()
    App().mainloop()
