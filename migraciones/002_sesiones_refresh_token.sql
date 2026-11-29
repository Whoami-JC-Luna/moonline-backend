-- 002 · Sesiones y refresh tokens
--
-- Permite revocar tokens: cerrar sesión, cerrar todas las sesiones y cambiar la
-- contraseña invalidan al momento los tokens de acceso de esas sesiones. Cada
-- refresh token es de un solo uso; reutilizar uno revoca la sesión entera.
-- Ver app/models/sesion.py y app/services/sesiones.py.
--
-- Solo crea tablas nuevas: no modifica ni borra datos existentes.
-- Tras aplicarla, las sesiones abiertas antes del cambio dejan de valer
-- (sus tokens no llevan el claim "sid") y los usuarios tendrán que volver a entrar.

CREATE TABLE Sesion (
    id_sesion   VARCHAR(32) NOT NULL,          -- UUID4 en hexadecimal; viaja en el JWT como "sid"
    id_usuario  INT         NOT NULL,
    creada      DATETIME    NOT NULL,          -- todas las fechas en UTC
    expira_max  DATETIME    NOT NULL,          -- duración absoluta (SESION_MAX_DIAS)
    ultimo_uso  DATETIME    NULL,
    revocada_en DATETIME    NULL,              -- NULL = activa
    PRIMARY KEY (id_sesion),
    KEY id_usuario (id_usuario),
    CONSTRAINT fk_sesion_usuario FOREIGN KEY (id_usuario) REFERENCES Usuario (id_usuario)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE RefreshToken (
    id_refresh INT         NOT NULL AUTO_INCREMENT,
    id_sesion  VARCHAR(32) NOT NULL,
    token_hash VARCHAR(64) NOT NULL,          -- SHA-256 del token; el token en claro nunca se guarda
    creado     DATETIME    NOT NULL,
    expira     DATETIME    NOT NULL,           -- inactividad máxima (REFRESH_EXPIRE_DIAS)
    usado_en   DATETIME    NULL,               -- NULL = no usado; si se reutiliza, se revoca la sesión
    PRIMARY KEY (id_refresh),
    UNIQUE KEY token_hash (token_hash),
    KEY id_sesion (id_sesion),
    CONSTRAINT fk_refresh_sesion FOREIGN KEY (id_sesion) REFERENCES Sesion (id_sesion) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
