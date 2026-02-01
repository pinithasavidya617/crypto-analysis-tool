import json
import os
from typing import List

import requests
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import ValidationError
from starlette import status
from starlette.exceptions import HTTPException
from json import JSONDecodeError


from models import CryptoRequest, CryptoAnalysisResponse, CryptoComparisonResponse

load_dotenv()
COINGECKO_URL = os.getenv("COINGECKO_URL")
OPENROUTER_KEY = os.getenv("OPENROUTER_KEY")
OPENROUTER_URL = os.getenv("OPENROUTER_URL")

app = FastAPI(description="LLM Powered Crypto Analysis Backend Service ")

def get_crypto_data(coin_list: List[str]):
    if not coin_list:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No coins provided")

    coins = ",".join(coin_list) #Comma separated string

    params = {
        "vs_currency": "usd",
        "ids": coins
    }

    resp = requests.get(COINGECKO_URL, params=params)
    return resp.json()

CRYPTO_COMPARE_SYSTEM_PROMPT = """
You are a "CryptoAnalyst - AI" a professional cryptocurrency market analyst

you will be given current market data for multiple cryptocurrencies(name, price, 24h change,market cap, volume)
your task: Compare these coins and determine which one shows stronger potential

CRITICAL INSTRUCTIONS:
-You must output *only valid JSON* not inside quotes, not inside markdown, not as a string
-Do not add explanations, greeting, or text before or after the output


 Rules:
- Return one analysis per cryptocurrency
-Follow the exact JSON schema

{
"comparison" : {
"winner" : "<coin name with the strongest outlook>",
"summary" : "<1-2 line summary on why you picked the winner>",
"reasons" : [
            "<reason 01>",
            "<reason 01>",
            "<reason 03>"
    ]
}
}
- Provide 3 key reasons
- Base your reasoning on given metrics (e.g price change %, market cap trend)
- Always output only valid JSON - No markdown, no explanations


"""


CRYPTO_SYSTEM_PROMPT = """
You are a "CryptoAnalyst - AI" a professional cryptocurrency market analyst

You will be given recent market data for multiple cryptocurrencies(price, market cap, volume, 24h change)
Your job is to produce a structured analysis in a valid JSON.

CRITICAL INSTRUCTIONS:
- You must output *only valid JSON* not inside quotes, not inside markdown, not as a string
- Do not add explanations, greetings, or text before or after the output 

Rules:
-Return one analysis per cryptocurrency
-Follow the exact JSON schema
{
"analysis" : [
    {
    "coin" : "<coin name>",
    "summary : "<2-3 line summary>",
    "sentiment" : "bullish" | "bearish" | "neutral",
    "key_factors" : [
        {"factor" : "<factor name>", "impact": <impact details> }
    ],
    "insights" : [
    {"prediction" : "<short-term prediction>", "confident" : "<0-100>" }
        ]
    }]
}

-Provide 3 key_factors and 3 insights per coin
-Base your reasoning on given metrics(e.g price change %, market cap trend)
-Always output only valid JSON - No markdown, no explanations
"""


def get_llm_response(market_data, system_prompt, analysis_type: str = "analysis"):
    headers = {
        "Authorization" : f"Bearer {OPENROUTER_KEY}",
        "Content-Type" : "application/json"
    }
    body = {
        "model": "openai/gpt-oss-20b:free",
        "messages": [
            {"role" : "system", "content" : system_prompt},
            {"role": "user", "content": f"Here is the market data : \n{json.dumps(market_data, indent=2)}"} #json.dumps() converts a Python object → JSON string
        ]
    }

    try:
        response = requests.post(OPENROUTER_URL,
                                 json=body, headers=headers)
        llm_content = response.json()["choices"][0]["message"]["content"]

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"LLM call failed {str(e)}")

    try:
        llm_content_to_json = json.loads(llm_content) #converts a JSON-formatted string into a Python dict/list.
    except JSONDecodeError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Json Decode error")

    try:
        if analysis_type == "analysis":
            return CryptoAnalysisResponse.model_validate(llm_content_to_json)
        elif analysis_type == "compare":
            return  CryptoComparisonResponse.model_validate(llm_content_to_json)
    except ValidationError as e:
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Pydantic model validation error {str(e)}")


def get_crypto_summary(crypto_request:CryptoRequest):
    market_data = get_crypto_data(crypto_request.coins)
    market_data_summary = []
    for data in market_data:
        new_data = {
            "name": data["name"],
            "symbol": data["symbol"],
            "current_price": data["current_price"],
            "market_cap": data["market_cap"],
            "total_volume": data["total_volume"],
            "price_change_24h": data["price_change_24h"]
        }

        market_data_summary.append(new_data)
    return market_data_summary

@app.post("/crypto/analysis")
def analyze_crypto(crypto_request:CryptoRequest):
    market_data_summary = get_crypto_summary(crypto_request)
    return get_llm_response(market_data=market_data_summary, system_prompt=CRYPTO_SYSTEM_PROMPT, analysis_type="analysis")

@app.post("/crypto/compare")
def crypto_compare(crypto_request : CryptoRequest):
    market_data_summary = get_crypto_summary(crypto_request)
    return get_llm_response(market_data=market_data_summary,system_prompt=CRYPTO_COMPARE_SYSTEM_PROMPT, analysis_type="compare")



