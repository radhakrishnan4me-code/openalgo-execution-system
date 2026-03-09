'use client';
import { useEffect, useState } from 'react';

type Trade = {
    id: number;
    symbol: string;
    exchange: string;
    action: string;
    quantity: number;
    entry_price: number;
    targets: number[];
    stoploss: number;
    status: string;
    target1?: number;
    target2?: number;
    target3?: number;
};

export default function Dashboard() {
    const [trades, setTrades] = useState<Trade[]>([]);
    const [prices, setPrices] = useState<Record<string, number>>({});

    // Fetch initial trades
    useEffect(() => {
        fetch('http://localhost:8000/trades')
            .then(res => res.json())
            .then(data => setTrades(data))
            .catch(console.error);

        // Simplified WS connection for live prices
        const ws = new WebSocket('ws://localhost:8000/ws');
        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.symbol && data.ltp) {
                    setPrices(prev => ({ ...prev, [data.symbol]: data.ltp }));
                }
            } catch (e) { }
        };

        return () => ws.close();
    }, []);

    return (
        <div className="space-y-6">
            <h2 className="text-2xl font-semibold">Active Trades Dashboard</h2>
            <div className="overflow-x-auto rounded-lg border border-gray-800 bg-gray-900/50">
                <table className="w-full text-left text-sm">
                    <thead className="bg-gray-800 text-gray-400">
                        <tr>
                            <th className="p-4">Symbol</th>
                            <th className="p-4">Action</th>
                            <th className="p-4">Entry</th>
                            <th className="p-4">LTP</th>
                            <th className="p-4">Target 1</th>
                            <th className="p-4">Stoploss</th>
                            <th className="p-4">Status</th>
                            <th className="p-4">Actions</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800">
                        {trades.map(trade => (
                            <tr key={trade.id} className="hover:bg-gray-800/50 transition-colors">
                                <td className="p-4 font-medium">{trade.symbol} <span className="text-xs text-gray-500">{trade.exchange}</span></td>
                                <td className={`p-4 font-bold ${trade.action === 'BUY' ? 'text-emerald-400' : 'text-red-400'}`}>{trade.action}</td>
                                <td className="p-4">{trade.entry_price}</td>
                                <td className="p-4 font-mono text-blue-400">{prices[trade.symbol] || '-'}</td>
                                <td className="p-4 text-emerald-300">{trade.target1 || '-'}</td>
                                <td className="p-4 text-red-300">{trade.stoploss}</td>
                                <td className="p-4">
                                    <span className={`px-2 py-1 rounded text-xs font-medium 
                    ${trade.status === 'ACTIVE' ? 'bg-blue-500/20 text-blue-400' :
                                            trade.status === 'TARGET_HIT' ? 'bg-emerald-500/20 text-emerald-400' :
                                                trade.status === 'STOPLOSS_HIT' ? 'bg-red-500/20 text-red-400' :
                                                    'bg-gray-700 text-gray-300'}`}>
                                        {trade.status}
                                    </span>
                                </td>
                                <td className="p-4">
                                    <a href={`/trade/${trade.id}`} className="text-sm text-blue-400 hover:underline">View Chart</a>
                                </td>
                            </tr>
                        ))}
                        {trades.length === 0 && (
                            <tr>
                                <td colSpan={8} className="p-8 text-center text-gray-500">No trades found.</td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
