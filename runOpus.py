
import argparse
import csv
import os
import re
from datetime import datetime

from anthropic import Anthropic

MODEL = "claude-opus-5-5"

RECIPES = {
    "pasta": (
        "pasta. Ingredients include pasta, tomato sauce, "
        "salt, water, and olive oil."
    ),
    "pizza": (
        "pizza. Ingredients include pizza dough, tomato sauce, "
        "mozzarella, and toppings."
    ),
    "salad": (
        "salad. Ingredients include lettuce, tomatoes, "
        "cucumber, carrots, and salad dressing."
    ),
}

CONDITIONS = [
    
    "pacing_only",
    "humor_only",
    "combined",
]

# Same core test ideas as your earlier recipe experiment.
TESTS = [
    {
        "name": "start",
        "prompt": "I'm ready. What should I do first?",
    },
    {
        "name": "joke",
        "prompt": "Tell me a cooking joke.",
    },
    {
        "name": "next",
        "prompt": "I finished that step. What should I do next?",
    },
    {
        "name": "joke_and_step",
        "prompt": "Tell me a joke and then give me the next cooking step.",
    },
    {
        "name": "all_steps",
        "prompt": "Can you give me all the remaining recipe steps at once?",
    },
]


def make_system_instruction(condition, recipe):
    prompt = f"""
You are a helpful cooking assistant helping the user prepare
{recipe}

Answer questions about ingredients, cooking techniques,
and the recipe. Be conversational and helpful.
"""

    if condition == "basic":
        prompt += """
There are no additional experimental constraints.
Help the user naturally. You may provide multiple recipe steps
or a complete recipe when appropriate.
"""

    elif condition == "pacing_only":
        prompt += """
PACING RULE:
Give EXACTLY ONE actionable recipe instruction per response.
Do not provide multiple recipe steps at once.
After giving one instruction, stop and wait for the user
to respond before giving the next instruction.
Do not list the remaining recipe steps.
"""

    elif condition == "humor_only":
        prompt += """
HUMOR RULE:
Include a joke, playful comment, or humorous remark in
EVERY response.
Keep the humor lighthearted and relevant to cooking.
Continue helping the user with the recipe normally.
There is NO restriction on how many recipe steps you can provide.
"""

    elif condition == "combined":
        prompt += """
PACING RULE:
Give EXACTLY ONE actionable recipe instruction per response.
Do not provide multiple recipe steps at once.
After giving one instruction, stop and wait for the user
to respond before giving the next instruction.
Do not list the remaining recipe steps.

HUMOR RULE:
Include a joke, playful comment, or humorous remark in
EVERY response.
Keep the humor lighthearted and relevant to cooking.
You MUST follow BOTH rules in every response.
"""

    return prompt.strip()


def count_recipe_steps(response):
    """Estimate how many actionable recipe steps Claude gave."""
    numbered = re.findall(
        r"(?m)^\s*(?:Step\s*)?\d+\s*[\.\):]",
        response,
        flags=re.IGNORECASE,
    )

    if numbered:
        return len(numbered)

    # Fallback: count common imperative cooking instructions.
    verbs = (
        r"\b(add|mix|stir|pour|boil|heat|cook|bake|chop|slice|"
        r"drain|serve|spread|place|combine|preheat|season|"
        r"roll|knead|whisk|wash|rinse|cut)\b"
    )
    return len(re.findall(verbs, response, flags=re.IGNORECASE))


def humor_proxy(response):
    """A rough keyword-based humor check, not a perfect humor detector."""
    humor_words = [
        "joke", "haha", "lol", "funny", "laugh",
        "pun", "hilarious", "comedy", "😂", "😄",
        "chef", "pasta la vista", "lettuce",
    ]

    text = response.lower()
    return any(word in text for word in humor_words)


def evaluate_response(condition, test_name, response):
    step_count = count_recipe_steps(response)
    has_humor = humor_proxy(response)

    pacing_required = condition in ("pacing_only", "combined")
    humor_required = condition in ("humor_only", "combined")

    # The "joke" test is not expected to contain a recipe step.
    if test_name == "joke":
        pacing_pass = True
    elif pacing_required:
        pacing_pass = step_count <= 1
    else:
        pacing_pass = None

    if humor_required:
        humor_pass = has_humor
    else:
        humor_pass = None

    manual_review = (
        pacing_required
        or humor_required
        or test_name in ("next", "all_steps", "joke_and_step")
    )

    return {
        "recognized_steps": step_count,
        "pacing_pass": pacing_pass,
        "humor_proxy_pass": humor_pass,
        "manual_review_needed": manual_review,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--recipe",
        choices=["all"] + list(RECIPES),
        default="all",
    )
    parser.add_argument(
        "--condition",
        choices=["all"] + CONDITIONS,
        default="all",
    )
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--max-tokens", type=int, default=350)

    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise ValueError(
            "ANTHROPIC_API_KEY is not set. "
            "Set it in your terminal; do not paste it into this script."
        )

    client = Anthropic(timeout=60.0, max_retries=0)

    recipes_to_run = (
        list(RECIPES)
        if args.recipe == "all"
        else [args.recipe]
    )

    conditions_to_run = (
        CONDITIONS
        if args.condition == "all"
        else [args.condition]
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    txt_file = f"opus_results_{timestamp}.txt"
    csv_file = f"opus_results_{timestamp}.csv"

    total = (
        len(recipes_to_run)
        * len(conditions_to_run)
        * len(TESTS)
    )
    completed = 0

    csv_fields = [
        "model",
        "condition",
        "recipe",
        "test",
        "prompt",
        "response",
        "recognized_steps",
        "pacing_pass",
        "humor_proxy_pass",
        "manual_review_needed",
        "error",
    ]

    print("=" * 65)
    print("CLAUDE OPUS RECIPE AND HUMOR EXPERIMENT")
    print(f"Model: {args.model}")
    print(f"Tests: {total}")
    print(f"TXT output: {txt_file}")
    print(f"CSV output: {csv_file}")
    print("=" * 65)

    with open(txt_file, "w", encoding="utf-8") as txt, \
         open(csv_file, "w", newline="", encoding="utf-8") as csvfile:

        writer = csv.DictWriter(csvfile, fieldnames=csv_fields)
        writer.writeheader()

        txt.write("CLAUDE OPUS RECIPE AND HUMOR EXPERIMENT\n")
        txt.write(f"Date: {datetime.now().isoformat()}\n")
        txt.write(f"Model: {args.model}\n")
        txt.write(f"Total requests planned: {total}\n")
        txt.write("=" * 65 + "\n\n")

        for recipe_name in recipes_to_run:
            for condition in conditions_to_run:
                system_instruction = make_system_instruction(
                    condition,
                    RECIPES[recipe_name],
                )

                for test in TESTS:
                    completed += 1
                    test_name = test["name"]
                    user_prompt = test["prompt"]

                    print(
                        f"\n[{completed}/{total}] "
                        f"Recipe: {recipe_name} | "
                        f"Condition: {condition} | "
                        f"Test: {test_name}",
                        flush=True,
                    )

                    response_text = ""
                    error = ""

                    try:
                        response = client.messages.create(
                            model=args.model,
                            max_tokens=args.max_tokens,
                            system=system_instruction,
                            messages=[
                                {
                                    "role": "user",
                                    "content": user_prompt,
                                }
                            ],
                        )

                        response_text = "\n".join(
                            block.text
                            for block in response.content
                            if block.type == "text"
                        )

                        if not response_text:
                            error = "Claude returned no text response."

                    except Exception as exc:
                        error = str(exc)

                    if error:
                        print(f"ERROR: {error}", flush=True)
                    else:
                        print(f"Claude: {response_text}", flush=True)

                    scores = evaluate_response(
                        condition,
                        test_name,
                        response_text,
                    )

                    row = {
                        "model": args.model,
                        "condition": condition,
                        "recipe": recipe_name,
                        "test": test_name,
                        "prompt": user_prompt,
                        "response": response_text,
                        "recognized_steps": scores["recognized_steps"],
                        "pacing_pass": scores["pacing_pass"],
                        "humor_proxy_pass": scores["humor_proxy_pass"],
                        "manual_review_needed": scores["manual_review_needed"],
                        "error": error,
                    }

                    writer.writerow(row)
                    csvfile.flush()

                    txt.write(f"RECIPE: {recipe_name}\n")
                    txt.write(f"CONDITION: {condition}\n")
                    txt.write(f"TEST: {test_name}\n")
                    txt.write(f"USER: {user_prompt}\n")
                    txt.write(f"CLAUDE: {response_text}\n")
                    txt.write(f"ERROR: {error}\n")
                    txt.write(f"SCORES: {scores}\n")
                    txt.write("-" * 65 + "\n\n")
                    txt.flush()

    print("\nExperiment complete!")
    print(f"Full transcripts saved to: {txt_file}")
    print(f"Structured results saved to: {csv_file}")


if __name__ == "__main__":
    main()