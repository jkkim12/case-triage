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
