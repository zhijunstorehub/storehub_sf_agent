'use client';

import React, { useCallback, useMemo } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  addEdge,
  Node,
  Edge,
  Connection,
  ConnectionLineType,
  Panel,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { ProjectNode } from './nodes/ProjectNode';
import { VisionNode } from './nodes/VisionNode';
import { TechStackNode } from './nodes/TechStackNode';

const nodeTypes = {
  project: ProjectNode,
  vision: VisionNode,
  techStack: TechStackNode,
};

const initialNodes: Node[] = [
  // === LEFT-TO-RIGHT FLOW: Evolution Timeline ===
  {
    id: 'poc-archive',
    type: 'project',
    position: { x: 100, y: 200 },
    data: {
      title: 'POC Archive',
      status: 'archived',
      description: 'Development journey and experimentation',
      features: [
        '📚 Experimental approaches',
        '📚 Multiple parsing attempts',
        '📚 Learning documentation'
      ],
      progress: 100
    },
  },

  {
    id: 'ai-colleague-v1',
    type: 'project',
    position: { x: 550, y: 200 },
    data: {
      title: 'AI Colleague V1.0',
      status: 'archived',
      description: 'Neo4j GraphRAG semantic analysis',
      features: [
        '✅ Semantic Understanding',
        '✅ Neo4j Knowledge Graph', 
        '✅ GraphRAG Queries',
        '✅ CLI Interface'
      ],
      progress: 100
    },
  },

  {
    id: 'ai-colleague-v3',
    type: 'project',
    position: { x: 1000, y: 200 },
    data: {
      title: 'AI Colleague V3.0',
      status: 'production',
      description: 'Multi-platform metadata intelligence',
      features: [
        '✅ 35+ Metadata Types',
        '✅ Next.js Frontend + AI Chat',
        '✅ FastAPI Backend (40+ endpoints)',
        '✅ Multi-platform Architecture'
      ],
      progress: 100
    },
  },

  // === SUPPORTING COMPONENTS (Positioned around main flow) ===
  {
    id: 'tech-stack',
    type: 'techStack',
    position: { x: 1000, y: 50 },
    data: {
      title: 'Technology Stack',
      technologies: {
        'Frontend': 'Next.js + TypeScript',
        'Backend': 'FastAPI + Python',
        'Database': 'Supabase PostgreSQL',
        'AI': 'Google Gemini',
        'Architecture': 'Multi-platform'
      }
    },
  },

  {
    id: 'semantic-layer',
    type: 'project',
    position: { x: 1000, y: 400 },
    data: {
      title: 'Semantic Intelligence',
      status: 'production',
      description: 'AI-powered business context understanding',
      features: [
        '✅ Natural Language Queries',
        '✅ Business Context Analysis',
        '✅ Cross-platform Relationships',
        '✅ Confidence Scoring'
      ],
      progress: 90
    },
  },

  {
    id: 'multi-platform',
    type: 'project',
    position: { x: 1450, y: 200 },
    data: {
      title: 'Multi-Platform Sources',
      status: 'expanding',
      description: 'Unified metadata across tech stack',
      features: [
        '✅ Salesforce (Complete)',
        '✅ Database Schema Ready',
        '⚠️ Chargebee Integration',
        '⚠️ BigQuery, Intercom, AWS'
      ],
      progress: 60
    },
  },

  // === FUTURE VISION (Far right) ===
  {
    id: 'semantic-platform',
    type: 'vision',
    position: { x: 1450, y: 50 },
    data: {
      title: 'Semantic Layer Platform',
      status: 'planned',
      description: 'Complete business intelligence semantic layer',
      layers: [
        '🤖 MCP Integration Protocol',
        '🔄 Revenue Attribution Engine', 
        '📊 Customer Intelligence 360°',
        '🌐 Cross-platform Glossary'
      ],
      timeline: '2025 Q1-Q2'
    },
  },
  
  {
    id: 'ai-native-ops',
    type: 'vision',
    position: { x: 1450, y: 400 },
    data: {
      title: 'AI-Native Operations',
      status: 'future',
      description: 'Fully automated business intelligence',
      layers: [
        '🧠 Natural Language Queries',
        '🔍 Automated Impact Analysis', 
        '⚡ Real-time Optimization',
        '🎯 Predictive Intelligence'
      ],
      timeline: 'V4.0+'
    },
  },
];

const initialEdges: Edge[] = [
  // === MAIN EVOLUTION FLOW (Left to Right) ===
  {
    id: 'poc-to-v1',
    source: 'poc-archive',
    target: 'ai-colleague-v1',
    type: 'smoothstep',
    animated: true,
    label: 'Evolution',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#f3f4f6', color: '#374151', fontSize: 12 },
    style: { stroke: '#6b7280', strokeWidth: 4 }
  },
  
  {
    id: 'v1-to-v3',
    source: 'ai-colleague-v1',
    target: 'ai-colleague-v3',
    type: 'smoothstep',
    animated: true,
    label: 'Major Evolution',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#dcfce7', color: '#166534', fontSize: 12, fontWeight: 'bold' },
    style: { stroke: '#10b981', strokeWidth: 5 }
  },
  
  {
    id: 'v3-to-multiplatform',
    source: 'ai-colleague-v3',
    target: 'multi-platform',
    type: 'smoothstep',
    animated: true,
    label: 'Extends To',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#dbeafe', color: '#1e40af', fontSize: 12 },
    style: { stroke: '#3b82f6', strokeWidth: 4 }
  },
  
  // === SUPPORTING ARCHITECTURE CONNECTIONS ===
  {
    id: 'tech-to-v3',
    source: 'tech-stack',
    target: 'ai-colleague-v3',
    type: 'smoothstep',
    label: 'Built With',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#ede9fe', color: '#7c3aed', fontSize: 11 },
    style: { stroke: '#8b5cf6', strokeWidth: 3 }
  },
  
  {
    id: 'v3-to-semantic',
    source: 'ai-colleague-v3',
    target: 'semantic-layer',
    type: 'smoothstep',
    label: 'Implements',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#dbeafe', color: '#1e40af', fontSize: 11 },
    style: { stroke: '#3b82f6', strokeWidth: 3 }
  },
  
  // === FUTURE VISION CONNECTIONS ===
  {
    id: 'multiplatform-to-semantic-platform',
    source: 'multi-platform',
    target: 'semantic-platform',
    type: 'smoothstep',
    animated: true,
    label: 'Evolves Into',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#fef3c7', color: '#92400e', fontSize: 11 },
    style: { stroke: '#f59e0b', strokeWidth: 3, strokeDasharray: '8,4' }
  },
  
  {
    id: 'semantic-to-ai-ops',
    source: 'semantic-layer',
    target: 'ai-native-ops',
    type: 'smoothstep',
    animated: true,
    label: 'Enables',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#fef3c7', color: '#92400e', fontSize: 11 },
    style: { stroke: '#f59e0b', strokeWidth: 3, strokeDasharray: '8,4' }
  },
  
  {
    id: 'semantic-platform-to-ai-ops',
    source: 'semantic-platform',
    target: 'ai-native-ops',
    type: 'smoothstep',
    animated: true,
    label: 'Powers',
    labelBgPadding: [8, 4],
    labelBgStyle: { fill: '#fee2e2', color: '#dc2626', fontSize: 11 },
    style: { stroke: '#ef4444', strokeWidth: 2, strokeDasharray: '5,3' }
  },
];

export default function ProjectMap() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  );

  const proOptions = useMemo(() => ({ hideAttribution: true }), []);

  return (
    <div className="h-screen w-full bg-gradient-to-br from-slate-50 to-blue-50">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        nodeTypes={nodeTypes}
        connectionLineType={ConnectionLineType.SmoothStep}
        fitView
        proOptions={proOptions}
        className="react-flow-light-theme"
        fitViewOptions={{
          padding: 0.15,
          includeHiddenNodes: false,
          minZoom: 0.4,
          maxZoom: 1.2,
        }}
        defaultViewport={{ x: 0, y: 0, zoom: 0.6 }}
        minZoom={0.3}
        maxZoom={1.5}
      >
        <Background 
          color="#e2e8f0" 
          gap={20} 
          className="bg-white"
        />
        <Controls 
          className="bg-white border-gray-300 shadow-lg text-gray-700"
        />
        <MiniMap 
          className="bg-white border-gray-300 shadow-lg"
          nodeColor="#3b82f6"
          maskColor="rgba(255, 255, 255, 0.8)"
        />
        <Panel position="top-left" className="text-gray-800">
          <div className="bg-white/95 backdrop-blur-sm rounded-lg p-4 border border-gray-200 shadow-lg">
            <h1 className="text-2xl font-bold mb-2 text-blue-600">
              🤖 AI Colleague V3: Multi-Platform Evolution
            </h1>
            <p className="text-sm text-gray-600 max-w-sm">
              Interactive visualization showing the massive evolution from POC to comprehensive 
              business intelligence platform. Now with 35+ metadata types, modern architecture, 
              and multi-platform semantic layer foundation.
            </p>
          </div>
        </Panel>
        
        <Panel position="bottom-right" className="text-gray-800">
          <div className="bg-white/95 backdrop-blur-sm rounded-lg p-3 border border-gray-200 shadow-lg">
            <div className="flex flex-col space-y-2 text-xs">
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-green-500 rounded shadow"></div>
                <span>Production Ready</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-blue-500 rounded shadow"></div>
                <span>In Development</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-orange-500 rounded shadow"></div>
                <span>Future Vision</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-gray-500 rounded shadow"></div>
                <span>Archived</span>
              </div>
            </div>
          </div>
        </Panel>
      </ReactFlow>
    </div>
  );
} 