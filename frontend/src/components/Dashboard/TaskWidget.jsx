import React from 'react';
import { CheckCircle2, Circle, ListTodo } from 'lucide-react';

export default function TaskWidget({ tasks = [] }) {
  return (
    <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex flex-col h-[320px]">
      <div className="flex items-center gap-2 border-b border-gray-50 pb-3 mb-3">
        <ListTodo className="w-5 h-5 text-purple-600" />
        <h3 className="font-bold text-gray-800 text-lg">Action Items</h3>
        <span className="ml-auto bg-purple-50 text-purple-700 text-xs px-2.5 py-0.5 rounded-full font-semibold">
          {tasks.length} Total
        </span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2 pr-1">
        {tasks.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-gray-400 gap-2">
            <p className="text-sm">No tasks tracked in graph state.</p>
          </div>
        ) : (
          tasks.map((task) => {
            // CRITICAL FIX: Evaluate string status from the database, not a boolean
            const isCompleted = task.status === 'completed';
            
            return (
              <div key={task.id} className="flex items-start gap-3 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors">
                {isCompleted ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                ) : (
                  <Circle className="w-5 h-5 text-gray-400 shrink-0 mt-0.5" />
                )}
                <div className="flex-1 min-w-0">
                  <p className={`text-sm font-medium ${isCompleted ? 'line-through text-gray-400' : 'text-gray-700'}`}>
                    {task.title}
                  </p>
                  {task.description && <p className="text-xs text-gray-400 truncate mt-0.5">{task.description}</p>}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}