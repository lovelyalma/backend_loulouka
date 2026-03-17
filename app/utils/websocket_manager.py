from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        # Dictionnaire : user_id -> WebSocket
        self.active_connections: dict[int, WebSocket] = {}

    async def connect(self, user_id: int, websocket: WebSocket):
        """Connecte un utilisateur"""
        await websocket.accept()
        self.active_connections[user_id] = websocket
        print(f"✅ User {user_id} connecté au chat")

    def disconnect(self, user_id: int):
        """Déconnecte un utilisateur"""
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            print(f"👋 User {user_id} déconnecté du chat")

    async def send_to_user(self, user_id: int, message: dict):
        """Envoie un message à un utilisateur spécifique"""
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            await websocket.send_json(message)
            return True
        return False  # Utilisateur hors ligne

    def is_online(self, user_id: int) -> bool:
        """Vérifie si un utilisateur est connecté"""
        return user_id in self.active_connections

# Instance unique partagée dans tout le projet
manager = ConnectionManager()