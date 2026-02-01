from typing import List, Literal

from pydantic import BaseModel, Field


class MarketFactor(BaseModel):
    factor : str
    impact : str

class CryptoInsight(BaseModel):
    prediction : str
    confident : int = Field(..., ge=0, le=100)

class CryptoAnalysis(BaseModel):
    coin : str
    summary : str
    sentiment : Literal["bullish", "neutral", "bearish"]
    key_factors : List[MarketFactor]
    insights : List[CryptoInsight]

class CryptoAnalysisResponse(BaseModel):
    analysis : List[CryptoAnalysis]

class CryptoRequest(BaseModel):
    coins : List[str]
from typing import List, Literal

from pydantic import BaseModel, Field


class MarketFactor(BaseModel):
    factor : str
    impact : str

class CryptoInsight(BaseModel):
    prediction : str
    confident : int = Field(..., ge=0, le=100)

class CryptoAnalysis(BaseModel):
    coin : str
    summary : str
    sentiment : Literal["bullish", "neutral", "bearish"]
    key_factors : List[MarketFactor]
    insights : List[CryptoInsight]

class CryptoAnalysisResponse(BaseModel):
    analysis : List[CryptoAnalysis]

class CryptoRequest(BaseModel):
    coins : List[str]

class CryptoComparison(BaseModel):
    winner : str
    summary : str
    reasons : List[str]

class CryptoComparisonResponse(BaseModel):
    comparison : CryptoComparison