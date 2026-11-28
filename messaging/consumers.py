import json
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone
from .models import Conversation, ConversationParticipant, Message
from notifications.models import Notification

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.group_name = f"chat_{self.conversation_id}"
        user = self.scope.get("user")
        if not user or not user.is_authenticated or not await self.is_member(user.id):
            await self.close()
            return
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        try:
            payload = json.loads(text_data)
            if not isinstance(payload, dict):
                return
            action = payload.get("action", "send")
        except (ValueError, TypeError):
            return
        user = self.scope["user"]
        if action in ("edit", "delete"):
            try:
                message_id = int(payload.get("id"))
            except (TypeError, ValueError):
                return
            text = str(payload.get("text", "")).strip() if action == "edit" else ""
            if action == "edit" and (not text or len(text) > 4000):
                await self.send(text_data=json.dumps({"action": "error", "text": "Сообщение должно содержать от 1 до 4000 символов."}))
                return
            result = await self.change_message(user.id, message_id, action, text)
            if not result:
                await self.send(text_data=json.dumps({"action": "error", "text": "Можно изменить или удалить только своё сообщение."}))
                return
            await self.channel_layer.group_send(self.group_name, {"type": "message_event", "payload": result})
            return
        text = str(payload.get("text", "")).strip()
        if not text or len(text) > 4000:
            return
        message = await self.save_message(user.id, text)
        await self.channel_layer.group_send(self.group_name, {
            "type": "message_event", "payload": {"action": "send", **message},
        })

    async def message_event(self, event):
        await self.send(text_data=json.dumps(event["payload"]))

    @database_sync_to_async
    def is_member(self, user_id):
        return ConversationParticipant.objects.filter(conversation_id=self.conversation_id, user_id=user_id).exists()

    @database_sync_to_async
    def save_message(self, user_id, text):
        conversation = Conversation.objects.get(pk=self.conversation_id)
        msg = Message.objects.create(conversation=conversation, sender_id=user_id, text=text)
        conversation.save(update_fields=["updated_at"])
        recipient_ids = list(ConversationParticipant.objects.filter(
            conversation=conversation
        ).exclude(user_id=user_id).values_list("user_id", flat=True))
        for recipient_id in recipient_ids:
            Notification.objects.create(
                recipient_id=recipient_id, actor_id=user_id,
                notification_type=Notification.MESSAGE, text=text[:180],
            )
        return {"id": msg.id, "text": msg.text, "sender": msg.sender.username, "created_at": msg.created_at.isoformat()}

    @database_sync_to_async
    def change_message(self, user_id, message_id, action, text):
        message = Message.objects.filter(
            pk=message_id, conversation_id=self.conversation_id, sender_id=user_id
        ).first()
        if message is None:
            return None
        if action == "delete":
            result = {"action": "delete", "id": message.pk}
            message.delete()
            return result
        message.text = text
        message.save(update_fields=["text"])
        return {"action": "edit", "id": message.pk, "text": message.text}
