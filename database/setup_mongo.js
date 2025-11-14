print("Conectando a MongoDB y cambiando a la base de datos 'proyecto_db'...");
db = db.getSiblingDB('proyecto_db');

// --- Limpiando colecciones existentes ---
print("Limpiando colecciones antiguas...");
db.usuarios.drop();
db.cursos.drop();
db.actividades.drop();
db.datos_progreso.drop();
db.metricas_analizadas.drop();
db.alertas_ia.drop();
db.logros_gamificacion.drop();

// --- 1. Creando Colección 'usuarios' ---
print("Insertando 'usuarios'...");
db.usuarios.insertMany([
  {
    "usuario_id": 1,
    "nombre": "Ana Torres",
    "rol": "docente",
    "perfil_accesibilidad": null
  },
  {
    "usuario_id": 2,
    "nombre": "Lisandro Portillo",
    "rol": "estudiante",
    "perfil_accesibilidad": {
      "lector_pantalla": true,
      "alto_contraste": false
    }
  },
  {
    "usuario_id": 3,
    "nombre": "Carla Ruiz",
    "rol": "estudiante",
    "perfil_accesibilidad": null
  }
]);

// --- 2. Creando Colección 'cursos' ---
print("Insertando 'cursos'...");
db.cursos.insertOne({
  "curso_id": 1,
  "nombre_curso": "Introducción a Data Science"
});

// --- 3. Creando Colección 'actividades' ---
print("Insertando 'actividades'...");
db.actividades.insertMany([
  {
    "actividad_id": 1,
    "curso_id": 1,
    "nombre_actividad": "Video: Introducción a Datos",
    "tipo_actividad": "video"
  },
  {
    "actividad_id": 2,
    "curso_id": 1,
    "nombre_actividad": "Lectura: ¿Qué es Big Data?",
    "tipo_actividad": "lectura"
  },
  {
    "actividad_id": 3,
    "curso_id": 1,
    "nombre_actividad": "Foro de Discusión 1",
    "tipo_actividad": "foro"
  }
]);

// --- 4. Creando Colección 'datos_progreso' ---
print("Insertando 'datos_progreso' de prueba...");
db.datos_progreso.insertMany([
    {
        "usuario_id" : 2,
        "actividad_id" : 1,
        "completado" : true,
        "tiempo_interaccion_min" : 45,
        "calificacion" : 8.5,
        "fecha_registro" : new Date("2025-10-20T14:00:00Z")
    },
    {
        "usuario_id" : 2,
        "actividad_id" : 2,
        "completado" : false,
        "tiempo_interaccion_min" : 15,
        "calificacion" : null,
        "fecha_registro" : new Date("2025-10-21T10:30:00Z")
    }
]);


// --- 5. Creando colecciones vacías (la API las llenará) ---
print("Creando colecciones vacías (metricas, alertas, logros)...");
db.createCollection("metricas_analizadas");
db.createCollection("alertas_ia");
db.createCollection("logros_gamificacion");

print("--- ¡Base de datos 'proyecto_db' creada exitosamente! ---");