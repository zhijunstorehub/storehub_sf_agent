import React, { memo } from 'react';
import { Handle, Position, NodeProps } from '@xyflow/react';
import { Zap, Calendar, Layers } from 'lucide-react';

interface VisionNodeData {
  title: string;
  status: 'planned' | 'future';
  description: string;
  layers: string[];
  timeline: string;
}

export const VisionNode = memo(({ data }: NodeProps<VisionNodeData>) => {
  const isPlanned = data.status === 'planned';
  
  return (
    <div className={`bg-white/95 ${isPlanned ? 'border-purple-400 bg-purple-50' : 'border-orange-400 bg-orange-50'} border-2 rounded-lg p-4 min-w-[320px] max-w-[360px] shadow-xl backdrop-blur-sm hover:shadow-2xl transition-all duration-200`}>
      <Handle type="target" position={Position.Top} className="!bg-gray-400" />
      <Handle type="target" position={Position.Left} className="!bg-gray-400" />
      
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xl font-bold text-gray-900 leading-tight">{data.title}</h3>
        <div className={`flex items-center space-x-1 px-3 py-1 rounded-full ${isPlanned ? 'bg-purple-500/20 border-purple-500' : 'bg-orange-500/20 border-orange-500'} border`}>
          <Zap className={`w-4 h-4 ${isPlanned ? 'text-purple-700' : 'text-orange-700'}`} />
          <span className={`text-sm font-bold ${isPlanned ? 'text-purple-700' : 'text-orange-700'} capitalize`}>{data.status}</span>
        </div>
      </div>
      
      {/* Description */}
      <p className="text-base text-gray-800 mb-4 leading-relaxed font-medium">{data.description}</p>
      
      {/* Timeline */}
      <div className="flex items-center space-x-2 mb-4">
        <Calendar className="w-5 h-5 text-gray-700" />
        <span className="text-base text-gray-800 font-bold">{data.timeline}</span>
      </div>
      
      {/* Layers/Components */}
      <div className="space-y-2">
        <div className="flex items-center space-x-2 mb-3">
          <Layers className="w-5 h-5 text-gray-600" />
          <span className="text-base font-bold text-gray-700">Components</span>
        </div>
        {data.layers.map((layer, index) => (
          <div key={index} className={`text-sm p-3 rounded-lg border font-semibold ${isPlanned ? 'bg-purple-100/80 border-purple-300 text-purple-800' : 'bg-orange-100/80 border-orange-300 text-orange-800'} flex items-start shadow-sm`}>
            <span className="mr-2 text-gray-600">•</span>
            <span>{layer}</span>
          </div>
        ))}
      </div>
      
      <Handle type="source" position={Position.Right} className="!bg-gray-400" />
      <Handle type="source" position={Position.Bottom} className="!bg-gray-400" />
    </div>
  );
}); 