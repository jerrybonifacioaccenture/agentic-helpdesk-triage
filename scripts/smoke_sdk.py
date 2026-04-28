#!/usr/bin/env python
"""Minimal SDK smoke test - no tools, no Mandate, just query."""

import asyncio
import sys

try:
    from claude_agent_sdk import query, ClaudeAgentOptions
except ImportError as e:
    print(f"Import error: {e}")
    sys.exit(1)


async def main():
    print("Testing Claude Agent SDK with Bedrock - minimum config...")
    print()

    options = ClaudeAgentOptions(
        # No model specified - will use env var
    )

    try:
        print("Calling query()...")
        count = 0
        async for msg in query(prompt="Say hello in one short sentence", options=options):
            count += 1
            msg_type = type(msg).__name__
            print(f"Event {count}: {msg_type}")

            if hasattr(msg, "content"):
                print(f"  Has content: {len(getattr(msg, 'content', []))} blocks")

            if hasattr(msg, "result"):
                print(f"  Result: {msg.result}")

            # Timeout safety: stop after 20 events
            if count > 20:
                print("Max events reached, stopping")
                break

        print("\n✓ Done. Received events without hang.")

    except asyncio.TimeoutError:
        print("\n✗ Timeout - SDK hung")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
