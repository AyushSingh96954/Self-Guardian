import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="google.api_core._python_version_support")

from chatbot.langgraph_flow import chat_with_bot, graph, postgres_chatbot
from database.models import Base
from database.db import engine

# print(chat_with_bot("Which medicines are available?"), 1)

print(chat_with_bot("Add rice expiring in 4 days", 1))
