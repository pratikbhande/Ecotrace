import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import type { TopEmissionDay } from '@/lib/types'

interface Props {
  data: TopEmissionDay[]
}

export default function TopEmissionDaysChart({ data }: Props) {
  const formatted = data.map(d => ({
    ...d,
    date: d.date.slice(5), // MM-DD
  }))

  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={formatted} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
        <XAxis dataKey="date" tick={{ fill: '#9ca3af', fontSize: 12 }} />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
        <Tooltip
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
          formatter={(val) => [`${Number(val).toFixed(2)} kg CO₂`, 'Emissions']}
        />
        <Bar dataKey="co2" fill="#10b981" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}
