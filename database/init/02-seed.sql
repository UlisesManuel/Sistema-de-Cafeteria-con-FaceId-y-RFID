-- Roles del sistema
INSERT INTO roles (nombre)
VALUES
    ('ADMINISTRADOR'),
    ('SISTEMAS'),
    ('CAFETERIA')
ON CONFLICT DO NOTHING;

-- Cafeterías
INSERT INTO cafeterias (nombre)
VALUES
    ('Cafetería 1'),
    ('Cafetería 2')
ON CONFLICT DO NOTHING;