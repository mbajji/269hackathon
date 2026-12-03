
import argparse

from experiment_claude import (
    CONDITIONS,
    RECIPES,
    MODEL,
    call_claude,
    make_system_instruction,
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--recipe",
        choices=sorted(RECIPES),
        default="pasta",
    )

    parser.add_argument(
        "--condition",
        choices=CONDITIONS,
        default="combined",
    )

    parser.add_argument(
        "--model",
        default=MODEL,
    )

    parser.add_argument(
        "--max-tokens",
        type=int,
        default=2048,
    )

    args = parser.parse_args()

    system_instruction = make_system_instruction(
        args.condition,
        RECIPES[args.recipe],
    )

    history = []

    print(
        f"Claude cooking chatbot | recipe: {args.recipe} "
        f"| condition: {args.condition}"
    )

    print(f"Model: {args.model}")
    print("Type 'quit' to exit.\n")

    while True:

        try:
            user_text = input("You: ").strip()

        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if user_text.lower() in {"quit", "exit"}:
            print("Goodbye!")
            break

        if not user_text:
            continue

        # Add the user's message to conversation history.
        history.append({
            "role": "user",
            "content": user_text,
        })

        try:
            answer = call_claude(
                system_instruction,
                history,
                args.model,
                args.max_tokens,
            )

        except Exception as exc:
            print(f"\n[Claude error] {exc}\n")

            # Remove the failed message so history stays valid.
            history.pop()
            continue

        print(f"\nBot: {answer}\n")

        # Save Claude's response in conversation history.
        history.append({
            "role": "assistant",
            "content": answer,
        })


if __name__ == "__main__":
    main()
