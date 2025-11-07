// Contenido completo para: frontend/src/App.js

import React, { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
import './App.css'; // Importa nuestros nuevos estilos

// --- Constantes de la API ---
const API_BASE_URL = 'http://127.0.0.1:8000'; 

// --- IDs de ejemplo (sacados de la base de datos que creamos) ---
const STUDENT_ID = 2; // ID de 'Lisandro Portillo'
const COURSE_ID = 1;  // ID de 'Introducción a Data Science'

function App() {
  // --- Estados para guardar los datos de la API ---
  const [dashboardData, setDashboardData] = useState(null);
  const [realtimeData, setRealtimeData] = useState([]);
  const [iaAlert, setIaAlert] = useState(null);
  const [gamificationResult, setGamificationResult] = useState(null); // <-- MODIFICACIÓN: Estado para CU08
  const [analysisMessage, setAnalysisMessage] = useState(''); 
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [reportData, setReportData] = useState(null); 
  
  const [loadingDashboard, setLoadingDashboard] = useState(true);
  const [loadingMonitor, setLoadingMonitor] = useState(true);
  
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [isLoadingReport, setIsLoadingReport] = useState(false); 
  
  // --- Refs ---
  const effectRan = useRef(false); // Para el useEffect
  const isAnalyzingRef = useRef(false); // Para el handler

  // --- (CU04) Lógica del monitor ---
  const fetchMonitor = useCallback(async () => {
    try {
      setLoadingMonitor(true);
      const response = await axios.get(`${API_BASE_URL}/api/cu04/monitor_realtime/${COURSE_ID}`);
      setRealtimeData(response.data.actividad_reciente);
    } catch (err) {
      console.error("Error cargando el monitor (CU04):", err);
    } finally {
      setLoadingMonitor(false);
    }
  }, []); // useCallback con array vacío

  // --- useEffect se ejecuta cuando el componente se carga por primera vez ---
  useEffect(() => {
    
    // Control para evitar doble ejecución
    if (effectRan.current === true) {
      return; 
    }
    
    // --- 1. Cargar el Dashboard (CU03) ---
    const fetchDashboard = async () => {
      try {
        setLoadingDashboard(true);
        const response = await axios.get(`${API_BASE_URL}/api/cu03/dashboard/${STUDENT_ID}`);
        setDashboardData(response.data);
      } catch (err) {
        console.error("Error cargando el dashboard (CU03):", err);
      } finally {
        setLoadingDashboard(false);
      }
    };

    fetchDashboard();
    fetchMonitor();
    
    // Marcamos el 'ref' para que no se repita
    return () => {
      effectRan.current = true;
    };
    
  }, [fetchMonitor]); // Añadir fetchMonitor como dependencia

  // --- Funciones para ejecutar con botones (Acciones del Usuario) ---

  // --- Ejecutar Análisis de Datos (CU02) ---
  const handleRunAnalysis = async () => {
    
    if (isAnalyzingRef.current) {
        console.log("Bloqueando llamada duplicada por re-render.");
        return;
    }
    try {
      isAnalyzingRef.current = true; 
      setIsAnalyzing(true); 
      setAnalysisMessage("Procesando análisis de datos (CU02)...");
      setEvaluationResult(null); 
      
      const response = await axios.post(`${API_BASE_URL}/api/cu02/analyze_data/${STUDENT_ID}`);
      setAnalysisMessage(response.data.mensaje);

      // Recargar el dashboard después de analizar
      const dashResponse = await axios.get(`${API_BASE_URL}/api/cu03/dashboard/${STUDENT_ID}`);
      setDashboardData(dashResponse.data);

    } catch (err) {
      console.error("Error analizando datos (CU02):", err);
      const errorMsg = err.response?.data?.detail || "Error al procesar el análisis.";
      setAnalysisMessage(errorMsg);
    } finally {
      isAnalyzingRef.current = false; 
      setIsAnalyzing(false); 
    }
  };

  // --- Ejecutar Evaluación Individual (CU05) ---
  const handleEvaluateProgress = async () => {
    setIsEvaluating(true);
    setEvaluationResult(null); 
    try {
      const response = await axios.post(`${API_BASE_URL}/api/cu05/evaluate_student/${STUDENT_ID}`);
      setEvaluationResult(response.data); 
    } catch (err) {
      console.error("Error evaluando progreso (CU05):", err);
      const errorMsg = err.response?.data?.detail || "Error al procesar la evaluación.";
      setEvaluationResult([{ metrica: "Error", mensaje: errorMsg, critico: true, valor: 0, umbral: 0 }]);
    } finally {
      setIsEvaluating(false);
    }
  };
  
  // --- Generar Reporte Agregado (CU06) ---
  const handleGenerateReport = async () => {
    setIsLoadingReport(true);
    setReportData(null);
    try {
      const response = await axios.get(`${API_BASE_URL}/api/cu06/report_aggregated/${COURSE_ID}`);
      setReportData(response.data); 
    } catch (err) {
      console.error("Error generando reporte (CU06):", err);
      setReportData({ reporte_agregado: [], mensaje: "Error al conectar con el servidor." });
    } finally {
      setIsLoadingReport(false);
    }
  };

  // --- Ejecutar predicción de IA (CU07) ---
  const handleRunIAPrediction = async () => {
    try {
      setIaAlert({ mensaje_alerta: "Procesando predicción de IA..." });
      const response = await axios.post(`${API_BASE_URL}/api/cu07/predict_ia/${STUDENT_ID}`);
      setIaAlert(response.data);
    } catch (err)
 {
      console.error("Error ejecutando la predicción (CU07):", err);
      setIaAlert({ mensaje_alerta: "Error al procesar la predicción.", riesgo_predicho: -1 });
    }
  };

  // --- MODIFICACIÓN: Ejecutar chequeo de Gamificación (CU08) ---
  const handleCheckGamification = async () => {
    try {
      setGamificationResult({ nuevos_logros: [], mensaje_sugerencia: "Buscando nuevos logros..." });
      const response = await axios.post(`${API_BASE_URL}/api/cu08/check_achievements/${STUDENT_ID}`);
      setGamificationResult(response.data); // Recibe {nuevos_logros: [], mensaje_sugerencia: "..."}
    } catch (err) {
      console.error("Error chequeando gamificación (CU08):", err);
      setGamificationResult({ nuevos_logros: [], mensaje_sugerencia: "Error al conectar con el servicio de gamificación." });
    }
  };
  
  // --- Simular captura de datos (CU01) ---
  const handleCaptureData = async () => {
    const mockData = {
      usuario_id: STUDENT_ID,
      actividad_id: 3, // ID de 'Foro de Discusión 1'
      completado: true,
      tiempo_interaccion_min: 15,
      calificacion: null
    };

    try {
      alert("Simulando envío de datos: 'Participación en Foro 1'...");
      const response = await axios.post(`${API_BASE_URL}/api/cu01/capture_data`, mockData);
      alert(response.data.mensaje);
    } catch (err) {
      console.error("Error capturando datos (CU01):", err);
      alert("Error al guardar los datos.");
    }
  };


  // --- Renderizado de la Interfaz (con las nuevas clases CSS) ---

  return (
    <div className="App">
      <header className="App-header">
        <h1>Dashboard Educativo Inclusivo (DEMO)</h1>

        {/* --- Sección del Dashboard (CU03) --- */}
        <div className="card">
          <h2>Mi Dashboard (Caso de Uso 03)</h2>
          {loadingDashboard ? (
            <p>Cargando datos del dashboard...</p>
          ) : dashboardData ? (
            <>
              <h3>
                {dashboardData.nombre} 
                <span className="text-secondary"> ({dashboardData.rol})</span>
              </h3>
              
              {dashboardData.perfil_accesibilidad && (dashboardData.perfil_accesibilidad.lector_pantalla || dashboardData.perfil_accesibilidad.alto_contraste) && (
                <div className="alert alert-info" style={{padding: '10px', marginTop: '0', marginBottom: '15px'}}>
                  <strong>Perfil de Accesibilidad:</strong> 
                  {dashboardData.perfil_accesibilidad.lector_pantalla && " Lector de Pantalla. "}
                  {dashboardData.perfil_accesibilidad.alto_contraste && " Alto Contraste."}
                </div>
              )}

              <p>
                Progreso Total del Curso: 
                <strong className="text-positive"> {dashboardData.progreso_total}%</strong>
              </p>
              <p>
                Tiempo Total de Interacción: 
                <strong> {dashboardData.tiempo_total} min</strong>
              </p>

              {dashboardData.metricas_analizadas.length > 0 ? (
                <>
                  <h4>Insights (Datos Analizados):</h4>
                  <ul>
                    {dashboardData.metricas_analizadas.map((metrica, index) => (
                      <li key={index} style={{color: '#333', fontWeight: 500}}>
                        {metrica.metrica === 'participacion_foro' && `Participaciones en Foros: ${metrica.valor}`}
                        {metrica.metrica === 'tiempo_promedio_min' && `Tiempo Promedio: ${metrica.valor} min`}
                      </li>
                    ))}
                  </ul>
                </>
              ) : (
                <p className="text-secondary" style={{fontSize: '0.9rem'}}>Presiona "Analizar Datos" para generar insights.</p>
              )}
              
              <h4>Actividades Registradas (Raw):</h4>
              <ul>
                {dashboardData.actividades.map((act, index) => (
                  <li key={index}>
                    {act.nombre_actividad} - 
                    (Completado: {act.completado ? 'Sí' : 'No'}) - 
                    (Calificación: {act.calificacion || 'N/A'})
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p className="alert alert-danger">No se pudieron cargar los datos del dashboard.</p>
          )}
        </div>

        {/* --- Sección de Acciones (IA y Gamificación) --- */}
        <div className="card">
          <h2>Acciones y Alertas</h2>
          
          <button className="btn-info" onClick={handleRunAnalysis} disabled={isAnalyzing}>
            {isAnalyzing ? "Analizando..." : "Analizar Datos (CU02)"}
          </button>
          
          <button className="btn-positive" onClick={handleEvaluateProgress} disabled={isEvaluating}>
            {isEvaluating ? "Evaluando..." : "Evaluar Progreso (CU05)"}
          </button>

          <button className="btn-positive" onClick={handleRunIAPrediction}>
            Ejecutar Predicción IA (CU07)
          </button>
          
          <button className="btn-categorical" onClick={handleCheckGamification}>
            Chequear Logros (CU08)
          </button>
          
          {analysisMessage && (
            <div className="alert alert-info">
              <strong>Análisis:</strong> {analysisMessage}
            </div>
          )}
          
          {evaluationResult && (
            <div className="alert alert-info" style={{marginTop: '1rem'}}>
              <strong>Resultado de Evaluación (CU05):</strong>
              <ul style={{paddingLeft: '20px', marginBottom: 0}}>
                {evaluationResult.map((insight, index) => (
                  <li key={index} className={insight.critico ? 'text-positive' : ''} style={insight.critico ? {color: '#e65100', fontWeight: 'bold'} : {color: '#333'}}>
                    {insight.metrica}: {insight.mensaje} (Valor: {insight.valor} / Umbral: {insight.umbral})
                  </li>
                ))}
              </ul>
            </div>
          )}

          {iaAlert && (
            <div className={`alert ${iaAlert.riesgo_predicho > 40 ? 'alert-danger' : 'alert-success'}`}>
              <strong>Alerta IA:</strong> {iaAlert.mensaje_alerta} 
              {iaAlert.riesgo_predicho > 0 && ` (Riesgo: ${iaAlert.riesgo_predicho}%)`}
            </div>
          )}
          
          {/* --- MODIFICACIÓN: (CU08) Display de Gamificación --- */}
          {gamificationResult && (
            <div className="alert alert-info">
              {/* Flujo 3: Actualiza dashboard con logros visibles */}
              {gamificationResult.nuevos_logros && gamificationResult.nuevos_logros.length > 0 ? (
                <>
                  <strong style={{color: '#28a745'}}>¡Nuevos Logros Obtenidos!</strong>
                  <ul style={{paddingLeft: '20px', marginBottom: 0, color: '#333'}}>
                    {gamificationResult.nuevos_logros.map((logro, index) => (
                      <li key={index}>{logro}</li>
                    ))}
                  </ul>
                </>
              ) : (
                /* Flujo 1a: Sugiere actividades alternativas */
                <>
                  <strong>Gamificación:</strong> {gamificationResult.mensaje_sugerencia}
                </>
              )}
            </div>
          )}
        </div>

        {/* --- Sección de Simulación (CU01) --- */}
        <div className="card">
          <h2>Simulación (Caso de Uso 01)</h2>
          <button className="btn-info" onClick={handleCaptureData}>
            Simular "Participar en Foro" (CU01)
          </button>
        </div>

        {/* --- Sección de Monitor (CU04) --- */}
        <div className="card">
          <h2>Monitor "Tiempo Real" (CU04)</h2>
          <p className="text-secondary">(Actividad en la última hora para el Curso {COURSE_ID})</p>
          
          <button className="btn-info" onClick={fetchMonitor} disabled={loadingMonitor}>
            {loadingMonitor ? "Actualizando..." : "Actualizar Monitor"}
          </button>

          {loadingMonitor ? (
            <p>Cargando monitor...</p>
          ) : (
            <ul style={{marginTop: '15px'}}>
              {realtimeData.length > 0 ? realtimeData.map((act, index) => (
                <li key={index}>
                  <strong>{act.nombre}</strong> interactuó con "{act.nombre_actividad}"
                </li>
              )) : (
                <li>No hay actividad reciente.</li>
              )}
            </ul>
          )}
        </div>

        {/* --- Sección de Reportes (CU06) --- */}
        <div className="card">
          <h2>Reportes de Administrador (CU06)</h2>
          <p className="text-secondary">(Simulación de rol de Administrador)</p>
          
          <button className="btn-info" onClick={handleGenerateReport} disabled={isLoadingReport}>
            {isLoadingReport ? "Generando..." : "Generar Reporte Agregado (CU06)"}
          </button>

          {isLoadingReport ? (
            <p>Cargando reporte...</p>
          ) : reportData ? (
            <div style={{marginTop: '15px'}}>
              
              {reportData.reporte_agregado.length > 0 ? (
                <>
                  <p><strong>{reportData.mensaje}</strong></p>
                  <h4>Reporte para Curso ID: {reportData.curso_id}</h4>
                  
                  <ul style={{paddingLeft: '20px', marginBottom: 0}}>
                    {reportData.reporte_agregado.map((estudiante, index) => (
                      <li key={index} style={{color: '#333'}}>
                        <strong>{estudiante.nombre}:</strong> 
                        &nbsp;{estudiante.actividades_registradas} activ., 
                        Promedio: {estudiante.promedio_calificacion ? parseFloat(estudiante.promedio_calificacion).toFixed(2) : 'N/A'}, 
                        Tiempo Total: {estudiante.tiempo_total_curso} min.
                      </li>
                    ))}
                  </ul>
                </>
              ) : (
                <p className="alert alert-danger">{reportData.mensaje || 'No hay datos para mostrar.'}</p>
              )}
            </div>
          ) : null}
        </div>

      </header>
    </div>
  );
}

export default App;