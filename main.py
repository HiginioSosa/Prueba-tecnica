from fastapi import FastAPI, HTTPException, Query
import psycopg2
from psycopg2.extras import RealDictCursor

app = FastAPI(title="Toroto Geospatial API", version="1.0")

# Configuración de BD (debe coincidir con la Fase 1)
DB_CONFIG = {
    "host": "localhost",
    "database": "geospatial_interventions",
    "user": "toroto_admin",
    "password": "secure_password"
}

def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

@app.get("/api/interventions/nearest")
def get_nearest_neighbor(lat: float, lon: float):
    """¿Cuál es la intervención más cercana a este punto?"""
    query = """
        SELECT id, type, subtype, status, project_id, region, 
               ST_Y(location::geometry) as lat, ST_X(location::geometry) as lon,
               ST_Distance(location, ST_SetSRID(ST_MakePoint(%s, %s), 4326)) as distance_meters
        FROM interventions
        ORDER BY location <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326)
        LIMIT 1;
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                # Pasamos los parámetros (lon, lat) para la distancia y para el ordenamiento
                cur.execute(query, (lon, lat, lon, lat))
                result = cur.fetchone()
                if not result:
                    raise HTTPException(status_code=404, detail="No interventions found.")
                return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/interventions/radius")
def get_within_radius(lat: float, lon: float, radius_km: float = Query(..., gt=0)):
    """¿Qué intervenciones ocurrieron dentro de un radio de X km?"""
    radius_meters = radius_km * 1000
    query = """
        SELECT id, subtype, status, region, intervention_date
        FROM interventions
        WHERE ST_DWithin(location, ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s);
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, (lon, lat, radius_meters))
                results = cur.fetchall()
                return {"count": len(results), "interventions": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/interventions/area/{area_id}")
def get_within_area(area_id: str):
    """¿Cuántas intervenciones están dentro de una zona específica?"""
    query = """
        SELECT i.id, i.subtype, i.status
        FROM interventions i
        JOIN zones z ON ST_Contains(z.geom, i.location)
        WHERE z.area_id = %s;
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, (area_id,))
                results = cur.fetchall()
                return {"area_id": area_id, "count": len(results), "interventions": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))