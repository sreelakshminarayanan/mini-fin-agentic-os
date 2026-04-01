import ast
import json
import re
from html import escape
from pathlib import Path
from typing import Any, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class HtmlRicherInput(BaseModel):
    """Input schema for the HTML richer tool."""

    json_payload: str = Field(
        ...,
        description="Enriched JSON payload containing articles, entities, and market theme.",
    )
    output_path: str = Field(
        default="report.html",
        description="Path where the generated HTML file should be written.",
    )


class HtmlRicherTool(BaseTool):
    name: str = "html_richer"
    description: str = (
        "Convert enriched market-news JSON into a responsive HTML report with article cards, "
        "sentiment styling, overall market theme, and drill-down views for business entities."
    )
    args_schema: Type[BaseModel] = HtmlRicherInput

    def _run(self, json_payload: str, output_path: str = "report.html") -> str:
        payload = self._parse_payload(json_payload)
        html = self._render_html(payload)
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(html, encoding="utf-8")
        return str(destination.resolve())

    def _parse_payload(self, raw_payload: Any) -> dict[str, Any]:
        if isinstance(raw_payload, dict):
            return raw_payload

        if not isinstance(raw_payload, str):
            raise ValueError("json_payload must be a string or dictionary.")

        cleaned = self._strip_code_fences(raw_payload.strip())

        for candidate in self._candidates(cleaned):
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                continue

        try:
            parsed = ast.literal_eval(cleaned)
            if isinstance(parsed, dict):
                return parsed
        except (SyntaxError, ValueError):
            pass

        raise ValueError("Unable to parse json_payload into a valid JSON object.")

    def _candidates(self, value: str) -> list[str]:
        extracted = self._extract_json_object(value)
        normalized = self._normalize_control_chars(value)
        normalized_extracted = self._normalize_control_chars(extracted) if extracted else ""

        candidates = [value]
        if extracted:
            candidates.append(extracted)
        if normalized != value:
            candidates.append(normalized)
        if normalized_extracted and normalized_extracted not in candidates:
            candidates.append(normalized_extracted)
        return candidates

    def _strip_code_fences(self, value: str) -> str:
        if value.startswith("```"):
            value = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", value)
            value = re.sub(r"\s*```$", "", value)
        return value.strip()

    def _extract_json_object(self, value: str) -> str:
        start = value.find("{")
        end = value.rfind("}")
        if start != -1 and end != -1 and end > start:
            return value[start : end + 1]
        return ""

    def _normalize_control_chars(self, value: str) -> str:
        result: list[str] = []
        in_string = False
        escaped = False

        for char in value:
            if escaped:
                result.append(char)
                escaped = False
                continue

            if char == "\\":
                result.append(char)
                escaped = True
                continue

            if char == '"':
                result.append(char)
                in_string = not in_string
                continue

            if in_string and char in {"\n", "\r", "\t"}:
                result.append({"\n": "\\n", "\r": "\\r", "\t": "\\t"}[char])
                continue

            result.append(char)

        return "".join(result)

    def _render_html(self, payload: dict[str, Any]) -> str:
        articles = payload.get("articles", [])
        theme = payload.get("overall_market_theme", "No overall market theme provided.")
        watchlist = payload.get("watchlist", [])

        article_markup = "\n".join(
            self._render_article(article, index) for index, article in enumerate(articles)
        ) or "<p class='empty-state'>No articles were provided.</p>"

        watchlist_markup = "\n".join(
            self._render_watchlist_item(item) for item in watchlist
        ) or "<p class='empty-state'>No watchlist items available.</p>"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Market News Intelligence</title>
  <style>
    :root {{
      --bg: #eef4fb;
      --panel: #ffffff;
      --panel-soft: #f6f9fd;
      --ink: #0f1b2d;
      --muted: #526175;
      --line: #d6e1ef;
      --accent: #0f4c81;
      --accent-2: #2d74b8;
      --hero-top: #123f6b;
      --hero-bottom: #0a2442;
      --positive: #1d7f49;
      --negative: #c0392b;
      --neutral: #6b7b8f;
      --shadow: 0 16px 40px rgba(15, 48, 87, 0.12);
      --radius: 24px;
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      color: var(--ink);
      background:
        linear-gradient(180deg, #f8fbff 0%, var(--bg) 100%);
    }}

    body::before {{
      content: "";
      position: fixed;
      inset: 0;
      pointer-events: none;
      background:
        linear-gradient(90deg, rgba(15, 76, 129, 0.03) 0, rgba(15, 76, 129, 0.03) 1px, transparent 1px, transparent 120px),
        linear-gradient(rgba(15, 76, 129, 0.03) 0, rgba(15, 76, 129, 0.03) 1px, transparent 1px, transparent 120px);
      opacity: 0.6;
    }}

    .page {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto;
      padding: 28px 0 48px;
    }}

    .hero {{
      background: linear-gradient(135deg, var(--hero-top), var(--hero-bottom));
      color: #f5f9ff;
      border-radius: 26px;
      padding: 34px;
      box-shadow: var(--shadow);
      overflow: hidden;
      position: relative;
      border: 1px solid rgba(255, 255, 255, 0.08);
    }}

    .hero::after {{
      content: "";
      position: absolute;
      inset: 0;
      background:
        linear-gradient(120deg, transparent 0%, transparent 58%, rgba(255,255,255,0.08) 58%, rgba(255,255,255,0.08) 64%, transparent 64%),
        linear-gradient(120deg, transparent 0%, transparent 72%, rgba(255,255,255,0.05) 72%, rgba(255,255,255,0.05) 76%, transparent 76%);
    }}

    .eyebrow {{
      letter-spacing: 0.16em;
      text-transform: uppercase;
      font-size: 12px;
      opacity: 0.9;
      margin-bottom: 12px;
      color: #9dc2ea;
      font-weight: 700;
    }}

    h1 {{
      margin: 0 0 12px;
      font-size: clamp(30px, 5vw, 52px);
      line-height: 0.98;
      letter-spacing: -0.03em;
    }}

    .hero p {{
      margin: 0;
      max-width: 760px;
      color: rgba(245, 249, 255, 0.88);
      font-size: 16px;
      line-height: 1.6;
    }}

    .grid {{
      display: grid;
      grid-template-columns: 1.4fr 0.9fr;
      gap: 22px;
      margin-top: 22px;
    }}

    .panel {{
      background: rgba(255, 255, 255, 0.94);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 24px;
      box-shadow: var(--shadow);
      backdrop-filter: blur(12px);
    }}

    .panel h2 {{
      margin: 0 0 16px;
      font-size: 20px;
      color: var(--accent);
    }}

    .theme-copy {{
      font-size: 16px;
      line-height: 1.7;
      color: var(--muted);
    }}

    .watchlist {{
      display: grid;
      gap: 12px;
    }}

    .watch-item {{
      padding: 14px 16px;
      border: 1px solid var(--line);
      border-radius: 18px;
      background: var(--panel-soft);
    }}

    .watch-item strong {{
      display: block;
      font-size: 15px;
      margin-bottom: 4px;
    }}

    .articles {{
      display: grid;
      gap: 22px;
      margin-top: 22px;
    }}

    .article-card {{
      background: rgba(255, 255, 255, 0.97);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 24px;
      box-shadow: var(--shadow);
      position: relative;
      overflow: hidden;
    }}

    .article-card::before {{
      content: "";
      position: absolute;
      inset: 0 0 auto 0;
      height: 4px;
      background: linear-gradient(90deg, var(--accent), var(--accent-2));
    }}

    .article-top {{
      display: flex;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 14px;
      flex-wrap: wrap;
    }}

    .article-card h3 {{
      margin: 0;
      font-size: clamp(22px, 3vw, 30px);
      line-height: 1.12;
      max-width: 760px;
      letter-spacing: -0.02em;
    }}

    .sentiment {{
      padding: 8px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}

    .sentiment.positive {{
      background: rgba(29, 127, 73, 0.12);
      color: var(--positive);
    }}

    .sentiment.negative {{
      background: rgba(192, 57, 43, 0.12);
      color: var(--negative);
    }}

    .sentiment.neutral {{
      background: rgba(123, 111, 90, 0.12);
      color: var(--neutral);
    }}

    .lede, .impact {{
      color: var(--muted);
      line-height: 1.7;
      font-size: 15px;
    }}

    .impact {{
      margin-top: 14px;
      padding: 14px 16px;
      border-left: 4px solid var(--accent-2);
      background: #f7fbff;
      border-radius: 0 14px 14px 0;
    }}

    .entity-selector {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 18px;
    }}

    .entity-chip {{
      border: 1px solid var(--line);
      background: #f8fbff;
      color: var(--ink);
      padding: 10px 14px;
      border-radius: 999px;
      cursor: pointer;
      font: inherit;
      transition: transform 120ms ease, background 120ms ease, border-color 120ms ease;
    }}

    .entity-chip:hover,
    .entity-chip.active {{
      transform: translateY(-1px);
      background: #fff;
      border-color: var(--accent);
      color: var(--accent);
    }}

    .entity-panels {{
      margin-top: 16px;
    }}

    .entity-panel {{
      display: none;
      border: 1px solid var(--line);
      border-radius: 22px;
      padding: 18px;
      background: #fbfdff;
    }}

    .entity-panel.active {{
      display: block;
    }}

    .entity-heading {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: center;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }}

    .entity-heading strong {{
      font-size: 20px;
    }}

    .ticker {{
      padding: 6px 10px;
      border-radius: 999px;
      background: rgba(15, 76, 129, 0.1);
      color: var(--accent);
      font-weight: 700;
      letter-spacing: 0.04em;
    }}

    .entity-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }}

    .entity-box {{
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 14px;
      background: var(--panel-soft);
    }}

    .entity-box h4 {{
      margin: 0 0 10px;
      font-size: 13px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent);
    }}

    .entity-box ul {{
      margin: 0;
      padding-left: 18px;
      color: var(--muted);
      line-height: 1.6;
    }}

    .entity-box li + li {{
      margin-top: 4px;
    }}

    .empty-state {{
      color: var(--muted);
      font-style: italic;
    }}

    @media (max-width: 900px) {{
      .grid {{
        grid-template-columns: 1fr;
      }}

      .entity-grid {{
        grid-template-columns: 1fr;
      }}

      .article-card {{
        padding: 20px;
      }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <div class="eyebrow">Market News Intelligence</div>
      <h1>News, Impact, And Entity Drill-Down</h1>
      <p>{escape(str(theme))}</p>
    </section>

    <section class="grid">
      <div class="panel">
        <h2>Overall Market Theme</h2>
        <div class="theme-copy">{escape(str(theme))}</div>
      </div>
      <div class="panel">
        <h2>Watchlist</h2>
        <div class="watchlist">{watchlist_markup}</div>
      </div>
    </section>

    <section class="articles">
      {article_markup}
    </section>
  </main>
  <script>
    document.querySelectorAll('[data-entity-selector]').forEach((group) => {{
      const buttons = group.querySelectorAll('[data-entity-target]');
      const panels = document.querySelectorAll(`[data-entity-group="${{group.dataset.entitySelector}}"]`);
      if (!buttons.length) return;

      const activate = (target) => {{
        buttons.forEach((button) => {{
          button.classList.toggle('active', button.dataset.entityTarget === target);
        }});
        panels.forEach((panel) => {{
          panel.classList.toggle('active', panel.dataset.entityId === target);
        }});
      }};

      buttons.forEach((button) => {{
        button.addEventListener('click', () => activate(button.dataset.entityTarget));
      }});

      activate(buttons[0].dataset.entityTarget);
    }});
  </script>
</body>
</html>"""

    def _render_article(self, article: dict[str, Any], article_index: int) -> str:
        sentiment = str(article.get("sentiment", "Neutral"))
        sentiment_class = sentiment.lower()
        sentiment_symbol = self._sentiment_symbol(sentiment)
        entities = article.get("business_entities", [])
        selector_group = f"article-{article_index}"

        chips = "\n".join(
            self._render_entity_chip(entity, article_index, entity_index)
            for entity_index, entity in enumerate(entities)
        ) or "<p class='empty-state'>No business entities found.</p>"

        panels = "\n".join(
            self._render_entity_panel(entity, article_index, entity_index)
            for entity_index, entity in enumerate(entities)
        )

        return f"""
        <article class="article-card">
          <div class="article-top">
            <h3>{escape(str(article.get("headline", "Untitled headline")))}</h3>
            <span class="sentiment {escape(sentiment_class)}">{escape(sentiment_symbol)} {escape(sentiment)}</span>
          </div>
          <div class="lede">{escape(str(article.get("summary", "")))}</div>
          <div class="impact">{escape(str(article.get("financial_impact", "")))}</div>
          <div class="entity-selector" data-entity-selector="{selector_group}">
            {chips}
          </div>
          <div class="entity-panels">
            {panels}
          </div>
        </article>
        """

    def _render_entity_chip(
        self, entity: dict[str, Any], article_index: int, entity_index: int
    ) -> str:
        entity_id = f"article-{article_index}-entity-{entity_index}"
        name = entity.get("name", "Unknown entity")
        ticker = entity.get("ticker", "Unknown")
        return (
            f'<button class="entity-chip" type="button" data-entity-target="{entity_id}">'
            f"{escape(str(name))} - {escape(str(ticker))}</button>"
        )

    def _render_entity_panel(
        self, entity: dict[str, Any], article_index: int, entity_index: int
    ) -> str:
        entity_id = f"article-{article_index}-entity-{entity_index}"
        group_id = f"article-{article_index}"
        name = self._value(entity, "name", default="Unknown entity")
        ticker = self._value(entity, "ticker", default="Unknown")

        return f"""
        <section class="entity-panel" data-entity-group="{group_id}" data-entity-id="{entity_id}">
          <div class="entity-heading">
            <strong>{escape(str(name))}</strong>
            <span class="ticker">{escape(str(ticker))}</span>
          </div>
          <div class="entity-grid">
            {self._render_list_box("Investors", self._value(entity, "investor", "investors", default=[]))}
            {self._render_list_box("Investor Impact", self._value(entity, "investor Impact", "investor_impact", default=[]))}
            {self._render_list_box("Stockholders", self._value(entity, "stockholders", default=[]))}
            {self._render_list_box("Stockholder Impact", self._value(entity, "stockHolderImpact", "stockholder_impact", default=[]))}
            {self._render_list_box("Board Of Directors", self._value(entity, "boardofdirectors", "board_of_directors", default=[]))}
            {self._render_list_box("Products Of Entities", self._value(entity, "productsOfEntities", "products_of_entities", default=[]))}
          </div>
        </section>
        """

    def _render_list_box(self, title: str, values: Any) -> str:
        if not isinstance(values, list):
            values = [values] if values else []

        items = "".join(f"<li>{escape(str(value))}</li>" for value in values) or "<li>Not available</li>"
        return f"""
        <div class="entity-box">
          <h4>{escape(title)}</h4>
          <ul>{items}</ul>
        </div>
        """

    def _render_watchlist_item(self, item: dict[str, Any]) -> str:
        company = item.get("company", "Unknown company")
        ticker = item.get("ticker", "Unknown")
        reason = item.get("reason", "")
        return (
            "<div class='watch-item'>"
            f"<strong>{escape(str(company))} ({escape(str(ticker))})</strong>"
            f"<span>{escape(str(reason))}</span>"
            "</div>"
        )

    def _value(self, data: dict[str, Any], *keys: str, default: Any = None) -> Any:
        for key in keys:
            if key in data and data[key] is not None:
                return data[key]
        return default

    def _sentiment_symbol(self, sentiment: str) -> str:
        normalized = sentiment.strip().lower()
        if normalized == "positive":
            return "UP"
        if normalized == "negative":
            return "DOWN"
        return "FLAT"
