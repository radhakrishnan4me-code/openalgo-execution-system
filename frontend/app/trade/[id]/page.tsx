'use client';
import { useEffect, useRef, useState } from 'react';
import { createChart, ColorType } from 'lightweight-charts';

export default function TradeDetails({ params }: { params: { id: string } }) {
    const chartContainerRef = useRef<HTMLDivElement>(null);
    const [trade, setTrade] = useState<any>(null);
    const [livePrice, setLivePrice] = useState<number | null>(null);

    useEffect(() => {
        // Fetch trade details
        fetch('http://localhost:8000/trades')
            .then(res => res.json())
            .then(trades => {
                const t = trades.find((x: any) => x.id.toString() === params.id);
                setTrade(t);
            })
            .catch(console.error);
    }, [params.id]);

    useEffect(() => {
        if (!trade || !chartContainerRef.current) return;

        // Initialize chart
        const chart = createChart(chartContainerRef.current, {
            layout: {
                background: { type: ColorType.Solid, color: 'transparent' },
                textColor: '#d1d5db',
            },
            grid: {
                vertLines: { color: '#374151' },
                horzLines: { color: '#374151' },
            },
            width: chartContainerRef.current.clientWidth,
            height: 400,
            timeScale: {
                timeVisible: true,
                secondsVisible: false,
            },
        });

        const lineSeries = chart.addLineSeries({
            color: '#3b82f6',
            lineWidth: 2,
        });

        // Create price lines for entry, target, stoploss
        lineSeries.createPriceLine({
            price: trade.entry_price,
            color: '#60a5fa',
            lineWidth: 2,
            lineStyle: 2, // Dashed
            axisLabelVisible: true,
            title: 'Entry',
        });

        lineSeries.createPriceLine({
            price: trade.stoploss,
            color: '#ef4444',
            lineWidth: 2,
            lineStyle: 1, // Solid
            axisLabelVisible: true,
            title: 'SL',
        });

        const targetPrice = trade.target3 || trade.target2 || trade.target1;
        if (targetPrice) {
            lineSeries.createPriceLine({
                price: targetPrice,
                color: '#10b981',
                lineWidth: 2,
                lineStyle: 1,
                axisLabelVisible: true,
                title: 'Target',
            });
        }

        // Mock initial data point
        const now = Math.floor(Date.now() / 1000);
        lineSeries.setData([{ time: now as any, value: trade.entry_price }]);

        // WebSocket for live updates
        const ws = new WebSocket('ws://localhost:8000/ws');
        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.symbol === trade.symbol && data.ltp) {
                    setLivePrice(data.ltp);
                    const t = Math.floor(Date.now() / 1000);
                    lineSeries.update({ time: t as any, value: data.ltp });
                }
            } catch (e) { }
        };

        const handleResize = () => {
            if (chartContainerRef.current) {
                chart.applyOptions({ width: chartContainerRef.current.clientWidth });
            }
        };

        window.addEventListener('resize', handleResize);

        return () => {
            ws.close();
            window.removeEventListener('resize', handleResize);
            chart.remove();
        };
    }, [trade]);

    if (!trade) return <div className="p-8 text-center text-gray-500 animate-pulse">Loading trade details...</div>;

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-3xl font-bold">{trade.symbol}</h2>
                    <p className="text-gray-400 text-sm mt-1">{trade.exchange} • {trade.action} • {trade.quantity} QTY</p>
                </div>
                <div className="text-right">
                    <p className="text-sm font-medium text-gray-400">Current Status</p>
                    <p className={`text-lg font-bold ${trade.status === 'ACTIVE' ? 'text-blue-400' : 'text-gray-300'}`}>{trade.status}</p>
                </div>
            </div>

            <div className="bg-gray-900 border border-gray-800 p-6 rounded-lg grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                    <p className="text-sm text-gray-400">Entry Price</p>
                    <p className="text-xl font-mono mt-1">{trade.entry_price}</p>
                </div>
                <div>
                    <p className="text-sm text-gray-400">Live Price (LTP)</p>
                    <p className={`text-xl font-mono mt-1 font-bold ${livePrice && livePrice > trade.entry_price && trade.action === 'BUY' ? 'text-emerald-400' : 'text-red-400'}`}>
                        {livePrice || '-'}
                    </p>
                </div>
                <div>
                    <p className="text-sm text-gray-400">Primary Target</p>
                    <p className="text-xl font-mono mt-1 text-emerald-400">{trade.target1 || '-'}</p>
                </div>
                <div>
                    <p className="text-sm text-gray-400">Stoploss</p>
                    <p className="text-xl font-mono mt-1 text-red-500">{trade.stoploss}</p>
                </div>
            </div>

            <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg shadow-lg">
                <h3 className="text-sm font-medium text-gray-400 mb-4 px-2">Live Chart</h3>
                <div ref={chartContainerRef} className="w-full h-[400px]" />
            </div>
        </div>
    );
}
