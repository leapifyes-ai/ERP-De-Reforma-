# ERP SERAMA - PRD (Product Requirements Document)

## Problema Original
Diseñar un ERP simple para Job Serrano, dueño de empresa de reformas/construcción tipo SERAMA. El ERP se centra en control interno: facturas, contabilidad ligera, presupuestos, gastos, pagos/cobros, incidencias, obras, materiales, organización y tiempos.

## Arquitectura Implementada
- **Backend**: FastAPI (Python) con MongoDB
- **Frontend**: React con Tailwind CSS + Shadcn/UI
- **Auth**: JWT con bcrypt
- **PDF**: ReportLab para generación de presupuestos y facturas

## User Persona
**Job Serrano** - Dueño-operador de empresa de reformas en Barcelona. Necesita:
- Control de flujo de caja (cobros/pagos)
- Seguimiento de obras y márgenes
- Gestión de presupuestos con versiones
- Documentación de incidencias
- Lista de tareas diarias

## Requisitos Core (Implementados)

### Módulos
1. **Dashboard** - KPIs: cobros pendientes, facturas vencidas, presupuestos sin respuesta, obras activas/en riesgo, pagos próximos
2. **Clientes** - CRUD completo con datos operativos
3. **Presupuestos** - Con items, versiones, estados (borrador/enviado/aceptado/rechazado), PDF
4. **Obras** - Estados (pendiente/en_curso/pausada/finalizada/cancelada), vinculación a presupuestos
5. **Gastos** - Por obra, categorías (material/mano_obra/transporte/otros)
6. **Facturas** - Con items, IVA, estados, vencimientos, PDF
7. **Pagos a Proveedores** - Calendario de vencimientos
8. **Incidencias** - Por obra, gravedad (baja/media/alta/crítica), resolución
9. **Pendientes** - Tareas con prioridad y fechas límite

## Lo Implementado (Fecha: Enero 2025)
- ✅ Sistema completo de autenticación JWT
- ✅ Todos los módulos CRUD funcionando
- ✅ Dashboard con métricas en tiempo real
- ✅ Generación de PDFs para presupuestos y facturas
- ✅ Interfaz responsive en español
- ✅ Navegación con sidebar
- ✅ Estados y flujos de trabajo definidos

## Backlog Priorizado

### P0 (Crítico - Próximo)
- [ ] Backup automático de MongoDB
- [ ] Validaciones adicionales en formularios

### P1 (Importante)
- [ ] Exportación a Excel de informes
- [ ] Notificaciones de vencimientos por email
- [ ] Búsqueda global
- [ ] Filtros avanzados en tablas

### P2 (Mejoras)
- [ ] Calendario visual de obras
- [ ] Gráficos de tendencias en dashboard
- [ ] Historial de cambios (audit log)
- [ ] Duplicar presupuesto/factura
- [ ] Plantillas de presupuestos

## Próximos Pasos
1. Configurar credenciales de usuario de producción
2. Añadir más datos de ejemplo para demo
3. Implementar notificaciones email (opcional)
4. Mejorar gráficos del dashboard

## Credenciales de Prueba
- Email: job@serama.es
- Password: test123
