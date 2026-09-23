from .connection_manager import ConnectionManager
class MessageHandler:
    def __init__(self, manager: ConnectionManager):
        self.manager = manager

    async def handle(self, sender_id: str, message: str):
        if message.startswith("/whisper "):
            await self._handle_whisper(sender_id, message)
        else:
            await self.manager.broadcast_chat(f"{sender_id}: {message}")

    async def _handle_whisper(self, sender_id: str, message: str):
        parts = message.split(" ", 2)
        if len(parts) < 3:
            await self.manager.send_personal_message(
                "⚠️ Usage: /whisper <username> <message>", sender_id
            )
            return

        target_id = parts[1]
        whisper_text = parts[2]

        sent = await self.manager.send_personal_message(
            f"🤫 (whisper from {sender_id}): {whisper_text}", target_id
        )

        if sent:
            await self.manager.send_personal_message(
                f"🤫 (whisper to {target_id}): {whisper_text}", sender_id
            )
        else:
            await self.manager.send_personal_message(
                f"⚠️ User '{target_id}' not found or offline.", sender_id
            )
