#!/usr/bin/env python

from crewai.tools import BaseTool
from typing import Type
from pydantic import BaseModel, Field
from newsdataapi import NewsDataApiClient
import os
from dotenv import load_dotenv
load_dotenv()

class NewsApiTool(BaseTool):
    name: str = "news_api_tool"
    description: str = "Fetch business news from NewsData.io and return title, description, and publication date."

    def _run(self) -> str:
        # Implementation goes here
        api_env_key=os.getenv("NEWS_API_KEY")
        api_env_key="pub_2faca0e20a2d4bbd816cd800ba34d5f9"
        print("api_env_key: ", api_env_key)
        api = NewsDataApiClient (apikey=api_env_key)
        category = "business"
        country = "us"
        language = "en"
        response = api.news_api(category=category, country= country, language=language)
        out = response.get("results", [])
        news_list = [
            {
                "title": x.get("title"),
                "description": x.get("description"),
                "date": x.get("pubDate")
            }
            for x in out
        ]
        return news_list
