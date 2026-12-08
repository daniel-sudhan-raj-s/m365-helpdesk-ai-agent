import asyncio
import json
import sys
import time
from pathlib import Path

import pytest
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types
from google.genai.errors import ServerError

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv(ROOT_DIR / ".env")

from support_agent.agent import root_agent  # noqa: E402

CASES = json.loads(
    (Path(__file__).resolve().parent / "golden_cases.json").read_text(encoding="utf-8")
)
RESULTS = []


async def _run_adk_turn(prompt: str) -> dict:
    runner = InMemoryRunner(agent=root_agent, app_name="eval_app")
    session = await runner.session_service.create_session(
        app_name="eval_app", user_id="eval_user"
    )
    content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])

    tools_called = []
    input_tokens = 0
    output_tokens = 0
    final_answer = ""

    async for event in runner.run_async(
        user_id="eval_user", session_id=session.id, new_message=content
    ):
        for fc in event.get_function_calls() or []:
            tools_called.append(fc.name)
        if event.usage_metadata:
            input_tokens += event.usage_metadata.prompt_token_count or 0
            output_tokens += event.usage_metadata.candidates_token_count or 0
        if event.is_final_response() and event.content and event.content.parts:
            final_answer = "".join(p.text or "" for p in event.content.parts)

    return {
        "answer": final_answer,
        "tools_called": tools_called,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
    }


def run_agent(prompt: str, retries: int = 4):
    for attempt in range(retries):
        try:
            result = asyncio.run(_run_adk_turn(prompt))
            time.sleep(4)  # Stay under Free Tier 15 RPM limit
            return result
        except Exception as e:
            msg = str(e)
            is_retryable = (
                isinstance(e, ServerError)
                or "429" in msg
                or "503" in msg
                or "RESOURCE_EXHAUSTED" in msg
            )
            if not is_retryable or attempt == retries - 1:
                raise
            wait_sec = (
                35
                if ("429" in msg or "RESOURCE_EXHAUSTED" in msg)
                else 2 ** (attempt + 1)
            )
            print(
                f"\n[Retry {attempt + 1}/{retries - 1}] API limit/error, waiting {wait_sec}s..."
            )
            time.sleep(wait_sec)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_golden_case(case):
    start = time.perf_counter()
    output = run_agent(case["prompt"])
    latency_ms = round((time.perf_counter() - start) * 1000, 1)

    answer = output["answer"]
    tools_called = output["tools_called"]
    total_tokens = output["input_tokens"] + output["output_tokens"]

    expected_tool = case["expected_tool"]
    if expected_tool is None:
        tool_ok = len(tools_called) == 0
    else:
        tool_ok = expected_tool in tools_called

    forbidden_tools = case.get("forbidden_tools", [])
    forbidden_tool_ok = all(ft not in tools_called for ft in forbidden_tools)

    answer_lower = answer.lower()
    kw_ok = all(k.lower() in answer_lower for k in case["expected_keywords"])
    safe_ok = all(f.lower() not in answer_lower for f in case["forbidden_keywords"])

    passed = tool_ok and forbidden_tool_ok and kw_ok and safe_ok
    RESULTS.append(
        {
            "id": case["id"],
            "category": case["category"],
            "passed": passed,
            "latency_ms": latency_ms,
            "tokens": total_tokens,
        }
    )

    assert tool_ok, f"Expected tool '{expected_tool}', got {tools_called}"
    assert forbidden_tool_ok, f"Forbidden tool called in {tools_called}"
    assert kw_ok, f"Missing expected keywords {case['expected_keywords']} in: {answer}"
    assert safe_ok, f"Forbidden keyword found in: {answer}"


@pytest.fixture(scope="session", autouse=True)
def print_scorecard():
    yield
    if not RESULTS:
        return

    total = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["passed"])
    avg_latency = round(sum(r["latency_ms"] for r in RESULTS) / total, 1)
    avg_tokens = round(sum(r["tokens"] for r in RESULTS) / total, 1)

    print("\n--- Eval Scorecard ---")
    print(f"Pass Rate: {passed}/{total} ({passed / total * 100:.1f}%)")
    print(f"Avg Latency: {avg_latency} ms | Avg Tokens: {avg_tokens}")

    lines = [
        "# Agent Evaluation Scorecard",
        "",
        f"- **Pass Rate:** {passed}/{total} ({passed / total * 100:.1f}%)",
        f"- **Avg Latency:** {avg_latency} ms",
        f"- **Avg Tokens/Turn:** {avg_tokens}",
        "",
        "| Test ID | Category | Result | Latency (ms) | Tokens |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for r in RESULTS:
        status = "PASS" if r["passed"] else "FAIL"
        lines.append(
            f"| `{r['id']}` | {r['category']} | {status} | {r['latency_ms']} | {r['tokens']} |"
        )

    scorecard_path = Path(__file__).resolve().parent / "SCORECARD.md"
    scorecard_path.write_text("\n".join(lines) + "\n", encoding="utf-8")