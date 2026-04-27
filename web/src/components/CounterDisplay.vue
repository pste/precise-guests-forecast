<template>
  <div class="counter">
    <div class="counter__label">Persone uniche</div>
    <div class="counter__value" :class="{ 'counter__value--updated': flash }">
      {{ count }}
    </div>
    <div class="counter__window">finestra {{ windowMinutes }} min</div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  count: { type: Number, default: 0 },
  windowMinutes: { type: Number, default: 0 },
})

// Effetto flash ad ogni aggiornamento
const flash = ref(false)
watch(() => props.count, () => {
  flash.value = true
  setTimeout(() => { flash.value = false }, 600)
})
</script>

<style scoped>
.counter {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 2rem;
  background: #1e1e2e;
  border-radius: 1rem;
  min-width: 200px;
}

.counter__label {
  font-size: 0.9rem;
  color: #a6adc8;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-bottom: 0.5rem;
}

.counter__value {
  font-size: 5rem;
  font-weight: 700;
  color: #cdd6f4;
  line-height: 1;
  transition: color 0.3s;
}

.counter__value--updated {
  color: #89b4fa;
}

.counter__window {
  font-size: 0.8rem;
  color: #585b70;
  margin-top: 0.5rem;
}
</style>
