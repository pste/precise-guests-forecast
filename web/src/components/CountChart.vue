<template>
  <div class="chart-wrap">
    <h2 class="chart-wrap__title">Andamento (ultimi {{ points.length }} campioni)</h2>
    <Line :data="chartData" :options="chartOptions" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Line } from 'vue-chartjs'
import {
  Chart as ChartJS,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Filler,
  Tooltip,
} from 'chart.js'

ChartJS.register(LineElement, PointElement, LinearScale, CategoryScale, Filler, Tooltip)

const props = defineProps({
  // Array di { recorded_at, global_unique_count }
  points: { type: Array, default: () => [] },
})

const chartData = computed(() => ({
  labels: props.points.map((p) =>
    new Date(p.recorded_at).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' })
  ),
  datasets: [
    {
      label: 'Persone uniche',
      data: props.points.map((p) => p.global_unique_count),
      borderColor: '#89b4fa',
      backgroundColor: 'rgba(137, 180, 250, 0.15)',
      fill: true,
      tension: 0.3,
      pointRadius: 3,
      pointBackgroundColor: '#89b4fa',
    },
  ],
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        label: (ctx) => ` ${ctx.parsed.y} persone`,
      },
    },
  },
  scales: {
    x: {
      ticks: { color: '#585b70', maxTicksLimit: 8 },
      grid: { color: '#313244' },
    },
    y: {
      min: 0,
      ticks: { color: '#585b70', stepSize: 1 },
      grid: { color: '#313244' },
    },
  },
}
</script>

<style scoped>
.chart-wrap {
  background: #1e1e2e;
  border-radius: 1rem;
  padding: 1.5rem;
}

.chart-wrap__title {
  font-size: 0.9rem;
  color: #a6adc8;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 1rem;
}

canvas {
  height: 200px !important;
}
</style>
