import React, { useState } from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { Button } from './ui/button';
import { LogOut, Workflow as WorkflowIcon, FileText, BarChart3 } from 'lucide-react';
import WorkflowDesigner from './WorkflowDesigner';
import ExpenseList from './ExpenseList';
import ExpenseReports from './ExpenseReports';

const Dashboard = ({ user, onLogout }) => {
  const [activeTab, setActiveTab] = useState('home');

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Mobile-First Header */}
      <header className="bg-white/90 backdrop-blur-xl border-b border-slate-200 sticky top-0 z-50 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div>
                <h1 className="text-xl font-bold text-slate-900">Masraf Yönetimi</h1>
                <p className="text-sm text-slate-600">{user.name}</p>
              </div>
            </div>
            
            <Button
              data-testid="logout-btn"
              onClick={onLogout}
              variant="ghost"
              size="sm"
              className="gap-2"
            >
              <LogOut className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content - Mobile Optimized */}
      <div className="max-w-7xl mx-auto px-4 py-4">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          {/* Bottom Navigation - Mobile Style */}
          <div className="bg-white rounded-2xl shadow-xl overflow-hidden mb-4">
            <div className="p-4 sm:p-6">
              <TabsContent value="home" className="mt-0">
                <ExpenseList user={user} />
              </TabsContent>

              <TabsContent value="workflow" className="mt-0">
                <WorkflowDesigner user={user} />
              </TabsContent>

              <TabsContent value="reports" className="mt-0">
                <ExpenseReports user={user} />
              </TabsContent>
            </div>
          </div>

          {/* Fixed Bottom Navigation */}
          <TabsList className="fixed bottom-0 left-0 right-0 w-full h-16 bg-white/95 backdrop-blur-xl border-t border-slate-200 shadow-2xl grid grid-cols-3 p-2 rounded-none z-50">
            <TabsTrigger 
              value="home" 
              className="flex-col gap-1 h-full data-[state=active]:bg-indigo-50 data-[state=active]:text-indigo-600 rounded-xl transition-all" 
              data-testid="tab-home"
            >
              <FileText className="w-5 h-5" />
              <span className="text-xs font-medium">Masraflar</span>
            </TabsTrigger>
            <TabsTrigger 
              value="reports" 
              className="flex-col gap-1 h-full data-[state=active]:bg-indigo-50 data-[state=active]:text-indigo-600 rounded-xl transition-all" 
              data-testid="tab-reports"
            >
              <BarChart3 className="w-5 h-5" />
              <span className="text-xs font-medium">Raporlar</span>
            </TabsTrigger>
            <TabsTrigger 
              value="workflow" 
              className="flex-col gap-1 h-full data-[state=active]:bg-indigo-50 data-[state=active]:text-indigo-600 rounded-xl transition-all" 
              data-testid="tab-workflow"
            >
              <WorkflowIcon className="w-5 h-5" />
              <span className="text-xs font-medium">Surecler</span>
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </div>

      {/* Bottom padding to prevent content hiding behind fixed nav */}
      <div className="h-20"></div>
    </div>
  );
};

export default Dashboard;
