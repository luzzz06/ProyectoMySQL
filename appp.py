# app.py
import re
import bcrypt
import mysql.connector
from mysql.connector import Error
import flet as ft

# -----------------------
# 1) Configuración de DB
# Cambia estos valores a tu entorno
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASSWORD = 'tu_password'
DB_NAME = 'sistema_alumnos'

# -----------------------
# 2) Funciones de DB (conexión y utilidades)

def get_connection():
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        return conn
    except Error as e:
        print(f"DB connection error: {e}")
        return None

def fetch_one(query, params=None):
    conn = get_connection()
    if not conn:
        return None
    cur = conn.cursor(dictionary=True)
    cur.execute(query, params or ())
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row

def fetch_all(query, params=None):
    conn = get_connection()
    if not conn:
        return []
    cur = conn.cursor(dictionary=True)
    cur.execute(query, params or ())
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def execute(query, params=None):
    conn = get_connection()
    if not conn:
        return False
    cur = conn.cursor()
    try:
        cur.execute(query, params or ())
        conn.commit()
        return True
    except Error as e:
        print(f"DB execute error: {e}")
        conn.rollback()
        return False
    finally:
        cur.close()
        conn.close()

# -----------------------
# 3) Utils: validaciones y hashing

CURP_REGEX = re.compile(r'^[A-Z0-9]{18}$')
TELEFONO_REGEX = re.compile(r'^\d{10}$')

def validar_curp(curp: str) -> bool:
    curp = curp.strip().upper()
    return bool(CURP_REGEX.match(curp))

def normalizar_curp(curp: str) -> str:
    return curp.strip().upper()

def validar_telefono(tel: str) -> bool:
    return bool(TELEFONO_REGEX.match(tel))

def hash_password(plain_text: str) -> str:
    return bcrypt.hashpw(plain_text.encode(), bcrypt.gensalt()).decode()

def verify_password(plain_text: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain_text.encode(), hashed.encode())
    except Exception:
        return False

# -----------------------
# 4) Interfaz con Flet: Login y Panel CRUD

def main(page: ft.Page):
    page.title = "Sistema CRUD de Alumnos"
    # Estado de sesión simple
    session = {"logged_in": False, "user": None}

    usuario_input = ft.TextField(label="Usuario", width=320)
    pass_input = ft.TextField(label="Contraseña", width=320, password=True) # Nota: En Flet es TextField con password=True
    status_text = ft.Text(color=ft.colors.RED_500)
    
    login_col = ft.Column(
        alignment="center",
        controls=[usuario_input, pass_input, status_text]
    )
    
    
    def handle_login(e):
        usuario = usuario_input.value or ""
        password = pass_input.value or ""
        if not usuario or not password:
            status_text.value = "Ingrese usuario y contraseña."
            page.update()
            return

        row = fetch_one("SELECT id, usuario, password_hash FROM usuarios WHERE usuario = %s", (usuario,))
        if not row:
            status_text.value = "Usuario no encontrado."
            page.update()
            return

        if not verify_password(password, row['password_hash']):
            status_text.value = "Contraseña incorrecta."
            page.update()
            return

        # Éxito: cargar panel CRUD
        session["logged_in"] = True
        session["user"] = row
        load_crud_view()

    login_col.children = [
        ft.Text("Iniciar Sesión", size=22, weight="bold"),
        ft.SizedBox(height=12),
        usuario_input,
        pass_input,
        ft.ElevatedButton("Iniciar sesión", on_click=handle_login),
        status_text,
        ft.Text(style="caption", text_align="center", value="Conéctate para gestionar alumnos.")
    ]
    page.add(login_col)

    # VISTA 2: PANEL CRUD (oculta al inicio)
    crud_view = ft.Column(visible=False)

    # Campos del alumno (formulario)
    matricula_input = ft.TextField(label="Matrícula (PK)", width=320)
    ap_paterno_input = ft.TextField(label="Apellido Paterno", width=320)
    ap_materno_input = ft.TextField(label="Apellido Materno", width=320)
    nombres_input = ft.TextField(label="Nombre(s)", width=320)
    curp_input = ft.TextField(label="CURP (18 chars)", width=320)
    especialidad_input = ft.TextField(label="Especialidad", width=320)
    telefono_input = ft.TextField(label="Teléfono (10 dígitos)", width=320)
    ciudad_input = ft.TextField(label="Ciudad de Origen", width=320)
    estado_input = ft.Dropdown(
        width=320,
        label="Estado",
        options=[ft.PopupMenuItem(text="Selecciona", value="")],
    )
    # Disciplinas deportivas (checkboxes simples)
    disciplina_options = ["Fútbol", "Básquetbol", "Atletismo", " Natación"]
    disciplina_checkboxes = [ft.Checkbox(label=d) for d in disciplina_options]
    foto_path_input = ft.TextField(label="Foto (ruta local)", width=320)

    # Tabla de alumnos
    rows_table = ft.DataTable(
        columns=[
            ft.DataColumn(label=ft.Text("Matrícula")),
            ft.DataColumn(label=ft.Text("CURP")),
            ft.DataColumn(label=ft.Text("Nombre(s)")),
            ft.DataColumn(label=ft.Text("Teléfono")),
        ],
        rows=[]
    )

    def cargar_estado_from_db():
        # Cargar estados desde DB para el combo
        estados = fetch_all("SELECT id, nombre FROM estados ORDER BY nombre")
        options = [ft.PopupMenuItem(text=e['nombre'], value=str(e['id'])) for e in estados]
        if options:
            estado_input.options = options
        else:
            estado_input.options = [ft.PopupMenuItem(text="Sin datos", value="")]
        page.update()

    def construir_disciplina():
        seleccion = [cb.label for cb in disciplina_checkboxes if cb.value]
        return ",".join(seleccion)

    def validar_campos():
        if not matricula_input.value:
            return False, "La Matrícula es obligatoria."
        if not ap_paterno_input.value or not ap_materno_input.value or not nombres_input.value:
            return False, "Nombre y apellidos son obligatorios."
        if not curp_input.value or not validar_curp(curp_input.value):
            return False, "CURP inválido (debe ser de 18 caracteres alfanuméricos)."
        if not validar_telefono(telefono_input.value) if telefono_input.value else False:
            return False, "Teléfono debe ser de 10 dígitos."
        return True, ""

    def insert_alumno():
        valid, msg = validar_campos()
        if not valid:
            ft.toast(msg)
            return
        curp = normalizar_curp(curp_input.value)
        disciplinas = construir_disciplina()
        sql = """
        INSERT INTO alumnos (
            matricula, apellido_paterno, apellido_materno, nombres, curp,
            especialidad, telefono, ciudad_origen, estado_id, disciplinas, foto_path
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """
        params = (
            matricula_input.value, ap_paterno_input.value, ap_materno_input.value,
            nombres_input.value, curp, especialidad_input.value,
            telefono_input.value, ciudad_input.value, estado_input.value or None,
            disciplinas, foto_path_input.value
        )
        ok = execute(sql, params)
        if ok:
            ft.toast("Alumno creado exitosamente.")
            cargar_tabla()
        else:
            ft.toast("Error al crear alumno.")

    def update_alumno():
        # Implementa lógicamente: similar a insert, pero UPDATE
        pass

    def delete_alumno(matricula):
        if not matricula:
            return
        ok = execute("DELETE FROM alumnos WHERE matricula = %s", (matricula,))
        if ok:
            ft.toast("Alumno eliminado.")
            cargar_tabla()
        else:
            ft.toast("Error al eliminar.")

    def cargar_tabla():
        data = fetch_all("SELECT matricula, curp, nombres, telefono FROM alumnos ORDER BY matricula")
        rows = []
        for r in data:
            rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text(r['matricula'])),
                ft.DataCell(ft.Text(r['curp'] or "")),
                ft.DataCell(ft.Text(r['nombres'] or "")),
                ft.DataCell(ft.Text(r['telefono'] or ""))
            ]))
        rows_table.rows = rows
        page.update()

    # Panel de control
    crud_view.children = [
        ft.Text("Panel de Alumnos", size=20, weight="bold"),
        ft.SizedBox(height=6),
        ft.Row([
            ft.Column([
                matricula_input,
                ap_paterno_input,
                ap_materno_input,
                nombres_input,
                curp_input,
                especialidad_input,
                telefono_input,
                ciudad_input,
                estado_input,
                ft.Text("Disciplinas Deportivas:"),
                ft.Column([ft.Row([cb], wrap=True) for cb in disciplina_checkboxes]),
                foto_path_input
            ], width=420),
            ft.Column([
                ft.ElevatedButton("Crear", on_click=lambda e: insert_alumno()),
                ft.ElevatedButton("Actualizar", on_click=lambda e: update_alumno()),
                ft.ElevatedButton("Eliminar", on_click=lambda e: delete_alumno(matricula_input.value)),
            ])
        ], alignment="start"),
        ft.SizedBox(height=12),
        rows_table
    ]
    page.update()

    def load_crud_view():
        login_col.visible = False
        crud_view.visible = True
        cargar_estado_from_db()
        cargar_tabla()
        page.update()

    # Inicia con login; al éxito, se llama load_crud_view
    # Hacer que handle_login llame a load_crud_view() al éxito
    # Por simplicidad, enlazamos el flujo desde handle_login anterior
    # Nota: reestructura ligeramente para encajar dentro de este único archivo

    # Observación: para mantenerlo autocontenible, se llama a load_crud_view() al éxito dentro de handle_login
    # (El manejo ya está preparado en el callback anterior.)

    # Fin de main
    pass  # El flujo de login llama a load_crud_view al éxito; este bloque es un placeholder para claridad

# Bloque de arranque
if __name__ == "__main__":
    ft.app(target=main)
