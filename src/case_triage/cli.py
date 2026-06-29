import asyncio
import json
import sys
from .models import CaseInput
from .chat import ChatModel, AzureChatModel
from .triage import triage
from .render import render


async def run(ci: CaseInput, chat: ChatModel) -> str:
    return render(await triage(ci, chat))


def main() -> None:
    ci = CaseInput(**json.loads(open(sys.argv[1]).read()))
    print(asyncio.run(run(ci, AzureChatModel.from_env())))
