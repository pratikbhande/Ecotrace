import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import type { MonthlyTrend } from '@/lib/types'

interface Props {
  data: MonthlyTrend[]
}

export default function MonthlyTrendChart({ data }: Props) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
        <defs>
          {[
            { id: 'infra', color: '#10b981' },
            { id: 'ai', color: '#3b82f6' },
            { id: 'dev', color: '#f59e0b' },
          ].map(({ id, color }) => (
            <linearGradient key={id} id={id} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={color} stopOpacity={0.3} />
              <stop offset="95%" stopColor={color} stopOpacity={0} />
            </linearGradient>
          ))}
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
        <XAxis dataKey="month" tick={{ fill: '#9ca3af', fontSize: 12 }} />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
        <Tooltip
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
          formatter={(val) => [`${Number(val).toFixed(2)} kg`, '']}
        />
        <Legend />
        <Area type="monotone" dataKey="infrastructure" stroke="#10b981" fill="url(#infra)" strokeWidth={2} />
        <Area type="monotone" dataKey="ai" stroke="#3b82f6" fill="url(#ai)" strokeWidth={2} />
        <Area type="monotone" dataKey="developer" stroke="#f59e0b" fill="url(#dev)" strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  )
}
