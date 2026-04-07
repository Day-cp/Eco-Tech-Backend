import json
from channels.generic.websocket import AsyncWebsocketConsumer  
from backend.firebase_config import get_firestore_client
from firebase_admin import firestore
from asgiref.sync import sync_to_async

db = get_firestore_client()

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Nombre del grupo
        self.room_name = "adso_chat_global"
        
        # Unirse al grupo
        await self.channel_layer.group_add(self.room_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        # Salir del grupo
        await self.channel_layer.group_discard(self.room_name, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            mensaje = data.get('mensaje', '')
            uid_usuario = data.get('uid_usuario', 'Anónimo')

            # 1. Guardar el mensaje en Firestore usando la función corregida
            await self.guardar_mensaje_firestore(uid_usuario, mensaje)

            # 2. Enviar el mensaje a todos los clientes del grupo
            await self.channel_layer.group_send(
                self.room_name,
                {
                    # Usamos guion bajo para que coincida exactamente con la función de abajo
                    "type": "chat_message", 
                    "mensaje": mensaje,
                    "usuario": uid_usuario
                }
            )
        except Exception as e:
            print(f"Error en receive: {e}")

    # Esta función DEBE llamarse igual al 'type' del group_send
    async def chat_message(self, event):
        try:
            # Enviar el mensaje de vuelta al celular
            await self.send(text_data=json.dumps({
                "mensaje": event["mensaje"],
                "usuario": event["usuario"]
            }))
        except Exception as e:
            print(f"Error al enviar mensaje por socket: {e}")

    @sync_to_async
    def guardar_mensaje_firestore(self, uid_usuario, mensaje):
        """
        Función para interactuar con Firestore sin bloquear el WebSocket
        """
        try:
            db.collection('api_chat_mensajes').add({
                'usuario': uid_usuario,
                'mensaje': mensaje,
                'timestamp': firestore.SERVER_TIMESTAMP
            })
            print(f"Mensaje de {uid_usuario} guardado en Firestore")
        except Exception as e:
            print(f"Error guardando el mensaje en BD: {e}")