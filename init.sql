-- Habilitar extensión espacial
CREATE EXTENSION IF NOT EXISTS postgis;

-- Tabla de Intervenciones
CREATE TABLE IF NOT EXISTS interventions (
    id VARCHAR(50) PRIMARY KEY,
    type VARCHAR(50),
    subtype VARCHAR(50),
    status VARCHAR(50),
    project_id VARCHAR(50),
    region VARCHAR(50),
    operator_id VARCHAR(50),
    priority VARCHAR(20),
    quality_score FLOAT,
    intervention_date DATE,
    -- Usamos GEOGRAPHY para cálculos de distancia en metros exactos
    location GEOGRAPHY(POINT, 4326),
    metrics JSONB,
    metadata JSONB
);

-- Tabla de Áreas (Polígonos)
CREATE TABLE IF NOT EXISTS zones (
    area_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100),
    geom GEOGRAPHY(POLYGON, 4326)
);

-- Índices espaciales GIST para optimización de queries
CREATE INDEX idx_interventions_location ON interventions USING GIST (location);
CREATE INDEX idx_zones_geom ON zones USING GIST (geom);