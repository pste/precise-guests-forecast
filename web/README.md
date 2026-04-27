# web — Dashboard Vue 3

Frontend della dashboard di conteggio persone. Si connette all'API via
REST per il caricamento iniziale e via WebSocket per gli aggiornamenti real-time.

## Funzionalità

- **Contatore globale** — persone uniche nella finestra temporale configurata
- **Grafico andamento** — ultimi 60 campioni (aggiornato in real-time)
- **Lista sorgenti** — conteggio individuale per ogni telecamera
- **Stato connessione** — indicatore verde/rosso della connessione WebSocket
- **Riconnessione automatica** — il WebSocket si riconnette dopo 3s in caso di perdita

## Struttura

```
web/
├── src/
│   ├── App.vue                    # Root component
│   ├── main.js                    # Entry point Vue
│   ├── views/
│   │   └── Dashboard.vue          # Vista principale con tutta la logica
│   ├── components/
│   │   ├── CounterDisplay.vue     # Contatore grande con flash ad ogni update
│   │   ├── SourceList.vue         # Card per ogni sorgente con conteggio
│   │   └── CountChart.vue         # Grafico lineare (Chart.js)
│   └── services/
│       ├── api.js                 # Chiamate REST all'API
│       └── websocket.js           # Connessione WebSocket con retry
├── index.html
├── vite.config.js
├── package.json
├── nginx.conf                     # Configurazione nginx (Docker)
└── Dockerfile                     # Multi-stage: build + nginx
```

## Sviluppo locale (senza Docker)

```bash
npm install
npm run dev
```

Il dev server gira su `http://localhost:5173` con proxy verso l'API su `localhost:8002`.

## Build per produzione

```bash
npm run build
```

L'output va in `dist/` e viene servito da nginx nel container Docker.

## Dipendenze

| Pacchetto    | Versione | Utilizzo                   |
|--------------|----------|----------------------------|
| `vue`        | ^3.4     | Framework UI               |
| `chart.js`   | ^4.4     | Grafico andamento          |
| `vue-chartjs`| ^5.3     | Wrapper Vue per Chart.js   |
