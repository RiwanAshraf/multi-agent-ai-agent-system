import time
from openai import OpenAI, BadRequestError, AuthenticationError, NotFoundError
import config

client = OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL, timeout=30, max_retries=0)

def ask(system_prompt: str, user_prompt: str, temperature: float | None = None, retries: int = 4) -> str:
    """Send a prompt to the LLM and return the text. Retries only on temporary errors."""
    kwargs = dict(
        model=config.LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    if temperature is not None:
        kwargs["temperature"] = temperature

    for attempt in range(retries):
        try:
            response = client.chat.completions.create(**kwargs)
            return response.choices[0].message.content
        except (BadRequestError, AuthenticationError, NotFoundError) as e:
            raise RuntimeError(f"Request rejected: {e.response.text}") from e
        except Exception as e:
            print(f"[Temporary LLM error, attempt {attempt + 1}/{retries}] {e}")
            time.sleep(2 ** (attempt + 1))  # 2s, 4s, 8s... helps with free-tier rate limits
    raise RuntimeError("LLM call failed after all retries")