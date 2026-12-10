import Measurement from './Measurement';
import React from 'react';
import type { Element } from '../types';
import StatusBadge from './StatusBadge';
import ConfidenceBadge from './ConfidenceBadge';

interface ElementTableProps {
  elements: Element[];
  onRowClick?: (element: Element) => void;
  selectedId?: string | null;
}

const ElementTable: React.FC<ElementTableProps> = ({ elements, onRowClick, selectedId }) => {
  const getTypeColor = (type: string) => {
    switch(type.toLowerCase()) {
      case 'wall': return 'bg-slate-100 text-slate-700 border-slate-300';
      case 'door': return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'window': return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'room': return 'bg-purple-50 text-purple-700 border-purple-200';
      default: return 'bg-gray-50 text-gray-700 border-gray-200';
    }
  };

  const getMainMeasurement = (el: Element) => {
    const key = el.type === 'wall' ? 'length' : el.type === 'room' ? 'area' : 'width';
    return el.measurements[key] !== undefined ? <Measurement name={key} value={el.measurements[key]} sources={el.properties.measurement_sources} /> : '-';
  };

  return (
    <div className="overflow-x-auto bg-white rounded-lg border border-slate-200">
      <table className="w-full text-sm text-left text-slate-600">
        <thead className="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
          <tr>
            <th className="px-4 py-3">ID</th>
            <th className="px-4 py-3">Type</th>
            <th className="px-4 py-3">Layer</th>
            <th className="px-4 py-3">Method</th>
            <th className="px-4 py-3">Rule match score</th>
            <th className="px-4 py-3">Measurement</th>
            <th className="px-4 py-3">Status</th>
          </tr>
        </thead>
        <tbody>
          {elements.map((el) => (
            <tr 
              key={el.id} 
              onClick={() => onRowClick?.(el)}
              className={`border-b border-slate-100 cursor-pointer hover:bg-slate-50 transition-colors ${
                selectedId === el.element_id ? 'bg-blue-50/50' : ''
              }`}
            >
              <td className="px-4 py-3 font-medium text-slate-900">{el.element_id}{el.properties.room_label && <span className="block text-xs">{el.properties.room_label}</span>}</td>
              <td className="px-4 py-3">
                <span className={`px-2.5 py-1 text-xs font-medium rounded-full border ${getTypeColor(el.type)}`}>
                  {el.type}
                </span>
              </td>
              <td className="px-4 py-3 text-slate-500">{el.layer || '-'}</td>
              <td className="px-4 py-3 text-xs">{el.detection_method}</td>
              <td className="px-4 py-3">
                <ConfidenceBadge confidence={el.confidence} />
              </td>
              <td className="px-4 py-3 font-mono text-xs">{getMainMeasurement(el)}</td>
              <td className="px-4 py-3">
                <StatusBadge status={el.verification_status} />
              </td>
            </tr>
          ))}
          {elements.length === 0 && (
            <tr>
              <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                No elements found.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};

export default ElementTable;
