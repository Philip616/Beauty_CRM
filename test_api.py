import httpx
import json

client = httpx.Client(timeout=10)
try:
    response = client.post(
        "http://127.0.0.1:7860/api/on_calendar_select",
        json={"data": []}
    )
    print(response.status_code, response.text)
except Exception as e:
    print(e)
