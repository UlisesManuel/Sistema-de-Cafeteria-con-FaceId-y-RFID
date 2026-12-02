--SISTEMA DE ASISTENCIA DE CAFETERÍAS
-- PostgreSQL 16

CREATE EXTENSION IF NOT EXISTS btree_gist;

-- 1. CATÁLOGOS
CREATE TABLE cafeterias (
    id          SMALLSERIAL PRIMARY KEY,
    nombre      VARCHAR(80) NOT NULL UNIQUE,
    activa      BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE semestres (
    id            SERIAL PRIMARY KEY,
    clave         VARCHAR(20) NOT NULL UNIQUE,
    fecha_inicio  DATE NOT NULL,
    fecha_fin     DATE NOT NULL,
    max_faltas    SMALLINT NOT NULL DEFAULT 6 CHECK (max_faltas > 0),
    activo        BOOLEAN NOT NULL DEFAULT FALSE,
    creado_en     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (fecha_fin >= fecha_inicio),
    EXCLUDE USING gist (daterange(fecha_inicio, fecha_fin, '[]') WITH &&)
);

CREATE UNIQUE INDEX uq_un_semestre_activo
    ON semestres (activo) WHERE activo = TRUE;

CREATE TABLE turnos_servicio (
    id            SERIAL PRIMARY KEY,
    cafeteria_id  SMALLINT NOT NULL REFERENCES cafeterias(id),
    tipo_comida   VARCHAR(10) NOT NULL
                  CHECK (tipo_comida IN ('ALMUERZO', 'COMIDA')),
    hora_inicio   TIME NOT NULL,
    hora_fin      TIME NOT NULL,
    activo        BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (cafeteria_id, tipo_comida),
    CHECK (hora_fin > hora_inicio)
);

CREATE TABLE dias_no_laborables (
    id            SERIAL PRIMARY KEY,
    fecha         DATE NOT NULL,
    motivo        VARCHAR(150) NOT NULL,
    cafeteria_id  SMALLINT REFERENCES cafeterias(id),
    -- cafeteria_id NULL significa que no hay servicio en ninguna cafetería.
    creado_en     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_dia_no_laborable_global
    ON dias_no_laborables (fecha) WHERE cafeteria_id IS NULL;

CREATE UNIQUE INDEX uq_dia_no_laborable_cafeteria
    ON dias_no_laborables (fecha, cafeteria_id)
    WHERE cafeteria_id IS NOT NULL;

-- 2. USUARIOS Y ROLES DEL SISTEMA
CREATE TABLE roles (
    id           SMALLSERIAL PRIMARY KEY,
    nombre       VARCHAR(40) NOT NULL UNIQUE,
    descripcion  VARCHAR(180)
);

CREATE TABLE usuarios (
    id              SERIAL PRIMARY KEY,
    rol_id          SMALLINT NOT NULL REFERENCES roles(id),
    cafeteria_id    SMALLINT REFERENCES cafeterias(id),
    username        VARCHAR(60) NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    password_hash   TEXT NOT NULL,
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION actualizar_timestamp()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.actualizado_en := NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_usuarios_actualizado
BEFORE UPDATE ON usuarios
FOR EACH ROW EXECUTE FUNCTION actualizar_timestamp();

-- 3. BENEFICIARIOS, TARJETAS RFID Y ROSTROS
CREATE TABLE alumnos (
    id              SERIAL PRIMARY KEY,
    matricula       VARCHAR(30) NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    carrera         VARCHAR(120) NOT NULL,
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_alumnos_actualizado
BEFORE UPDATE ON alumnos
FOR EACH ROW EXECUTE FUNCTION actualizar_timestamp();

CREATE TABLE alumno_tarjetas (
    id              SERIAL PRIMARY KEY,
    alumno_id       INT NOT NULL REFERENCES alumnos(id) ON DELETE CASCADE,
    uid_rfid        VARCHAR(64) NOT NULL
                    CHECK (uid_rfid = BTRIM(uid_rfid) AND uid_rfid <> ''),
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    asignada_en     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    desactivada_en  TIMESTAMPTZ,
    UNIQUE (id, alumno_id),
    CHECK (
        (activa = TRUE AND desactivada_en IS NULL)
        OR
        (activa = FALSE AND desactivada_en IS NOT NULL)
    )
);


CREATE UNIQUE INDEX uq_tarjeta_uid_activo
    ON alumno_tarjetas (uid_rfid) WHERE activa = TRUE;


CREATE UNIQUE INDEX uq_tarjeta_activa_por_alumno
    ON alumno_tarjetas (alumno_id) WHERE activa = TRUE;

CREATE TABLE alumno_rostros (
    id              SERIAL PRIMARY KEY,
    alumno_id       INT NOT NULL REFERENCES alumnos(id) ON DELETE CASCADE,
    ruta_archivo    TEXT NOT NULL UNIQUE,
    sha256          CHAR(64) NOT NULL
                    CHECK (sha256 ~ '^[a-fA-F0-9]{64}$'),
    encoding        BYTEA NOT NULL
                    CHECK (OCTET_LENGTH(encoding) = 1024),
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rostros_alumno_activo
    ON alumno_rostros (alumno_id) WHERE activo = TRUE;

-- 4. INSCRIPCIÓN DEL BENEFICIARIO EN UN SEMESTRE
CREATE TABLE inscripciones_cafeteria (
    id            SERIAL PRIMARY KEY,
    alumno_id     INT NOT NULL REFERENCES alumnos(id),
    semestre_id   INT NOT NULL REFERENCES semestres(id),
    cafeteria_id  SMALLINT NOT NULL REFERENCES cafeterias(id),
    estado        VARCHAR(10) NOT NULL DEFAULT 'ACTIVO'
                  CHECK (estado IN ('ACTIVO', 'BAJA')),
    fecha_baja    TIMESTAMPTZ,
    motivo_baja   VARCHAR(150),
    creado_en     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (alumno_id, semestre_id),
    UNIQUE (id, alumno_id),
    CHECK (
        (estado = 'ACTIVO' AND fecha_baja IS NULL)
        OR
        (estado = 'BAJA' AND fecha_baja IS NOT NULL)
    )
);

CREATE INDEX idx_inscripciones_semestre_cafeteria
    ON inscripciones_cafeteria (semestre_id, cafeteria_id);

-- 5. ASISTENCIAS
CREATE TABLE asistencias (
    id                 BIGSERIAL PRIMARY KEY,
    inscripcion_id     INT NOT NULL,
    alumno_id          INT NOT NULL,
    cafeteria_id       SMALLINT NOT NULL REFERENCES cafeterias(id),
    tarjeta_id         INT NOT NULL,
    fecha_comida       DATE NOT NULL
                       DEFAULT ((NOW() AT TIME ZONE 'America/Mexico_City')::DATE),
    tipo_comida        VARCHAR(10) NOT NULL
                       CHECK (tipo_comida IN ('ALMUERZO', 'COMIDA')),
    distancia_facial   NUMERIC(6,4) NOT NULL CHECK (distancia_facial >= 0),
    registrado_en      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Evita registrar dos veces el mismo servicio para una inscripción.
    UNIQUE (inscripcion_id, fecha_comida, tipo_comida),

    FOREIGN KEY (inscripcion_id, alumno_id)
        REFERENCES inscripciones_cafeteria (id, alumno_id),

    FOREIGN KEY (tarjeta_id, alumno_id)
        REFERENCES alumno_tarjetas (id, alumno_id),

    CHECK (EXTRACT(ISODOW FROM fecha_comida) BETWEEN 1 AND 5)
);

CREATE INDEX idx_asistencias_fecha_cafeteria
    ON asistencias (fecha_comida, cafeteria_id, tipo_comida);

CREATE INDEX idx_asistencias_alumno
    ON asistencias (alumno_id, fecha_comida DESC);

-- 6. FALTAS
CREATE TABLE faltas (
    id                    BIGSERIAL PRIMARY KEY,
    inscripcion_id        INT NOT NULL REFERENCES inscripciones_cafeteria(id),
    fecha_comida          DATE NOT NULL,
    tipo_comida           VARCHAR(10) NOT NULL
                          CHECK (tipo_comida IN ('ALMUERZO', 'COMIDA')),
    justificada           BOOLEAN NOT NULL DEFAULT FALSE,
    motivo_justificacion  VARCHAR(150),
    justificada_en        TIMESTAMPTZ,
    UNIQUE (inscripcion_id, fecha_comida, tipo_comida),
    CHECK (EXTRACT(ISODOW FROM fecha_comida) BETWEEN 1 AND 5),
    CHECK (
        (justificada = FALSE AND motivo_justificacion IS NULL
                             AND justificada_en IS NULL)
        OR
        (justificada = TRUE AND motivo_justificacion IS NOT NULL
                            AND justificada_en IS NOT NULL)
    )
);

CREATE INDEX idx_faltas_inscripcion
    ON faltas (inscripcion_id, fecha_comida);

-- 7. FUNCIONES DE VALIDACIÓN
CREATE OR REPLACE FUNCTION hay_servicio(
    p_fecha DATE,
    p_cafeteria SMALLINT
)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
AS $$
    SELECT
        EXTRACT(ISODOW FROM p_fecha) BETWEEN 1 AND 5
        AND NOT EXISTS (
            SELECT 1
            FROM dias_no_laborables d
            WHERE d.fecha = p_fecha
              AND (d.cafeteria_id IS NULL OR d.cafeteria_id = p_cafeteria)
        );
$$;

-- Validar la asistencia antes de insertarla.
CREATE OR REPLACE FUNCTION validar_asistencia()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_inscripcion inscripciones_cafeteria%ROWTYPE;
    v_semestre    semestres%ROWTYPE;
    v_turno       turnos_servicio%ROWTYPE;
    v_alumno_activo BOOLEAN;
    v_hora        TIME;
BEGIN
    SELECT *
      INTO v_inscripcion
      FROM inscripciones_cafeteria
     WHERE id = NEW.inscripcion_id
     FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'La inscripción no existe';
    END IF;

    SELECT * INTO v_semestre
      FROM semestres
     WHERE id = v_inscripcion.semestre_id;

    SELECT activo INTO v_alumno_activo
      FROM alumnos
     WHERE id = NEW.alumno_id;

    IF v_inscripcion.estado <> 'ACTIVO' THEN
        RAISE EXCEPTION 'El beneficiario tiene la inscripción dada de baja';
    END IF;

    IF NOT v_alumno_activo THEN
        RAISE EXCEPTION 'El beneficiario está inactivo';
    END IF;

    IF NOT v_semestre.activo THEN
        RAISE EXCEPTION 'El semestre no está activo';
    END IF;

    IF NEW.fecha_comida NOT BETWEEN v_semestre.fecha_inicio AND v_semestre.fecha_fin THEN
        RAISE EXCEPTION 'La fecha está fuera del periodo del semestre';
    END IF;

    IF NEW.cafeteria_id <> v_inscripcion.cafeteria_id THEN
        RAISE EXCEPTION 'El beneficiario no está asignado a esta cafetería';
    END IF;

    IF NOT hay_servicio(NEW.fecha_comida, NEW.cafeteria_id) THEN
        RAISE EXCEPTION 'No hay servicio en esta fecha';
    END IF;

    IF NEW.fecha_comida <>
       (NEW.registrado_en AT TIME ZONE 'America/Mexico_City')::DATE THEN
        RAISE EXCEPTION 'La asistencia debe registrarse en la fecha actual';
    END IF;

    IF NOT EXISTS (
        SELECT 1
          FROM alumno_tarjetas t
         WHERE t.id = NEW.tarjeta_id
           AND t.alumno_id = NEW.alumno_id
           AND t.activa = TRUE
           AND t.asignada_en <= NEW.registrado_en
    ) THEN
        RAISE EXCEPTION 'La tarjeta no está activa o no pertenece al beneficiario';
    END IF;

    SELECT *
      INTO v_turno
      FROM turnos_servicio
     WHERE cafeteria_id = NEW.cafeteria_id
       AND tipo_comida = NEW.tipo_comida
       AND activo = TRUE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'No existe un horario activo para este servicio';
    END IF;

    v_hora := (NEW.registrado_en AT TIME ZONE 'America/Mexico_City')::TIME;

    IF v_hora NOT BETWEEN v_turno.hora_inicio AND v_turno.hora_fin THEN
        RAISE EXCEPTION 'La asistencia está fuera del horario del servicio';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM faltas f
         WHERE f.inscripcion_id = NEW.inscripcion_id
           AND f.fecha_comida = NEW.fecha_comida
           AND f.tipo_comida = NEW.tipo_comida
    ) THEN
        RAISE EXCEPTION 'Ya existe una falta para este servicio';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_asistencia
BEFORE INSERT ON asistencias
FOR EACH ROW EXECUTE FUNCTION validar_asistencia();

-- Validar faltas y serializar operaciones por inscripción.
CREATE OR REPLACE FUNCTION validar_falta()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_inscripcion inscripciones_cafeteria%ROWTYPE;
    v_semestre    semestres%ROWTYPE;
BEGIN
    SELECT *
      INTO v_inscripcion
      FROM inscripciones_cafeteria
     WHERE id = NEW.inscripcion_id
     FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'La inscripción no existe';
    END IF;

    SELECT * INTO v_semestre
      FROM semestres
     WHERE id = v_inscripcion.semestre_id;

    IF v_inscripcion.estado <> 'ACTIVO' THEN
        RAISE EXCEPTION 'No se pueden registrar faltas a una inscripción inactiva';
    END IF;

    IF NEW.fecha_comida NOT BETWEEN v_semestre.fecha_inicio AND v_semestre.fecha_fin THEN
        RAISE EXCEPTION 'La fecha está fuera del semestre';
    END IF;

    IF NOT hay_servicio(NEW.fecha_comida, v_inscripcion.cafeteria_id) THEN
        RAISE EXCEPTION 'No hubo servicio en esa fecha';
    END IF;

    IF NEW.fecha_comida > (NOW() AT TIME ZONE 'America/Mexico_City')::DATE THEN
        RAISE EXCEPTION 'No se pueden registrar faltas futuras';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM asistencias a
         WHERE a.inscripcion_id = NEW.inscripcion_id
           AND a.fecha_comida = NEW.fecha_comida
           AND a.tipo_comida = NEW.tipo_comida
    ) THEN
        RAISE EXCEPTION 'El beneficiario ya tiene asistencia en ese servicio';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_falta
BEFORE INSERT ON faltas
FOR EACH ROW EXECUTE FUNCTION validar_falta();

-- Dar de baja automáticamente al alcanzar el límite de faltas no justificadas.
CREATE OR REPLACE FUNCTION evaluar_baja_por_faltas()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_max_faltas INT;
    v_total_faltas INT;
BEGIN
    SELECT s.max_faltas
      INTO v_max_faltas
      FROM inscripciones_cafeteria ic
      JOIN semestres s ON s.id = ic.semestre_id
     WHERE ic.id = NEW.inscripcion_id
       AND ic.estado = 'ACTIVO'
     FOR UPDATE OF ic;

    IF NOT FOUND THEN
        RETURN NULL;
    END IF;

    SELECT COUNT(*)
      INTO v_total_faltas
      FROM faltas
     WHERE inscripcion_id = NEW.inscripcion_id
       AND justificada = FALSE;

    IF v_total_faltas >= v_max_faltas THEN
        UPDATE inscripciones_cafeteria
           SET estado = 'BAJA',
               fecha_baja = NOW(),
               motivo_baja = 'Baja automática por límite de faltas'
         WHERE id = NEW.inscripcion_id
           AND estado = 'ACTIVO';
    END IF;

    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_baja_automatica
AFTER INSERT ON faltas
FOR EACH ROW EXECUTE FUNCTION evaluar_baja_por_faltas();

-- Si se justifica una falta, recalcular el límite.
-- La reactivación de una inscripción dada de baja queda a decisión del administrador.
CREATE OR REPLACE FUNCTION actualizar_justificacion()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.justificada = TRUE AND OLD.justificada = FALSE THEN
        NEW.justificada_en := NOW();
    ELSIF NEW.justificada = FALSE THEN
        NEW.motivo_justificacion := NULL;
        NEW.justificada_en := NULL;
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_actualizar_justificacion
BEFORE UPDATE OF justificada ON faltas
FOR EACH ROW EXECUTE FUNCTION actualizar_justificacion();

-- 8. FUNCIÓN PARA GENERAR FALTAS AL CERRAR UN TURNO
-- Debe ejecutarse desde el backend al finalizar el horario del servicio.
-- Es idempotente: no duplica faltas ni genera falta si ya existe asistencia.
CREATE OR REPLACE FUNCTION generar_faltas(
    p_fecha DATE,
    p_tipo_comida VARCHAR(10),
    p_cafeteria SMALLINT
)
RETURNS INT
LANGUAGE plpgsql
AS $$
DECLARE
    v_hora_fin TIME;
    v_ahora_local TIMESTAMP;
    v_insertadas INT;
BEGIN
    IF p_tipo_comida NOT IN ('ALMUERZO', 'COMIDA') THEN
        RAISE EXCEPTION 'Tipo de comida no válido';
    END IF;

    IF NOT hay_servicio(p_fecha, p_cafeteria) THEN
        RETURN 0;
    END IF;

    SELECT hora_fin
      INTO v_hora_fin
      FROM turnos_servicio
     WHERE cafeteria_id = p_cafeteria
       AND tipo_comida = p_tipo_comida
       AND activo = TRUE;

    IF NOT FOUND THEN
        RETURN 0;
    END IF;

    v_ahora_local := NOW() AT TIME ZONE 'America/Mexico_City';

    IF p_fecha > v_ahora_local::DATE
       OR (p_fecha = v_ahora_local::DATE AND v_ahora_local::TIME <= v_hora_fin) THEN
        RAISE EXCEPTION 'El turno todavía no termina';
    END IF;

    INSERT INTO faltas (inscripcion_id, fecha_comida, tipo_comida)
    SELECT ic.id, p_fecha, p_tipo_comida
      FROM inscripciones_cafeteria ic
      JOIN semestres s ON s.id = ic.semestre_id
      JOIN alumnos a ON a.id = ic.alumno_id
     WHERE ic.cafeteria_id = p_cafeteria
       AND ic.estado = 'ACTIVO'
       AND a.activo = TRUE
       AND s.activo = TRUE
       AND p_fecha BETWEEN s.fecha_inicio AND s.fecha_fin
       AND (ic.creado_en AT TIME ZONE 'America/Mexico_City')::DATE <= p_fecha
       AND NOT EXISTS (
           SELECT 1
             FROM asistencias x
            WHERE x.inscripcion_id = ic.id
              AND x.fecha_comida = p_fecha
              AND x.tipo_comida = p_tipo_comida
       )
    ON CONFLICT (inscripcion_id, fecha_comida, tipo_comida) DO NOTHING;

    GET DIAGNOSTICS v_insertadas = ROW_COUNT;
    RETURN v_insertadas;
END;
$$;

-- 9. VISTA DE RESUMEN DE FALTAS POR BENEFICIARIO E INSCRIPCIÓN
CREATE VIEW v_resumen_faltas AS
SELECT
    ic.id AS inscripcion_id,
    ic.alumno_id,
    ic.semestre_id,
    ic.estado,
    s.max_faltas,
    COUNT(f.id) AS faltas_totales,
    COUNT(f.id) FILTER (WHERE f.justificada = FALSE) AS faltas_no_justificadas,
    GREATEST(
        s.max_faltas - COUNT(f.id) FILTER (WHERE f.justificada = FALSE),
        0
    ) AS faltas_restantes
FROM inscripciones_cafeteria ic
JOIN semestres s ON s.id = ic.semestre_id
LEFT JOIN faltas f ON f.inscripcion_id = ic.id
GROUP BY ic.id, ic.alumno_id, ic.semestre_id, ic.estado, s.max_faltas;

-- Fin del esquema.
