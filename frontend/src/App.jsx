import React, { useState } from 'react';
import ChatPanel from './components/Chat/ChatPanel';
import TaskWidget from './components/Dashboard/TaskWidget';
import CalendarWidget from './components/Dashboard/CalendarWidget';

export default function App() {
  // This state holds the live data coming from the LangGraph agent
  const [dashboardState, setDashboardState] = useState({
    ui_tasks: [],
    ui_calendar_events: []
  });

  // This function is triggered by the ChatPanel whenever a new state streams in
  const handleStateUpdate = (updatedState) => {
    setDashboardState((prev) => ({
      ...prev,
      ui_tasks: updatedState.ui_tasks || prev.ui_tasks,
      ui_calendar_events: updatedState.ui_calendar_events || prev.ui_calendar_events,
    }));
  };

  return (
    <div className="flex h-screen w-full bg-gray-50 overflow-hidden">
      
      {/* Left Column: Chat Control Interface (35% width) */}
      <div className="w-[35%] h-full border-r border-gray-200 bg-white shadow-lg z-10 flex flex-col">
        <div className="p-4 border-b border-gray-100 bg-blue-600 text-white flex items-center justify-between">
          <h1 className="text-lg font-bold tracking-tight">AI Executive Suite</h1>
        </div>
        
        {/* We pass the update function down to the ChatPanel */}
        <div className="flex-1 overflow-hidden">
          <ChatPanel onStateUpdate={handleStateUpdate} />
        </div>
      </div>

      {/* Right Column: Reactive Functional Workspace (65% width) */}
      <div className="flex-1 h-full overflow-y-auto p-8 bg-gray-50">
        <header className="mb-6">
          <h2 className="text-2xl font-bold text-gray-800">Operational Dashboard</h2>
          <p className="text-sm text-gray-500 mt-1">
            Real-time insight visualization synchronized with current agent state graphs.
          </p>
        </header>

        {/* We pass the live state data into the widgets */}
        <div className="grid grid-cols-2 gap-6">
          <CalendarWidget events={dashboardState.ui_calendar_events} />
          <TaskWidget tasks={dashboardState.ui_tasks} />
        </div>
      </div>
      
    </div>
  );
}