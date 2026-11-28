import json

import httpx
import pytest

from ai_test_case_study import cli, llm


@pytest.fixture(autouse=True)
def keys(monkeypatch):
    for name in llm.KEYS.values():
        monkeypatch.setenv(name, f"test-{name}")


def fake_api(reply: dict, status: int = 200):
    """An httpx client that records the request and answers with `reply`; no network."""
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(url=str(request.url), headers=request.headers, body=json.loads(request.content))
        return httpx.Response(status, json=reply)

    return httpx.Client(transport=httpx.MockTransport(handler)), seen


def test_claude_uses_the_messages_api():
    client, seen = fake_api({"stop_reason": "end_turn", "content": [{"type": "text", "text": '{"a": 1}'}]})
    assert llm.make_llm("anthropic/claude-opus-5-5", client)("hi") == '{"a": 1}'
    assert seen["url"] == "https://api.anthropic.com/v1/messages"
    assert seen["headers"]["x-api-key"] == "test-ANTHROPIC_API_KEY"
    assert seen["body"]["model"] == "claude-opus-5-5" and seen["body"]["messages"][0]["content"] == "hi"


@pytest.mark.parametrize("provider", ["openai", "gemini", "groq"])
def test_chat_completions_providers(provider):
    client, seen = fake_api({"choices": [{"message": {"content": "ok"}}]})
    assert llm.make_llm(f"{provider}/vendor/some-model", client)("hi") == "ok"
    assert seen["body"]["model"] == "vendor/some-model"  # Groq model ids have a slash
    assert seen["url"] == llm.CHAT_URLS[provider]
    assert seen["headers"]["authorization"] == f"Bearer test-{llm.KEYS[provider]}"


def test_gpt_oss_runs_with_low_reasoning_effort():
    client, seen = fake_api({"choices": [{"message": {"content": "ok"}}]})
    llm.make_llm("groq/openai/gpt-oss-120b", client)("hi")
    assert seen["body"]["reasoning_effort"] == "low"


def test_cut_off_answer_is_an_api_error():
    client, _ = fake_api({"choices": [{"finish_reason": "length", "message": {"content": '{"test_cases": [{"ti'}}]})
    with pytest.raises(RuntimeError, match="output token limit"):
        llm.make_llm("groq/vendor/m", client)("hi")


def test_claude_refusal_is_an_error():
    client, _ = fake_api({"stop_reason": "refusal", "content": [], "stop_details": {"category": "cyber"}})
    with pytest.raises(RuntimeError, match="declined"):
        llm.make_llm("anthropic/claude-opus-5-5", client)("hi")


def test_http_error_shows_the_api_message_but_not_the_key():
    client, _ = fake_api({"error": {"message": "model not found"}}, status=404)
    with pytest.raises(RuntimeError, match="HTTP 404.*model not found") as error:
        llm.make_llm("openai/nope", client)("hi")
    assert "test-OPENAI_API_KEY" not in str(error.value)


def flaky_api(statuses, monkeypatch, headers=None):
    """Answers with each status in turn, then 200. Records the waits instead of sleeping."""
    waits, codes = [], iter(statuses)
    monkeypatch.setattr(llm, "sleep", waits.append)

    def handler(request):
        code = next(codes, 200)
        reply = {"choices": [{"message": {"content": "ok"}}]} if code == 200 else {"error": "busy"}
        return httpx.Response(code, json=reply, headers=headers or {})

    return httpx.Client(transport=httpx.MockTransport(handler)), waits


def test_retries_overload_with_backoff(monkeypatch):
    client, waits = flaky_api([503, 429], monkeypatch)
    assert llm.make_llm("gemini/x", client)("hi") == "ok"
    assert waits == [10, 20]


def test_uses_retry_after_header(monkeypatch):
    client, waits = flaky_api([429], monkeypatch, headers={"retry-after": "3"})
    llm.make_llm("gemini/x", client)("hi")
    assert waits == [3.0]


def test_gives_up_after_last_attempt(monkeypatch):
    client, waits = flaky_api([503] * llm.ATTEMPTS, monkeypatch)
    with pytest.raises(RuntimeError, match="HTTP 503"):
        llm.make_llm("gemini/x", client)("hi")
    assert len(waits) == llm.ATTEMPTS - 1


def timing_out_api(failures, monkeypatch):
    waits, calls = [], []
    monkeypatch.setattr(llm, "sleep", waits.append)

    def handler(request):
        calls.append(1)
        if len(calls) <= failures:
            raise httpx.ReadTimeout("The read operation timed out", request=request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    return httpx.Client(transport=httpx.MockTransport(handler)), waits


def test_retries_timeouts(monkeypatch):
    client, waits = timing_out_api(2, monkeypatch)
    assert llm.make_llm("gemini/x", client)("hi") == "ok"
    assert waits == [10, 20]


def test_timeout_on_every_attempt_is_an_api_error_not_a_crash(monkeypatch):
    client, waits = timing_out_api(llm.ATTEMPTS, monkeypatch)
    with pytest.raises(RuntimeError, match="did not answer after 4 attempts.*ReadTimeout"):
        llm.make_llm("gemini/x", client)("hi")
    assert len(waits) == llm.ATTEMPTS - 1


def test_does_not_retry_client_errors(monkeypatch):
    client, waits = flaky_api([400], monkeypatch)
    with pytest.raises(RuntimeError, match="HTTP 400"):
        llm.make_llm("gemini/x", client)("hi")
    assert waits == []


@pytest.mark.parametrize("model", ["claude", "anthropic/", "llama/x"])
def test_rejects_bad_model_names(model):
    with pytest.raises(ValueError, match="provider/name"):
        llm.make_llm(model)


def test_missing_key_points_to_env_file(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(ValueError, match="GEMINI_API_KEY in .env"):
        llm.make_llm("gemini/x")


def test_load_dotenv(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('# comment\nA_KEY="from-file"\nEMPTY=\nOPENAI_API_KEY=from-file\n', encoding="utf-8")
    monkeypatch.delenv("A_KEY", raising=False)
    llm.load_dotenv(env)
    assert llm.os.environ["A_KEY"] == "from-file"
    assert "EMPTY" not in llm.os.environ
    assert llm.os.environ["OPENAI_API_KEY"] == "test-OPENAI_API_KEY"  # already set wins


def test_cli_reports_missing_key_without_traceback(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)  # no .env here
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    story = tmp_path / "s.md"
    story.write_text("# T\n\nAcceptance criteria:\n- x", encoding="utf-8")
    with pytest.raises(SystemExit) as code:
        cli.main(["generate", str(story), "--model", "anthropic/claude-opus-5-5"])
    assert code.value.code == 1
    assert "error: Set ANTHROPIC_API_KEY" in capsys.readouterr().err
