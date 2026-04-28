#!/usr/bin/env python
"""Test Anthropic SDK directly with Bedrock (not Agent SDK)."""

import os
from anthropic import Anthropic

print("Testing Anthropic SDK with Bedrock backend...")
print()

# Use Bedrock client
client = Anthropic(api_key="ignored-bedrock-uses-aws-creds")

try:
    # Bedrock model ID from environment or default
    model = os.environ.get("ANTHROPIC_MODEL", "us.anthropic.claude-haiku-4-5-20251001-v1:0")
    print(f"Using model: {model}")
    print()

    response = client.messages.create(
        model=model,
        max_tokens=100,
        messages=[
            {"role": "user", "content": "Say hello in one short sentence."}
        ],
    )

    print("✓ Got response!")
    print(f"Stop reason: {response.stop_reason}")
    print(f"Content: {response.content[0].text}")

except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
