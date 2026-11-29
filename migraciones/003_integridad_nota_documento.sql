-- 003 · Integridad de Nota y Documento
--
-- Alinea la base de datos con los modelos:
-- - Nota.id_usuario pasa a tener clave ajena: la base de datos garantiza que el dueño existe.
-- - Las fechas de creación, actualización y subida pasan a ser obligatorias.
--
-- No modifica datos. Antes de aplicarla, estas consultas deben devolver 0:
--   SELECT COUNT(*) FROM Nota WHERE fecha_creacion IS NULL OR fecha_actualizacion IS NULL;
--   SELECT COUNT(*) FROM Nota n LEFT JOIN Usuario u ON u.id_usuario = n.id_usuario WHERE u.id_usuario IS NULL;
--   SELECT COUNT(*) FROM Documento WHERE fecha_subida IS NULL;

ALTER TABLE Nota
    MODIFY fecha_creacion DATETIME NOT NULL,
    MODIFY fecha_actualizacion DATETIME NOT NULL,
    ADD CONSTRAINT fk_nota_usuario FOREIGN KEY (id_usuario) REFERENCES Usuario (id_usuario);

ALTER TABLE Documento
    MODIFY fecha_subida DATETIME NOT NULL;
