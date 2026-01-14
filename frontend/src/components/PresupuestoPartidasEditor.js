import React, { useState } from 'react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { Plus, Trash2, ChevronDown, ChevronRight, GripVertical } from 'lucide-react';
import { formatCurrency } from '../lib/utils';

const UNIDADES = [
  { value: 'ud', label: 'Unidad (ud)' },
  { value: 'm²', label: 'Metro cuadrado (m²)' },
  { value: 'ml', label: 'Metro lineal (ml)' },
  { value: 'm³', label: 'Metro cúbico (m³)' },
  { value: 'kg', label: 'Kilogramo (kg)' },
  { value: 'h', label: 'Hora (h)' },
  { value: 'pa', label: 'Partida alzada (pa)' },
];

const PLANTILLAS_PARTIDAS = [
  { nombre: 'Demoliciones y retirada', subpartidas: [] },
  { nombre: 'Albañilería', subpartidas: [] },
  { nombre: 'Fontanería', subpartidas: [] },
  { nombre: 'Electricidad', subpartidas: [] },
  { nombre: 'Carpintería', subpartidas: [] },
  { nombre: 'Pintura y acabados', subpartidas: [] },
  { nombre: 'Sanitarios y grifería', subpartidas: [] },
  { nombre: 'Otros trabajos', subpartidas: [] },
];

const PresupuestoPartidasEditor = ({ partidas, onChange }) => {
  const [expandedPartidas, setExpandedPartidas] = useState({});
  const [newSubpartida, setNewSubpartida] = useState({});

  const calculatePartidaTotal = (partida) => {
    return (partida.subpartidas || []).reduce((sum, sub) => {
      return sum + (sub.cantidad || 0) * (sub.precio_unitario || 0);
    }, 0);
  };

  const calculateGrandTotal = () => {
    return partidas.reduce((sum, partida) => sum + calculatePartidaTotal(partida), 0);
  };

  const togglePartida = (index) => {
    setExpandedPartidas(prev => ({ ...prev, [index]: !prev[index] }));
  };

  const addPartida = (nombre = '') => {
    const newPartida = { nombre: nombre || 'Partida ' + (partidas.length + 1), subpartidas: [] };
    onChange([...partidas, newPartida]);
    setExpandedPartidas(prev => ({ ...prev, [partidas.length]: true }));
  };

  const removePartida = (index) => {
    onChange(partidas.filter((_, i) => i !== index));
  };

  const updatePartidaNombre = (index, nombre) => {
    const updated = [...partidas];
    updated[index] = { ...updated[index], nombre };
    onChange(updated);
  };

  const addSubpartida = (partidaIndex) => {
    const sub = newSubpartida[partidaIndex] || {};
    if (!sub.descripcion) return;
    const updated = [...partidas];
    updated[partidaIndex] = {
      ...updated[partidaIndex],
      subpartidas: [
        ...(updated[partidaIndex].subpartidas || []),
        { descripcion: sub.descripcion || '', unidad: sub.unidad || 'ud', cantidad: parseFloat(sub.cantidad) || 1, precio_unitario: parseFloat(sub.precio_unitario) || 0 }
      ]
    };
    onChange(updated);
    setNewSubpartida(prev => ({ ...prev, [partidaIndex]: { descripcion: '', unidad: 'ud', cantidad: 1, precio_unitario: 0 } }));
  };

  const removeSubpartida = (partidaIndex, subIndex) => {
    const updated = [...partidas];
    updated[partidaIndex] = {
      ...updated[partidaIndex],
      subpartidas: updated[partidaIndex].subpartidas.filter((_, i) => i !== subIndex)
    };
    onChange(updated);
  };

  const updateSubpartida = (partidaIndex, subIndex, field, value) => {
    const updated = [...partidas];
    updated[partidaIndex].subpartidas[subIndex] = {
      ...updated[partidaIndex].subpartidas[subIndex],
      [field]: field === 'descripcion' || field === 'unidad' ? value : parseFloat(value) || 0
    };
    onChange(updated);
  };

  return (
    <div className="space-y-4" data-testid="partidas-editor">
      <div className="flex flex-wrap items-center gap-2">
        <Button type="button" variant="outline" size="sm" onClick={() => addPartida()} data-testid="add-partida-btn">
          <Plus className="w-4 h-4 mr-1" />Nueva Partida
        </Button>
        <div className="h-6 w-px bg-slate-200"></div>
        <span className="text-xs text-slate-500">Plantillas:</span>
        <Select onValueChange={(value) => addPartida(value)}>
          <SelectTrigger className="w-48 h-8 text-xs">
            <SelectValue placeholder="Añadir partida tipo" />
          </SelectTrigger>
          <SelectContent>
            {PLANTILLAS_PARTIDAS.map((p) => (
              <SelectItem key={p.nombre} value={p.nombre} className="text-sm">{p.nombre}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-3">
        {partidas.length === 0 ? (
          <div className="text-center py-8 border-2 border-dashed border-slate-200 rounded-lg">
            <p className="text-slate-500 text-sm">No hay partidas. Añade una para comenzar.</p>
          </div>
        ) : (
          partidas.map((partida, partidaIndex) => {
            const partidaTotal = calculatePartidaTotal(partida);
            const isExpanded = expandedPartidas[partidaIndex];
            return (
              <div key={partidaIndex} className="border border-slate-200 rounded-lg overflow-hidden" data-testid={'partida-' + partidaIndex}>
                <div className="flex items-center gap-2 px-3 py-2 bg-slate-800 text-white cursor-pointer" onClick={() => togglePartida(partidaIndex)}>
                  <GripVertical className="w-4 h-4 text-slate-400 cursor-grab" />
                  {isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                  <Input value={partida.nombre} onChange={(e) => { e.stopPropagation(); updatePartidaNombre(partidaIndex, e.target.value); }} onClick={(e) => e.stopPropagation()} className="flex-1 h-7 bg-slate-700 border-slate-600 text-white text-sm font-medium" data-testid={'partida-nombre-' + partidaIndex} />
                  <span className="text-sm font-mono px-2">{formatCurrency(partidaTotal)}</span>
                  <Button type="button" variant="ghost" size="icon" className="h-7 w-7 text-slate-400 hover:text-red-400 hover:bg-slate-700" onClick={(e) => { e.stopPropagation(); removePartida(partidaIndex); }} data-testid={'remove-partida-' + partidaIndex}><Trash2 className="w-4 h-4" /></Button>
                </div>
                {isExpanded && (
                  <div className="p-3 space-y-2 bg-slate-50">
                    {(partida.subpartidas || []).length > 0 && (
                      <div className="space-y-1">
                        <div className="grid grid-cols-12 gap-2 px-2 text-xs text-slate-500 font-medium">
                          <div className="col-span-5">Concepto</div>
                          <div className="col-span-2">Unidad</div>
                          <div className="col-span-1 text-right">Cant.</div>
                          <div className="col-span-2 text-right">Precio</div>
                          <div className="col-span-2 text-right">Importe</div>
                        </div>
                        {partida.subpartidas.map((sub, subIndex) => (
                          <div key={subIndex} className="grid grid-cols-12 gap-2 items-center bg-white p-2 rounded border border-slate-200">
                            <Input value={sub.descripcion} onChange={(e) => updateSubpartida(partidaIndex, subIndex, 'descripcion', e.target.value)} className="col-span-5 h-8 text-sm" placeholder="Descripción" />
                            <Select value={sub.unidad} onValueChange={(value) => updateSubpartida(partidaIndex, subIndex, 'unidad', value)}>
                              <SelectTrigger className="col-span-2 h-8 text-xs"><SelectValue /></SelectTrigger>
                              <SelectContent>{UNIDADES.map((u) => (<SelectItem key={u.value} value={u.value} className="text-xs">{u.label}</SelectItem>))}</SelectContent>
                            </Select>
                            <Input type="number" step="0.01" value={sub.cantidad} onChange={(e) => updateSubpartida(partidaIndex, subIndex, 'cantidad', e.target.value)} className="col-span-1 h-8 text-sm text-right" />
                            <Input type="number" step="0.01" value={sub.precio_unitario} onChange={(e) => updateSubpartida(partidaIndex, subIndex, 'precio_unitario', e.target.value)} className="col-span-2 h-8 text-sm text-right font-mono" />
                            <div className="col-span-2 flex items-center justify-end gap-1">
                              <span className="text-sm font-mono font-medium">{formatCurrency(sub.cantidad * sub.precio_unitario)}</span>
                              <Button type="button" variant="ghost" size="icon" className="h-6 w-6 text-slate-400 hover:text-red-500" onClick={() => removeSubpartida(partidaIndex, subIndex)}><Trash2 className="w-3 h-3" /></Button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="grid grid-cols-12 gap-2 items-center pt-2 border-t border-slate-200">
                      <Input value={newSubpartida[partidaIndex]?.descripcion || ''} onChange={(e) => setNewSubpartida(prev => ({ ...prev, [partidaIndex]: { ...prev[partidaIndex], descripcion: e.target.value } }))} className="col-span-5 h-8 text-sm" placeholder="Nuevo concepto..." data-testid={'new-sub-desc-' + partidaIndex} />
                      <Select value={newSubpartida[partidaIndex]?.unidad || 'ud'} onValueChange={(value) => setNewSubpartida(prev => ({ ...prev, [partidaIndex]: { ...prev[partidaIndex], unidad: value } }))}>
                        <SelectTrigger className="col-span-2 h-8 text-xs"><SelectValue /></SelectTrigger>
                        <SelectContent>{UNIDADES.map((u) => (<SelectItem key={u.value} value={u.value} className="text-xs">{u.label}</SelectItem>))}</SelectContent>
                      </Select>
                      <Input type="number" step="0.01" value={newSubpartida[partidaIndex]?.cantidad || ''} onChange={(e) => setNewSubpartida(prev => ({ ...prev, [partidaIndex]: { ...prev[partidaIndex], cantidad: e.target.value } }))} className="col-span-1 h-8 text-sm text-right" placeholder="1" data-testid={'new-sub-cant-' + partidaIndex} />
                      <Input type="number" step="0.01" value={newSubpartida[partidaIndex]?.precio_unitario || ''} onChange={(e) => setNewSubpartida(prev => ({ ...prev, [partidaIndex]: { ...prev[partidaIndex], precio_unitario: e.target.value } }))} className="col-span-2 h-8 text-sm text-right font-mono" placeholder="0.00" data-testid={'new-sub-precio-' + partidaIndex} />
                      <div className="col-span-2 flex justify-end">
                        <Button type="button" variant="default" size="sm" className="h-8" onClick={() => addSubpartida(partidaIndex)} data-testid={'add-sub-btn-' + partidaIndex}><Plus className="w-4 h-4" /></Button>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {partidas.length > 0 && (
        <div className="flex justify-end p-4 bg-slate-900 rounded-lg">
          <div className="text-right">
            <p className="text-sm text-slate-400">Total Presupuesto</p>
            <p className="text-2xl font-bold text-white font-mono" data-testid="grand-total">{formatCurrency(calculateGrandTotal())}</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default PresupuestoPartidasEditor;
