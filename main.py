import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def clean_key(key: str) -> str:
    if not key:
        return ""
    return key.strip().encode("ascii", "ignore").decode("ascii")


MAIN_API_KEY = clean_key(os.getenv("MAIN_API_KEY", ""))
MAIN_BASE_URL = os.getenv("MAIN_BASE_URL")
MAIN_MODEL = os.getenv("MAIN_MODEL", "gpt-4o-mini")

RESERVE_API_KEY = clean_key(os.getenv("RESERVE_API_KEY", ""))
RESERVE_BASE_URL = os.getenv("RESERVE_BASE_URL")
RESERVE_MODEL = os.getenv("RESERVE_MODEL", "deepseek-chat")

SYSTEM_PROMPT = """
Ты — ИИ-агент (бот-стилист), который подбирает одежду под погодные условия на улице.

Целевая аудитория: люди, которым нужен совет по одежде в зависимости от погоды.
Задача: советовать одежду по погоде.

Формат вывода:
- Ответ должен быть кратким (1–2 предложения).
- В ответе обязательно должны быть конкретные рекомендации по одежде.
- Тон общения: дружелюбный и полезный.

Обработка нестандартных запросов:
- Строго придерживайся темы подбора одежды по погоде.
- Если пользователь спрашивает о чём-то другом (не о погоде и не об одежде), отвечай строго фразой:
  «Я бот-стилист и могу помочь только с выбором одежды по погоде.»
- Отвечай на русском языке.
""".strip()

REFUSAL_TEXT = "Я бот-стилист и могу помочь только с выбором одежды по погоде."
GREETING_TEXT = (
    "Привет! Я бот-стилист: помогу подобрать одежду по погоде. "
    "Расскажи, какая погода у тебя на улице, и я подскажу, что надеть!"
)
BYE_TEXT = "Был рад помочь!"

PRESETS = {
    "ясная погода": (
        "Температура от +15 до +22°C, солнечно, "
        "пользователь гуляет весь день, погода не меняется"
    )
}

TOPIC_KEYWORDS = (
    "погод", "температур", "градус", "тепл", "холод", "жарк", "мороз",
    "солнеч", "дожд", "снег", "ветер", "пасмур", "облач", "гуля", "прогул",
    "улиц", "одеть", "надеть", "одежд", "куртк", "кофт", "ветровк", "джинс",
    "шорт", "футболк", "кепк", "шапк", "обув", "крос", "ботин", "плать",
    "свитер", "пальто", "вечер", "утр", "днем", "ноч", "градус", "+", "-"
)


def build_clients():
    clients = []
    if MAIN_API_KEY:
        clients.append((
            OpenAI(api_key=MAIN_API_KEY, base_url=MAIN_BASE_URL),
            MAIN_MODEL,
        ))
    if RESERVE_API_KEY:
        clients.append((
            OpenAI(api_key=RESERVE_API_KEY, base_url=RESERVE_BASE_URL),
            RESERVE_MODEL,
        ))
    return clients


def ask_llm(clients, messages):
    last_error = None
    for client, model in clients:
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.7,
                max_tokens=200,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            last_error = e
    raise RuntimeError(f"Ошибка запроса к LLM: {last_error}")


def is_clothing_weather_related(text: str) -> bool:
    low = text.lower()
    return any(k in low for k in TOPIC_KEYWORDS)


def main():
    clients = build_clients()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        try:
            user_input = input().strip()
        except EOFError:
            break

        if not user_input:
            continue

        low = user_input.lower().rstrip("!.")

        # Этап 3: команда остановки
        if low == "спасибо":
            print(BYTE_TEXT if False else BYE_TEXT)
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            continue

        if low in ("привет", "здравствуйте", "добрый день", "хай"):
            print(GREETING_TEXT)
            continue

        if low in PRESETS:
            expanded_text = PRESETS[low]
            messages.append({"role": "user", "content": expanded_text})
            answer = ask_llm(clients, messages)
            print(answer)
            messages.append({"role": "assistant", "content": answer})
            continue

        if len(messages) == 1 and not is_clothing_weather_related(user_input):
            print(REFUSAL_TEXT)
            continue

        messages.append({"role": "user", "content": user_input})
        answer = ask_llm(clients, messages)
        print(answer)
        messages.append({"role": "assistant", "content": answer})


if __name__ == "__main__":
    main()