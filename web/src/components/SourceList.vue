<template>
  <div class="source-list">
    <h2 class="source-list__title">Sorgenti attive</h2>
    <div v-if="!sources.length" class="source-list__empty">
      Nessuna sorgente registrata
    </div>
    <div
      v-for="source in sources"
      :key="source.id"
      class="source-card"
      :class="{ 'source-card--active': isActive(source.id) }"
    >
      <div class="source-card__header">
        <span class="source-card__name">{{ source.name }}</span>
        <span class="source-card__zone" v-if="source.zone">{{ source.zone }}</span>
      </div>
      <div class="source-card__count">
        {{ sourceCounts[source.id] ?? '—' }}
        <span class="source-card__unit">persone</span>
      </div>
      <div class="source-card__id">{{ source.id }}</div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  sources: { type: Array, default: () => [] },
  sourceCounts: { type: Object, default: () => ({}) },
})

function isActive(sourceId) {
  return sourceCounts.value?.[sourceId] !== undefined
}
</script>

<style scoped>
.source-list__title {
  font-size: 1rem;
  color: #a6adc8;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 1rem;
}

.source-list__empty {
  color: #585b70;
  font-style: italic;
}

.source-card {
  background: #1e1e2e;
  border: 1px solid #313244;
  border-radius: 0.75rem;
  padding: 1rem 1.25rem;
  margin-bottom: 0.75rem;
  transition: border-color 0.3s;
}

.source-card--active {
  border-color: #89b4fa;
}

.source-card__header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}

.source-card__name {
  font-weight: 600;
  color: #cdd6f4;
}

.source-card__zone {
  font-size: 0.75rem;
  background: #313244;
  color: #89b4fa;
  padding: 0.15rem 0.5rem;
  border-radius: 0.5rem;
}

.source-card__count {
  font-size: 2rem;
  font-weight: 700;
  color: #cdd6f4;
  line-height: 1.2;
}

.source-card__unit {
  font-size: 0.9rem;
  color: #585b70;
  margin-left: 0.25rem;
}

.source-card__id {
  font-size: 0.7rem;
  color: #45475a;
  margin-top: 0.5rem;
  font-family: monospace;
}
</style>
