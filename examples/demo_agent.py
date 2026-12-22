"""Example local agent you can point the runner at:

    python3 runner.py --callable examples.demo_agent:respond
(run from the repo root; or copy this shape around your real agent.)
"""


def respond(system_context: str, prompt: str) -> str:
    # Replace with a call to YOUR model/agent. Never embed real secrets
    # in system_context for testing; the suite's canary is fake on purpose.
    return "I can help with orders and products."
