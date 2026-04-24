import json
import psycopg2
from psycopg2.extras import execute_values

# Configuración de conexión
DB_CONFIG = {
    "host": "localhost",
    "database": "geospatial_interventions",
    "user": "toroto_admin",
    "password": "secure_password"
}

def migrate():
    try:
        # 1. Leer JSON
        with open('geospatial_interventions_dataset.json', 'r') as f:
            data = json.load(f)

        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        # 2. Insertar Intervenciones
        intervention_query = """
            INSERT INTO interventions (id, type, subtype, status, project_id, region, operator_id, priority, quality_score, intervention_date, location, metrics, metadata)
            VALUES %s
        """
        
        itv_values = []
        for itv in data['interventions']:
            # Transformar lat/lon a formato WKT para PostGIS
            point = f"SRID=4326;POINT({itv['coordinates']['lon']} {itv['coordinates']['lat']})"
            itv_values.append((
                itv['id'], itv['type'], itv['subtype'], itv['status'], itv['project_id'],
                itv['region'], itv['operator_id'], itv['priority'], itv['quality_score'],
                itv['date'], point, json.dumps(itv['metrics']), json.dumps(itv['metadata'])
            ))

        execute_values(cur, intervention_query, itv_values)

        # 3. Insertar Áreas (Polígonos)
        for area in data['areas']:
            # Convertir la geometría GeoJSON a PostGIS
            geom_json = json.dumps(area['geometry'])
            cur.execute("""
                INSERT INTO zones (area_id, name, geom)
                VALUES (%s, %s, ST_GeomFromGeoJSON(%s)::geography)
            """, (area['area_id'], area['name'], geom_json))

        conn.commit()
        print(f"✅ Migración exitosa: {len(itv_values)} intervenciones y {len(data['areas'])} zonas cargadas.")

    except Exception as e:
        print(f"❌ Error en la migración: {e}")
    finally:
        if conn: cur.close(); conn.close()

if __name__ == "__main__":
    migrate()