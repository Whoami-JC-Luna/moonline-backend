-- 001 · Evento.id_usuario
--
-- Antes, un evento solo tenía dueño a través de su asistente. Un evento creado sin
-- asistente quedaba sin propietario: se guardaba, pero el usuario no podía verlo ni
-- borrarlo. Con esta columna el evento pertenece siempre a un usuario y el asistente
-- pasa a ser opcional, igual que en la tabla Nota.
--
-- MySQL confirma cada ALTER TABLE por separado (no hay transacción): haz una copia
-- de seguridad antes de ejecutarlo.

-- 1. Columna nueva, de momento admite NULL para poder rellenarla
ALTER TABLE Evento ADD COLUMN id_usuario INT NULL AFTER id_asistente;

-- 2. Los eventos con asistente heredan el dueño del asistente
UPDATE Evento e
JOIN Asistente a ON a.id_asistente = e.id_asistente
SET e.id_usuario = a.id_usuario;

-- 3. Los eventos sin asistente no tienen dueño conocido y ya eran inaccesibles desde la API
DELETE FROM Evento WHERE id_usuario IS NULL;

-- 4. Ya rellena: obligatoria, indexada y con clave ajena (mismo esquema que Nota)
ALTER TABLE Evento
    MODIFY id_usuario INT NOT NULL,
    ADD INDEX id_usuario (id_usuario),
    ADD CONSTRAINT fk_evento_usuario FOREIGN KEY (id_usuario) REFERENCES Usuario (id_usuario);
