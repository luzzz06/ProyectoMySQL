import os
import shutil
import bcrypt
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
        conexion = mysql.connector.connect(
            host="localhost",
            user="root",        # Cambia si tu usuario de MySQL es diferente
            password="",        # Coloca aquí tu contraseña de MySQL si tiene
            database="sistema_alumnos"  # Ajustado al nombre de la BD creada en HeidiSQL
        )
        return conexion
    except Error as e:
        print(f"Error de conexión: {e}")
        return None

# ==========================================
# FUNCIONES DE AUTENTICACIÓN (BCRYPT)
# ==========================================
def verificar_login(username, password):
    conexion = conectar_bd()
    if not conexion:
        return False
    cursor = conexion.cursor(dictionary=True)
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
    page.window_width = 1100
    page.window_height = 750
    page.theme_mode = ft.ThemeMode.LIGHT
    
    # Variables globales del estado de la app
    foto_path_temporal = ""
    alumno_seleccionado_matricula = None

    # Lista de estados de México (Catálogo Estático)
    estados_mexico = [
        "Aguascalientes", "Baja California", "Baja California Sur", "Campeche", "Chiapas", 
        "Chihuahua", "Coahuila", "Colima", "Ciudad de México", "Durango", "Guanajuato", 
        "Guerrero", "Hidalgo", "Jalisco", "México", "Michoacán", "Morelos", "Nayarit", 
        "Nuevo León", "Oaxaca", "Puebla", "Querétaro", "Quintana Roo", "San Luis Potosí", 
        "Sinaloa", "Sonora", "Tabasco", "Tamaulipas", "Tlaxcala", "Veracruz", "Yucatán", "Zacatecas"
    ]

    drop_estado = ft.Dropdown(
        label="Estado",
        width=250,
        border_radius=12,
        border_color=ft.Colors.BLUE_700,
        options=[
            ft.dropdown.Option(estado)
            for estado in estados_mexico
        ]
    )

    # --- Función para copiar la imagen localmente con Shutil ---
    def guardar_imagen_local(ruta_original):
        if not ruta_original: 
            return ""
        try:
            nombre_archivo = os.path.basename(ruta_original)
            ruta_destino = os.path.join(UPLOAD_DIR, nombre_archivo)
            shutil.copy2(ruta_original, ruta_destino)
            return nombre_archivo
        except Exception as ex:
            print(f"Error al copiar imagen con shutil: {ex}")
            return ""

    # ==========================================
    # COMPONENTES DE LA INTERFAZ
    # ==========================================
    
    def crear_campo(label, icon_name, width=200, max_len=None, on_chg=None):
        return ft.TextField(
            label=label, 
            prefix_icon=icon_name,
            width=width, 
            max_length=max_len,
            border_radius=12, 
            border_color=ft.Colors.BLUE_700,
            focused_border_color=ft.Colors.ORANGE_700, 
            on_change=on_chg
        )

    # Definimos los campos usando nombres de iconos universales
    txt_matricula = crear_campo("Matrícula *", "person", 200)
    txt_apellido_p = crear_campo("Apellido Paterno *", "person", 200)
    txt_apellido_m = crear_campo("Apellido Materno", "person", 200)
    txt_nombres = crear_campo("Nombre(s) *", "person_outline", 250)
    
    def cambiar_curp_mayusculas(e):
        txt_curp.value = txt_curp.value.upper()
        page.update()
        
    txt_curp = crear_campo("CURP * (18 carac.)", "fingerprint", 250, 18, cambiar_curp_mayusculas)
    txt_especialidad = crear_campo("Especialidad", "school", 250)
    txt_telefono = crear_campo("Teléfono (10 dig.)", "phone", 200, 10)
    txt_ciudad = crear_campo("Ciudad de Origen", "location_city", 200)
    
    drop_disciplina = ft.Dropdown(
        label="Disciplina Deportiva", width=250, border_radius=12, border_color=ft.Colors.BLUE_700,
        options=[
            ft.dropdown.Option("Ninguna"), ft.dropdown.Option("Fútbol"),
            ft.dropdown.Option("Básquetbol"), ft.dropdown.Option("Vóleibol"),
            ft.dropdown.Option("Atletismo"), ft.dropdown.Option("Natación")
        ]
    )
    
    img_perfil = ft.Image(src="https://via.placeholder.com/100", width=100, height=100, border_radius=50)
    lbl_foto_ruta = ft.Text("No se ha seleccionado foto", size=11, color=ft.Colors.GREY_700)

    txt_buscar = ft.TextField(label="Buscar por Matrícula o Apellido", width=350, suffix_icon="search", border_radius=12)
    
    tabla_alumnos = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Matrícula", weight="bold")),
            ft.DataColumn(ft.Text("Nombre Completo", weight="bold")),
            ft.DataColumn(ft.Text("Especialidad", weight="bold")),
            ft.DataColumn(ft.Text("Teléfono", weight="bold")),
            ft.DataColumn(ft.Text("Acciones", weight="bold")),
        ],
        rows=[]
    )

    def al_seleccionar_archivo(e):
        nonlocal foto_path_temporal
        if e.files and len(e.files) > 0:
            foto_path_temporal = e.files[0].path
            img_perfil.src = foto_path_temporal
            lbl_foto_ruta.value = os.path.basename(foto_path_temporal)
            page.update()
    
    # 1. Creamos el FilePicker totalmente vacío para que no falle el constructor
    fp_cargar_foto = ft.FilePicker()
    
    # 2. Le asignamos la función de respuesta por fuera
    fp_cargar_foto.on_result = al_seleccionar_archivo
    
    # 3. Lo registramos de forma invisible en la página
    page.add(fp_cargar_foto)
    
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
        btn_guardar.icon = ft.Icons.ADD
        page.update()

    def mostrar_snack(mensaje, color=ft.Colors.GREEN):
        page.snack_bar = ft.SnackBar(ft.Text(mensaje), bgcolor=color)
        page.snack_bar.open = True
        page.update()

    def cargar_alumnos(busqueda=""):
        conexion = conectar_bd()
        if not conexion:
            return
        cursor = conexion.cursor(dictionary=True)
        try:
            if busqueda:
                query = """SELECT * FROM alumnos WHERE matricula LIKE %s 
                           OR apellido_paterno LIKE %s OR apellido_materno LIKE %s"""
                like_val = f"%{busqueda}%"
                cursor.execute(query, (like_val, like_val, like_val))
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
                                    ft.IconButton(ft.Icons.EDIT, icon_color=ft.Colors.BLUE, on_click=lambda e, m=matr: preparar_edicion(m)),
                                    ft.IconButton(ft.Icons.DELETE, icon_color=ft.Colors.RED, on_click=lambda e, m=matr: confirmar_borrado(m))
                                ])
                            ),
                        ]
                    )
                )
            page.update()
        except Error as e:
            mostrar_snack(f"Error al cargar datos: {e}", ft.Colors.RED)
        finally:
            cursor.close()
            conexion.close()
            
            def cerrar_sesion(e):
                limpiar_formulario()
                mostrar_vista_login()

    def guardar_alumno(e):
        nonlocal alumno_seleccionado_matricula
        
        if not (txt_matricula.value and txt_apellido_p.value and txt_nombres.value and txt_curp.value):
            mostrar_snack("Por favor llena los campos obligatorios (*)", ft.Colors.ORANGE_700)
            return
        
        if len(txt_curp.value) != 18:
            mostrar_snack("La CURP debe tener exactamente 18 caracteres", ft.Colors.ORANGE_700)
            return
            
        if txt_telefono.value and (len(txt_telefono.value) != 10 or not txt_telefono.value.isdigit()):
            mostrar_snack("El teléfono debe tener 10 dígitos numéricos", ft.Colors.ORANGE_700)
            return

        nombre_foto_bd = ""
        if foto_path_temporal:
            nombre_foto_bd = guardar_imagen_local(foto_path_temporal)
        elif alumno_seleccionado_matricula:
            nombre_foto_bd = lbl_foto_ruta.value if lbl_foto_ruta.value != "No se ha seleccionado foto" else ""

        conexion = conectar_bd()
        if not conexion:
            return
        cursor = conexion.cursor()
        
        try:
            if alumno_seleccionado_matricula is None:
                query = """INSERT INTO alumnos (matricula, apellido_paterno, apellido_materno, nombres, 
                           curp, especialidad, telefono, ciudad_origen, estado, disciplinas, foto_perfil) 
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                valores = (
                    txt_matricula.value.strip(), txt_apellido_p.value.strip(), txt_apellido_m.value.strip(),
                    txt_nombres.value.strip(), txt_curp.value.strip(), txt_especialidad.value.strip(),
                    txt_telefono.value.strip(), txt_ciudad.value.strip(), drop_estado.value or "",
                    drop_disciplina.value or "Ninguna", nombre_foto_bd
                )
                cursor.execute(query, valores)
                mostrar_snack("Alumno registrado exitosamente")
            else:
                query = """UPDATE alumnos SET apellido_paterno=%s, apellido_materno=%s, nombres=%s, 
                           curp=%s, especialidad=%s, telefono=%s, ciudad_origen=%s, estado=%s, 
                           disciplinas=%s, foto_perfil=%s WHERE matricula=%s"""
                valores = (
                    txt_apellido_p.value.strip(), txt_apellido_m.value.strip(), txt_nombres.value.strip(),
                    txt_curp.value.strip(), txt_especialidad.value.strip(), txt_telefono.value.strip(),
                    txt_ciudad.value.strip(), drop_estado.value or "", drop_disciplina.value or "Ninguna",
                    nombre_foto_bd, alumno_seleccionado_matricula
                )
                cursor.execute(query, valores)
                mostrar_snack("Registro actualizado correctamente")
            
            conexion.commit()
            limpiar_formulario()
            cargar_alumnos()
        except Error as err:
            mostrar_snack(f"Error en Base de Datos: {err}", ft.Colors.RED)
        finally:
            cursor.close()
            conexion.close()

    def preparar_edicion(matricula):
        nonlocal alumno_seleccionado_matricula
        conexion = conectar_bd()
        if not conexion: 
            return
        cursor = conexion.cursor(dictionary=True)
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
                drop_estado.value = al['estado'] if al['estado'] in estados_mexico else None
                drop_disciplina.value = al['disciplinas']
                
                ruta_completa_foto = os.path.join(UPLOAD_DIR, al['foto_perfil']) if al['foto_perfil'] else ""
                if ruta_completa_foto and os.path.exists(ruta_completa_foto):
                    img_perfil.src = ruta_completa_foto
                else:
                    img_perfil.src = "https://via.placeholder.com/100"
                    lbl_foto_ruta.value = al['foto_perfil'] if al['foto_perfil'] else "No se ha seleccionado foto"
                
                btn_guardar.text = "Actualizar Cambios"
                btn_guardar.icon = ft.Icons.SAVE
                page.update()
        except Error as e:
            mostrar_snack(f"Error al cargar datos: {e}", ft.Colors.RED)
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
                mostrar_snack("Registro eliminado correctamente", ft.Colors.BLUE_GREY)
                limpiar_formulario()
                cargar_alumnos()
            except Error as ex:
                mostrar_snack(f"Error al eliminar: {ex}", ft.Colors.RED)
            finally:
                cursor.close()
                conexion.close()

        def cancelar_borrado(e):
            dialogo_confirmacion.open = False
            page.update()

        dialogo_confirmacion = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text(f"¿Deseas eliminar permanentemente la matrícula {matricula}?"),
            actions=[
                ft.TextButton("Sí, eliminar", on_click=proceder_borrado, style=ft.ButtonStyle(color=ft.Colors.RED)),
                ft.TextButton("Cancelar", on_click=cancelar_borrado)
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.overlay.append(dialogo_confirmacion)
        dialogo_confirmacion.open = True
        page.update()
        
        btn_guardar = ft.FilledButton(
        "Registrar Alumno",
        icon=ft.Icons.ADD,
        on_click=guardar_alumno
    )
        
    
    ft.IconButton(ft.Icons.LOGOUT, icon_color=ft.Colors.WHITE, tooltip="Cerrar Sesión", on_click=cerrar_sesion)
    def mostrar_vista_crud():
        page.controls.clear()
        
        header = ft.Container(
            content=ft.Row([
                ft.Text("Panel de Control Escolar (MySQL + Flet)", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.IconButton(ft.Icons.LOGOUT, icon_color=ft.Colors.WHITE, tooltip="Cerrar Sesión", on_click=cerrar_sesion)
            ], alignment=ft.MainAxisAlignment.BETWEEN),
            bgcolor=ft.Colors.BLUE_800, padding=15, border_radius=10
        )
        
        formulario = ft.Container(
            content=ft.Column([
                ft.Text("Datos del Alumno", size=18, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_900),
                txt_matricula,
                ft.Row([txt_apellido_p, txt_apellido_m]),
                txt_nombres,
                ft.Row([txt_curp, txt_especialidad]),
                ft.Row([txt_telefono, txt_ciudad]),
                ft.Row([drop_estado, drop_disciplina]),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                ft.Text("Fotografía de Perfil:", size=14, weight=ft.FontWeight.W_500),
                ft.Row([
                    img_perfil,
                    ft.Column([
                        ft.ElevatedButton("Buscar Imagen", icon=ft.Icons.IMAGE, on_click=lambda _: fp_cargar_foto.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE)),
                        lbl_foto_ruta
                    ])
                ]),
                ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                ft.Row([
                    btn_guardar,
                    ft.TextButton("Limpiar", icon=ft.Icons.CLEAR, on_click=lambda e: limpiar_formulario())
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            ], scroll=ft.ScrollMode.AUTO),
            padding=20, bgcolor=ft.Colors.BLUE_GREY_50, border_radius=12, expand=4
        )
        
        txt_buscar.on_change = lambda e: cargar_alumnos(txt_buscar.value)
        
        panel_tabla = ft.Container(
            content=ft.Column([
                ft.Text("Alumnos Registrados", size=18, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_900),
                ft.Row([txt_buscar, ft.IconButton(ft.Icons.REFRESH, on_click=lambda e: cargar_alumnos())]),
                ft.Divider(),
                ft.Column([tabla_alumnos], scroll=ft.ScrollMode.ALWAYS, expand=True)
            ]),
            padding=20, border=ft.Border.all(1, ft.Colors.BLUE_GREY_100), border_radius=12, expand=6
        )

        cuerpo = ft.Row([formulario, panel_tabla], spacing=20, expand=True)
        page.add(header, cuerpo)
        cargar_alumnos()
        
        

    def mostrar_vista_login():
        page.controls.clear()
        
        txt_user = ft.TextField(label="Nombre de Usuario", width=300, icon=ft.Icons.PERSON, border_radius=12)
        txt_pass = ft.TextField(label="Contraseña", width=300, password=True, can_reveal_password=True, icon=ft.Icons.LOCK, border_radius=12)
        lbl_error = ft.Text("", color=ft.Colors.RED_600, size=14)

        def intentar_ingreso(e):
            if verificar_login(txt_user.value, txt_pass.value):
                mostrar_vista_crud()
            else:
                lbl_error.value = "Usuario o contraseña incorrectos."
                page.update()

        card_login = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Icon(ft.Icons.ACCOUNT_CIRCLE, size=80, color=ft.Colors.BLUE_800),
                    ft.Text("Inicio de Sesión", size=22, weight=ft.FontWeight.BOLD),
                    ft.Text("Sistema de Gestión de Alumnos", size=14, color=ft.Colors.GREY_600),
                    ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                    txt_user,
                    txt_pass,
                    lbl_error,
                    ft.FilledButton("Ingresar", icon=ft.Icons.LOGIN, on_click=intentar_ingreso, width=300),
                    ft.Divider(height=10, color=ft.Colors.BLUE_800)
                ], 
                alignment=ft.MainAxisAlignment.CENTER, 
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
                ),
                padding=30, 
                width=360, 
                height=520  
            )
        )

        page.add(
            ft.Container(
                content=card_login, 
                alignment="center", 
                expand=True, 
                bgcolor=ft.Colors.BLUE_GREY_100
            )
        )
        page.update()
                
                
                
        # <-- Esto obliga a Flet a pintar el cuadro blanco
        
        def cerrar_sesion():
            limpiar_formulario()
            mostrar_vista_login()
        
        
        

    # Lanzamiento Inicial
    mostrar_vista_login()

if __name__ == "__main__":
    ft.run(main)

