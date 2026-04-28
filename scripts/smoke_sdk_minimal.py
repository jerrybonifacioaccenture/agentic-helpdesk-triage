#!/usr/bin/env python
"""Minimal SDK smoke test - verify Bedrock + Agent SDK works."""

import asyncio
import os
import sys

from claude_agent_sdk import query, ClaudeAgentOptions


async def main():
    # Print env to verify
    print(f"CLAUDE_CODE_USE_BEDROCK={os.environ.get('CLAUDE_CODE_USE_BEDROCK')}")
    print(f"AWS_REGION={os.environ.get('AWS_REGION')}")
    print(f"AWS_PROFILE={os.environ.get('AWS_PROFILE')}")
    print(f"ANTHROPIC_MODEL={os.environ.get('ANTHROPIC_MODEL')}")
    print()

    options = ClaudeAgentOptions(
        permission_mode="bypassPermissions",
        max_turns=1,
        allowed_tools=[],
    )
    print("Calling SDK with Bedrock - minimal config, no tools, no mandate...")
    print("Prompt: 'Reply with exactly: BEDROCK_OK'")
    print()

    msg_count = 0
    try:
        async for msg in query(prompt="Reply with exactly: BEDROCK_OK", options=options):
            msg_count += 1
            print(f"[{msg_count}] {type(msg).__name__}")
            if hasattr(msg, "result"):
                print(f"    result: {msg.result[:200]}")
            if hasattr(msg, "content"):
                print(f"    content preview: {str(msg.content)[:200]}")
        print(f"\nDone. Total messages: {msg_count}")
    except Exception as e:
        print(f"\n✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
