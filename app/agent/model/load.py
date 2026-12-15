import os

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

# Haiku 4.5 keeps dev cost low. Override with the MODEL_ID environment variable.
DEFAULT_MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"


def load_model() -> BaseChatModel:
    """Get a Bedrock chat model using IAM credentials."""
    model_id = os.environ.get("MODEL_ID") or DEFAULT_MODEL_ID
    return init_chat_model(model_id, model_provider="bedrock_converse", temperature=0)

