// Contenido completo para: frontend/src/App.js

import React, { useState, useEffect } from 'react';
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
  const [gamificationMessage, setGamificationMessage] = useState('');
  
  const [loadingDashboard, setLoadingDashboard] = useState(true);
  const [loadingMonitor, setLoadingMonitor] = useState(true);

  // --- useEffect se ejecuta cuando el componente se carga por primera vez ---
  useEffect(() => {
    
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

    // --- 2. Cargar el Monitor en Tiempo Real (CU04) ---
    const fetchMonitor = async () => {
      try {
        setLoadingMonitor(true);
        const response = await axios.get(`${API_BASE_URL}/api/cu04/monitor_realtime/${COURSE_ID}`);
        setRealtimeData(response.data.actividad_reciente);
      } catch (err) {
        console.error("Error cargando el monitor (CU04):", err);
      } finally {
        setLoadingMonitor(false);
      }
    };

    fetchDashboard();
    fetchMonitor();
    
  }, []); 

  // --- Funciones para ejecutar con botones (Acciones del Usuario) ---

  // --- 3. Ejecutar predicción de IA (CU07) ---
  const handleRunIAPrediction = async () => {
    try {
      setIaAlert({ mensaje_alerta: "Procesando predicción de IA..." });
      const response = await axios.post(`${API_BASE_URL}/api/cu07/predict_ia/${STUDENT_ID}`);
      setIaAlert(response.data);
    } catch (err) {
      console.error("Error ejecutando la predicción (CU07):", err);
      setIaAlert({ mensaje_alerta: "Error al procesar la predicción.", riesgo_predicho: -1 });
    }
  };

  // --- 4. Ejecutar chequeo de Gamificación (CU08) ---
  const handleCheckGamification = async () => {
    try {
      setGamificationMessage("Buscando nuevos logros...");
      const response = await axios.post(`${API_BASE_URL}/api/cu08/check_achievements/${STUDENT_ID}`);
      setGamificationMessage(response.data.mensaje);
    } catch (err) {
      console.error("Error chequeando gamificación (CU08):", err);
      setGamificationMessage("Error al conectar con el servicio de gamificación.");
    }
  };
  
  // --- 5. Simular captura de datos (CU01) ---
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
              <p>
                Progreso Total del Curso: 
                <strong className="text-positive"> {dashboardData.progreso_total}%</strong>
              </p>
              <p>
                Tiempo Total de Interacción: 
                <strong> {dashboardData.tiempo_total} min</strong>
              </p>
              
              <h4>Actividades Registradas:</h4>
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
          
          {/* Botón y resultado de IA (CU07) */}
          <button className="btn-positive" onClick={handleRunIAPrediction}>
            Ejecutar Predicción IA (CU07)
          </button>
          
          {/* Botón y resultado de Gamificación (CU08) */}
          <button className="btn-categorical" onClick={handleCheckGamification}>
            Chequear Logros (CU08)
          </button>
          
          {iaAlert && (
            <div className={`alert ${iaAlert.riesgo_predicho > 40 ? 'alert-danger' : 'alert-success'}`}>
              <strong>Alerta IA:</strong> {iaAlert.mensaje_alerta} 
              {iaAlert.riesgo_predicho > 0 && ` (Riesgo: ${iaAlert.riesgo_predicho}%)`}
            </div>
          )}
          
          {gamificationMessage && (
            <div className="alert alert-info">
              <strong>Gamificación:</strong> {gamificationMessage}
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
          {loadingMonitor ? (
            <p>Cargando monitor...</p>
          ) : (
            <ul>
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
      </header>
    </div>
  );
}

export default App;