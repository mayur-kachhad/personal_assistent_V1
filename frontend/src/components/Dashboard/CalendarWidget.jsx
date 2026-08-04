import React from 'react';
import { Calendar, Clock } from 'lucide-react';

export default function CalendarWidget({ events = [] }) {
  return (
    <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex flex-col h-[320px]">
      <div className="flex items-center gap-2 border-b border-gray-50 pb-3 mb-3">
        <Calendar className="w-5 h-5 text-emerald-600" />
        <h3 className="font-bold text-gray-800 text-lg">Upcoming Agenda</h3>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2 pr-1">
        {events.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-gray-400">
            <p className="text-sm">No synchronized events found.</p>
          </div>
        ) : (
          events.map((event) => (
            <div key={event.id} className="p-3 rounded-lg bg-gray-50 border-l-4 border-emerald-500 space-y-1">
              <h4 className="text-sm font-semibold text-gray-800 truncate">{event.summary}</h4>
              <div className="flex items-center gap-1.5 text-xs text-gray-500">
                <Clock className="w-3.5 h-3.5" />
                <span>
                  {new Date(event.start_time).toLocaleDateString([], { month: 'short', day: 'numeric' })} at{' '}
                  {new Date(event.start_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}