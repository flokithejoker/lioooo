import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel


class OrderLine(BaseModel):
    description: str
    price: float


class Match(BaseModel):
    id: int
    total_price: float
    total_lines: int
    order_lines: list[OrderLine]


class Output(BaseModel):
    matches: list[Match]


load_dotenv()
base = Path("Challenge 2")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

response = client.responses.parse(
    model="gpt-4.1-mini",
    instructions="Match order headers to order lines. Use each order line once. Return only valid matches.",
    input=f"order_headers.csv\n{(base / 'order_headers.csv').read_text()}\n\norder_lines.csv\n{(base / 'order_lines.csv').read_text()}",
    text_format=Output,
)

print(response.output_parsed.model_dump_json(indent=2))
