-- 1. Crear la base de datos correcta
CREATE DATABASE IF NOT EXISTS sistema_alumnos;
USE sistema_alumnos;

-- 2. Crear la tabla de usuarios con los tipos de datos correctos
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario VARCHAR(50) NOT NULL,
    contrasena VARCHAR(255) NOT NULL
);

-- 3. Crear la tabla de alumnos
CREATE TABLE IF NOT EXISTS alumnos (
    matricula VARCHAR(20) PRIMARY KEY,
    apellido_paterno VARCHAR(50) NOT NULL,
    apellido_materno VARCHAR(50),
    nombres VARCHAR(50) NOT NULL,
    curp VARCHAR(18) NOT NULL,
    especialidad VARCHAR(100),
    telefono VARCHAR(10),
    ciudad_origen VARCHAR(100),
    estado VARCHAR(50),
    disciplinas VARCHAR(50),
    foto_perfil VARCHAR(255)
);

-- 4. Insertar el usuario administrador (usuario: admin | contraseña cifrada: 123456)
INSERT INTO usuarios (usuario, contrasena) 
VALUES ('admin', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92');