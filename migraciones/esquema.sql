-- Esquema completo de la base de datos de MoonLine (MySQL 8).
-- Generado desde app/models con scripts/generar_esquema.py: no editar a mano.
--
-- Para una base de datos nueva:  mysql -u USUARIO -p NOMBRE_BD < migraciones/esquema.sql
-- Para actualizar una existente, aplicar en orden las migraciones numeradas.


CREATE TABLE `Etiqueta` (
    id_etiqueta INTEGER NOT NULL AUTO_INCREMENT,
    nombre VARCHAR(100),
    PRIMARY KEY (id_etiqueta)
);

CREATE TABLE `Usuario` (
    id_usuario INTEGER NOT NULL AUTO_INCREMENT,
    nombre_usuario VARCHAR(100),
    nombre VARCHAR(50),
    apellido VARCHAR(50),
    email VARCHAR(100),
    password VARCHAR(255),
    fecha_nacimiento DATE,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    verificado TINYINT(1) DEFAULT '0',
    codigo_verificacion VARCHAR(100),
    ultimo_login DATETIME,
    rol VARCHAR(20) DEFAULT 'USER',
    avatar_url TEXT,
    biografia TEXT,
    PRIMARY KEY (id_usuario)
);
CREATE UNIQUE INDEX email ON `Usuario` (email);
CREATE UNIQUE INDEX nombre_usuario ON `Usuario` (nombre_usuario);

CREATE TABLE `Asistente` (
    id_asistente INTEGER NOT NULL AUTO_INCREMENT,
    nombre VARCHAR(100),
    id_usuario INTEGER,
    PRIMARY KEY (id_asistente),
    CONSTRAINT `Asistente_ibfk_1` FOREIGN KEY(id_usuario) REFERENCES `Usuario` (id_usuario)
);
CREATE INDEX id_usuario ON `Asistente` (id_usuario);

CREATE TABLE `Sesion` (
    id_sesion VARCHAR(32) NOT NULL,
    id_usuario INTEGER NOT NULL,
    creada DATETIME NOT NULL,
    expira_max DATETIME NOT NULL,
    ultimo_uso DATETIME,
    revocada_en DATETIME,
    PRIMARY KEY (id_sesion),
    CONSTRAINT fk_sesion_usuario FOREIGN KEY(id_usuario) REFERENCES `Usuario` (id_usuario)
);
CREATE INDEX id_usuario ON `Sesion` (id_usuario);

CREATE TABLE `ConfiguracionAsistente` (
    id_config INTEGER NOT NULL AUTO_INCREMENT,
    prompt_personalidad TEXT,
    id_asistente INTEGER,
    PRIMARY KEY (id_config),
    CONSTRAINT `ConfiguracionAsistente_ibfk_1` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente)
);
CREATE UNIQUE INDEX id_asistente ON `ConfiguracionAsistente` (id_asistente);

CREATE TABLE `Documento` (
    id_documento INTEGER NOT NULL AUTO_INCREMENT,
    titulo VARCHAR(200),
    ruta TEXT,
    id_asistente INTEGER,
    fecha_subida DATETIME NOT NULL,
    tamano INTEGER,
    PRIMARY KEY (id_documento),
    CONSTRAINT `Documento_ibfk_1` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente)
);
CREATE INDEX id_asistente ON `Documento` (id_asistente);

CREATE TABLE `Evento` (
    id_evento INTEGER NOT NULL AUTO_INCREMENT,
    titulo VARCHAR(200),
    descripcion TEXT,
    hora TIME,
    fecha DATETIME,
    id_asistente INTEGER,
    id_usuario INTEGER NOT NULL,
    PRIMARY KEY (id_evento),
    CONSTRAINT `Evento_ibfk_1` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente),
    CONSTRAINT fk_evento_usuario FOREIGN KEY(id_usuario) REFERENCES `Usuario` (id_usuario)
);
CREATE INDEX id_asistente ON `Evento` (id_asistente);
CREATE INDEX id_usuario ON `Evento` (id_usuario);

CREATE TABLE `Historial` (
    id_historial INTEGER NOT NULL AUTO_INCREMENT,
    contenido TEXT,
    fecha DATETIME,
    id_asistente INTEGER,
    PRIMARY KEY (id_historial),
    CONSTRAINT `Historial_ibfk_1` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente)
);
CREATE INDEX id_asistente ON `Historial` (id_asistente);

CREATE TABLE `Integracion` (
    id_integracion INTEGER NOT NULL AUTO_INCREMENT,
    tipo VARCHAR(100),
    token TEXT,
    id_asistente INTEGER,
    PRIMARY KEY (id_integracion),
    CONSTRAINT `Integracion_ibfk_1` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente)
);
CREATE INDEX id_asistente ON `Integracion` (id_asistente);

CREATE TABLE `MensajeChat` (
    id_mensaje INTEGER NOT NULL AUTO_INCREMENT,
    contenido TEXT,
    fecha DATETIME,
    remitente VARCHAR(20) NOT NULL,
    id_asistente INTEGER,
    PRIMARY KEY (id_mensaje),
    CONSTRAINT `MensajeChat_ibfk_1` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente)
);
CREATE INDEX id_asistente ON `MensajeChat` (id_asistente);

CREATE TABLE `Nota` (
    id_nota INTEGER NOT NULL AUTO_INCREMENT,
    contenido TEXT,
    id_asistente INTEGER,
    id_usuario INTEGER NOT NULL,
    fecha_creacion DATETIME NOT NULL,
    fecha_actualizacion DATETIME NOT NULL,
    PRIMARY KEY (id_nota),
    CONSTRAINT `Nota_ibfk_1` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente),
    CONSTRAINT fk_nota_usuario FOREIGN KEY(id_usuario) REFERENCES `Usuario` (id_usuario)
);
CREATE INDEX id_asistente ON `Nota` (id_asistente);
CREATE INDEX id_usuario ON `Nota` (id_usuario);

CREATE TABLE `RefreshToken` (
    id_refresh INTEGER NOT NULL AUTO_INCREMENT,
    id_sesion VARCHAR(32) NOT NULL,
    token_hash VARCHAR(64) NOT NULL,
    creado DATETIME NOT NULL,
    expira DATETIME NOT NULL,
    usado_en DATETIME,
    PRIMARY KEY (id_refresh),
    CONSTRAINT fk_refresh_sesion FOREIGN KEY(id_sesion) REFERENCES `Sesion` (id_sesion) ON DELETE CASCADE
);
CREATE INDEX id_sesion ON `RefreshToken` (id_sesion);
CREATE UNIQUE INDEX token_hash ON `RefreshToken` (token_hash);

CREATE TABLE `Tarea` (
    id_tarea INTEGER NOT NULL AUTO_INCREMENT,
    id_usuario INTEGER NOT NULL,
    id_asistente INTEGER,
    titulo VARCHAR(150) NOT NULL,
    descripcion TEXT,
    estado VARCHAR(20),
    prioridad VARCHAR(10),
    fecha_limite DATE,
    fecha_creacion DATETIME,
    fecha_actualizacion DATETIME,
    PRIMARY KEY (id_tarea),
    FOREIGN KEY(id_usuario) REFERENCES `Usuario` (id_usuario),
    FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente)
);

CREATE TABLE `UsoIA` (
    id_uso INTEGER NOT NULL AUTO_INCREMENT,
    id_usuario INTEGER NOT NULL,
    id_asistente INTEGER,
    fecha DATETIME NOT NULL,
    tokens_prompt INTEGER NOT NULL,
    tokens_completion INTEGER NOT NULL,
    tokens_total INTEGER NOT NULL,
    PRIMARY KEY (id_uso),
    CONSTRAINT `UsoIA_ibfk_1` FOREIGN KEY(id_usuario) REFERENCES `Usuario` (id_usuario),
    CONSTRAINT `UsoIA_ibfk_2` FOREIGN KEY(id_asistente) REFERENCES `Asistente` (id_asistente)
);
CREATE INDEX id_asistente ON `UsoIA` (id_asistente);
CREATE INDEX id_usuario ON `UsoIA` (id_usuario);

CREATE TABLE `Documento_Etiqueta` (
    id_documento INTEGER NOT NULL,
    id_etiqueta INTEGER NOT NULL,
    PRIMARY KEY (id_documento, id_etiqueta),
    CONSTRAINT `Documento_Etiqueta_ibfk_1` FOREIGN KEY(id_documento) REFERENCES `Documento` (id_documento),
    CONSTRAINT `Documento_Etiqueta_ibfk_2` FOREIGN KEY(id_etiqueta) REFERENCES `Etiqueta` (id_etiqueta)
);
CREATE INDEX id_etiqueta ON `Documento_Etiqueta` (id_etiqueta);

CREATE TABLE `Nota_Etiqueta` (
    id_nota INTEGER NOT NULL,
    id_etiqueta INTEGER NOT NULL,
    PRIMARY KEY (id_nota, id_etiqueta),
    CONSTRAINT `Nota_Etiqueta_ibfk_2` FOREIGN KEY(id_etiqueta) REFERENCES `Etiqueta` (id_etiqueta),
    CONSTRAINT `Nota_Etiqueta_ibfk_1` FOREIGN KEY(id_nota) REFERENCES `Nota` (id_nota)
);
CREATE INDEX id_etiqueta ON `Nota_Etiqueta` (id_etiqueta);
