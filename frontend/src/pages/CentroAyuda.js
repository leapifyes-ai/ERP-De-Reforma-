import React, { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '../components/ui/accordion';
import { 
  HelpCircle, 
  Search,
  LayoutDashboard,
  Users,
  FileText,
  Building2,
  Receipt,
  Wallet,
  CreditCard,
  AlertTriangle,
  CheckSquare,
  Calculator,
  Settings,
  Calendar,
  BookOpen,
  ChevronRight,
  Lightbulb,
  Target,
  TrendingUp,
  Clock,
  Shield
} from 'lucide-react';

const SECCIONES = [
  {
    id: 'inicio',
    titulo: '¿Qué es SERAMA ERP?',
    icon: BookOpen,
    contenido: `
      <h3>Tu sistema de gestión para reformas y construcción</h3>
      <p>SERAMA ERP es una herramienta diseñada específicamente para empresas de reformas y construcción que quieren tener <strong>control total</strong> sobre su negocio sin complicaciones.</p>
      
      <h4>¿Qué puedes hacer?</h4>
      <ul>
        <li><strong>Gestionar clientes</strong> - Toda la información de tus clientes en un solo lugar</li>
        <li><strong>Crear presupuestos</strong> - Presupuestos profesionales con partidas detalladas</li>
        <li><strong>Controlar obras</strong> - Seguimiento del estado y progreso de cada trabajo</li>
        <li><strong>Facturar</strong> - Genera facturas profesionales en PDF</li>
        <li><strong>Controlar gastos</strong> - Saber cuánto gastas en cada obra</li>
        <li><strong>Planificar pagos</strong> - No olvides ningún pago a proveedores</li>
        <li><strong>Registrar incidencias</strong> - Documenta problemas para no repetirlos</li>
        <li><strong>Calcular rentabilidad</strong> - Saber si tus trabajos son rentables</li>
      </ul>
      
      <h4>Filosofía del sistema</h4>
      <p>Hemos diseñado SERAMA ERP pensando en que <strong>no necesitas ser contable ni informático</strong> para usarlo. Todo está pensado para que sea intuitivo y te ayude a tomar mejores decisiones de negocio.</p>
    `
  },
  {
    id: 'dashboard',
    titulo: 'Dashboard - Panel Principal',
    icon: LayoutDashboard,
    contenido: `
      <h3>Tu centro de control</h3>
      <p>El Dashboard es la primera pantalla que ves al entrar. Te muestra un <strong>resumen rápido</strong> de todo lo importante.</p>
      
      <h4>¿Qué ves en el Dashboard?</h4>
      <ul>
        <li><strong>Facturas pendientes de cobro</strong> - Cuánto dinero te deben</li>
        <li><strong>Facturas vencidas</strong> - Las que ya deberían estar pagadas</li>
        <li><strong>Presupuestos esperando respuesta</strong> - Los que has enviado pero no han contestado</li>
        <li><strong>Obras activas</strong> - Trabajos en curso</li>
        <li><strong>Próximos pagos</strong> - Lo que tienes que pagar pronto</li>
      </ul>
      
      <h4>Gráficos</h4>
      <ul>
        <li><strong>Tendencia de ingresos/gastos</strong> - Cómo va tu facturación mes a mes</li>
        <li><strong>Margen mensual</strong> - Tu beneficio real</li>
        <li><strong>Objetivos</strong> - Comparación con tus metas</li>
      </ul>
      
      <h4>Consejo</h4>
      <p>Revisa el Dashboard cada mañana. Te llevará 30 segundos y sabrás exactamente qué necesita tu atención.</p>
    `
  },
  {
    id: 'clientes',
    titulo: 'Clientes',
    icon: Users,
    contenido: `
      <h3>Gestión de clientes</h3>
      <p>Aquí guardas toda la información de tus clientes: particulares, comunidades, empresas...</p>
      
      <h4>Datos que puedes guardar</h4>
      <ul>
        <li>Nombre completo o razón social</li>
        <li>Teléfono y email</li>
        <li>Dirección</li>
        <li>NIF/CIF (para facturas)</li>
        <li>Notas internas</li>
      </ul>
      
      <h4>¿Para qué sirve?</h4>
      <ul>
        <li>Al crear un presupuesto o factura, seleccionas el cliente y sus datos se rellenan automáticamente</li>
        <li>Puedes ver todo el historial de un cliente: presupuestos, obras, facturas</li>
        <li>Buscador rápido para encontrar clientes</li>
      </ul>
      
      <h4>Consejo</h4>
      <p>Añade siempre el email del cliente. Te servirá para enviar presupuestos y facturas.</p>
    `
  },
  {
    id: 'presupuestos',
    titulo: 'Presupuestos',
    icon: FileText,
    contenido: `
      <h3>Crea presupuestos profesionales</h3>
      <p>Los presupuestos son la base de tu negocio. Aquí los creas, gestionas y conviertes en obras.</p>
      
      <h4>Estados de un presupuesto</h4>
      <ul>
        <li><strong>Borrador</strong> - Aún lo estás preparando</li>
        <li><strong>Enviado</strong> - Ya lo has mandado al cliente</li>
        <li><strong>Aceptado</strong> - ¡El cliente ha dicho que sí!</li>
        <li><strong>Rechazado</strong> - El cliente ha dicho que no</li>
      </ul>
      
      <h4>Estructura del presupuesto</h4>
      <p>Puedes añadir <strong>partidas</strong> con:</p>
      <ul>
        <li>Descripción del trabajo</li>
        <li>Unidad de medida (m², ml, ud, horas...)</li>
        <li>Cantidad</li>
        <li>Precio unitario</li>
      </ul>
      <p>El sistema calcula automáticamente subtotales, IVA y total.</p>
      
      <h4>Funciones útiles</h4>
      <ul>
        <li><strong>Descargar PDF</strong> - Genera un documento profesional para enviar</li>
        <li><strong>Duplicar</strong> - Crea una copia para un trabajo similar</li>
        <li><strong>Versiones</strong> - El sistema guarda la versión del presupuesto</li>
      </ul>
      
      <h4>Consejo</h4>
      <p>Usa la función "Duplicar" cuando tengas trabajos similares. Te ahorrará mucho tiempo.</p>
    `
  },
  {
    id: 'obras',
    titulo: 'Obras',
    icon: Building2,
    contenido: `
      <h3>Control de tus trabajos</h3>
      <p>Cada trabajo que haces es una "obra". Aquí las gestionas desde que empiezan hasta que terminan.</p>
      
      <h4>Estados de una obra</h4>
      <ul>
        <li><strong>Pendiente</strong> - Aprobada pero aún no has empezado</li>
        <li><strong>En curso</strong> - Estás trabajando en ella</li>
        <li><strong>Pausada</strong> - Temporalmente detenida</li>
        <li><strong>Finalizada</strong> - ¡Trabajo completado!</li>
        <li><strong>Cancelada</strong> - Se ha anulado</li>
      </ul>
      
      <h4>Información de la obra</h4>
      <ul>
        <li>Cliente asociado</li>
        <li>Presupuesto del que viene</li>
        <li>Dirección del trabajo</li>
        <li>Fecha de inicio y fin prevista</li>
        <li>Presupuesto económico</li>
      </ul>
      
      <h4>Vinculación con gastos</h4>
      <p>Cuando registras un gasto, lo asocias a una obra. Así sabes <strong>cuánto te está costando realmente</strong> cada trabajo.</p>
      
      <h4>Calendario</h4>
      <p>Usa el <strong>Calendario de Obras</strong> para ver visualmente cuándo tienes cada trabajo programado.</p>
    `
  },
  {
    id: 'facturas',
    titulo: 'Facturas',
    icon: Receipt,
    contenido: `
      <h3>Facturación profesional</h3>
      <p>Crea facturas legales y profesionales para cobrar tus trabajos.</p>
      
      <h4>Estados de una factura</h4>
      <ul>
        <li><strong>Borrador</strong> - Aún no está lista</li>
        <li><strong>Pendiente</strong> - Emitida, esperando cobro</li>
        <li><strong>Enviada</strong> - Ya se la has mandado al cliente</li>
        <li><strong>Cobrada</strong> - ¡Dinero en el banco!</li>
        <li><strong>Vencida</strong> - Ha pasado la fecha de pago</li>
      </ul>
      
      <h4>Datos de la factura</h4>
      <ul>
        <li>Número automático (FAC-2025-0001...)</li>
        <li>Fecha de emisión y vencimiento</li>
        <li>Conceptos facturados</li>
        <li>Base imponible, IVA y total</li>
      </ul>
      
      <h4>PDF profesional</h4>
      <p>El sistema genera facturas en PDF con:</p>
      <ul>
        <li>Tus datos de empresa</li>
        <li>Datos del cliente</li>
        <li>Desglose completo</li>
        <li>Información de pago</li>
        <li>Texto legal</li>
      </ul>
      
      <h4>Consejo</h4>
      <p>Configura tus datos de empresa en <strong>Configuración de Documentos</strong> para que aparezcan correctamente en las facturas.</p>
    `
  },
  {
    id: 'gastos',
    titulo: 'Gastos',
    icon: Wallet,
    contenido: `
      <h3>Control de lo que gastas</h3>
      <p>Registra todos los gastos asociados a tus obras para saber tu <strong>beneficio real</strong>.</p>
      
      <h4>Tipos de gastos</h4>
      <ul>
        <li><strong>Material</strong> - Compras de materiales</li>
        <li><strong>Mano de obra</strong> - Pagos a trabajadores</li>
        <li><strong>Transporte</strong> - Desplazamientos, alquiler de vehículos</li>
        <li><strong>Otros</strong> - Cualquier otro gasto</li>
      </ul>
      
      <h4>Información a registrar</h4>
      <ul>
        <li>Obra a la que pertenece</li>
        <li>Descripción del gasto</li>
        <li>Importe</li>
        <li>Fecha</li>
        <li>Proveedor (opcional)</li>
      </ul>
      
      <h4>¿Por qué es importante?</h4>
      <p>Si no registras los gastos, no sabrás si una obra te está dando beneficio o pérdidas. El margen real = lo que cobras - lo que gastas.</p>
      
      <h4>Consejo</h4>
      <p>Registra los gastos el mismo día que los haces. Si lo dejas para después, se te olvidarán.</p>
    `
  },
  {
    id: 'pagos',
    titulo: 'Pagos a Proveedores',
    icon: CreditCard,
    contenido: `
      <h3>No olvides ningún pago</h3>
      <p>Gestiona los pagos que tienes que hacer a proveedores, subcontratas, etc.</p>
      
      <h4>Estados de un pago</h4>
      <ul>
        <li><strong>Pendiente</strong> - Aún no lo has pagado</li>
        <li><strong>Pagado</strong> - Ya está abonado</li>
        <li><strong>Vencido</strong> - Deberías haberlo pagado ya</li>
      </ul>
      
      <h4>Información a registrar</h4>
      <ul>
        <li>Proveedor</li>
        <li>Concepto</li>
        <li>Importe</li>
        <li>Fecha límite de pago</li>
      </ul>
      
      <h4>En el Dashboard</h4>
      <p>Verás los pagos próximos a vencer para que no se te pase ninguno.</p>
    `
  },
  {
    id: 'incidencias',
    titulo: 'Incidencias',
    icon: AlertTriangle,
    contenido: `
      <h3>Documenta los problemas</h3>
      <p>Registra cualquier problema que surja en una obra. Esto te ayuda a:</p>
      <ul>
        <li>No olvidar resolverlo</li>
        <li>Tener documentación si hay reclamaciones</li>
        <li>Aprender de los errores</li>
      </ul>
      
      <h4>Niveles de gravedad</h4>
      <ul>
        <li><strong>Baja</strong> - Problema menor</li>
        <li><strong>Media</strong> - Requiere atención</li>
        <li><strong>Alta</strong> - Urgente</li>
        <li><strong>Crítica</strong> - Para todo y resuélvelo</li>
      </ul>
      
      <h4>Información a registrar</h4>
      <ul>
        <li>Obra afectada</li>
        <li>Descripción del problema</li>
        <li>Gravedad</li>
        <li>Estado (abierta/resuelta)</li>
        <li>Solución aplicada</li>
      </ul>
    `
  },
  {
    id: 'pendientes',
    titulo: 'Tareas Pendientes',
    icon: CheckSquare,
    contenido: `
      <h3>Tu lista de tareas</h3>
      <p>Anota todo lo que tienes que hacer para no olvidarte de nada.</p>
      
      <h4>Información de cada tarea</h4>
      <ul>
        <li>Descripción</li>
        <li>Fecha límite</li>
        <li>Prioridad (alta/media/baja)</li>
        <li>Estado (pendiente/completada)</li>
      </ul>
      
      <h4>En el Dashboard</h4>
      <p>Las tareas pendientes más urgentes aparecen en el panel principal.</p>
      
      <h4>Consejo</h4>
      <p>Revisa tus pendientes cada mañana. Empieza siempre por las de prioridad alta.</p>
    `
  },
  {
    id: 'calculadora',
    titulo: 'Calculadora ROI',
    icon: Calculator,
    contenido: `
      <h3>¿Es rentable este trabajo?</h3>
      <p>Antes de dar un presupuesto, usa la calculadora para saber si el trabajo te sale a cuenta.</p>
      
      <h4>Tipos de trabajo</h4>
      <ul>
        <li>Reforma integral</li>
        <li>Baño completo</li>
        <li>Cocina</li>
        <li>Pintura</li>
        <li>Fachada</li>
        <li>Reparaciones</li>
      </ul>
      
      <h4>Datos que introduces</h4>
      <ul>
        <li>Metros cuadrados</li>
        <li>Coste de materiales</li>
        <li>Horas de mano de obra</li>
        <li>Precio por hora</li>
        <li>Otros gastos</li>
        <li>Duración estimada</li>
      </ul>
      
      <h4>Resultados que obtienes</h4>
      <ul>
        <li><strong>Coste total</strong> - Lo que te va a costar</li>
        <li><strong>Precio sugerido</strong> - Lo que deberías cobrar</li>
        <li><strong>Beneficio neto</strong> - Lo que te quedará</li>
        <li><strong>ROI</strong> - Retorno de la inversión (%)</li>
        <li><strong>Precio por m²</strong> - Para comparar con el mercado</li>
      </ul>
      
      <h4>Recomendaciones</h4>
      <p>El sistema te da consejos automáticos según el margen calculado.</p>
    `
  },
  {
    id: 'calendario',
    titulo: 'Calendario de Obras',
    icon: Calendar,
    contenido: `
      <h3>Vista visual de tus trabajos</h3>
      <p>El calendario te muestra todas tus obras de forma visual.</p>
      
      <h4>Vistas disponibles</h4>
      <ul>
        <li><strong>Mes</strong> - Vista mensual completa</li>
        <li><strong>Semana</strong> - Detalle de la semana actual</li>
      </ul>
      
      <h4>Colores por estado</h4>
      <ul>
        <li><span style="color:#3b82f6">●</span> <strong>Azul</strong> - En curso</li>
        <li><span style="color:#22c55e">●</span> <strong>Verde</strong> - Finalizada</li>
        <li><span style="color:#f59e0b">●</span> <strong>Amarillo</strong> - Pausada</li>
        <li><span style="color:#ef4444">●</span> <strong>Rojo</strong> - Cancelada</li>
        <li><span style="color:#94a3b8">●</span> <strong>Gris</strong> - Pendiente</li>
      </ul>
      
      <h4>Interacción</h4>
      <p>Haz clic en cualquier obra para ver sus detalles y acceder a ella.</p>
    `
  },
  {
    id: 'configuracion',
    titulo: 'Configuración de Documentos',
    icon: Settings,
    contenido: `
      <h3>Personaliza tus documentos</h3>
      <p>Configura cómo aparecen tus facturas y presupuestos.</p>
      
      <h4>Datos de empresa</h4>
      <ul>
        <li>Nombre de la empresa</li>
        <li>CIF/NIF</li>
        <li>Dirección</li>
        <li>Teléfono</li>
        <li>Email</li>
      </ul>
      
      <h4>Apariencia</h4>
      <ul>
        <li>Color principal</li>
        <li>Mostrar/ocultar logo</li>
        <li>Paletas predefinidas</li>
      </ul>
      
      <h4>Impuestos</h4>
      <ul>
        <li>IVA (0%, 4%, 10%, 21%)</li>
        <li>IRPF (para autónomos)</li>
      </ul>
      
      <h4>Textos legales</h4>
      <ul>
        <li>Condiciones generales</li>
        <li>Información de pago (IBAN, etc.)</li>
      </ul>
    `
  },
  {
    id: 'acerca',
    titulo: 'Acerca de SERAMA ERP',
    icon: Shield,
    contenido: `
      <h3>Sobre el Sistema</h3>
      <p>SERAMA ERP es una solución de gestión empresarial diseñada específicamente para empresas de reformas y construcción.</p>
      
      <h4>Desarrollo y Autoría</h4>
      <div style="background: #f8fafc; border-radius: 8px; padding: 16px; margin: 16px 0; border-left: 4px solid #1e3a5f;">
        <p style="margin: 0 0 8px 0;"><strong>ERP desarrollado, ideado y construido por:</strong></p>
        <p style="margin: 0 0 4px 0; color: #1e3a5f; font-weight: 600;">DigitalLeap Solutions S.L.</p>
        <p style="margin: 0 0 12px 0; font-size: 13px; color: #64748b;">Marca tecnológica: <strong style="color: #1e3a5f;">Leapifyes</strong></p>
        <p style="margin: 0; font-size: 13px; color: #64748b;">Dirección y concepto: <strong style="color: #334155;">Ricardo Serrano</strong></p>
      </div>
      
      <h4>Características</h4>
      <ul>
        <li>Interfaz intuitiva y fácil de usar</li>
        <li>Documentos PDF profesionales</li>
        <li>Control completo de obras y proyectos</li>
        <li>Calculadora de rentabilidad integrada</li>
        <li>Exportación de datos a Excel</li>
        <li>Calendario visual de planificación</li>
      </ul>
      
      <h4>Versión</h4>
      <p>SERAMA ERP v1.0 - Enero 2025</p>
    `
  }
];

const FAQ = [
  {
    pregunta: '¿Cómo creo mi primer presupuesto?',
    respuesta: 'Ve a Presupuestos → Nuevo Presupuesto. Selecciona un cliente (o créalo primero), añade un título, y luego ve añadiendo las partidas con descripción, cantidad y precio. El sistema calcula todo automáticamente.'
  },
  {
    pregunta: '¿Cómo paso un presupuesto a obra?',
    respuesta: 'Cuando el cliente acepta, cambia el estado del presupuesto a "Aceptado". Luego ve a Obras → Nueva Obra y selecciona el presupuesto. Los datos se vincularán automáticamente.'
  },
  {
    pregunta: '¿Cómo sé si una obra me está dando beneficio?',
    respuesta: 'Registra todos los gastos asociados a la obra en la sección Gastos. El sistema comparará lo presupuestado con lo gastado realmente y te mostrará el margen.'
  },
  {
    pregunta: '¿Puedo modificar una factura ya emitida?',
    respuesta: 'Si la factura está en estado "Borrador", sí. Una vez emitida, lo correcto legalmente es crear una factura rectificativa. Puedes usar "Duplicar" y ajustar los importes.'
  },
  {
    pregunta: '¿Cómo cambio mis datos de empresa en las facturas?',
    respuesta: 'Ve a Configuración de Documentos. Ahí puedes cambiar el nombre, CIF, dirección y todos los datos que aparecen en los PDFs.'
  },
  {
    pregunta: '¿Qué hago si un cliente no paga?',
    respuesta: 'Cambia el estado de la factura a "Vencida". Aparecerá destacada en el Dashboard como factura pendiente de cobro. Puedes añadir notas con los intentos de cobro.'
  },
  {
    pregunta: '¿Puedo exportar mis datos?',
    respuesta: 'Sí. En el Dashboard tienes botones para exportar a Excel: clientes, presupuestos, obras, facturas, gastos o un informe completo. Puedes filtrar por fechas y estado.'
  },
  {
    pregunta: '¿El sistema aplica IVA automáticamente?',
    respuesta: 'Sí. En Configuración de Documentos defines el IVA por defecto (21% normalmente). En cada presupuesto puedes cambiarlo si necesitas otro tipo (4%, 10%, etc.).'
  }
];

const CentroAyuda = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [activeSection, setActiveSection] = useState('inicio');

  const filteredSecciones = SECCIONES.filter(s => 
    s.titulo.toLowerCase().includes(searchTerm.toLowerCase()) ||
    s.contenido.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const filteredFAQ = FAQ.filter(f =>
    f.pregunta.toLowerCase().includes(searchTerm.toLowerCase()) ||
    f.respuesta.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const currentSection = SECCIONES.find(s => s.id === activeSection);

  return (
    <div className="space-y-6 animate-fade-in" data-testid="ayuda-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Centro de Ayuda</h1>
          <p className="text-slate-500 text-sm mt-1">Aprende a usar SERAMA ERP</p>
        </div>
        
        {/* Search */}
        <div className="relative w-full sm:w-80">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input
            placeholder="Buscar en la ayuda..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-9"
            data-testid="search-help"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar - Sections */}
        <div className="lg:col-span-1 space-y-2">
          <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider px-2 mb-3">
            Secciones
          </p>
          {filteredSecciones.map((seccion) => {
            const Icon = seccion.icon;
            const isActive = activeSection === seccion.id;
            return (
              <button
                key={seccion.id}
                onClick={() => setActiveSection(seccion.id)}
                data-testid={`nav-${seccion.id}`}
                className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-left transition-colors ${
                  isActive 
                    ? 'bg-slate-900 text-white' 
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Icon className="w-4 h-4 flex-shrink-0" />
                <span className="text-sm truncate">{seccion.titulo}</span>
              </button>
            );
          })}
        </div>

        {/* Main Content */}
        <div className="lg:col-span-3 space-y-6">
          {/* Current Section Content */}
          {currentSection && (
            <Card className="border-slate-200">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <currentSection.icon className="w-5 h-5 text-slate-500" />
                  {currentSection.titulo}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div 
                  className="prose prose-slate prose-sm max-w-none
                    prose-headings:text-slate-900 prose-headings:font-semibold
                    prose-h3:text-lg prose-h3:mt-0 prose-h3:mb-3
                    prose-h4:text-base prose-h4:mt-4 prose-h4:mb-2
                    prose-p:text-slate-600 prose-p:leading-relaxed
                    prose-ul:text-slate-600 prose-ul:my-2
                    prose-li:my-0.5
                    prose-strong:text-slate-900"
                  dangerouslySetInnerHTML={{ __html: currentSection.contenido }}
                />
              </CardContent>
            </Card>
          )}

          {/* Quick Tips */}
          <Card className="border-slate-200 bg-gradient-to-br from-amber-50 to-orange-50">
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2 text-amber-800">
                <Lightbulb className="w-5 h-5" />
                Consejos Rápidos
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {[
                  { icon: Target, text: 'Revisa el Dashboard cada mañana' },
                  { icon: Clock, text: 'Registra gastos el mismo día' },
                  { icon: TrendingUp, text: 'Usa la calculadora antes de presupuestar' },
                  { icon: Shield, text: 'Documenta todas las incidencias' },
                ].map((tip, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-sm text-amber-900">
                    <tip.icon className="w-4 h-4 text-amber-600" />
                    <span>{tip.text}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* FAQ */}
          <Card className="border-slate-200">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <HelpCircle className="w-5 h-5 text-slate-500" />
                Preguntas Frecuentes
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Accordion type="single" collapsible className="w-full">
                {filteredFAQ.map((faq, idx) => (
                  <AccordionItem key={idx} value={`faq-${idx}`}>
                    <AccordionTrigger className="text-left text-sm font-medium">
                      {faq.pregunta}
                    </AccordionTrigger>
                    <AccordionContent className="text-sm text-slate-600">
                      {faq.respuesta}
                    </AccordionContent>
                  </AccordionItem>
                ))}
              </Accordion>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default CentroAyuda;
