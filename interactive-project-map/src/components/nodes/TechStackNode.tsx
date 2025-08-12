import React, { memo } from 'react';
import { Handle, Position, NodeProps } from '@xyflow/react';
import { Code, Database, Cpu, Globe, Terminal } from 'lucide-react';

interface TechStackNodeData {
  title: string;
  technologies: Record<string, string>;
}

const techIcons: Record<string, any> = {
  'LLM': Cpu,
  'Database': Database,
  'Backend': Code,
  'Architecture': Globe,
  'Interface': Terminal,
};

export const TechStackNode = memo(({ data }: NodeProps<TechStackNodeData>) => {
  return (
    <div className="bg-white/95 border-2 border-purple-400 rounded-lg p-4 min-w-[320px] max-w-[360px] shadow-xl backdrop-blur-sm bg-purple-50 hover:shadow-2xl transition-all duration-200">
      <Handle type="target" position={Position.Top} className="!bg-gray-400" />
      <Handle type="target" position={Position.Left} className="!bg-gray-400" />
      
      {/* Header */}
      <div className="flex items-center space-x-2 mb-4">
        <Code className="w-6 h-6 text-purple-700" />
        <h3 className="text-xl font-bold text-gray-900">{data.title}</h3>
      </div>
      
      {/* Technologies */}
      <div className="space-y-3">
        {Object.entries(data.technologies).map(([category, tech]) => {
          const IconComponent = techIcons[category] || Code;
          return (
            <div key={category} className="flex items-center justify-between p-3 bg-purple-100/80 border border-purple-300 rounded-lg shadow-sm">
              <div className="flex items-center space-x-2">
                <IconComponent className="w-5 h-5 text-purple-700" />
                <span className="text-base font-bold text-purple-800">{category}</span>
              </div>
              <span className="text-sm text-gray-800 font-mono font-bold">{tech}</span>
            </div>
          );
        })}
      </div>
      
      <Handle type="source" position={Position.Right} className="!bg-gray-400" />
      <Handle type="source" position={Position.Bottom} className="!bg-gray-400" />
    </div>
  );
}); 