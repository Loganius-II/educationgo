
from openai import OpenAI

client = OpenAI(api_key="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")  # Don't hardcode keys in production!

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "user", "content": "Write a one-sentence bedtime story about a unicorn."}
    ]
)

print(response.choices[0].message.content)
