<template>
  <div class="dashboard">
    <header class="dashboard__header">
      <h1 class="dashboard__title">Precise Guests Forecast</h1>
      <div class="dashboard__status" :class="`dashboard__status--${wsStatus}`">
        <span class="dashboard__status-dot" />
        {{ wsStatusLabel }}
      </div>
    </header>

    <main class="dashboard__main">
      <!-- Contatore globale prominente -->
      <section class="dashboard__hero">
        <CounterDisplay
          :count="currentCount.global_unique_count"
          :window-minutes="currentCount.window_minutes"
        />
        <div class="dashboard__last-update" v-if="lastUpdate">
          Ultimo aggiornamento: {{ lastUpdate }}
        </div>
      </section>

      <!-- Grafico andamento -->
      <section class="dashboard__chart" v-if="history.length">
        <CountChart :points="history" />
      </section>

      <!-- Lista sorgenti -->
      <section class="dashboard__sources">
        <SourceList
          :sources="sources"
          :source-counts="currentCount.source_counts"
        />
      </section>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import CounterDisplay from '../components/CounterDisplay.vue'
import CountChart from '../components/CountChart.vue'
import SourceList from '../components/SourceList.vue'
import { fetchSources, fetchCurrentCount, fetchHistory } from '../services/api.js'
import { connectCountsWS } from '../services/websocket.js'

// ── Stato ─────────────────────────────────────────────────────────────────────

const wsStatus = ref('disconnesso')
const sources = ref([])
const currentCount = ref({ global_unique_count: 0, source_counts: {}, window_minutes: 0 })
const history = ref([])   // ultimi N snapshot per il grafico
const lastUpdate = ref(null)

const MAX_HISTORY_POINTS = 60  // punti massimi nel grafico

const wsStatusLabel = computed(() => ({
  connesso: 'Connesso',
  disconnesso: 'Disconnesso',
  errore: 'Errore connessione',
}[wsStatus.value] ?? wsStatus.value))

// ── Caricamento iniziale ───────────────────────────────────────────────────────

async function loadInitialData() {
  try {
    const [srcs, current, hist] = await Promise.all([
      fetchSources(),
      fetchCurrentCount(),
      fetchHistory({ limit: MAX_HISTORY_POINTS }),
    ])
    sources.value = srcs
    currentCount.value = current
    // fetchHistory restituisce dal più recente, invertiamo per il grafico
    history.value = hist.reverse()
  } catch (err) {
    console.error('Errore caricamento dati iniziali:', err)
  }
}

// ── Aggiornamento real-time via WebSocket ──────────────────────────────────────

function handleWsMessage(data) {
  currentCount.value = {
    global_unique_count: data.global_unique_count,
    source_counts: data.source_counts,
    window_minutes: currentCount.value.window_minutes,
  }

  // Aggiunge il punto al grafico e mantiene la finestra massima
  history.value.push({
    recorded_at: data.captured_at,
    global_unique_count: data.global_unique_count,
  })
  if (history.value.length > MAX_HISTORY_POINTS) {
    history.value.shift()
  }

  lastUpdate.value = new Date().toLocaleTimeString('it-IT')
}

// ── Lifecycle ─────────────────────────────────────────────────────────────────

let stopWS = null

onMounted(async () => {
  await loadInitialData()
  stopWS = connectCountsWS(handleWsMessage, (status) => {
    wsStatus.value = status
  })
})

onUnmounted(() => {
  stopWS?.()
})
</script>

<style scoped>
.dashboard {
  min-height: 100vh;
  background: #181825;
  color: #cdd6f4;
  font-family: 'Inter', system-ui, sans-serif;
  padding: 2rem;
}

.dashboard__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 2.5rem;
}

.dashboard__title {
  font-size: 1.5rem;
  font-weight: 700;
  color: #cdd6f4;
  margin: 0;
}

.dashboard__status {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.85rem;
  color: #585b70;
}

.dashboard__status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #585b70;
}

.dashboard__status--connesso .dashboard__status-dot { background: #a6e3a1; }
.dashboard__status--connesso { color: #a6e3a1; }
.dashboard__status--errore .dashboard__status-dot { background: #f38ba8; }

.dashboard__main {
  display: grid;
  gap: 1.5rem;
  grid-template-columns: auto 1fr;
  grid-template-areas:
    "hero chart"
    "sources sources";
  align-items: start;
}

.dashboard__hero {
  grid-area: hero;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}

.dashboard__last-update {
  font-size: 0.75rem;
  color: #45475a;
}

.dashboard__chart {
  grid-area: chart;
  min-height: 260px;
}

.dashboard__sources {
  grid-area: sources;
}

@media (max-width: 700px) {
  .dashboard__main {
    grid-template-columns: 1fr;
    grid-template-areas:
      "hero"
      "chart"
      "sources";
  }
}
</style>
