from types import SimpleNamespace

from config.ai_config import AIConfig
from services.ai.factory import create_ai_provider
from services.ai.mock_provider import MockAIProvider
from services.ai.openai_provider import OpenAIProvider
from services.ai.prompt_builder import PromptBuilder
from services.ai.provider import AIProvider, PlanItem
from services.ai.resilient_provider import ResilientAIProvider
from services.learning_context_service import LearningContext


def _context() -> LearningContext:
    return LearningContext(
        user="Tester",
        daily_hours=2,
        goals=[],
        pending_tasks=[],
        vocabulary_review_count=0,
        english_words=10,
        spanish_words=5,
        recent_study_hours=1.5,
        completion_rate=0.5,
        overdue_tasks_count=1,
        average_daily_minutes=20,
        preferred_subject="English",
    )


class FakeResponses:
    def __init__(self) -> None:
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            output_parsed={
                "plan": [
                    {
                        "title": "English review",
                        "subject": "English",
                        "duration_minutes": 20,
                        "priority": "high",
                        "description": "Review vocabulary",
                    }
                ]
            }
        )


class FakeClient:
    def __init__(self) -> None:
        self.responses = FakeResponses()


class FailingProvider(AIProvider):
    def generate_plan(self, context):
        raise TimeoutError("offline")

    def analyze_material(self, text):
        raise ConnectionError("offline")


def test_ai_config_defaults_to_mock() -> None:
    config = AIConfig.from_env({})

    assert config.provider == "mock"
    assert config.model == "gpt-5.4-mini"
    assert config.timeout == 20
    assert config.max_retries == 2
    assert config.api_key is None


def test_ai_config_reads_environment() -> None:
    config = AIConfig.from_env(
        {
            "STUDYOS_AI_PROVIDER": "openai",
            "STUDYOS_AI_MODEL": "custom-model",
            "STUDYOS_AI_API_KEY": "unit-test-placeholder",
            "STUDYOS_AI_TIMEOUT": "7.5",
            "STUDYOS_AI_MAX_RETRIES": "4",
        }
    )

    assert config.provider == "openai"
    assert config.model == "custom-model"
    assert config.timeout == 7.5
    assert config.max_retries == 4


def test_openai_without_key_uses_mock() -> None:
    provider = create_ai_provider(AIConfig(provider="openai", api_key=None))

    assert isinstance(provider, MockAIProvider)


def test_openai_provider_uses_model_and_prompt() -> None:
    client = FakeClient()
    provider = OpenAIProvider(
        AIConfig(provider="openai", model="test-model"), client=client
    )

    response = provider.generate_plan(_context())

    assert response["plan"][0]["subject"] == "English"
    assert client.responses.calls[0]["model"] == "test-model"
    assert "Learning context" in client.responses.calls[0]["input"]
    assert client.responses.calls[0]["text_format"].__name__ == "_PlanResponse"


def test_openai_client_receives_timeout_and_retries(monkeypatch) -> None:
    received = {}

    def fake_openai(**kwargs):
        received.update(kwargs)
        return FakeClient()

    monkeypatch.setattr("services.ai.openai_provider.OpenAI", fake_openai)
    OpenAIProvider(
        AIConfig(
            provider="openai",
            api_key="unit-test-placeholder",
            timeout=9,
            max_retries=3,
        )
    )

    assert received["timeout"] == 9
    assert received["max_retries"] == 3
    assert received["api_key"] == "unit-test-placeholder"


def test_runtime_failure_uses_mock_and_tracks_source() -> None:
    provider = ResilientAIProvider(FailingProvider(), MockAIProvider())

    plan = provider.generate_plan(_context())

    assert plan
    assert all(isinstance(item, PlanItem) for item in plan)
    assert provider.last_source == "rule"


def test_prompt_builder_truncates_large_material() -> None:
    prompt = PromptBuilder().build_material_analysis_prompt("x" * 25_000)

    assert "Material truncated: yes" in prompt
    assert len(prompt) < 21_000
    assert "recommended_tasks" in prompt
