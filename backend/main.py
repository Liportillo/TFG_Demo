import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
import mysql.connector
from pydantic import BaseModel
from typing import List, Optional
import random # Para simular la IA
import json

# --- Configuración de la App ---
app = FastAPI(
    title="API de Monitoreo Educativo Inclusivo",
    description="Backend para el TFG de Lisandro Portillo, usando MySQL."
)

# --- 1. Corrección de CORS ---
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
def get_db():
    db = None
    cursor = None
    try:
        db = mysql.connector.connect(**DB_CONFIG)
        cursor = db.cursor(dictionary=True) 
        yield (db, cursor)
    except mysql.connector.Error as err:
        print(f"Error en la conexión a la BD: {err}")
        raise HTTPException(status_code=500, detail=f"Error en la base de datos: {err}")
    except Exception as e:
        print(f"ERROR GENERAL EN GET_DB: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno del servidor: {e}")
    finally:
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
    perfil_accesibilidad: Optional[dict] = None 
    metricas_analizadas: List[dict] = []     

class AlertaGenerada(BaseModel):
    usuario_id: int
    mensaje_alerta: str
    riesgo_predicho: int

class EvaluationInsight(BaseModel):
    metrica: str
    valor: float
    umbral: float
    mensaje: str
    critico: bool

class ReporteAgregado(BaseModel):
    curso_id: int
    reporte_agregado: List[dict]
    mensaje: Optional[str] = None

# --- (NUEVO) Modelo de Pydantic para CU08 ---
class GamificationResult(BaseModel):
    nuevos_logros: List[str]
    mensaje_sugerencia: str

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
        print(f"Error en CU01: {err}")
        raise HTTPException(status_code=400, detail=f"Error en la BD (CU01): {err}")

# ---
# CU02: Integrar y Analizar Datos
# ---
@app.post("/api/cu02/analyze_data/{user_id}")
def cu02_analizar_datos(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    try:
        # Algoritmo 1: Conteo de participación en foros
        query_foro = """
        SELECT COUNT(dp.id) AS total_foros
        FROM DatosProgreso dp
        JOIN Actividades a ON dp.actividad_id = a.id
        WHERE dp.usuario_id = %s AND a.tipo_actividad = 'foro'
        """
        cursor.execute(query_foro, (user_id,))
        foro_result = cursor.fetchone()
        total_foros = foro_result['total_foros'] if foro_result else 0

        # Algoritmo 2: Tiempo promedio de interacción
        query_tiempo = "SELECT AVG(tiempo_interaccion_min) AS tiempo_promedio FROM DatosProgreso WHERE usuario_id = %s"
        cursor.execute(query_tiempo, (user_id,))
        tiempo_result = cursor.fetchone()
        tiempo_promedio = tiempo_result['tiempo_promedio'] if tiempo_result['tiempo_promedio'] else 0

        # Borramos métricas anteriores para no duplicar
        cursor.execute("DELETE FROM MetricasAnalizadas WHERE usuario_id = %s", (user_id,))
        
        # Insertamos las nuevas métricas
        query_insert = "INSERT INTO MetricasAnalizadas (usuario_id, metrica, valor) VALUES (%s, %s, %s)"
        cursor.execute(query_insert, (user_id, 'participacion_foro', total_foros))
        cursor.execute(query_insert, (user_id, 'tiempo_promedio_min', round(tiempo_promedio, 2)))
        
        db.commit()

        return {"mensaje": f"Análisis completado para Usuario {user_id}: {total_foros} participaciones en foro, {tiempo_promedio:.0f} min en promedio."}

    except mysql.connector.Error as err:
        print(f"Error en CU02: {err}")
        raise HTTPException(status_code=500, detail=f"Error en el análisis de datos (CU02): {err}")


# ---
# CU03: Generar Dashboard Personalizado
# ---
@app.get("/api/cu03/dashboard/{user_id}", response_model=DashboardData)
def cu03_generar_dashboard(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    # Cargamos perfil (incluyendo accesibilidad)
    cursor.execute("SELECT nombre, rol, perfil_accesibilidad FROM Usuarios WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # Cargamos datos de progreso (raw)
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
    
    # Cargamos datos analizados (de CU02)
    query_metricas = "SELECT metrica, valor FROM MetricasAnalizadas WHERE usuario_id = %s"
    cursor.execute(query_metricas, (user_id,))
    metricas_analizadas = cursor.fetchall()

    # --- Cálculos para el dashboard ---
    tiempo_total = sum(a['tiempo_interaccion_min'] for a in actividades)
    progreso_total = 0
    if actividades:
        progreso_total = (sum(1 for a in actividades if a['completado']) / len(actividades)) * 100
    
    # Parsear el JSON de accesibilidad
    try:
        perfil_accesibilidad = json.loads(user['perfil_accesibilidad']) if user['perfil_accesibilidad'] else {}
    except json.JSONDecodeError:
        perfil_accesibilidad = {"error": "Perfil JSON malformado"}

    return {
        "nombre": user['nombre'],
        "rol": user['rol'],
        "progreso_total": round(progreso_total, 2),
        "tiempo_total": tiempo_total,
        "actividades": actividades,
        "perfil_accesibilidad": perfil_accesibilidad, 
        "metricas_analizadas": metricas_analizadas  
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
@app.post("/api/cu05/evaluate_student/{student_id}", response_model=List[EvaluationInsight])
def cu05_evaluar_progreso(student_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    # Precondición: Datos analizados listos
    query = "SELECT metrica, valor FROM MetricasAnalizadas WHERE usuario_id = %s"
    cursor.execute(query, (student_id,))
    metricas = cursor.fetchall()
    
    if not metricas:
        raise HTTPException(status_code=404, detail="No hay datos analizados para este estudiante. Ejecute el 'Análisis de Datos (CU02)' primero.")

    insights = []
    
    # Flujo 2a: Usar umbrales predeterminados
    UMBRALES = {
        "participacion_foro": 1, # Umbral: 1 participación
        "tiempo_promedio_min": 30 # Umbral: 30 minutos
    }
    
    metricas_dict = {m['metrica']: float(m['valor']) for m in metricas}

    # --- Flujo 2: Comparar métricas con umbrales ---
    
    # 1. Evaluación de Foros
    valor_foro = metricas_dict.get('participacion_foro', 0)
    umbral_foro = UMBRALES['participacion_foro']
    critico_foro = False
    if valor_foro < umbral_foro:
        mensaje = "Brecha detectada: Participación en foros es inferior al mínimo esperado."
        critico_foro = True # Flujo 3a: Es una brecha crítica
    else:
        mensaje = "Nivel de participación en foros adecuado."
    
    insights.append({
        "metrica": "Participación en Foros",
        "valor": valor_foro,
        "umbral": umbral_foro,
        "mensaje": mensaje,
        "critico": critico_foro
    })

    # 2. Evaluación de Tiempo Promedio
    valor_tiempo = metricas_dict.get('tiempo_promedio_min', 0)
    umbral_tiempo = UMBRALES['tiempo_promedio_min']
    critico_tiempo = False
    if valor_tiempo < umbral_tiempo:
        mensaje = "Brecha detectada: Tiempo de interacción promedio es bajo."
        critico_tiempo = True # Flujo 3a: Es una brecha crítica
    else:
        mensaje = "Tiempo de interacción promedio es saludable."
        
    insights.append({
        "metrica": "Tiempo Promedio (min)",
        "valor": valor_tiempo,
        "umbral": umbral_tiempo,
        "mensaje": mensaje,
        "critico": critico_tiempo
    })

    # --- Flujo 3a: Brechas críticas activan alertas ---
    if critico_foro or critico_tiempo:
        try:
            mensaje_alerta = f"Evaluación manual detectó brechas: Foros ({valor_foro}/{umbral_foro}), Tiempo ({valor_tiempo}/{umbral_tiempo} min)"
            riesgo = 75 
            
            query_insert = "INSERT INTO AlertasIA (usuario_id, mensaje_alerta, riesgo_predicho) VALUES (%s, %s, %s)"
            cursor.execute(query_insert, (student_id, mensaje_alerta, riesgo))
            db.commit()
        except mysql.connector.Error as err:
            print(f"Error en CU05 (Insertar Alerta): {err}")
    
    return insights


# ---
# CU06: Generar Reportes Agregados
# ---
@app.get("/api/cu06/report_aggregated/{curso_id}", response_model=ReporteAgregado)
def cu06_generar_reporte(curso_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    # Flujo 2: El sistema agrega métricas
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
    
    # Flujo Alternativo 1a: Si datos insuficientes
    if not reporte:
        return {"curso_id": curso_id, "reporte_agregado": [], "mensaje": "Datos insuficientes para generar reporte."}

    # Flujo 3: Se produce el reporte
    return {"curso_id": curso_id, "reporte_agregado": reporte, "mensaje": "Reporte agregado generado exitosamente."}

# ---
# CU07: Predecir Brechas Inclusivas con IA
# ---
@app.post("/api/cu07/predict_ia/{user_id}", response_model=AlertaGenerada)
def cu07_predecir_brechas(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    try:
        # Flujo 1: Consolidar datos (Progreso y Perfil)
        cursor.execute("SELECT perfil_accesibilidad FROM Usuarios WHERE id = %s", (user_id,))
        user_profile = cursor.fetchone()
        perfil = {}
        if user_profile and user_profile['perfil_accesibilidad']:
            try:
                perfil = json.loads(user_profile['perfil_accesibilidad'])
            except json.JSONDecodeError:
                perfil = {} 
        
        cursor.execute("SELECT * FROM DatosProgreso WHERE usuario_id = %s", (user_id,))
        progreso = cursor.fetchall()
        
        riesgo = random.randint(5, 20) 
        mensaje = "Sin riesgo detectado."
        
        # --- Flujo 2: Aplicar IA (Simulación de patrones) ---

        # Patrón 1: Poca participación (Alt 1a: maneja datos faltantes)
        if len(progreso) == 0:
            riesgo = 80
            mensaje = "Riesgo Crítico: Sin actividad registrada. (Alt 1a)"
        elif len(progreso) < 3:
            riesgo = 65
            mensaje = f"Riesgo de desvinculación detectado (poca participación: {len(progreso)} actividades)."
        else:
            # Patrón 2: Bajo tiempo de interacción (solo si hay progreso)
            tiempo_promedio = sum(p['tiempo_interaccion_min'] for p in progreso) / len(progreso)
            if tiempo_promedio < 30:
                riesgo = max(riesgo, 45) 
                mensaje = f"Riesgo por bajo tiempo de interacción (Promedio: {tiempo_promedio:.0f} min)."

        # --- Flujo 3: Alertas adaptadas a perfiles inclusivos ---
        if perfil.get('lector_pantalla') == True:
            query_videos = """
            SELECT COUNT(dp.id) as total_videos
            FROM DatosProgreso dp
            JOIN Actividades a ON dp.actividad_id = a.id
            WHERE dp.usuario_id = %s AND a.tipo_actividad = 'video'
            """
            cursor.execute(query_videos, (user_id,))
            videos = cursor.fetchone()
            
            if videos and videos['total_videos'] == 0:
                riesgo = max(riesgo, 70) 
                mensaje = f"Alerta Inclusiva: Usuario con lector de pantalla no ha interactuado con actividades de video. Podría ser una barrera de accesibilidad. (Análisis de patrón base: {mensaje})"

        # --- Postcondición: Generar Alerta Proactiva ---
        if riesgo > 40:
            query_insert = "INSERT INTO AlertasIA (usuario_id, mensaje_alerta, riesgo_predicho) VALUES (%s, %s, %s)"
            cursor.execute(query_insert, (user_id, mensaje, riesgo))
            db.commit()

        return {"usuario_id": user_id, "mensaje_alerta": mensaje, "riesgo_predicho": riesgo}
    
    except mysql.connector.Error as err:
        # Flujo Alternativo 3a: Error en predicción
        print(f"Error en CU07: {err}")
        raise HTTPException(status_code=500, detail=f"Error en BD (CU07): {err}")
    except Exception as e:
        # Flujo Alternativo 3a: Error en predicción
        print(f"Error general en CU07: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno en análisis IA (CU07): {e}")

# ---
# CU08: Gestionar Gamificación Inclusiva
# (MODIFICADO: Implementa Flujos 1, 2, 3 y 1a)
# ---
@app.post("/api/cu08/check_achievements/{user_id}", response_model=GamificationResult)
def cu08_gestionar_gamificacion(user_id: int, db_cursor = Depends(get_db)):
    db, cursor = db_cursor
    
    try:
        # Precondición: Cargar perfil de usuario
        cursor.execute("SELECT perfil_accesibilidad FROM Usuarios WHERE id = %s", (user_id,))
        user_profile = cursor.fetchone()
        perfil = {}
        if user_profile and user_profile['perfil_accesibilidad']:
            try:
                perfil = json.loads(user_profile['perfil_accesibilidad'])
            except json.JSONDecodeError:
                perfil = {}

        # Flujo 1: Evaluar progreso y participación
        
        # 1. Tiempo total
        cursor.execute("SELECT SUM(tiempo_interaccion_min) as tiempo_total FROM DatosProgreso WHERE usuario_id = %s", (user_id,))
        data_tiempo = cursor.fetchone()
        tiempo_total = data_tiempo['tiempo_total'] if data_tiempo and data_tiempo['tiempo_total'] else 0
        
        # 2. Lecturas completadas (para el logro adaptativo)
        query_lecturas = """
        SELECT COUNT(dp.id) as total_lecturas
        FROM DatosProgreso dp
        JOIN Actividades a ON dp.actividad_id = a.id
        WHERE dp.usuario_id = %s AND a.tipo_actividad = 'lectura' AND dp.completado = 1
        """
        cursor.execute(query_lecturas, (user_id,))
        data_lecturas = cursor.fetchone()
        total_lecturas = data_lecturas['total_lecturas'] if data_lecturas else 0

        nuevos_logros = []
        
        # --- Flujo 2: Asignar elementos gamificados (genéricos y adaptativos) ---

        # Logro 1: "Explorador Dedicado" (Genérico)
        cursor.execute("SELECT id FROM LogrosGamificacion WHERE usuario_id = %s AND nombre_logro = 'Explorador Dedicado'", (user_id,))
        if not cursor.fetchone() and tiempo_total > 100:
            query_insert = "INSERT INTO LogrosGamificacion (usuario_id, nombre_logro, descripcion) VALUES (%s, 'Explorador Dedicado', 'Más de 100 minutos de interacción total.')"
            cursor.execute(query_insert, (user_id,))
            nuevos_logros.append("¡Logro 'Explorador Dedicado' obtenido!")

        # Logro 2: "Maestro Lector" (Adaptativo)
        if perfil.get('lector_pantalla') == True:
            cursor.execute("SELECT id FROM LogrosGamificacion WHERE usuario_id = %s AND nombre_logro = 'Maestro Lector'", (user_id,))
            if not cursor.fetchone() and total_lecturas > 0:
                query_insert = "INSERT INTO LogrosGamificacion (usuario_id, nombre_logro, descripcion) VALUES (%s, 'Maestro Lector', 'Logro adaptativo: Completaste una lectura usando tu perfil de lector de pantalla.')"
                cursor.execute(query_insert, (user_id,))
                nuevos_logros.append("¡Logro Adaptativo 'Maestro Lector' obtenido!")

        # --- Flujo 1a: Sugerir actividades si no se alcanzan umbrales ---
        mensaje_sugerencia = "¡Sigue así!"
        if not nuevos_logros:
            if tiempo_total < 100:
                mensaje_sugerencia = f"¡Casi lo logras! Te faltan {100 - tiempo_total} minutos para el logro 'Explorador Dedicado'."
            elif perfil.get('lector_pantalla') == True and total_lecturas == 0:
                 mensaje_sugerencia = "Sugerencia: ¡Completa una actividad de 'lectura' para desbloquear un logro adaptado a tu perfil!"
            else:
                mensaje_sugerencia = "No hay nuevos logros por ahora, ¡buen trabajo!"

        db.commit()
        # Postcondición: Elementos asignados
        return {"nuevos_logros": nuevos_logros, "mensaje_sugerencia": mensaje_sugerencia}

    except mysql.connector.Error as err:
        # Flujo Alternativo 3a: Error en adaptación
        print(f"Error en CU08: {err}")
        return {"nuevos_logros": [], "mensaje_sugerencia": "Error al procesar la gamificación. Notificando al docente."}


# --- Ejecutar la App ---
if __name__ == "__main__":
    print("Iniciando servidor en http://127.0.0.1:8000")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)