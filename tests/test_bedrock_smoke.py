import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions

async def main():
    options = ClaudeAgentOptions(
        permission_mode='bypassPermissions',
        max_turns=1,
        allowed_tools=[]
    )
    print("Sending hello to Claude via Bedrock...")
    async for message in query(prompt="Say hello in one short sentence", options=options):
        print(f"--> {type(message).__name__}")
        if hasattr(message, 'result'):
            print(f"--> Result: {message.result}")

asyncio.run(main())
