"""
Interactive Dialog Example

Demonstrates a multi-turn command-line chat using MAO to maintain
conversation context across exchanges. Type 'stop' to exit.

Usage:
    python 05_input.py
"""
from gait import Agent, MAO

if __name__ == "__main__":
    print("Interactive AI Chat Session")
    print("=" * 40)
    print("Type your messages and press Enter to chat.")
    print("Type 'stop' to exit the conversation.")
    print("=" * 40)

    agent = Agent(
        # Uses LLM_MODEL_NAME env var by default.
        # Uncomment one of the following to use a specific model:
        # model="ollama_chat/llama3.2:latest",
        # model=f"azure/{os.environ['AZURE_API_DEPLOYMENT']}",
    )

    mao = MAO(agent)

    try:
        while (user_input := input("\nYou: ")) != "stop":
            if not user_input.strip():
                print("Please enter a message or type 'stop' to exit.")
                continue

            print("Agent: ", end="", flush=True)

            for response in mao(user_input):
                if response.content:
                    print(response.content)
                    mao.terminate()

    except KeyboardInterrupt:
        print("\n\nChat session interrupted. Goodbye!")

    finally:
        print("\n" + "=" * 40)
        print("Chat session ended.")
        print(f"Total messages: {len(list(mao.dialog))}")
        print("=" * 40)
