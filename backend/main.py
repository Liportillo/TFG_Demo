import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
import mysql.connector
from pydantic import BaseModel
from typing import List, Optional
import random # Para simular la IA

# --- Configuración de la App ---
app = FastAPI(
    title="API de Monitoreo Educativo Inclusivo",
    description="Backend para el TFG de Lisandro Portillo, usando MySQL."
)

# --- 1. Corrección de CORS ---
# Esto permite que tu frontend en localhost:3000 hable con este backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], # Tu frontend de React
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 2. Corrección de la Configuración de BD (Puerto 3307) ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Asumimos que la contraseña está vacía (config de XAMPP)
    'database': 'proyecto_db',
    'port': 3307     # ¡La corrección clave del puerto!
}

# --- 3. Corrección de get_db (Robusta) y Cursor (dictionary=True) ---
# Dependencia para obtener la conexión y el cursor de la BD
def get_db():
    db = None
    cursor = None
    try:
        db = mysql.connector.connect(**DB_CONFIG)
        # ¡Corrección clave del cursor!
        cursor = db.cursor(dictionary=True) 
        yield (db, cursor)
    except mysql.connector.Error as err:
        # Imprime el error real en la consola del backend
        print(f"Error en la conexión a la BD: {err}")
        raise HTTPException(status_code=500, detail=f"Error en la base de datos: {err}")
    except Exception as e:
        print(f"ERROR GENERAL EN GET_DB: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno del servidor: {e}")
    finally:
        # ¡Corrección clave para evitar UnboundLocalError!
        if cursor:
            cursor.close()
        if db:
            db.close()

# --- Modelos de Pydantic (para validación de datos) ---
class ProgresoInput(BaseModel):
    usuario_id: int
    actividad_id: int
    completado: bool
    tiempo_interaccion_min: int
    calificacion: Optional[float] = None

class DashboardData(BaseModel):
    nombre: str
    rol: str
    progreso_total: float
    tiempo_total: int
    actividades: List[dict]

class AlertaGenerada(BaseModel):
    usuario_id: int
    mensaje_alerta: str
    riesgo_predicho: int

# --- API Endpoints para los 8 Casos de Uso ---

@app.get("/")
def root():
    return {"mensaje": "Bienvenido a la API del TFG. Los endpoints de los Casos de Uso están en /api/cuXX/"}

# ---
# CU01: Capturar Datos Educativos
# ---
@app.post("/api/cu01/capture_data", status_code=201)
def cu01_capturar_datos(data: ProgresoInput, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    query = """
    INSERT INTO DatosProgreso 
    (usuario_id, actividad_id, completado, tiempo_interaccion_min, calificacion)
    VALUES (%s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(query, (
            data.usuario_id, 
            data.actividad_id, 
            data.completado, 
            data.tiempo_interaccion_min, 
            data.calificacion
        ))
        db.commit()
        return {"mensaje": "Datos de progreso capturados exitosamente."}
    except mysql.connector.Error as err:
        # Si algo sale mal aquí (ej. ID de usuario no existe), el 'try' de get_db no lo captura
        # así que lo manejamos aquí también.
        print(f"Error en CU01: {err}")
        raise HTTPException(status_code=400, detail=f"Error en la BD (CU01): {err}")

# ---
# CU02: Integrar y Analizar Datos
# (Este es un proceso de backend, aquí lo simulamos como un endpoint)
# ---
@app.post("/api/cu02/analyze_data/{user_id}")
def cu02_analizar_datos(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    cursor.execute("SELECT nombre FROM Usuarios WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    print(f"Analizando e integrando datos para el usuario: {user['nombre']}...")
    return {"mensaje": f"Análisis para {user['nombre']} completado (simulación)."}

# ---
# CU03: Generar Dashboard Personalizado
# ---
@app.get("/api/cu03/dashboard/{user_id}", response_model=DashboardData)
def cu03_generar_dashboard(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    cursor.execute("SELECT nombre, rol FROM Usuarios WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    query_progreso = """
    SELECT 
        a.nombre_actividad, 
        dp.completado, 
        dp.tiempo_interaccion_min, 
        dp.calificacion
    FROM DatosProgreso dp
    JOIN Actividades a ON dp.actividad_id = a.id
    WHERE dp.usuario_id = %s
    """
    cursor.execute(query_progreso, (user_id,))
    actividades = cursor.fetchall()
    
    tiempo_total = sum(a['tiempo_interaccion_min'] for a in actividades)
    progreso_total = 0
    if actividades:
        progreso_total = (sum(1 for a in actividades if a['completado']) / len(actividades)) * 100

    return {
        "nombre": user['nombre'],
        "rol": user['rol'],
        "progreso_total": round(progreso_total, 2),
        "tiempo_total": tiempo_total,
        "actividades": actividades
    }

# ---
# CU04: Monitorear Participación en Tiempo Real
# ---
@app.get("/api/cu04/monitor_realtime/{curso_id}")
def cu04_monitorear_participacion(curso_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    query = """
    SELECT u.nombre, a.nombre_actividad, dp.fecha_registro
    FROM DatosProgreso dp
    JOIN Usuarios u ON dp.usuario_id = u.id
    JOIN Actividades a ON dp.actividad_id = a.id
    WHERE a.curso_id = %s AND dp.fecha_registro >= NOW() - INTERVAL 1 HOUR
    """
    cursor.execute(query, (curso_id,))
    actividad_reciente = cursor.fetchall()
    
    return {"actividad_reciente": actividad_reciente}

# ---
# CU05: Evaluar Progreso Individual
# ---
@app.get("/api/cu05/evaluate_student/{student_id}")
def cu05_evaluar_progreso(student_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    query = """
    SELECT 
        u.nombre,
        c.nombre_curso,
        a.nombre_actividad,
        dp.completado,
        dp.tiempo_interaccion_min,
        dp.calificacion,
        dp.fecha_registro
    FROM DatosProgreso dp
    JOIN Usuarios u ON dp.usuario_id = u.id
    JOIN Actividades a ON dp.actividad_id = a.id
    JOIN Cursos c ON a.curso_id = c.id
    WHERE dp.usuario_id = %s
    ORDER BY c.nombre_curso, a.nombre_actividad
    """
    cursor.execute(query, (student_id,))
    progreso = cursor.fetchall()
    
    if not progreso:
        raise HTTPException(status_code=404, detail="No hay datos de progreso para este estudiante.")
    
    return {"estudiante": progreso[0]['nombre'], "progreso_detallado": progreso}

# ---
# CU06: Generar Reportes Agregados
# ---
@app.get("/api/cu06/report_aggregated/{curso_id}")
def cu06_generar_reporte(curso_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    query = """
    SELECT
        u.nombre,
        COUNT(dp.id) AS actividades_registradas,
        AVG(dp.calificacion) AS promedio_calificacion,
        SUM(dp.tiempo_interaccion_min) AS tiempo_total_curso
    FROM DatosProgreso dp
    JOIN Actividades a ON dp.actividad_id = a.id
    JOIN Usuarios u ON dp.usuario_id = u.id
    WHERE a.curso_id = %s AND u.rol = 'estudiante'
    GROUP BY u.id
    """
    cursor.execute(query, (curso_id,))
    reporte = cursor.fetchall()
    return {"curso_id": curso_id, "reporte_agregado": reporte}

# ---
# CU07: Predecir Brechas Inclusivas con IA
# ---
@app.post("/api/cu07/predict_ia/{user_id}", response_model=AlertaGenerada)
def cu07_predecir_brechas(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    cursor.execute("SELECT * FROM DatosProgreso WHERE usuario_id = %s", (user_id,))
    progreso = cursor.fetchall()
    
    riesgo = 0
    mensaje = "Sin riesgo detectado."
    
    if len(progreso) < 3:
        riesgo = random.randint(60, 80)
        mensaje = f"Riesgo de desvinculación detectado (poca participación: {len(progreso)} actividades)."
    else:
        tiempo_promedio = sum(p['tiempo_interaccion_min'] for p in progreso) / len(progreso)
        if tiempo_promedio < 30:
            riesgo = random.randint(40, 60)
            mensaje = f"Riesgo por bajo tiempo de interacción (Promedio: {tiempo_promedio:.0f} min)."
        else:
            riesgo = random.randint(5, 20)
    
    if riesgo > 40:
        query_insert = "INSERT INTO AlertasIA (usuario_id, mensaje_alerta, riesgo_predicho) VALUES (%s, %s, %s)"
        cursor.execute(query_insert, (user_id, mensaje, riesgo))
        db.commit()

    return {"usuario_id": user_id, "mensaje_alerta": mensaje, "riesgo_predicho": riesgo}

# ---
# CU08: Gestionar Gamificación Inclusiva
# ---
@app.post("/api/cu08/check_achievements/{user_id}")
def cu08_gestionar_gamificacion(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    cursor.execute("SELECT * FROM LogrosGamificacion WHERE usuario_id = %s AND nombre_logro = 'Explorador Dedicado'", (user_id,))
    if cursor.fetchone():
        return {"mensaje": "El usuario ya tiene este logro."}
        
    cursor.execute("SELECT SUM(tiempo_interaccion_min) as tiempo_total FROM DatosProgreso WHERE usuario_id = %s", (user_id,))
    data = cursor.fetchone()
    
    if data and data['tiempo_total'] and data['tiempo_total'] > 100:
        query_insert = """
        INSERT INTO LogrosGamificacion (usuario_id, nombre_logro, descripcion) 
        VALUES (%s, 'Explorador Dedicado', 'Más de 100 minutos de interacción total en la plataforma.')
        """
        cursor.execute(query_insert, (user_id,))
        db.commit()
        return {"mensaje": "¡Logro 'Explorador Dedicado' obtenido!"}

    return {"mensaje": "Aún no se cumplen los requisitos para nuevos logros."}

# --- Ejecutar la App ---
if __name__ == "__main__":
    print("Iniciando servidor en http://127.0.0.1:8000")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)