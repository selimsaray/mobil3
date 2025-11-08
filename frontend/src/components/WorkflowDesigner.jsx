import React, { useState, useCallback, useEffect, useMemo } from 'react';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  addEdge,
  useNodesState,
  useEdgesState,
  ReactFlowProvider
} from 'reactflow';
import 'reactflow/dist/style.css';
import axios from 'axios';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select';
import { toast } from 'sonner';
import { Save, Play, Upload, Brain, Tag, CheckCircle2, Database, Flag, Trash2, X } from 'lucide-react';

const iconMap = {
  'Play': Play,
  'Upload': Upload,
  'Brain': Brain,
  'Tag': Tag,
  'CheckCircle2': CheckCircle2,
  'Database': Database,
  'Flag': Flag
};

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = BACKEND_URL; // Already contains /api

const nodeTypes = [
  { id: 'start', label: 'Başla', icon: 'Play', color: 'bg-gradient-to-br from-green-400 to-emerald-500', type: 'input' },
  { id: 'upload', label: 'Fatura Yükle', icon: 'Upload', color: 'bg-gradient-to-br from-blue-400 to-cyan-500', type: 'default' },
  { id: 'llm_parse', label: 'AI İşleme', icon: 'Brain', color: 'bg-gradient-to-br from-purple-400 to-pink-500', type: 'default' },
  { id: 'categorize', label: 'Kategorile', icon: 'Tag', color: 'bg-gradient-to-br from-amber-400 to-orange-500', type: 'default' },
  { id: 'approval', label: 'Onay', icon: 'CheckCircle2', color: 'bg-gradient-to-br from-teal-400 to-cyan-500', type: 'default' },
  { id: 'db_insert', label: 'Oracle DB', icon: 'Database', color: 'bg-gradient-to-br from-red-400 to-rose-500', type: 'default' },
  { id: 'end', label: 'Bitiş', icon: 'Flag', color: 'bg-gradient-to-br from-slate-400 to-gray-500', type: 'output' }
];

const initialNodes = [
  {
    id: '1',
    type: 'input',
    data: { label: '⚡ Başla' },
    position: { x: 250, y: 50 },
  },
  {
    id: '2',
    type: 'output',
    data: { label: '🏁 Bitiş' },
    position: { x: 250, y: 500 },
  },
];

const initialEdges = [];

// Define nodeTypes and edgeTypes OUTSIDE component to maintain stable references
const nodeTypesForReactFlow = {};
const edgeTypesForReactFlow = {};

const WorkflowCanvas = ({ user }) => {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [workflows, setWorkflows] = useState([]);
  const [selectedWorkflow, setSelectedWorkflow] = useState('');
  const [workflowName, setWorkflowName] = useState('');
  const [showSaveDialog, setShowSaveDialog] = useState(false);

  useEffect(() => {
    loadWorkflows();
  }, []);

  const loadWorkflows = async () => {
    try {
      const response = await axios.get(`${API}/workflows`, { withCredentials: true });
      setWorkflows(response.data);
    } catch (error) {
      console.error('Failed to load workflows:', error);
    }
  };

  const onConnect = useCallback(
    (params) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  );

  const addNode = useCallback((nodeType) => {
    const newNode = {
      id: `${Date.now()}`,
      type: nodeType.type,
      data: { label: nodeType.label },
      position: { x: Math.random() * 400, y: Math.random() * 400 },
    };
    setNodes((nds) => nds.concat(newNode));
  }, [setNodes]);

  const deleteNode = useCallback((nodeId) => {
    setNodes((nds) => nds.filter(n => n.id !== nodeId));
    setEdges((eds) => eds.filter(e => e.source !== nodeId && e.target !== nodeId));
  }, [setNodes, setEdges]);

  const clearCanvas = useCallback(() => {
    if (window.confirm('Tüm node\'ları ve bağlantıları silmek istediğinizden emin misiniz?')) {
      setNodes([]);
      setEdges([]);
      toast.success('Canvas temizlendi');
    }
  }, [setNodes, setEdges]);

  const deleteWorkflow = async (workflowId) => {
    if (!window.confirm('Bu workflow\'u silmek istediğinizden emin misiniz?')) {
      return;
    }

    try {
      await axios.delete(`${API}/workflows/${workflowId}`, { withCredentials: true });
      toast.success('Workflow silindi');
      loadWorkflows();
      if (selectedWorkflow === workflowId) {
        setSelectedWorkflow('');
        setNodes([]);
        setEdges([]);
      }
    } catch (error) {
      console.error('Failed to delete workflow:', error);
      toast.error('Workflow silinemedi');
    }
  };

  const saveWorkflow = async () => {
    if (!workflowName.trim()) {
      toast.error('Lütfen workflow adı girin');
      return;
    }

    try {
      const formData = new FormData();
      formData.append('name', workflowName);
      formData.append('nodes', JSON.stringify(nodes));
      formData.append('edges', JSON.stringify(edges));

      await axios.post(`${API}/workflows`, formData, { withCredentials: true });
      toast.success('Workflow kaydedildi');
      setShowSaveDialog(false);
      setWorkflowName('');
      loadWorkflows();
    } catch (error) {
      console.error('Failed to save workflow:', error);
      toast.error('Workflow kaydedilemedi');
    }
  };

  const loadWorkflow = async (workflowId) => {
    try {
      const response = await axios.get(`${API}/workflows/${workflowId}`, { withCredentials: true });
      const workflow = response.data;
      setNodes(workflow.nodes || []);
      setEdges(workflow.edges || []);
      setSelectedWorkflow(workflowId);
      toast.success('Workflow yüklendi');
    } catch (error) {
      console.error('Failed to load workflow:', error);
      toast.error('Workflow yüklenemedi');
    }
  };

  return (
    <div className="h-[600px]" data-testid="workflow-designer">
      {/* Toolbar */}
      <div className="mb-4 flex flex-wrap gap-2 items-center">
        <div className="flex gap-2 flex-wrap">
          {nodeTypes.map((nodeType) => {
            const IconComponent = iconMap[nodeType.icon];
            return (
              <button
                key={nodeType.id}
                onClick={() => addNode(nodeType)}
                data-testid={`add-node-${nodeType.id}`}
                className={`${nodeType.color} text-white px-4 py-2 rounded-lg shadow-md hover:shadow-lg transform hover:scale-105 transition-all duration-200 flex items-center gap-2 font-medium text-sm`}
              >
                {IconComponent && <IconComponent className="w-4 h-4" />}
                <span>{nodeType.label}</span>
              </button>
            );
          })}
        </div>
        
        <div className="ml-auto flex gap-2">
          <Select value={selectedWorkflow} onValueChange={loadWorkflow}>
            <SelectTrigger className="w-[200px]" data-testid="workflow-select">
              <SelectValue placeholder="Workflow Seç" />
            </SelectTrigger>
            <SelectContent>
              {workflows.map((wf) => (
                <SelectItem key={wf.id} value={wf.id}>
                  {wf.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          
          {selectedWorkflow && (
            <Button
              data-testid="delete-workflow-btn"
              size="sm"
              variant="destructive"
              onClick={() => deleteWorkflow(selectedWorkflow)}
              className="gap-2"
            >
              <Trash2 className="w-4 h-4" />
              Sil
            </Button>
          )}
          
          <Button
            data-testid="clear-canvas-btn"
            size="sm"
            variant="outline"
            onClick={clearCanvas}
            className="gap-2"
          >
            <X className="w-4 h-4" />
            Temizle
          </Button>
          
          <Button
            data-testid="save-workflow-btn"
            size="sm"
            onClick={() => setShowSaveDialog(true)}
            className="gap-2 bg-indigo-600 hover:bg-indigo-700"
          >
            <Save className="w-4 h-4" />
            Kaydet
          </Button>
        </div>
      </div>

      {/* Save Dialog */}
      {showSaveDialog && (
        <div className="mb-4 p-4 bg-slate-50 rounded-lg border border-slate-200">
          <Label htmlFor="workflow-name">Workflow Adı</Label>
          <div className="flex gap-2 mt-2">
            <Input
              id="workflow-name"
              data-testid="workflow-name-input"
              value={workflowName}
              onChange={(e) => setWorkflowName(e.target.value)}
              placeholder="Örn: Fatura Onay Süreci"
            />
            <Button data-testid="confirm-save-btn" onClick={saveWorkflow}>
              Kaydet
            </Button>
            <Button
              data-testid="cancel-save-btn"
              variant="outline"
              onClick={() => setShowSaveDialog(false)}
            >
              İptal
            </Button>
          </div>
        </div>
      )}

      {/* ReactFlow Canvas */}
      <div className="h-[500px] border border-slate-200 rounded-lg overflow-hidden">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          nodeTypes={nodeTypesForReactFlow}
          edgeTypes={edgeTypesForReactFlow}
          fitView
        >
          <Background />
          <Controls />
          <MiniMap />
        </ReactFlow>
      </div>
    </div>
  );
};

const WorkflowDesigner = ({ user }) => {
  return (
    <ReactFlowProvider>
      <WorkflowCanvas user={user} />
    </ReactFlowProvider>
  );
};

export default WorkflowDesigner;
