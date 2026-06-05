import os
import shutil
import mysql.connector
from mysql.connector import Error
import flet as ft

UPLOAD_DIR = "assets/uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# ==========================================
# CONEXIÓN A LA BASE DE DATOS
# ==========================================
def conectar_bd():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",        
            password="",        
            database="sistema_alumnos"  
        )
    except Error as e:
        print(f"Error de conexión: {e}")
        return None

# ==========================================
# FUNCIONES DE AUTENTICACIÓN
# ==========================================
def verificar_login(username, password):
    conexion = conectar_bd()
    if not conexion: 
        return False
    cursor = conexion.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute("SELECT contrasena FROM usuarios WHERE usuario = %s", (username,))
        usuario = cursor.fetchone()
        if usuario:
            import hashlib
            password_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
            return password_hash == usuario['contrasena']
        return False
    except Error as e:
        print(f"Error en login: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

# ==========================================
# APLICACIÓN PRINCIPAL (FLET)
# ==========================================
def main(page: ft.Page):
    page.title = "Sistema de Control de Alumnos"
    
    foto_path_temporal = ""
    alumno_seleccionado_matricula = None

    estados_mexico = [
        "Aguascalientes", "Baja California", "Baja California Sur", "Campeche", "Chiapas", 
        "Chihuahua", "Coahuila", "Colima", "Ciudad de México", "Durango", "Guanajuato", 
        "Guerrero", "Hidalgo", "Jalisco", "México", "Michoacán", "Morelos", "Nayarit", 
        "Nuevo León", "Oaxaca", "Puebla", "Querétaro", "Quintana Roo", "San Luis Potosí", 
        "Sinaloa", "Sonora", "Tabasco", "Tamaulipas", "Tlaxcala", "Veracruz", "Yucatán", "Zacatecas"
    ]

    # --- 1. Componentes del Formulario ---
    txt_matricula = ft.TextField(label="Matrícula *")
    txt_apellido_p = ft.TextField(label="Apellido Paterno *")
    txt_apellido_m = ft.TextField(label="Apellido Materno")
    txt_nombres = ft.TextField(label="Nombre(s) *")
    
    def cambiar_curp_mayusculas(e):
        txt_curp.value = txt_curp.value.upper()
        page.update()
        
    txt_curp = ft.TextField(label="CURP * (18 carac.)", max_length=18, on_change=cambiar_curp_mayusculas)
    txt_especialidad = ft.TextField(label="Especialidad")
    txt_telefono = ft.TextField(label="Teléfono (10 dig.)", max_length=10)
    txt_ciudad = ft.TextField(label="Ciudad de Origen")
    
    drop_estado = ft.Dropdown(label="Estado", options=[ft.dropdown.Option(est) for est in estados_mexico])
    drop_disciplina = ft.Dropdown(
        label="Disciplina Deportiva", 
        options=[ft.dropdown.Option("Ninguna"), ft.dropdown.Option("Fútbol"), ft.dropdown.Option("Básquetbol"), ft.dropdown.Option("Vóleibol")]
    )
    
    img_perfil = ft.Image(src="https://via.placeholder.com/100", width=100, height=100)
    lbl_foto_ruta = ft.Text("No se ha seleccionado foto")
    txt_buscar = ft.TextField(label="Buscar por Matrícula o Apellido")
    
    tabla_alumnos = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Matrícula")),
            ft.DataColumn(ft.Text("Nombre Completo")),
            ft.DataColumn(ft.Text("Especialidad")),
            ft.DataColumn(ft.Text("Teléfono")),
            ft.DataColumn(ft.Text("Acciones")),
        ],
        rows=[]
    )

    # --- 2. Manejo del FilePicker (CORREGIDO) ---
    def al_seleccionar_archivo(e):
        nonlocal foto_path_temporal
        if e.files and len(e.files) > 0:
            foto_path_temporal = e.files[0].path
            img_perfil.src = foto_path_temporal
            lbl_foto_ruta.value = os.path.basename(foto_path_temporal)
            page.update()
    
    # Declaramos el FilePicker vacío y luego le asignamos el evento en una línea separada
    fp_cargar_foto = ft.FilePicker()
    fp_cargar_foto.on_result = al_seleccionar_archivo
    page.overlay.append(fp_cargar_foto)
    
    # --- 3. Funciones de Limpieza y Carga ---
    def limpiar_formulario():
        nonlocal alumno_seleccionado_matricula, foto_path_temporal
        alumno_seleccionado_matricula = None
        foto_path_temporal = ""
        txt_matricula.disabled = False
        txt_matricula.value = ""
        txt_apellido_p.value = ""
        txt_apellido_m.value = ""
        txt_nombres.value = ""
        txt_curp.value = ""
        txt_especialidad.value = ""
        txt_telefono.value = ""
        txt_ciudad.value = ""
        drop_estado.value = None
        drop_disciplina.value = None
        img_perfil.src = "https://via.placeholder.com/100"
        lbl_foto_ruta.value = "No se ha seleccionado foto"
        btn_guardar.text = "Registrar Alumno"
        page.update()

    def cerrar_sesion(e=None):
        limpiar_formulario()
        mostrar_vista_login()

    def cargar_alumnos(busqueda=""):
        conexion = conectar_bd()
        if not conexion: 
            return
        cursor = conexion.cursor(dictionary=True, buffered=True)
        try:
            if busqueda:
                query = "SELECT * FROM alumnos WHERE matricula LIKE %s OR apellido_paterno LIKE %s"
                cursor.execute(query, (f"%{busqueda}%", f"%{busqueda}%"))
            else:
                cursor.execute("SELECT * FROM alumnos")
            
            registros = cursor.fetchall()
            tabla_alumnos.rows.clear()
            
            for al in registros:
                nombre_completo = f"{al['apellido_paterno']} {al['apellido_materno']}, {al['nombres']}"
                matr = al['matricula']
                
                tabla_alumnos.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(al['matricula'])),
                            ft.DataCell(ft.Text(nombre_completo)),
                            ft.DataCell(ft.Text(al['especialidad'])),
                            ft.DataCell(ft.Text(al['telefono'])),
                            ft.DataCell(
                                ft.Row([
                                    ft.IconButton(ft.Icons.EDIT, on_click=lambda e, m=matr: preparar_edicion(m)),
                                    ft.IconButton(ft.Icons.DELETE, on_click=lambda e, m=matr: confirmar_borrado(m))
                                ])
                            ),
                        ]
                    )
                )
            page.update()
        except Error as e:
            print(e)
        finally:
            cursor.close()
            conexion.close()

    def guardar_alumno(e):
        nonlocal alumno_seleccionado_matricula
        if not (txt_matricula.value and txt_apellido_p.value and txt_nombres.value): 
            return

        conexion = conectar_bd()
        if not conexion: 
            return
        cursor = conexion.cursor()
        try:
            if alumno_seleccionado_matricula is None:
                query = """INSERT INTO alumnos (matricula, apellido_paterno, apellido_materno, nombres, 
                           curp, especialidad, telefono, ciudad_origen, estado, disciplinas, foto_perfil) 
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                valores = (txt_matricula.value, txt_apellido_p.value, txt_apellido_m.value, txt_nombres.value, 
                           txt_curp.value, txt_especialidad.value, txt_telefono.value, txt_ciudad.value, 
                           drop_estado.value or "", drop_disciplina.value or "Ninguna", lbl_foto_ruta.value)
                cursor.execute(query, valores)
            else:
                query = """UPDATE alumnos SET apellido_paterno=%s, apellido_materno=%s, nombres=%s, 
                           curp=%s, especialidad=%s, telefono=%s, ciudad_origen=%s, estado=%s, 
                           disciplinas=%s, foto_perfil=%s WHERE matricula=%s"""
                valores = (txt_apellido_p.value, txt_apellido_m.value, txt_nombres.value, txt_curp.value, 
                           txt_especialidad.value, txt_telefono.value, txt_ciudad.value, drop_estado.value or "", 
                           drop_disciplina.value or "Ninguna", lbl_foto_ruta.value, alumno_seleccionado_matricula)
                cursor.execute(query, valores)
            
            conexion.commit()
            limpiar_formulario()
            cargar_alumnos()
        except Error as err:
            print(err)
        finally:
            cursor.close()
            conexion.close()

    def preparar_edicion(matricula):
        nonlocal alumno_seleccionado_matricula
        conexion = conectar_bd()
        if not conexion: 
            return
        cursor = conexion.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute("SELECT * FROM alumnos WHERE matricula = %s", (matricula,))
            al = cursor.fetchone()
            if al:
                alumno_seleccionado_matricula = al['matricula']
                txt_matricula.value = al['matricula']
                txt_matricula.disabled = True
                txt_apellido_p.value = al['apellido_paterno']
                txt_apellido_m.value = al['apellido_materno']
                txt_nombres.value = al['nombres']
                txt_curp.value = al['curp']
                txt_especialidad.value = al['especialidad']
                txt_telefono.value = al['telefono']
                txt_ciudad.value = al['ciudad_origen']
                drop_estado.value = al['estado']
                drop_disciplina.value = al['disciplinas']
                btn_guardar.text = "Actualizar Cambios"
                page.update()
        finally:
            cursor.close()
            conexion.close()

    def confirmar_borrado(matricula):
        def proceder_borrado(e):
            dialogo_confirmacion.open = False
            conexion = conectar_bd()
            if not conexion: 
                return
            cursor = conexion.cursor()
            try:
                cursor.execute("DELETE FROM alumnos WHERE matricula = %s", (matricula,))
                conexion.commit()
                limpiar_formulario()
                cargar_alumnos()
            finally:
                cursor.close()
                conexion.close()

        dialogo_confirmacion = ft.AlertDialog(
            title=ft.Text("Eliminar"),
            content=ft.Text(f"¿Eliminar matrícula {matricula}?"),
            actions=[
                ft.TextButton("Sí", on_click=proceder_borrado),
                ft.TextButton("No", on_click=lambda _: setattr(dialogo_confirmacion, "open", False))
            ]
        )
        page.overlay.append(dialogo_confirmacion)
        dialogo_confirmacion.open = True
        page.update()

    btn_guardar = ft.Button("Registrar Alumno", on_click=guardar_alumno)

    # --- 4. Gestión de Vistas ---
    def mostrar_vista_crud():
        page.controls.clear()
        txt_buscar.on_change = lambda e: cargar_alumnos(txt_buscar.value)
        
        page.add(
            ft.Text("PANEL DE CONTROL", size=20, weight="bold"),
            ft.Button("Cerrar Sesión", on_click=cerrar_sesion),
            ft.Text("Formulario:"),
            txt_matricula, txt_apellido_p, txt_apellido_m, txt_nombres,
            txt_curp, txt_especialidad, txt_telefono, txt_ciudad,
            drop_estado, drop_disciplina,
            img_perfil,
            ft.Button("Buscar Imagen", on_click=lambda _: fp_cargar_foto.pick_files(allow_multiple=False)),
            lbl_foto_ruta,
            btn_guardar,
            ft.Button("Limpiar", on_click=lambda _: limpiar_formulario()),
            ft.Text("Lista de Alumnos:"),
            txt_buscar,
            tabla_alumnos
        )
        cargar_alumnos()
        page.update()

    def mostrar_vista_login():
        page.controls.clear()
        txt_user = ft.TextField(label="Usuario")
        txt_pass = ft.TextField(label="Contraseña", password=True)
        lbl_error = ft.Text("", color="red")

        def intentar_ingreso(e):
            if verificar_login(txt_user.value, txt_pass.value):
                mostrar_vista_crud()
            else:
                lbl_error.value = "Incorrecto o Base de datos no lista."
                page.update()

        page.add(
            ft.Text("INICIO DE SESIÓN", size=20, weight="bold"),
            txt_user,
            txt_pass,
            lbl_error,
            ft.Button("Ingresar", on_click=intentar_ingreso)
        )
        page.update()

    mostrar_vista_login()

if __name__ == "__main__":
    ft.run(main)

