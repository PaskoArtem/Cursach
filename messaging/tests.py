import json

from channels.testing import WebsocketCommunicator
from channels.layers import InMemoryChannelLayer
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings
from asgiref.sync import sync_to_async

from messaging.consumers import ChatConsumer
from messaging.models import Conversation, ConversationParticipant, Message


@override_settings(CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}})
class MessageEditDeleteTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        User = get_user_model()
        self.sender = User.objects.create_user(username="sender", password="password")
        self.recipient = User.objects.create_user(username="recipient", password="password")
        self.conversation = Conversation.objects.create()
        ConversationParticipant.objects.create(conversation=self.conversation, user=self.sender)
        ConversationParticipant.objects.create(conversation=self.conversation, user=self.recipient)
        self.message = Message.objects.create(
            conversation=self.conversation, sender=self.sender, text="original message"
        )

    def communicator_for(self, user):
        consumer = ChatConsumer.as_asgi()

        async def authenticated_consumer(scope, receive, send):
            scope["user"] = user
            scope["url_route"] = {"kwargs": {"conversation_id": self.conversation.pk}}
            await consumer(scope, receive, send)

        return WebsocketCommunicator(
            authenticated_consumer, f"/ws/chat/{self.conversation.pk}/"
        )

    async def message_text(self):
        return await sync_to_async(
            lambda: Message.objects.get(pk=self.message.pk).text
        )()

    async def message_exists(self):
        return await sync_to_async(
            lambda: Message.objects.filter(pk=self.message.pk).exists()
        )()

    async def test_multiple_messages_send_without_reconnecting(self):
        sender_socket = self.communicator_for(self.sender)
        recipient_socket = self.communicator_for(self.recipient)
        self.assertTrue((await sender_socket.connect())[0])
        self.assertTrue((await recipient_socket.connect())[0])

        try:
            for text in ("first message", "second message"):
                await sender_socket.send_json_to({"text": text})
                sender_event = await sender_socket.receive_json_from()
                recipient_event = await recipient_socket.receive_json_from()
                self.assertEqual(sender_event["action"], "send")
                self.assertEqual(sender_event["text"], text)
                self.assertEqual(recipient_event, sender_event)
        finally:
            await sender_socket.disconnect()
            await recipient_socket.disconnect()
    async def test_edit_updates_message_and_broadcasts_to_both_participants(self):
        sender_socket = self.communicator_for(self.sender)
        recipient_socket = self.communicator_for(self.recipient)
        self.assertTrue((await sender_socket.connect())[0])
        self.assertTrue((await recipient_socket.connect())[0])

        try:
            await sender_socket.send_json_to({
                "action": "edit", "id": self.message.pk, "text": "updated message"
            })
            sender_event = await sender_socket.receive_json_from()
            recipient_event = await recipient_socket.receive_json_from()

            self.assertEqual(sender_event, {
                "action": "edit", "id": self.message.pk, "text": "updated message"
            })
            self.assertEqual(recipient_event, sender_event)
            self.assertEqual(await self.message_text(), "updated message")
        finally:
            await sender_socket.disconnect()
            await recipient_socket.disconnect()

    async def test_delete_removes_message_and_broadcasts_to_both_participants(self):
        sender_socket = self.communicator_for(self.sender)
        recipient_socket = self.communicator_for(self.recipient)
        self.assertTrue((await sender_socket.connect())[0])
        self.assertTrue((await recipient_socket.connect())[0])

        try:
            await sender_socket.send_json_to({
                "action": "delete", "id": self.message.pk
            })
            expected = {"action": "delete", "id": self.message.pk}
            self.assertEqual(await sender_socket.receive_json_from(), expected)
            self.assertEqual(await recipient_socket.receive_json_from(), expected)
            self.assertFalse(await self.message_exists())
        finally:
            await sender_socket.disconnect()
            await recipient_socket.disconnect()

    async def test_participant_cannot_edit_or_delete_another_users_message(self):
        recipient_socket = self.communicator_for(self.recipient)
        self.assertTrue((await recipient_socket.connect())[0])

        try:
            for action, payload in (
                ("edit", {"text": "unauthorized edit"}),
                ("delete", {}),
            ):
                await recipient_socket.send_json_to({
                    "action": action, "id": self.message.pk, **payload
                })
                response = await recipient_socket.receive_json_from()
                self.assertEqual(response["action"], "error")
                self.assertIn("своё сообщение", response["text"])
                self.assertEqual(await self.message_text(), "original message")
                self.assertTrue(await self.message_exists())
        finally:
            await recipient_socket.disconnect()