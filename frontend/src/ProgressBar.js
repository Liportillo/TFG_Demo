import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

const ProgressBar = ({ percentage = 0 }) => {
  const svgRef = useRef(null);
  const width = 300; // Ancho total de la barra
  const height = 30; // Alto de la barra

  useEffect(() => {
    // Seleccionamos el contenedor SVG usando la ref de React
    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height)
      .style('background-color', '#e0e0e0')
      .style('border-radius', '5px');

    // Limpiamos el SVG antes de volver a dibujar
    svg.selectAll("*").remove();

    // Dibujamos la barra de "progreso"
    svg.append('rect')
      .attr('width', 0) // Empezamos en 0 para la transición
      .attr('height', height)
      .attr('fill', '#4caf50') // Color verde
      .style('border-radius', '5px')
      .transition() // Aplicamos una transición D3
      .duration(800) // Duración de 800ms
      .attr('width', (percentage / 100) * width); // Ancho final basado en el porcentaje

    // Dibujamos el texto del porcentaje
    svg.append('text')
      .attr('x', '50%') // Centrado horizontal
      .attr('y', '50%') // Centrado vertical
      .attr('dy', '.35em') // Ajuste fino vertical
      .attr('text-anchor', 'middle') // Anclaje de texto
      .style('fill', '#000') // Color de texto
      .style('font-weight', 'bold')
      .text(`${percentage}%`);

  }, [percentage]); // El hook se ejecuta cada vez que 'percentage' cambia

  return (
    <div className="progress-bar-container">
      <svg ref={svgRef}></svg>
    </div>
  );
};

export default ProgressBar;