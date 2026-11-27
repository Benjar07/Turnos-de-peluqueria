"""Capa de acceso a datos (SQLite). La base se crea sola en turnos.db."""
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "turnos.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    telefono TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS servicios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    duracion_min INTEGER NOT NULL DEFAULT 30,
    precio REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS turnos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    servicio_id INTEGER NOT NULL REFERENCES servicios(id),
    fecha TEXT NOT NULL,           -- AAAA-MM-DD
    hora TEXT NOT NULL,            -- HH:MM
    estado TEXT NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'atendido', 'cancelado'))
);
"""


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def inicializar():
    """Crea las tablas si no existen y carga servicios de ejemplo."""
    conn = conectar()
    try:
        conn.executescript(ESQUEMA)
        if conn.execute("SELECT COUNT(*) FROM servicios").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO servicios (nombre, duracion_min, precio) VALUES (?, ?, ?)",
                [("Corte de pelo", 30, 8000), ("Barba", 20, 4000), ("Color", 90, 25000)],
            )
        conn.commit()
    finally:
        conn.close()


def _ejecutar(sql, params=(), consulta=False):
    conn = conectar()
    try:
        cur = conn.execute(sql, params)
        if consulta:
            return [dict(fila) for fila in cur.fetchall()]
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


# ---------- Clientes ----------
def listar_clientes():
    return _ejecutar("SELECT * FROM clientes ORDER BY nombre", consulta=True)


def agregar_cliente(nombre, telefono):
    return _ejecutar("INSERT INTO clientes (nombre, telefono) VALUES (?, ?)", (nombre, telefono))


def eliminar_cliente(cliente_id):
    try:
        _ejecutar("DELETE FROM clientes WHERE id = ?", (cliente_id,))
    except sqlite3.IntegrityError:
        raise ValueError("No se puede eliminar: el cliente tiene turnos asociados.")


# ---------- Servicios ----------
def listar_servicios():
    return _ejecutar("SELECT * FROM servicios ORDER BY nombre", consulta=True)


def agregar_servicio(nombre, duracion, precio):
    return _ejecutar(
        "INSERT INTO servicios (nombre, duracion_min, precio) VALUES (?, ?, ?)",
        (nombre, duracion, precio),
    )


def eliminar_servicio(servicio_id):
    try:
        _ejecutar("DELETE FROM servicios WHERE id = ?", (servicio_id,))
    except sqlite3.IntegrityError:
        raise ValueError("No se puede eliminar: el servicio tiene turnos asociados.")


# ---------- Turnos ----------
def listar_turnos(fecha=None):
    sql = """
        SELECT t.id, t.fecha, t.hora, c.nombre AS cliente,
               s.nombre AS servicio, t.estado
        FROM turnos t
        JOIN clientes c ON c.id = t.cliente_id
        JOIN servicios s ON s.id = t.servicio_id
    """
    params = ()
    if fecha:
        sql += " WHERE t.fecha = ?"
        params = (fecha,)
    sql += " ORDER BY t.fecha, t.hora"
    return _ejecutar(sql, params, consulta=True)


def horario_ocupado(fecha, hora):
    filas = _ejecutar(
        "SELECT id FROM turnos WHERE fecha = ? AND hora = ? AND estado = 'pendiente'",
        (fecha, hora),
        consulta=True,
    )
    return len(filas) > 0


def agendar_turno(cliente_id, servicio_id, fecha, hora):
    if horario_ocupado(fecha, hora):
        raise ValueError("Ese día y horario ya tiene un turno pendiente.")
    return _ejecutar(
        "INSERT INTO turnos (cliente_id, servicio_id, fecha, hora) VALUES (?, ?, ?, ?)",
        (cliente_id, servicio_id, fecha, hora),
    )


def cambiar_estado(turno_id, estado):
    _ejecutar("UPDATE turnos SET estado = ? WHERE id = ?", (estado, turno_id))
