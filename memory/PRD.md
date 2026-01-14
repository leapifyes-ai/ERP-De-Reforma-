# ERP SERAMA - PRD (Product Requirements Document)

## Problema Original
Diseñar un ERP simple para Job Serrano, dueño de empresa de reformas/construcción tipo SERAMA. El ERP se centra en control interno: facturas, contabilidad ligera, presupuestos, gastos, pagos/cobros, incidencias, obras, materiales, organización y tiempos.

## Arquitectura Implementada
- **Backend**: FastAPI (Python) con MongoDB
- **Frontend**: React con Tailwind CSS + Shadcn/UI
- **Auth**: JWT con bcrypt
- **PDF**: ReportLab con motor profesional personalizado (`pdf_engine.py`)
- **Excel**: OpenPyXL para exportación de informes

## User Persona
**Job Serrano** - Dueño-operador de empresa de reformas en Barcelona. Necesita:
- Control de flujo de caja (cobros/pagos)
- Seguimiento de obras y márgenes
- Gestión de presupuestos con versiones
- Documentación de incidencias
- Lista de tareas diarias
- Documentos profesionales para clientes

## Requisitos Core (Implementados)

### Módulos
1. **Dashboard** - KPIs: cobros pendientes, facturas vencidas, presupuestos sin respuesta, obras activas/en riesgo, pagos próximos
2. **Clientes** - CRUD completo con datos operativos
3. **Presupuestos** - Con items/partidas, versiones, estados (borrador/enviado/aceptado/rechazado), PDF profesional
4. **Obras** - Estados (pendiente/en_curso/pausada/finalizada/cancelada), vinculación a presupuestos
5. **Gastos** - Por obra, categorías (material/mano_obra/transporte/otros)
6. **Facturas** - Con items, IVA, estados, vencimientos, PDF profesional
7. **Pagos a Proveedores** - Calendario de vencimientos
8. **Incidencias** - Por obra, gravedad (baja/media/alta/crítica), resolución
9. **Pendientes** - Tareas con prioridad y fechas límite
10. **Calculadora ROI** - Cálculo de rentabilidad por proyecto
11. **Configuración de Documentos** - Personalización de PDFs

## Lo Implementado

### Fase 1 - MVP (Enero 2025)
- ✅ Sistema completo de autenticación JWT
- ✅ Todos los módulos CRUD funcionando
- ✅ Dashboard con métricas en tiempo real
- ✅ Generación de PDFs para presupuestos y facturas
- ✅ Interfaz responsive en español
- ✅ Navegación con sidebar
- ✅ Estados y flujos de trabajo definidos
- ✅ **Datos de demostración** (5 clientes, 5 presupuestos, 3 obras, gastos, facturas, incidencias, pendientes)
- ✅ **Exportación a Excel** (Clientes, Presupuestos, Obras, Facturas, Gastos, Informe Completo)
- ✅ **Gráficos de Tendencias** (Ingresos/Gastos 6 meses, Margen por mes)
- ✅ **Objetivos configurables** (Anual, Trimestral, Mensual, Margen objetivo)
- ✅ **Calculadora ROI** completa para trabajos de reforma

### Fase 2 - Professional Document Engine (Enero 2025)
- ✅ **Motor de PDFs Profesional** - Diseño limpio estilo AON/Holded
- ✅ **Facturas PDF Profesionales**:
  - Header con datos de empresa y caja de número de factura
  - Fechas de emisión y vencimiento destacadas
  - Sección de datos del cliente
  - Tabla de conceptos con diseño moderno
  - Totales con Base Imponible, IVA, IRPF opcional
  - Información de pago destacada
  - Pie con texto legal
- ✅ **Presupuestos PDF Profesionales**:
  - Soporte para estructura de partidas y subpartidas
  - Unidades (m², ml, ud, kg, h, pa)
  - Subtotales por partida
  - Total general con impuestos
- ✅ **Configuración de Documentos** (`/configuracion-documentos`):
  - Tab "Datos Empresa": Nombre, CIF, Dirección, Teléfono, Email
  - Tab "Apariencia": Paletas predefinidas, Color Principal/Acento, Toggle Logo
  - Tab "Impuestos": Mostrar IVA (%), Mostrar IRPF (%)
  - Tab "Textos Legales": Texto legal, Información de pago
  - Vista previa profesional simulando A4 real
- ✅ **Editor de Partidas para Presupuestos**:
  - Componente `PresupuestoPartidasEditor.js`
  - Plantillas de partidas predefinidas (Demoliciones, Albañilería, Fontanería, etc.)
  - Unidades de medida comunes

### Fase 2.1 - Refinamiento Document Engine v1 (Enero 2025)
- ✅ **Descarga de PDF con autenticación**: Implementado fetch autenticado con blob
- ✅ **Vista previa profesional mejorada**: Simula documento A4 real con todos los elementos
- ✅ **Presupuestos con IVA configurable**:
  - Selector de IVA (0% Exento, 4% Superreducido, 10% Reducido, 21% General)
  - Cálculo automático de Subtotal, IVA y Total
  - Campos nuevos en modelo: subtotal, iva_percent, iva_amount, total
- ✅ **PDFs usan IVA del presupuesto**: Si el presupuesto tiene IVA configurado, se usa ese valor

### Fase 3 - Mejoras P1 (Enero 2025)
- ✅ **Calculadora ROI Mejorada**:
  - 6 tipos de trabajo: Reforma Integral, Baño, Cocina, Pintura, Fachada, Reparaciones
  - Iconos visuales por tipo
  - Precios de referencia del mercado (Barcelona)
  - Costes desglosados: Materiales, Mano de obra, Otros
  - Duración estimada en días
  - Selector de margen deseado (20%-50%)
  - Cálculo automático de precio sugerido
  - Métricas: ROI%, Margen%, Beneficio Neto, Precio/m², Beneficio/Hora, Beneficio/Día
  - Barra visual de progreso del margen
  - Recomendaciones automáticas según resultados
  - Comparación con precios de mercado (Bajo/Competitivo/Alto)
- ✅ **Exportaciones a Excel con Filtros**:
  - Presupuestos: filtro por fecha_desde, fecha_hasta, estado, cliente_id
  - Facturas: filtro por fecha_desde, fecha_hasta, estado, cliente_id
  - Obras: filtro por estado, cliente_id, fecha_desde, fecha_hasta
  - Clientes: filtro por búsqueda (search)
  - Fila de totales al final de cada exportación
- ✅ **Duplicar Presupuesto/Factura**:
  - Endpoint POST /api/presupuestos/{id}/duplicar
  - Endpoint POST /api/facturas/{id}/duplicar
  - Nuevo número automático (PRE-XXXX-XXXX / FAC-XXXX-XXXX)
  - Estado inicial: "borrador"
  - Copia todos los datos (cliente, items, importes)
  - Botón "Duplicar" en menú de acciones de ambas páginas

## Datos Demo Incluidos
- 5 clientes (María García, Carlos Rodríguez, Ana Martínez, Comunidad Eixample, Restaurant La Catalana)
- 5 presupuestos en diferentes estados
- 3 obras (1 finalizada, 2 en curso)
- 11 gastos asignados a obras
- 3 facturas
- 3 pagos a proveedores
- 2 incidencias
- 5 tareas pendientes

## Backlog Priorizado

### P0 (Crítico)
- [x] ~~Professional Document Engine~~ ✅ COMPLETADO

### P1 (Importante) - COMPLETADO
- [x] ~~Calculadora ROI mejorada~~ ✅ COMPLETADO (6 tipos de trabajo, métricas, recomendaciones)
- [x] ~~Exportaciones a Excel con filtros~~ ✅ COMPLETADO (fechas, estado, cliente)
- [x] ~~Duplicar presupuesto/factura~~ ✅ COMPLETADO
- [ ] Notificaciones email de vencimientos (SendGrid - API key pendiente del usuario)

### P2 (Mejoras) - PRÓXIMAS
- [ ] Calendario visual de obras (custom con Tailwind, vista mensual/semanal)
- [ ] Historial de cambios (audit log) - dentro de cada módulo
- [ ] Centro de Ayuda / Manual del ERP
- [ ] Búsqueda global
- [ ] Filtros avanzados en tablas

### P3 (Deuda Técnica)
- [ ] Añadir `data-testid` a todos los componentes interactivos
- [ ] Refactorizar `server.py` en múltiples routers
- [ ] Descomponer `DashboardPage.js` en componentes más pequeños

## Archivos Clave

### Backend
- `/app/backend/server.py` - API principal con todos los endpoints
- `/app/backend/pdf_engine.py` - Motor de generación de PDFs profesionales

### Frontend
- `/app/frontend/src/pages/ConfiguracionDocumentos.js` - Configuración de documentos
- `/app/frontend/src/components/PresupuestoPartidasEditor.js` - Editor de partidas
- `/app/frontend/src/pages/DashboardPage.js` - Dashboard con KPIs
- `/app/frontend/src/pages/CalculadoraROI.js` - Calculadora de ROI

## Endpoints API Nuevos (Document Engine)
- `GET /api/document-config` - Obtener configuración de documentos
- `PUT /api/document-config` - Actualizar configuración de documentos
- `GET /api/facturas/{id}/pdf` - Generar factura PDF profesional
- `GET /api/presupuestos/{id}/pdf` - Generar presupuesto PDF profesional

## Credenciales de Prueba
- Email: test@serama.es
- Password: test123

## Tests
- `/app/tests/test_document_config.py` - Tests del Document Engine (9 tests, 100% passed)
- `/app/test_reports/iteration_2.json` - Último reporte de tests
