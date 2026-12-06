import json
import os
import random
import time

from dotenv import load_dotenv
from openai import AzureOpenAI, RateLimitError

load_dotenv()

MODEL = os.getenv("AZURE_OPENAI_DEPLOYMENT")
MAX_RETRIES = 5

# SDK retries are disabled so the backoff below is the single retry policy.
client = AzureOpenAI(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    max_retries=0,
)


def chat_completion(**kwargs):
    """Call chat.completions.create with 429 backoff; return the raw response."""
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(**kwargs)
            break
        except RateLimitError:
            if attempt == MAX_RETRIES:
                raise
            delay = 2**attempt + random.uniform(0, 1)
            print(f"Rate limited (429). Retrying in {delay:.1f}s "
                  f"({attempt + 1}/{MAX_RETRIES})...")
            time.sleep(delay)

    # The SDK returns a bare string when the server sends a non-JSON body,
    # which typically means a proxy/firewall intercepted the request.
    if isinstance(response, str):
        raise RuntimeError(
            "Unexpected non-JSON response from the Azure OpenAI endpoint: "
            f"{response[:200]!r}. A proxy or firewall may be blocking it."
        )
    return response


def call_llm(system: str, user: str, json_mode: bool = False):
    """Call the chat model; return text, or a parsed dict when json_mode=True."""
    kwargs = {
        "model": MODEL,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    response = chat_completion(**kwargs)
    text = response.choices[0].message.content or ""
    return json.loads(text) if json_mode else text
