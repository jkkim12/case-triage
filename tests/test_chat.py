import pytest
from case_triage.chat import FakeChatModel


async def test_fake_matches_by_substring_and_records_calls():
    m = FakeChatModel({"technical": "tech-ans", "architecture": "arch-ans"})
    assert await m.complete("sys", "give technical view") == "tech-ans"
    assert await m.complete("sys", "give architecture view") == "arch-ans"
    assert len(m.calls) == 2


async def test_fake_fail_sentinel_raises():
    m = FakeChatModel({"architecture": "__FAIL__"})
    with pytest.raises(RuntimeError):
        await m.complete("sys", "architecture")


from case_triage.chat import AzureChatModel


def test_azure_from_env_reads_vars(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://x.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "k")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    m = AzureChatModel.from_env()
    assert m.deployment == "gpt-4o"
