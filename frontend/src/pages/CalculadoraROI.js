import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Progress } from '../components/ui/progress';
import { toast } from 'sonner';
import { Calculator, TrendingUp, AlertTriangle, CheckCircle, Info, Euro, Clock, Ruler } from 'lucide-react';
import { formatCurrency } from '../lib/utils';
import api from '../lib/api';

const CalculadoraROI = () => {
  const [preciosReferencia, setPreciosReferencia] = useState(null);
  const [resultado, setResultado] = useState(null);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    tipo_trabajo: 'reforma_bano',
    metros_cuadrados: '',
    coste_materiales: '',
    horas_mano_obra: '',
    coste_hora: 25,
    otros_gastos: '',
    precio_cliente: '',
    margen_deseado: 35,
  });

  useEffect(() => {
    loadPreciosReferencia();
  }, []);

  const loadPreciosReferencia = async () => {
    try {
      const response = await api.get('/calculadora/precios-referencia');
      setPreciosReferencia(response.data);
    } catch (error) {
      console.error('Error loading precios referencia:', error);
    }
  };

  const calcular = async () => {
    setLoading(true);
    try {
      const response = await api.post('/calculadora/roi', {
        tipo_trabajo: formData.tipo_trabajo,
        metros_cuadrados: parseFloat(formData.metros_cuadrados) || 0,
        coste_materiales: parseFloat(formData.coste_materiales) || 0,
        horas_mano_obra: parseFloat(formData.horas_mano_obra) || 0,
        coste_hora: parseFloat(formData.coste_hora) || 25,
        otros_gastos: parseFloat(formData.otros_gastos) || 0,
        precio_cliente: parseFloat(formData.precio_cliente) || 0,
        margen_deseado: parseFloat(formData.margen_deseado) || 35,
      });
      setResultado(response.data);
    } catch (error) {
      toast.error('Error al calcular');
    } finally {
      setLoading(false);
    }
  };

  const limpiar = () => {
    setFormData({
      tipo_trabajo: 'reforma_bano',
      metros_cuadrados: '',
      coste_materiales: '',
      horas_mano_obra: '',
      coste_hora: 25,
      otros_gastos: '',
      precio_cliente: '',
      margen_deseado: 35,
    });
    setResultado(null);
  };

  const tipoTrabajoActual = preciosReferencia?.tipos_trabajo?.find(
    t => t.id === formData.tipo_trabajo
  );

  const getIconForRecomendacion = (tipo) => {
    switch (tipo) {
      case 'success': return <CheckCircle className="w-4 h-4 text-green-600" />;
      case 'warning': return <AlertTriangle className="w-4 h-4 text-orange-500" />;
      default: return <Info className="w-4 h-4 text-blue-500" />;
    }
  };

  const getColorForRecomendacion = (tipo) => {
    switch (tipo) {
      case 'success': return 'bg-green-50 border-green-200';
      case 'warning': return 'bg-orange-50 border-orange-200';
      default: return 'bg-blue-50 border-blue-200';
    }
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="calculadora-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Calculadora ROI</h1>
        <p className="text-slate-500 text-sm mt-1">Calcula la rentabilidad de tus trabajos de reforma</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Formulario */}
        <Card className="lg:col-span-1 border-slate-200">
          <CardHeader className="pb-4">
            <CardTitle className="text-lg flex items-center gap-2">
              <Calculator className="w-5 h-5" />
              Datos del Trabajo
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Tipo de Trabajo</Label>
              <Select
                value={formData.tipo_trabajo}
                onValueChange={(value) => setFormData({ ...formData, tipo_trabajo: value })}
              >
                <SelectTrigger data-testid="tipo-trabajo-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {preciosReferencia?.tipos_trabajo?.map((tipo) => (
                    <SelectItem key={tipo.id} value={tipo.id}>{tipo.nombre}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {tipoTrabajoActual && (
                <p className="text-xs text-slate-500">
                  Precio mercado: {tipoTrabajoActual.min}-{tipoTrabajoActual.max} {tipoTrabajoActual.unidad}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label className="flex items-center gap-1">
                <Ruler className="w-3 h-3" />
                Metros Cuadrados
              </Label>
              <Input
                type="number"
                step="0.1"
                placeholder="Ej: 25"
                value={formData.metros_cuadrados}
                onChange={(e) => setFormData({ ...formData, metros_cuadrados: e.target.value })}
                data-testid="metros-input"
              />
            </div>

            <div className="space-y-2">
              <Label className="flex items-center gap-1">
                <Euro className="w-3 h-3" />
                Coste Materiales (€)
              </Label>
              <Input
                type="number"
                step="0.01"
                placeholder="Ej: 2500"
                value={formData.coste_materiales}
                onChange={(e) => setFormData({ ...formData, coste_materiales: e.target.value })}
                data-testid="materiales-input"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-2">
                <Label className="flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  Horas M.O.
                </Label>
                <Input
                  type="number"
                  step="0.5"
                  placeholder="Ej: 40"
                  value={formData.horas_mano_obra}
                  onChange={(e) => setFormData({ ...formData, horas_mano_obra: e.target.value })}
                  data-testid="horas-input"
                />
              </div>
              <div className="space-y-2">
                <Label>€/Hora</Label>
                <Input
                  type="number"
                  step="0.5"
                  value={formData.coste_hora}
                  onChange={(e) => setFormData({ ...formData, coste_hora: e.target.value })}
                  data-testid="coste-hora-input"
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label>Otros Gastos (€)</Label>
              <Input
                type="number"
                step="0.01"
                placeholder="Transporte, alquileres..."
                value={formData.otros_gastos}
                onChange={(e) => setFormData({ ...formData, otros_gastos: e.target.value })}
                data-testid="otros-gastos-input"
              />
            </div>

            <div className="pt-3 border-t border-slate-200 space-y-2">
              <Label>Precio al Cliente (€) <span className="text-slate-400 text-xs">(opcional)</span></Label>
              <Input
                type="number"
                step="0.01"
                placeholder="Dejar vacío para calcular"
                value={formData.precio_cliente}
                onChange={(e) => setFormData({ ...formData, precio_cliente: e.target.value })}
                data-testid="precio-cliente-input"
              />
              <p className="text-xs text-slate-500">Si lo dejas vacío, se calculará con el margen deseado</p>
            </div>

            <div className="space-y-2">
              <Label>Margen Deseado (%)</Label>
              <Input
                type="number"
                step="1"
                value={formData.margen_deseado}
                onChange={(e) => setFormData({ ...formData, margen_deseado: e.target.value })}
                data-testid="margen-input"
              />
            </div>

            <div className="flex gap-2 pt-2">
              <Button 
                onClick={calcular} 
                className="flex-1 bg-slate-900 hover:bg-slate-800"
                disabled={loading}
                data-testid="calcular-btn"
              >
                {loading ? 'Calculando...' : 'Calcular ROI'}
              </Button>
              <Button variant="outline" onClick={limpiar} data-testid="limpiar-btn">
                Limpiar
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Resultados */}
        <Card className="lg:col-span-2 border-slate-200">
          <CardHeader className="pb-4">
            <CardTitle className="text-lg flex items-center gap-2">
              <TrendingUp className="w-5 h-5" />
              Resultados
            </CardTitle>
          </CardHeader>
          <CardContent>
            {!resultado ? (
              <div className="text-center py-12 text-slate-500">
                <Calculator className="w-16 h-16 mx-auto mb-4 opacity-20" />
                <p>Introduce los datos del trabajo para calcular la rentabilidad</p>
              </div>
            ) : (
              <Tabs defaultValue="resumen" className="w-full">
                <TabsList className="grid w-full grid-cols-3 mb-6">
                  <TabsTrigger value="resumen">Resumen</TabsTrigger>
                  <TabsTrigger value="desglose">Desglose</TabsTrigger>
                  <TabsTrigger value="mercado">Mercado</TabsTrigger>
                </TabsList>

                <TabsContent value="resumen" className="space-y-6">
                  {/* KPIs principales */}
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="bg-slate-50 rounded-lg p-4 text-center">
                      <p className="text-xs text-slate-500 uppercase tracking-wide">Coste Total</p>
                      <p className="text-xl font-bold text-slate-900 mt-1">
                        {formatCurrency(resultado.resumen.coste_total)}
                      </p>
                    </div>
                    <div className="bg-slate-50 rounded-lg p-4 text-center">
                      <p className="text-xs text-slate-500 uppercase tracking-wide">Precio Sugerido</p>
                      <p className="text-xl font-bold text-slate-900 mt-1">
                        {formatCurrency(resultado.resumen.precio_sugerido)}
                      </p>
                    </div>
                    <div className="bg-green-50 rounded-lg p-4 text-center">
                      <p className="text-xs text-green-600 uppercase tracking-wide">Beneficio</p>
                      <p className="text-xl font-bold text-green-700 mt-1">
                        {formatCurrency(resultado.resumen.beneficio_bruto)}
                      </p>
                    </div>
                    <div className={`rounded-lg p-4 text-center ${resultado.resumen.roi_porcentaje >= 50 ? 'bg-green-50' : resultado.resumen.roi_porcentaje >= 25 ? 'bg-yellow-50' : 'bg-red-50'}`}>
                      <p className="text-xs text-slate-500 uppercase tracking-wide">ROI</p>
                      <p className={`text-xl font-bold mt-1 ${resultado.resumen.roi_porcentaje >= 50 ? 'text-green-700' : resultado.resumen.roi_porcentaje >= 25 ? 'text-yellow-700' : 'text-red-600'}`}>
                        {resultado.resumen.roi_porcentaje}%
                      </p>
                    </div>
                  </div>

                  {/* Margen Visual */}
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-600">Margen de beneficio</span>
                      <span className="font-semibold">{resultado.resumen.margen_porcentaje}%</span>
                    </div>
                    <Progress 
                      value={Math.min(resultado.resumen.margen_porcentaje, 100)} 
                      className="h-3"
                    />
                    <div className="flex justify-between text-xs text-slate-400">
                      <span>0%</span>
                      <span>Objetivo: {formData.margen_deseado}%</span>
                      <span>100%</span>
                    </div>
                  </div>

                  {/* Recomendaciones */}
                  <div className="space-y-2">
                    <p className="text-sm font-medium text-slate-700">Recomendaciones</p>
                    {resultado.recomendaciones.map((rec, i) => (
                      <div 
                        key={i} 
                        className={`flex items-start gap-3 p-3 rounded-lg border ${getColorForRecomendacion(rec.tipo)}`}
                      >
                        {getIconForRecomendacion(rec.tipo)}
                        <p className="text-sm text-slate-700">{rec.mensaje}</p>
                      </div>
                    ))}
                  </div>
                </TabsContent>

                <TabsContent value="desglose" className="space-y-6">
                  {/* Desglose de costes */}
                  <div className="space-y-4">
                    <p className="text-sm font-medium text-slate-700">Desglose de Costes</p>
                    <div className="space-y-3">
                      <div className="flex justify-between items-center">
                        <span className="text-slate-600">Materiales</span>
                        <span className="font-mono">{formatCurrency(resultado.desglose_costes.materiales)}</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-slate-600">Mano de obra ({resultado.metricas_avanzadas.horas_totales}h)</span>
                        <span className="font-mono">{formatCurrency(resultado.desglose_costes.mano_obra)}</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-slate-600">Otros gastos</span>
                        <span className="font-mono">{formatCurrency(resultado.desglose_costes.otros)}</span>
                      </div>
                      <div className="flex justify-between items-center pt-3 border-t border-slate-200">
                        <span className="font-medium text-slate-900">Total Costes</span>
                        <span className="font-mono font-bold">{formatCurrency(resultado.resumen.coste_total)}</span>
                      </div>
                    </div>
                  </div>

                  {/* Métricas por unidad */}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-slate-50 rounded-lg p-4">
                      <p className="text-xs text-slate-500 uppercase">Precio por m²</p>
                      <p className="text-lg font-bold text-slate-900 mt-1">
                        {formatCurrency(resultado.metricas_avanzadas.precio_m2)}
                      </p>
                    </div>
                    <div className="bg-slate-50 rounded-lg p-4">
                      <p className="text-xs text-slate-500 uppercase">Coste por m²</p>
                      <p className="text-lg font-bold text-slate-900 mt-1">
                        {formatCurrency(resultado.metricas_avanzadas.coste_m2)}
                      </p>
                    </div>
                    <div className="bg-green-50 rounded-lg p-4">
                      <p className="text-xs text-green-600 uppercase">Beneficio por hora</p>
                      <p className="text-lg font-bold text-green-700 mt-1">
                        {formatCurrency(resultado.metricas_avanzadas.beneficio_por_hora)}/h
                      </p>
                    </div>
                    <div className="bg-blue-50 rounded-lg p-4">
                      <p className="text-xs text-blue-600 uppercase">Horas totales</p>
                      <p className="text-lg font-bold text-blue-700 mt-1">
                        {resultado.metricas_avanzadas.horas_totales}h
                      </p>
                    </div>
                  </div>
                </TabsContent>

                <TabsContent value="mercado" className="space-y-6">
                  {/* Comparación mercado */}
                  <div className="space-y-4">
                    <p className="text-sm font-medium text-slate-700">
                      Comparación con Precios de Mercado
                    </p>
                    <div className={`p-4 rounded-lg border ${
                      resultado.comparacion_mercado.posicion === 'competitivo' 
                        ? 'bg-green-50 border-green-200' 
                        : resultado.comparacion_mercado.posicion === 'bajo'
                        ? 'bg-yellow-50 border-yellow-200'
                        : 'bg-orange-50 border-orange-200'
                    }`}>
                      <div className="flex items-center gap-2 mb-2">
                        {resultado.comparacion_mercado.posicion === 'competitivo' ? (
                          <CheckCircle className="w-5 h-5 text-green-600" />
                        ) : (
                          <AlertTriangle className="w-5 h-5 text-orange-500" />
                        )}
                        <span className="font-medium capitalize">
                          Precio {resultado.comparacion_mercado.posicion}
                        </span>
                      </div>
                      <p className="text-sm text-slate-600">
                        Tu precio: <strong>{formatCurrency(resultado.comparacion_mercado.tu_precio_m2)}/m²</strong>
                        <br />
                        Mercado: {resultado.comparacion_mercado.precio_min_mercado}-{resultado.comparacion_mercado.precio_max_mercado} €/m²
                      </p>
                    </div>
                  </div>

                  {/* Referencia de precios */}
                  {preciosReferencia && (
                    <div className="space-y-3">
                      <p className="text-sm font-medium text-slate-700">Precios de Referencia SERAMA</p>
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                          <thead>
                            <tr className="border-b border-slate-200">
                              <th className="text-left py-2">Tipo</th>
                              <th className="text-right py-2">Mín</th>
                              <th className="text-right py-2">Máx</th>
                              <th className="text-right py-2">Medio</th>
                            </tr>
                          </thead>
                          <tbody>
                            {preciosReferencia.tipos_trabajo.slice(0, 5).map((tipo) => (
                              <tr key={tipo.id} className="border-b border-slate-100">
                                <td className="py-2">{tipo.nombre}</td>
                                <td className="text-right py-2 font-mono">{tipo.min} €</td>
                                <td className="text-right py-2 font-mono">{tipo.max} €</td>
                                <td className="text-right py-2 font-mono font-medium">{tipo.medio} €</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      <p className="text-xs text-slate-400">* Precios por m² orientativos para Barcelona</p>
                    </div>
                  )}
                </TabsContent>
              </Tabs>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default CalculadoraROI;
