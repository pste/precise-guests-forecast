/**
 * Gestisce la connessione WebSocket verso /ws/counts con riconnessione automatica.
 * Restituisce una funzione per chiudere la connessione.
 */
export function connectCountsWS(onMessage, onStatusChange) {
  let ws = null
  let reconnectTimer = null
  let stopped = false

  function connect() {
    const protocol = location.protocol === 'https:' ? 'wss' : 'ws'
    ws = new WebSocket(`${protocol}://${location.host}/ws/counts`)

    ws.onopen = () => {
      onStatusChange?.('connesso')
    }

    ws.onmessage = (event) => {
      try {
        onMessage(JSON.parse(event.data))
      } catch {
        console.warn('Messaggio WebSocket non valido:', event.data)
      }
    }

    ws.onclose = () => {
      onStatusChange?.('disconnesso')
      if (!stopped) {
        // Riconnessione automatica dopo 3 secondi
        reconnectTimer = setTimeout(connect, 3000)
      }
    }

    ws.onerror = () => {
      onStatusChange?.('errore')
      ws.close()
    }
  }

  connect()

  return function stop() {
    stopped = true
    clearTimeout(reconnectTimer)
    ws?.close()
  }
}
