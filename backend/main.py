import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import json
import datetime
from pymongo import MongoClient
from bson import ObjectId
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

# --- Configuración de la App ---
app = FastAPI(
    title="API de Monitoreo Educativo Inclusivo (MongoDB)",
    description="Backend para el TFG de Lisandro Portillo, usando MongoDB."
)

# --- Configuración de CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 2. Configuración de BD (MongoDB Local) ---
# Conectamos a MongoDB local en el puerto por defecto 27017
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "proyecto_db"

# Modelo global para la IA (para no re-entrenar en cada llamada)
ia_model = None
ia_scaler = None

# --- Función para entrenar la IA (simulado) ---
def get_ia_model():
    global ia_model, ia_scaler
    
    # Solo entrenamos el modelo una vez al iniciar la API
    if ia_model is None:
        print("Entrenando modelo de IA (simulación)...")
        # Flujo 2 del PDF: Aplicar IA (scikit-learn)
        # 1. Creamos datos de entrenamiento falsos
        data = {
            'tiempo_promedio_min': [10, 15, 20, 30, 40, 50, 5, 60, 12, 25],
            'participacion_foro': [0, 0, 1, 2, 3, 4, 0, 5, 1, 2],
            'usa_lector_pantalla': [1, 1, 0, 0, 0, 0, 1, 0, 1, 0],
            'riesgo_abandono': [1, 1, 1, 0, 0, 0, 1, 0, 1, 0] # 1 = Riesgo Alto
        }
        df = pd.DataFrame(data)
        
        X = df[['tiempo_promedio_min', 'participacion_foro', 'usa_lector_pantalla']]
        y = df['riesgo_abandono']
        
        # 2. Escalar los datos
        ia_scaler = StandardScaler()
        X_scaled = ia_scaler.fit_transform(X)
        
        # 3. Entrenar el modelo
        ia_model = LogisticRegression()
        ia_model.fit(X_scaled, y)
        print("Modelo de IA entrenado y listo.")
        
    return ia_model, ia_scaler

# --- 3. Corrección de get_db (para MongoDB) ---
def get_db():
    try:
        client = MongoClient(MONGO_URI)
        db = client[DB_NAME]
        yield db
    except Exception as e:
        print(f"Error en la conexión a MongoDB: {e}")
        raise HTTPException(status_code=500, detail=f"Error en la base de datos: {e}")
    finally:
        client.close()

# --- Modelos de Pydantic ---
class ProgresoInput(BaseModel):
    usuario_id: int
    actividad_id: int
    completado: bool
    tiempo_interaccion_min: int
    calificacion: Optional[float] = None
    # Añadimos la fecha de registro para CU04
    fecha_registro: datetime.datetime = datetime.datetime.now(datetime.timezone.utc)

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
    riesgo_predicho: float # Cambiado a float para la probabilidad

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

class GamificationResult(BaseModel):
    nuevos_logros: List[str]
    mensaje_sugerencia: str

# --- API Endpoints para los 8 Casos de Uso (Refactorizados a MongoDB) ---

@app.get("/")
def root():
    # Entrenamos el modelo de IA al iniciar
    get_ia_model()
    return {"mensaje": "Bienvenido a la API del TFG (MongoDB)."}

# ---
# CU01: Capturar Datos Educativos (MongoDB)
# ---
@app.post("/api/cu01/capture_data", status_code=201)
def cu01_capturar_datos(data: ProgresoInput, db = Depends(get_db)):
    try:
        # Usamos insert_one en la colección 'datos_progreso'
        db.datos_progreso.insert_one(data.dict())
        return {"mensaje": "Datos de progreso capturados exitosamente en MongoDB."}
    except Exception as err:
        print(f"Error en CU01: {err}")
        raise HTTPException(status_code=400, detail=f"Error en la BD (CU01): {err}")

# ---
# CU02: Integrar y Analizar Datos (MongoDB)
# ---
@app.post("/api/cu02/analyze_data/{user_id}")
def cu02_analizar_datos(user_id: int, db = Depends(get_db)):
    try:
        # Usamos el framework de agregación de MongoDB (reemplaza JOINs y AVG)
        pipeline = [
            { '$match': { 'usuario_id': user_id } },
            {
                '$lookup': {
                    'from': 'actividades',
                    'localField': 'actividad_id',
                    'foreignField': 'actividad_id',
                    'as': 'actividad_info'
                }
            },
            { '$unwind': '$actividad_info' },
            {
                '$group': {
                    '_id': '$usuario_id',
                    'tiempo_promedio': { '$avg': '$tiempo_interaccion_min' },
                    'total_foros': {
                        '$sum': {
                            '$cond': [ { '$eq': ['$actividad_info.tipo_actividad', 'foro'] }, 1, 0 ]
                        }
                    }
                }
            }
        ]
        
        result = list(db.datos_progreso.aggregate(pipeline))
        
        if not result:
            total_foros = 0
            tiempo_promedio = 0
        else:
            total_foros = result[0].get('total_foros', 0)
            tiempo_promedio = result[0].get('tiempo_promedio', 0)

        # Borramos métricas anteriores
        db.metricas_analizadas.delete_many({'usuario_id': user_id})
        
        # Insertamos las nuevas métricas
        metricas = [
            {'usuario_id': user_id, 'metrica': 'participacion_foro', 'valor': total_foros},
            {'usuario_id': user_id, 'metrica': 'tiempo_promedio_min', 'valor': round(tiempo_promedio, 2)}
        ]
        db.metricas_analizadas.insert_many(metricas)
        
        return {"mensaje": f"Análisis completado para Usuario {user_id}: {total_foros} participaciones en foro, {tiempo_promedio:.0f} min en promedio."}

    except Exception as err:
        print(f"Error en CU02: {err}")
        raise HTTPException(status_code=500, detail=f"Error en el análisis de datos (CU02): {err}")


# ---
# CU03: Generar Dashboard Personalizado (MongoDB)
# ---
@app.get("/api/cu03/dashboard/{user_id}", response_model=DashboardData)
def cu03_generar_dashboard(user_id: int, db = Depends(get_db)):
    
    # Cargamos perfil (find_one)
    user = db.usuarios.find_one({"usuario_id": user_id}, {'_id': 0}) # {'_id': 0} excluye el ObjectId de Mongo
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # Cargamos datos de progreso (con $lookup para unir)
    pipeline_progreso = [
        { '$match': { 'usuario_id': user_id } },
        {
            '$lookup': {
                'from': 'actividades',
                'localField': 'actividad_id',
                'foreignField': 'actividad_id',
                'as': 'actividad_info'
            }
        },
        { '$unwind': '$actividad_info' },
        {
            '$project': {
                '_id': 0,
                'nombre_actividad': '$actividad_info.nombre_actividad',
                'completado': '$completado',
                'tiempo_interaccion_min': '$tiempo_interaccion_min',
                'calificacion': '$calificacion'
            }
        }
    ]
    actividades = list(db.datos_progreso.aggregate(pipeline_progreso))
    
    # Cargamos datos analizados (de CU02)
    metricas_analizadas = list(db.metricas_analizadas.find({"usuario_id": user_id}, {'_id': 0}))

    # --- Cálculos ---
    tiempo_total = sum(a['tiempo_interaccion_min'] for a in actividades)
    progreso_total = 0
    if actividades:
        progreso_total = (sum(1 for a in actividades if a['completado']) / len(actividades)) * 100
    
    # Parsear el JSON de accesibilidad (MongoDB ya lo da como dict si se guardó bien)
    perfil_accesibilidad = user.get('perfil_accesibilidad', {})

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
# CU04: Monitorear Participación en Tiempo Real (MongoDB)
# ---
@app.get("/api/cu04/monitor_realtime/{curso_id}")
def cu04_monitorear_participacion(curso_id: int, db = Depends(get_db)):
    
    # Filtramos por la última hora
    una_hora_atras = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)
    
    pipeline = [
        { '$match': { 'fecha_registro': { '$gte': una_hora_atras } } },
        {
            '$lookup': { 'from': 'actividades', 'localField': 'actividad_id', 'foreignField': 'actividad_id', 'as': 'act' }
        },
        { '$unwind': '$act' },
        { '$match': { 'act.curso_id': curso_id } },
        {
            '$lookup': { 'from': 'usuarios', 'localField': 'usuario_id', 'foreignField': 'usuario_id', 'as': 'usr' }
        },
        { '$unwind': '$usr' },
        {
            '$project': {
                '_id': 0,
                'nombre': '$usr.nombre',
                'nombre_actividad': '$act.nombre_actividad',
                'fecha_registro': '$fecha_registro'
            }
        }
    ]
    
    actividad_reciente = list(db.datos_progreso.aggregate(pipeline))
    
    return {"actividad_reciente": actividad_reciente}

# ---
# CU05: Evaluar Progreso Individual (MongoDB)
# ---
@app.post("/api/cu05/evaluate_student/{student_id}", response_model=List[EvaluationInsight])
def cu05_evaluar_progreso(student_id: int, db = Depends(get_db)):
    
    # Precondición: Datos analizados listos (find)
    metricas_cursor = db.metricas_analizadas.find({"usuario_id": student_id})
    metricas = list(metricas_cursor)
    
    if not metricas:
        raise HTTPException(status_code=404, detail="No hay datos analizados para este estudiante. Ejecute el 'Análisis de Datos (CU02)' primero.")

    insights = []
    
    UMBRALES = {
        "participacion_foro": 1, 
        "tiempo_promedio_min": 30 
    }
    
    # Convertimos la lista de dicts de Mongo a un solo dict
    metricas_dict = {m['metrica']: float(m['valor']) for m in metricas}

    # --- Flujo 2: Comparar métricas ---
    
    # 1. Evaluación de Foros
    valor_foro = metricas_dict.get('participacion_foro', 0)
    umbral_foro = UMBRALES['participacion_foro']
    critico_foro = False
    if valor_foro < umbral_foro:
        mensaje = "Brecha detectada: Participación en foros es inferior al mínimo esperado."
        critico_foro = True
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
        critico_tiempo = True
    else:
        mensaje = "Tiempo de interacción promedio es saludable."
        
    insights.append({
        "metrica": "Tiempo Promedio (min)",
        "valor": valor_tiempo,
        "umbral": umbral_tiempo,
        "mensaje": mensaje,
        "critico": critico_tiempo
    })

    # --- Flujo 3a: Brechas críticas activan alertas (insert_one) ---
    if critico_foro or critico_tiempo:
        try:
            mensaje_alerta = f"Evaluación manual detectó brechas: Foros ({valor_foro}/{umbral_foro}), Tiempo ({valor_tiempo}/{umbral_tiempo} min)"
            riesgo = 75 
            
            db.alertas_ia.insert_one({
                "usuario_id": student_id,
                "mensaje_alerta": mensaje_alerta,
                "riesgo_predicho": riesgo,
                "fecha_alerta": datetime.datetime.now(datetime.timezone.utc)
            })
        except Exception as err:
            print(f"Error en CU05 (Insertar Alerta): {err}")
    
    return insights


# ---
# CU06: Generar Reportes Agregados (MongoDB)
# ---
@app.get("/api/cu06/report_aggregated/{curso_id}", response_model=ReporteAgregado)
def cu06_generar_reporte(curso_id: int, db = Depends(get_db)):
    
    # Flujo 2: Agregación compleja con $lookup y $group
    pipeline = [
        {
            '$lookup': { 'from': 'actividades', 'localField': 'actividad_id', 'foreignField': 'actividad_id', 'as': 'act' }
        },
        { '$unwind': '$act' },
        { '$match': { 'act.curso_id': curso_id } },
        {
            '$lookup': { 'from': 'usuarios', 'localField': 'usuario_id', 'foreignField': 'usuario_id', 'as': 'usr' }
        },
        { '$unwind': '$usr' },
        { '$match': { 'usr.rol': 'estudiante' } },
        {
            '$group': {
                '_id': '$usr.usuario_id',
                'nombre': { '$first': '$usr.nombre' },
                'actividades_registradas': { '$sum': 1 },
                'promedio_calificacion': { '$avg': '$calificacion' },
                'tiempo_total_curso': { '$sum': '$tiempo_interaccion_min' }
            }
        },
        { '$project': { '_id': 0, 'promedio_calificacion': { '$round': ['$promedio_calificacion', 2] } } }
    ]
    
    reporte = list(db.datos_progreso.aggregate(pipeline))
    
    if not reporte:
        return {"curso_id": curso_id, "reporte_agregado": [], "mensaje": "Datos insuficientes para generar reporte."}

    return {"curso_id": curso_id, "reporte_agregado": reporte, "mensaje": "Reporte agregado generado exitosamente."}

# ---
# CU07: Predecir Brechas Inclusivas con IA con Scikit-learn
# ---
@app.post("/api/cu07/predict_ia/{user_id}", response_model=AlertaGenerada)
def cu07_predecir_brechas(user_id: int, db = Depends(get_db)):
    
    try:
        # Flujo 1: Consolidar datos (Progreso y Perfil)
        user_profile = db.usuarios.find_one({"usuario_id": user_id})
        perfil = user_profile.get('perfil_accesibilidad', {}) if user_profile else {}
        
        # Obtenemos las métricas analizadas (CU02)
        metricas_raw = list(db.metricas_analizadas.find({"usuario_id": user_id}))
        metricas = {m['metrica']: m['valor'] for m in metricas_raw}
        
        # Si CU02 no se ha ejecutado, no podemos predecir
        if 'tiempo_promedio_min' not in metricas:
            raise HTTPException(status_code=404, detail="Datos de análisis (CU02) no encontrados. Ejecute el análisis primero.")

        # Datos para el modelo de IA
        tiempo_promedio = metricas.get('tiempo_promedio_min', 0)
        participacion_foro = metricas.get('participacion_foro', 0)
        usa_lector = 1 if perfil.get('lector_pantalla') == True else 0

        # --- Flujo 2: Aplicar IA de scikit-learn ---
        model, scaler = get_ia_model()
        
        # Preparamos los datos del usuario
        user_data = pd.DataFrame({
            'tiempo_promedio_min': [tiempo_promedio],
            'participacion_foro': [participacion_foro],
            'usa_lector_pantalla': [usa_lector]
        })
        user_data_scaled = scaler.transform(user_data)
        
        # Predecir la probabilidad de riesgo
        # [:, 1] toma la probabilidad de la clase "1" (Riesgo Alto)
        probabilidad_riesgo = model.predict_proba(user_data_scaled)[0, 1]
        riesgo = round(probabilidad_riesgo * 100, 2)
        
        mensaje = "Análisis de IA completado."
        
        # --- Flujo 3: Definir mensajes basados en el riesgo ---
        if riesgo > 70:
            mensaje = f"Riesgo Crítico ({riesgo}%): Patrones de baja interacción detectados."
        elif riesgo > 40:
            mensaje = f"Riesgo Moderado ({riesgo}%): Interacción por debajo de lo esperado."
        else:
            mensaje = f"Riesgo Bajo ({riesgo}%): Interacción saludable."

        # Flujo 3a: Alerta adaptada (lógica original)
        if perfil.get('lector_pantalla') == True:
            # Chequeamos si interactuó con videos
            pipeline_videos = [
                { '$match': { 'usuario_id': user_id } },
                {
                    '$lookup': { 'from': 'actividades', 'localField': 'actividad_id', 'foreignField': 'actividad_id', 'as': 'act' }
                },
                { '$unwind': '$act' },
                { '$match': { 'act.tipo_actividad': 'video' } },
                { '$count': 'total_videos' }
            ]
            videos = list(db.datos_progreso.aggregate(pipeline_videos))
            total_videos = videos[0]['total_videos'] if videos else 0
            
            if total_videos == 0:
                riesgo = max(riesgo, 75.0) # Aumentamos el riesgo
                mensaje = f"Alerta Inclusiva (Riesgo {riesgo}%): Usuario con lector de pantalla no ha interactuado con videos. Podría ser una barrera."

        # --- Postcondición: Generar Alerta Proactiva ---
        if riesgo > 40:
            db.alertas_ia.insert_one({
                "usuario_id": user_id,
                "mensaje_alerta": mensaje,
                "riesgo_predicho": riesgo,
                "fecha_alerta": datetime.datetime.now(datetime.timezone.utc)
            })

        return {"usuario_id": user_id, "mensaje_alerta": mensaje, "riesgo_predicho": riesgo}
    
    except Exception as e:
        print(f"Error general en CU07: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno en análisis IA (CU07): {e}")

# ---
# CU08: Gestionar Gamificación Inclusiva (MongoDB)
# ---
@app.post("/api/cu08/check_achievements/{user_id}", response_model=GamificationResult)
def cu08_gestionar_gamificacion(user_id: int, db = Depends(get_db)):
    
    try:
        # Precondición: Cargar perfil de usuario
        user_profile = db.usuarios.find_one({"usuario_id": user_id})
        perfil = user_profile.get('perfil_accesibilidad', {}) if user_profile else {}

        # Flujo 1: Evaluar progreso y participación
        
        # 1. Tiempo total (Agregación)
        pipeline_tiempo = [
            { '$match': { 'usuario_id': user_id } },
            { '$group': { '_id': '$usuario_id', 'tiempo_total': { '$sum': '$tiempo_interaccion_min' } } }
        ]
        data_tiempo = list(db.datos_progreso.aggregate(pipeline_tiempo))
        tiempo_total = data_tiempo[0]['tiempo_total'] if data_tiempo else 0
        
        # 2. Lecturas completadas (Agregación)
        pipeline_lecturas = [
            { '$match': { 'usuario_id': user_id, 'completado': True } },
            {
                '$lookup': { 'from': 'actividades', 'localField': 'actividad_id', 'foreignField': 'actividad_id', 'as': 'act' }
            },
            { '$unwind': '$act' },
            { '$match': { 'act.tipo_actividad': 'lectura' } },
            { '$count': 'total_lecturas' }
        ]
        data_lecturas = list(db.datos_progreso.aggregate(pipeline_lecturas))
        total_lecturas = data_lecturas[0]['total_lecturas'] if data_lecturas else 0

        nuevos_logros = []
        
        # --- Flujo 2: Asignar elementos gamificados ---

        # Logro 1: "Explorador Dedicado" (find_one)
        logro1 = db.logros_gamificacion.find_one({"usuario_id": user_id, "nombre_logro": "Explorador Dedicado"})
        if not logro1 and tiempo_total > 100:
            db.logros_gamificacion.insert_one({
                "usuario_id": user_id, 
                "nombre_logro": "Explorador Dedicado", 
                "descripcion": "Más de 100 minutos de interacción total."
            })
            nuevos_logros.append("¡Logro 'Explorador Dedicado' obtenido!")

        # Logro 2: "Maestro Lector" (Adaptativo)
        if perfil.get('lector_pantalla') == True:
            logro2 = db.logros_gamificacion.find_one({"usuario_id": user_id, "nombre_logro": "Maestro Lector"})
            if not logro2 and total_lecturas > 0:
                db.logros_gamificacion.insert_one({
                    "usuario_id": user_id, 
                    "nombre_logro": "Maestro Lector", 
                    "descripcion": "Logro adaptativo: Completaste una lectura usando tu perfil."
                })
                nuevos_logros.append("¡Logro Adaptativo 'Maestro Lector' obtenido!")

        # --- Flujo 1a: Sugerir actividades ---
        mensaje_sugerencia = "¡Sigue así!"
        if not nuevos_logros:
            if tiempo_total < 100:
                mensaje_sugerencia = f"¡Casi lo logras! Te faltan {round(100 - tiempo_total, 0)} minutos para el logro 'Explorador Dedicado'."
            elif perfil.get('lector_pantalla') == True and total_lecturas == 0:
                 mensaje_sugerencia = "Sugerencia: ¡Completa una actividad de 'lectura' para desbloquear un logro adaptado a tu perfil!"
            else:
                mensaje_sugerencia = "No hay nuevos logros por ahora, ¡buen trabajo!"

        return {"nuevos_logros": nuevos_logros, "mensaje_sugerencia": mensaje_sugerencia}

    except Exception as err:
        print(f"Error en CU08: {err}")
        return {"nuevos_logros": [], "mensaje_sugerencia": "Error al procesar la gamificación."}


# --- Ejecutar la App ---
if __name__ == "__main__":
    print("Iniciando servidor en http://127.0.0.1:8000")
    print("Conectando a MongoDB en: mongodb://localhost:27017/")
    # Entrenamos la IA al iniciar
    get_ia_model()
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)