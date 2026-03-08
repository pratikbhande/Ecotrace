import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import type { AIModelBreakdown } from '@/lib/types'

interface Props {
  data: AIModelBreakdown[]
}

export default function AIModelChart({ data }: Props) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} layout="vertical" margin={{ top: 5, right: 20, left: 60, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" horizontal={false} />
        <XAxis type="number" tick={{ fill: '#9ca3af', fontSize: 12 }} />
        <YAxis dataKey="model" type="category" tick={{ fill: '#9ca3af', fontSize: 11 }} width={55} />
        <Tooltip
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
          formatter={(val) => [`${Number(val).toFixed(4)} kg CO₂`, 'CO₂']}
        />
        <Bar dataKey="co2" fill="#3b82f6" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}
