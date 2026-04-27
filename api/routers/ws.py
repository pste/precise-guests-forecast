import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """Gestisce le connessioni WebSocket attive."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)
        logger.info("Nuovo client WebSocket connesso — totale: %d", len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.remove(ws)
        logger.info("Client WebSocket disconnesso — totale: %d", len(self._connections))

    async def broadcast(self, data: dict) -> None:
        """Invia il messaggio a tutti i client connessi. Rimuove quelli disconnessi."""
        disconnected = []
        for ws in self._connections:
            try:
                await ws.send_json(data)
            except Exception:
                disconnected.append(ws)

        for ws in disconnected:
            self._connections.remove(ws)


# Istanza condivisa usata da main.py per registrare il broadcast come callback Redis
manager = ConnectionManager()


@router.websocket("/ws/counts")
async def ws_counts(websocket: WebSocket) -> None:
    """
    Stream real-time dei conteggi.
    Il client si connette e riceve un messaggio JSON ad ogni frame analizzato.

    Formato messaggio:
    {
      "source_id": "cam-01",
      "captured_at": "2026-04-27T10:00:00Z",
      "persons_detected": 5,
      "global_unique_count": 12,
      "source_counts": {"cam-01": 5, "cam-02": 3}
    }
    """
    await manager.connect(websocket)
    try:
        # Mantiene la connessione aperta finché il client non si disconnette
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
