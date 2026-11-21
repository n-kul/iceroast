
from app.database.database import Database

db = Database()

print("Creating conversation...")
conversation_id = db.create_conversation()

print("Conversation ID:", conversation_id)

print("\nSaving messages...")

db.add_message(
    conversation_id,
    "user",
    "Explain SPI communication."
)

db.add_message(
    conversation_id,
    "assistant",
    "SPI is a synchronous serial communication protocol."
)

print("\nReading messages:")

for message in db.get_messages(conversation_id):
    print(message["role"], ":", message["content"])

print("\nConversation history:")

for conversation in db.list_conversations():
    print(conversation["title"], conversation["id"])

print("\nDatabase test completed.")
print("Database location:", db.db_path)
