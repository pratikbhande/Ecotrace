import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import type { CategoryBreakdown } from '@/lib/types'

const COLORS = ['#10b981', '#3b82f6', '#f59e0b']

interface Props {
  data: CategoryBreakdown[]
}

export default function CategoryPieChart({ data }: Props) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie
          data={data}
          dataKey="co2"
          nameKey="category"
          cx="50%"
          cy="50%"
          outerRadius={90}
          strokeWidth={2}
          stroke="#111827"
        >
          {data.map((_, i) => (
            <Cell key={i} fill={COLORS[i % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip
          formatter={(val) => [`${Number(val).toFixed(2)} kg CO₂`, '']}
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
          labelStyle={{ color: '#f9fafb' }}
        />
        <Legend
          formatter={(val) => <span className="text-gray-300 text-sm">{val}</span>}
        />
      </PieChart>
    </ResponsiveContainer>
  )
}
