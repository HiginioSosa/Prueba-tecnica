# Prueba Técnica - Software Engineer Geoespacial (Toroto)

## 📌 Descripción del Proyecto

Este repositorio contiene la resolución de la prueba técnica para el diseño e implementación de un sistema de datos geoespaciales. El proyecto se estructura en tres fases principales que abarcan desde la persistencia de datos espaciales y el desarrollo de una API, hasta el diseño arquitectónico de una capa inteligente (IA) para consultas en lenguaje natural.

El objetivo principal es demostrar un enfoque robusto, escalable y seguro para el manejo de geometrías (puntos y polígonos) y la integración de modelos de lenguaje en entornos productivos.

## 🏗 Arquitectura del Sistema

La solución está construida bajo un enfoque de **Separación de Preocupaciones (Separation of Concerns)**, utilizando las siguientes tecnologías:

* **Base de Datos:** PostgreSQL + PostGIS (Dockerizado).
* **Backend / API:** FastAPI (Python) para un enrutamiento rápido, asíncrono y fuertemente tipado.
* **Orquestación IA (Diseño):** Arquitectura basada en *Tool Use / Function Calling* con LLMs.

### Diagrama de Flujo y Arquitectura

```mermaid
graph TD
    subgraph Frontend
        User((Usuario))
        UI[Interfaz Cliente]
    end

    subgraph Capa de Orquestación API
        API[FastAPI Backend\nOrquestador Central]
        Tools[Tool Definitions\nJSON Schema]
        Routes[Rutas Espaciales\nNearest, Radius, Area]
    end

    subgraph Inteligencia Artificial
        LLM{LLM\nMotor de Razonamiento}
    end

    subgraph Capa de Datos Geoespaciales
        DB[(PostgreSQL + PostGIS)]
        GiST[Índices GiST\nR-Tree]
    end

    User -- "1. Pregunta natural" --> UI
    UI -- "Request HTTP" --> API
    API -- "2. Prompt + Tools" --> LLM
    LLM -. "3. Extrae params" .-> API
    API -- "4. Ejecuta Query SQL" --> DB
    DB -- "5. Retorna Datos Crudos" --> API
    API -- "6. Inyecta contexto" --> LLM
    LLM -. "7. Sintetiza respuesta" .-> API
    API -- "8. Respuesta final" --> UI

    DB -.- GiST
    API --- Tools
    API --- Routes
```

---

## 🚀 Fase 1: Base de Datos e Ingesta de Datos

Se optó por **PostgreSQL con la extensión PostGIS** por ser el estándar de la industria para datos espaciales y garantizar precisión analítica sobre la esfera terrestre.

### Esquema Entidad-Relación (ERD)

```mermaid
erDiagram
    INTERVENTIONS {
        varchar(50) id PK
        varchar(50) type
        varchar(50) subtype
        varchar(50) status
        varchar(50) project_id
        varchar(50) region
        varchar(50) operator_id
        varchar(20) priority
        float quality_score
        date intervention_date
        GEOGRAPHY location "POINT(4326) - Indexed"
        jsonb metrics
        jsonb metadata
    }
    ZONES {
        varchar(50) area_id PK
        varchar(100) name
        GEOGRAPHY geom "POLYGON(4326) - Indexed"
    }
    
    INTERVENTIONS }o--o| ZONES : "ST_Contains(geom, location)"
```

### Decisiones Técnicas Clave:
1.  **Tipos de Datos:** Se utilizó el tipo `GEOGRAPHY (Point/Polygon, 4326)` en lugar de `GEOMETRY` genérico. Esto asegura que los cálculos de distancia (ej. radios) se ejecuten en metros reales, considerando la curvatura de la Tierra (WGS 84), eliminando márgenes de error.
2.  **Indexación:** Se implementaron índices espaciales **GiST (Generalized Search Tree)** en las columnas de ubicación. Esto transforma la complejidad de las consultas espaciales de búsquedas lineales a búsquedas eficientes en árboles (R-Trees).
3.  **Migración Automatizada:** Se desarrolló un script en Python (`migrate_data.py`) que lee el archivo JSON original, transforma las coordenadas crudas al formato *Well-Known Text* (WKT) requerido por PostGIS, y realiza la inserción de manera atómica de los ~130 registros y zonas de prueba.

---

## 🗺 Fase 2: Lógica de Consultas Geoespaciales (API)

Para desacoplar el motor de datos de la lógica de negocio, se implementó un microservicio RESTful con FastAPI. El servicio expone tres *endpoints* que resuelven los retos planteados utilizando funciones nativas de PostGIS altamente optimizadas:

1.  **Nearest Neighbor (Vecino más cercano):**
    * **Endpoint:** `GET /api/interventions/nearest?lat={lat}&lon={lon}`
    * **Estrategia:** Utiliza el operador de distancia `<->` exclusivo de PostGIS, el cual aprovecha los índices GiST para devolver el resultado más cercano (K-Nearest Neighbors) de manera casi instantánea sin escanear toda la tabla.
2.  **Within Radius (Dentro de un radio):**
    * **Endpoint:** `GET /api/interventions/radius?lat={lat}&lon={lon}&radius_km={x}`
    * **Estrategia:** Utiliza la función `ST_DWithin`. Al cruzar dos campos de tipo `GEOGRAPHY`, calcula la distancia geodésica exacta en metros.
3.  **Within Area (Dentro de un polígono):**
    * **Endpoint:** `GET /api/interventions/area/{area_id}`
    * **Estrategia:** Ejecuta un *Spatial JOIN* utilizando `ST_Contains(zona.geom, intervencion.location)` para identificar qué puntos se encuentran topológicamente dentro de un polígono delimitado.

---

## 🧠 Fase 3: Capa de Consulta Inteligente (Diseño)

Para permitir que los usuarios realicen consultas en lenguaje natural (ej. *"¿Qué hubo a 5km de esta coordenada?"*), se diseñó una arquitectura de intermediación segura, descartando la generación de SQL directo por los riesgos de inyección y las alucinaciones matemáticas.

### Estrategia: Tool Use / Function Calling
1.  **Interpretación (NLU):** El LLM se utiliza estrictamente para extraer la intención del usuario y mapear entidades (latitud, longitud, distancias).
2.  **Ejecución Estricta:** El LLM genera una firma JSON solicitando invocar uno de los *endpoints* predefinidos de nuestra API.
3.  **Precisión Determinista:** Las matemáticas espaciales son delegadas 100% a PostGIS.
4.  **Respuesta:** El orquestador recibe los datos crudos de la base de datos y se los devuelve al LLM para formular una respuesta humana y amigable.

### Trade-offs y Escalabilidad:
* **A favor:** Precisión matemática absoluta, nulo riesgo de *SQL Injection*, y alta observabilidad.
* **En contra:** Mayor latencia por los saltos de red adicionales entre la API y el proveedor del LLM.
* **Evolución Cloud-Native:** El backend es *stateless*, listo para ser desplegado en Kubernetes (AKS/EKS). Para aislar la carga analítica de las escrituras operacionales, la arquitectura de base de datos evolucionaría a un modelo *Primary-Read Replica*.

---

## 🌐 Fase 4: Interfaz de Usuario (Visualización Geoespacial)

Para completar la experiencia del usuario, se implementó una interfaz web interactiva utilizando **Leaflet.js**, una biblioteca JavaScript ligera y de código abierto para mapas interactivos. Esta interfaz permite la visualización en tiempo real de las intervenciones y zonas geoespaciales sobre un mapa base de OpenStreetMap.

### Características Principales:
- **Mapa Interactivo:** Centrado en las coordenadas de prueba (20.700, -103.320) con zoom inicial de 14.
- **Marcadores de Intervenciones:** Cada intervención se representa como un marcador en el mapa, con popups que muestran detalles como ID, tipo, estado y coordenadas.
- **Polígonos de Zonas:** Las áreas delimitadas se dibujan como polígonos coloreados, permitiendo identificar zonas de conservación o prueba.
- **Panel de Información:** Un panel flotante en la esquina superior derecha proporciona contexto sobre el "Centro de Comando Espacial".
- **Datos Simulados:** Actualmente utiliza datos mockup para demostración; en producción, se conecta a la API FastAPI mediante fetch() para obtener datos reales.

### Integración con la API:
La interfaz está diseñada para consumir los endpoints de la API de manera asíncrona. Por ejemplo, para mostrar intervenciones dentro de un radio, se puede realizar una petición GET a `/api/interventions/radius` y renderizar los resultados en el mapa. Esto permite una experiencia dinámica donde el usuario puede interactuar con el mapa para consultar datos en tiempo real.

### Decisiones Técnicas:
- **Leaflet sobre otras librerías:** Elegido por su simplicidad, rendimiento y compatibilidad con datos geoespaciales estándar (GeoJSON).
- **Estilos CSS:** Diseño minimalista y responsivo, con un panel informativo que no obstruye la vista del mapa.
- **Extensibilidad:** El código está preparado para integrar funcionalidades adicionales como clústeres de marcadores, capas de calor o controles de búsqueda.

---

## 🛠 Instrucciones de Ejecución (Local)

**1. Levantar Infraestructura:**
Asegúrate de tener Docker instalado. Ejecuta en la raíz del proyecto:
```bash
docker-compose up -d
```
Esto levantará el contenedor de PostGIS y creará las tablas y los índices automáticamente a través del script `init.sql` mapeado en el volumen.

**2. Ejecutar Migración de Datos:**
Con un entorno virtual de Python activo, instala las dependencias y corre el script de poblamiento:
```bash
pip install psycopg2-binary
python migrate_data.py
```

**3. Iniciar la API:**
Instala los requerimientos del backend y levanta el servidor uvicorn:
```bash
pip install fastapi uvicorn pydantic
uvicorn main:app --reload
```

**4. Probar la API:**
Visita `http://localhost:8000/docs` para acceder a la interfaz de Swagger UI autogenerada. Desde ahí podrás probar interactivamente las consultas de cercanía, radio y polígonos.