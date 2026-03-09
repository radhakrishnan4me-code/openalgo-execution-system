'use client';
import { useEffect, useState } from 'react';

export default function StatusPage() {
    const [status, setStatus] = useState<any>(null);

    useEffect(() => {
        fetch('http://localhost:8000/system/status')
            .then(res => res.json())
            .then(setStatus)
            .catch(console.error);

        const interval = setInterval(() => {
            fetch('http://localhost:8000/system/status')
                .then(res => res.json())
                .then(setStatus)
                .catch(console.error);
        }, 5000);

        return () => clearInterval(interval);
    }, []);

    if (!status) return <div className="p-8 text-center text-gray-500 animate-pulse">Loading status...</div>;

    return (
        <div className="max-w-2xl mx-auto space-y-6">
            <h2 className="text-2xl font-semibold">System Heartbeat</h2>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* REST API Status */}
                <div className="bg-gray-900 border border-gray-800 p-6 rounded-lg shadow-lg flex items-center justify-between">
                    <div>
                        <h3 className="text-gray-400 text-sm font-medium">OpenAlgo REST</h3>
                        <p className="text-lg font-bold font-mono mt-1">{status.openalgo_rest_status}</p>
                    </div>
                    <div className={`w-4 h-4 rounded-full ${status.openalgo_rest_status === 'CONNECTED' ? 'bg-emerald-500 shadow-[0_0_15px_rgba(16,185,129,0.5)]' : 'bg-red-500 shadow-[0_0_15px_rgba(239,68,68,0.5)]'}`}></div>
                </div>

                {/* WebSocket Status */}
                <div className="bg-gray-900 border border-gray-800 p-6 rounded-lg shadow-lg flex items-center justify-between">
                    <div>
                        <h3 className="text-gray-400 text-sm font-medium">OpenAlgo WebSockets</h3>
                        <p className="text-lg font-bold font-mono mt-1">{status.openalgo_ws_status}</p>
                    </div>
                    <div className={`w-4 h-4 rounded-full ${status.openalgo_ws_status === 'CONNECTED' ? 'bg-emerald-500 shadow-[0_0_15px_rgba(16,185,129,0.5)]' : 'bg-red-500 shadow-[0_0_15px_rgba(239,68,68,0.5)]'}`}></div>
                </div>

                {/* Active Trades */}
                <div className="bg-gray-900 border border-gray-800 p-6 rounded-lg shadow-lg">
                    <h3 className="text-gray-400 text-sm font-medium">Active Monitored Trades</h3>
                    <p className="text-3xl font-bold text-blue-400 mt-2">{status.active_trades}</p>
                </div>

                {/* Uptime */}
                <div className="bg-gray-900 border border-gray-800 p-6 rounded-lg shadow-lg">
                    <h3 className="text-gray-400 text-sm font-medium">System Uptime</h3>
                    <p className="text-xl font-bold font-mono text-gray-200 mt-2">{status.system_uptime}</p>
                </div>
            </div>
        </div>
    );
}
