# Turnero para peluquería (SQLite)

Aplicativo de escritorio para gestionar turnos, clientes y servicios.
Tecnologías: Python, Tkinter y SQLite (incluidos en Python, no hay que instalar nada).

## Puesta en marcha
1. Ejecutar: `python main.py`
2. La primera vez se crea solo el archivo `turnos.db` con las tablas y tres servicios de ejemplo.

## Funciones
- Alta, listado y baja de clientes y servicios.
- Agendar turnos (valida la fecha y no permite horarios duplicados).
- Marcar turnos como atendidos o cancelados y filtrar por fecha.
- No deja eliminar clientes o servicios que ya tienen turnos.
