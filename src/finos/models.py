from typing import List, Literal

from pydantic import BaseModel, ConfigDict, Field


class InitialBusinessEntity(BaseModel):
    name: str = Field(description="Business or organization name mentioned in the article.")
    ticker: str = Field(
        description="Public stock ticker symbol when known, otherwise 'Unknown'."
    )


class BusinessEntity(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(description="Business or organization name mentioned in the article.")
    ticker: str = Field(
        description="Public stock ticker symbol when known, otherwise 'Unknown'."
    )
    investors: List[str] = Field(
        default_factory=list,
        alias="investor",
        description="Known investors or institutional holders from Yahoo Finance.",
    )
    investor_impact: List[str] = Field(
        default_factory=list,
        alias="investor Impact",
        description="High-level implications of the investor base.",
    )
    stockholders: List[str] = Field(
        default_factory=list,
        alias="stockholders",
        description="Major stockholders or direct holders from Yahoo Finance.",
    )
    stockholder_impact: List[str] = Field(
        default_factory=list,
        alias="stockHolderImpact",
        description="High-level implications of the shareholder base.",
    )
    board_of_directors: List[str] = Field(
        default_factory=list,
        alias="boardofdirectors",
        description="Board members or senior company officers from Yahoo Finance.",
    )
    products_of_entities: List[str] = Field(
        default_factory=list,
        alias="productsOfEntities",
        description="Products, business lines, sector, or industry descriptors.",
    )


class InitialNewsArticleAnalysis(BaseModel):
    headline: str = Field(description="Article headline.")
    summary: str = Field(description="Brief summary of the article.")
    financial_impact: str = Field(
        description="High-level investment or business impact of the news."
    )
    sentiment: Literal["Positive", "Negative", "Neutral"] = Field(
        description="Overall sentiment for the affected business entities."
    )
    business_entities: List[InitialBusinessEntity] = Field(
        description="Companies or business entities mentioned in the article."
    )


class WatchlistItem(BaseModel):
    company: str = Field(description="Company name to watch.")
    ticker: str = Field(
        description="Public stock ticker symbol when known, otherwise 'Unknown'."
    )
    reason: str = Field(description="Why the company is important to watch.")


class NewsResearchOutput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    articles: List["NewsArticleAnalysis"] = Field(
        description="List of analyzed business news articles."
    )
    overall_market_theme: str = Field(
        description="Common market or business theme across the articles."
    )
    watchlist: List[WatchlistItem] = Field(
        description="Short watchlist of the most affected companies."
    )


class NewsArticleAnalysis(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    headline: str = Field(description="Article headline.")
    summary: str = Field(description="Brief summary of the article.")
    financial_impact: str = Field(
        description="High-level investment or business impact of the news."
    )
    sentiment: Literal["Positive", "Negative", "Neutral"] = Field(
        description="Overall sentiment for the affected business entities."
    )
    business_entities: List[BusinessEntity] = Field(
        description="Companies or business entities mentioned in the article."
    )


class InitialNewsResearchOutput(BaseModel):
    articles: List[InitialNewsArticleAnalysis] = Field(
        description="List of analyzed business news articles."
    )
    overall_market_theme: str = Field(
        description="Common market or business theme across the articles."
    )
    watchlist: List[WatchlistItem] = Field(
        description="Short watchlist of the most affected companies."
    )
