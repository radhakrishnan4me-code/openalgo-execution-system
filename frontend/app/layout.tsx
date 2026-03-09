import './globals.css'
import type { Metadata } from 'next'

export const metadata: Metadata = {
    title: 'OpenAlgo Execution System',
    description: 'Automated 24/7 Trading Engine',
}

export default function RootLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <html lang="en">
            <body className="bg-gray-950 text-white min-h-screen flex flex-col font-sans">
                <nav className="bg-gray-900 border-b border-gray-800 p-4">
                    <div className="container mx-auto flex items-center justify-between">
                        <h1 className="text-xl font-bold bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">
                            OpenAlgo Engine
                        </h1>
                        <div className="space-x-4">
                            <a href="/" className="hover:text-blue-400 transition-colors">Dashboard</a>
                            <a href="/status" className="hover:text-emerald-400 transition-colors">System Status</a>
                        </div>
                    </div>
                </nav>
                <main className="flex-1 container mx-auto p-4 sm:p-6">
                    {children}
                </main>
            </body>
        </html>
    )
}
