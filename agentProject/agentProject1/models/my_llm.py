import logging

from utils.env_utils import alibailian_api_key, alibailian_base_url

logger = logging.getLogger(__name__)


class MockChatOpenAI:
    def __init__(self, error_message: str):
        self.error_message = error_message

    def invoke(self, messages):
        return type(
            "MockResponse",
            (),
            {"content": f"LLM service is unavailable: {self.error_message}"},
        )()


try:
    from langchain_openai import ChatOpenAI

    if not alibailian_api_key or not alibailian_base_url:
        raise ValueError("API key or base URL for alibailian is missing")

    multiModel_llm = ChatOpenAI(
        model="qwen2.5-omni-7b",
        api_key=alibailian_api_key,
        base_url=alibailian_base_url,
        temperature=0.7,
        max_tokens=20000,
    )
    logger.info("multiModel_llm initialized successfully")
except Exception as exc:
    logger.error("Failed to initialize multiModel_llm: %s", exc)
    logger.warning("LLM functionality will be limited without a valid dependency set")
    multiModel_llm = MockChatOpenAI(str(exc))
