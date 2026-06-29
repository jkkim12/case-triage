from typing import Protocol


class ChatModel(Protocol):
    async def complete(self, system: str, user: str) -> str: ...


class FakeChatModel:
    def __init__(self, replies: dict[str, str], default: str = "{}"):
        self.replies = replies
        self.default = default
        self.calls: list[tuple[str, str]] = []

    async def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        for key, val in self.replies.items():
            if key in user:
                if val == "__FAIL__":
                    raise RuntimeError(f"fake failure for {key}")
                return val
        return self.default


import os


class AzureChatModel:
    def __init__(self, endpoint, api_key, deployment, api_version="2024-10-21"):
        self.deployment = deployment
        self.endpoint = endpoint
        self.api_key = api_key

    @classmethod
    def from_env(cls) -> "AzureChatModel":
        return cls(os.environ["AZURE_OPENAI_ENDPOINT"], os.environ["AZURE_OPENAI_API_KEY"],
                   os.environ["AZURE_OPENAI_DEPLOYMENT"])

    async def complete(self, system: str, user: str) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key="placeholder", base_url=self.endpoint,
                             default_headers={"api-key": self.api_key})
        combined_prompt = f"{system}\n\n{user}"
        resp = await client.responses.create(
            model=self.deployment, input=combined_prompt, max_output_tokens=8192)
        return resp.output_text
