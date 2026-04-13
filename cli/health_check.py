"""Simple health check for configured AI providers."""

from __future__ import annotations

from pathlib import Path
import sys
import warnings

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from llm_providers.base import call_llm
from llm_providers.manager import get_active_providers


warnings.filterwarnings("ignore", module=r"urllib3(\..*)?")


def run_health_check() -> int:
    """Run provider checks and return process exit code."""

    credentials = get_active_providers()
    if not credentials:
        print("No active providers found in env. Set API keys and LLM_PROVIDER_ORDER first.")
        return 1

    prompt = "Reply with only: OK"
    passed = 0
    failed = 0

    print("=" * 60)
    print("AI Provider Health Check")
    print("=" * 60)

    for cred in credentials:
        print(f"\nChecking provider: {cred.provider} ({cred.model_name})")
        try:
            response = call_llm(
                provider=cred.provider,
                api_key=cred.api_key,
                model=cred.model_name,
                prompt=prompt,
                temperature=0.0,
            )
            content_preview = (response.content or "").strip().replace("\n", " ")[:80]
            print(f"PASS - response: {content_preview}")
            passed += 1
        except Exception as exc:
            short = str(exc).splitlines()[0][:220]
            print(f"FAIL - {short}")
            failed += 1

    print("\n" + "-" * 60)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("-" * 60)

    return 0 if failed == 0 else 2


if __name__ == "__main__":
    raise SystemExit(run_health_check())
