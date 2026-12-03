
import os
from anthropic import Anthropic


# Original Herding AI Cats recipes.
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
    "basic",
    "pacing_only",
    "humor_only",
    "combined",
]


MODEL = "claude-opus-5-5"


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

    else:
        raise ValueError(f"Unknown condition: {condition}")

    return prompt.strip()


def call_claude(
    system_instruction,
    messages,
    model=MODEL,
    max_tokens=2048,
):

    api_key = os.environ.get("ANTHROPIC_API_KEY")

    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY was not found. "
            "Please set your Anthropic API key."
        )

    client = Anthropic(api_key=api_key)

    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system_instruction,
        messages=messages,
    )

    answer = "\n".join(
        block.text
        for block in response.content
        if block.type == "text"
    )

    if not answer:
        raise RuntimeError("Claude returned no text response.")

    return answer
