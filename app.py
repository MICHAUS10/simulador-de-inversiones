"""
NYSE Stock Analyzer & Portfolio Simulator
Streamlit UI + Claude claude-opus-4-6 agent with real-time market data tools.
"""

from __future__ import annotations

import json
import os
from typing import Any, Generator

import anthropic
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

from agent.prompts import SYSTEM_PROMPT
from agent.schemas import TOOL_SCHEMAS
from agent.tools import execute_tool

load_dotenv()

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="NYSE Stock Analyzer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stChatMessage { border-radius: 8px; }
    .stPlotlyChart { border-radius: 8px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------

if "api_messages" not in st.session_state:
    st.session_state.api_messages = []      # Full history for Claude API
if "display_messages" not in st.session_state:
    st.session_state.display_messages = []  # Simplified history for UI


# ---------------------------------------------------------------------------
# Anthropic client
# ---------------------------------------------------------------------------

@st.cache_resource
def get_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        st.error(
            "⚠️ **ANTHROPIC_API_KEY** not found. "
            "Create a `.env` file with `ANTHROPIC_API_KEY=your_key_here` and restart."
        )
        st.stop()
    return anthropic.Anthropic(api_key=api_key)


client = get_client()


# ---------------------------------------------------------------------------
# Chart rendering
# ---------------------------------------------------------------------------

_COLORS = ["#2196F3", "#FF9800", "#4CAF50", "#F44336", "#9C27B0", "#795548"]


def render_chart(chart_data: dict[str, Any]) -> go.Figure | None:
    """Build a Plotly figure from structured chart_data returned by tools."""
    kind = chart_data.get("type")

    if kind == "portfolio_performance":
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=chart_data["dates"],
            y=chart_data["portfolio"],
            name=chart_data.get("portfolio_label", "Portfolio"),
            line=dict(color=_COLORS[0], width=2.5),
            fill="tozeroy",
            fillcolor="rgba(33,150,243,0.08)",
        ))
        if "benchmark" in chart_data:
            fig.add_trace(go.Scatter(
                x=chart_data["dates"],
                y=chart_data["benchmark"],
                name=chart_data.get("benchmark_label", "S&P 500"),
                line=dict(color=_COLORS[1], width=2, dash="dash"),
            ))
        fig.update_layout(
            title="📊 Portfolio vs S&P 500",
            xaxis_title="Date",
            yaxis_title="Value (USD)",
            hovermode="x unified",
            height=420,
            legend=dict(orientation="h", y=1.02, x=1, xanchor="right"),
            margin=dict(l=0, r=0, t=40, b=0),
        )
        return fig

    if kind == "stock_comparison":
        fig = go.Figure()
        for i, (ticker, prices) in enumerate(chart_data.get("tickers", {}).items()):
            fig.add_trace(go.Scatter(
                x=chart_data["dates"],
                y=prices,
                name=ticker,
                line=dict(color=_COLORS[i % len(_COLORS)], width=2),
            ))
        fig.update_layout(
            title="📈 Normalized Price Performance (Base = 100)",
            xaxis_title="Date",
            yaxis_title="Relative Performance",
            hovermode="x unified",
            height=400,
            legend=dict(orientation="h", y=1.02, x=1, xanchor="right"),
            margin=dict(l=0, r=0, t=40, b=0),
        )
        return fig

    if kind == "technical":
        fig = go.Figure()
        dates = chart_data["dates"]
        fig.add_trace(go.Scatter(
            x=dates, y=chart_data["prices"],
            name=chart_data.get("ticker", "Price"),
            line=dict(color=_COLORS[0], width=2),
        ))
        if chart_data.get("sma_20"):
            fig.add_trace(go.Scatter(
                x=dates, y=chart_data["sma_20"],
                name="SMA 20", line=dict(color=_COLORS[1], width=1.5),
            ))
        if chart_data.get("sma_50"):
            fig.add_trace(go.Scatter(
                x=dates, y=chart_data["sma_50"],
                name="SMA 50", line=dict(color=_COLORS[2], width=1.5),
            ))
        if chart_data.get("bb_upper") and chart_data.get("bb_lower"):
            fig.add_trace(go.Scatter(
                x=dates, y=chart_data["bb_upper"],
                name="BB Upper", line=dict(color="#9E9E9E", width=1, dash="dot"),
                showlegend=True,
            ))
            fig.add_trace(go.Scatter(
                x=dates, y=chart_data["bb_lower"],
                name="BB Lower", line=dict(color="#9E9E9E", width=1, dash="dot"),
                fill="tonexty", fillcolor="rgba(158,158,158,0.1)",
            ))
        fig.update_layout(
            title=f"📉 {chart_data.get('ticker', '')} — Price & Technical Indicators",
            xaxis_title="Date",
            yaxis_title="Price (USD)",
            hovermode="x unified",
            height=460,
            legend=dict(orientation="h", y=1.02, x=1, xanchor="right"),
            margin=dict(l=0, r=0, t=40, b=0),
        )
        return fig

    return None


# ---------------------------------------------------------------------------
# Agent streaming loop
# ---------------------------------------------------------------------------

def stream_agent(
    user_message: str,
) -> Generator[dict[str, Any], None, None]:
    """
    Generator that runs the Claude agent loop with tool use.
    Yields dicts: {type: "text"|"tool_start"|"tool_end"|"chart", ...}
    Updates st.session_state.api_messages when the loop completes.
    """
    messages: list[dict] = list(st.session_state.api_messages) + [
        {"role": "user", "content": user_message}
    ]

    while True:
        # --- Stream one Claude response ---
        with client.messages.stream(
            model="claude-opus-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            thinking={"type": "adaptive"},
            tools=TOOL_SCHEMAS,
            messages=messages,
        ) as stream:
            for event in stream:
                if (
                    event.type == "content_block_delta"
                    and event.delta.type == "text_delta"
                ):
                    yield {"type": "text", "content": event.delta.text}
            final = stream.get_final_message()

        messages.append({"role": "assistant", "content": final.content})

        # --- Done? ---
        if final.stop_reason != "tool_use":
            st.session_state.api_messages = messages
            return

        # --- Execute tool calls ---
        tool_results = []
        for block in final.content:
            if block.type != "tool_use":
                continue

            yield {"type": "tool_start", "name": block.name, "input": block.input}
            result = execute_tool(block.name, block.input)
            yield {"type": "tool_end", "name": block.name}

            # Surface chart data if the tool produced it
            if isinstance(result, dict) and "chart_data" in result:
                yield {"type": "chart", "data": result["chart_data"]}

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(result, default=str),
            })

        messages.append({"role": "user", "content": tool_results})


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("📈 NYSE Analyzer")
    st.caption("Powered by Claude claude-opus-4-6 + yfinance")

    # --- Quick actions ---
    st.subheader("Quick Actions")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🌐 Market", use_container_width=True):
            st.session_state["pending_message"] = (
                "Give me the current US market overview with all major indices and sector performance."
            )
    with col2:
        if st.button("🗑️ Clear", use_container_width=True):
            st.session_state.api_messages = []
            st.session_state.display_messages = []
            st.rerun()

    st.divider()

    # --- Portfolio builder ---
    st.subheader("📂 Portfolio Builder")
    st.caption("Build an allocation, then click Simulate.")

    portfolio_data = st.data_editor(
        pd.DataFrame(
            st.session_state.get(
                "portfolio_df",
                [
                    {"Ticker": "AAPL", "Weight (%)": 25},
                    {"Ticker": "MSFT", "Weight (%)": 25},
                    {"Ticker": "JPM", "Weight (%)": 25},
                    {"Ticker": "JNJ", "Weight (%)": 25},
                ],
            )
        ),
        num_rows="dynamic",
        column_config={
            "Ticker": st.column_config.TextColumn(
                "Ticker", help="NYSE ticker symbol", max_chars=10, required=True
            ),
            "Weight (%)": st.column_config.NumberColumn(
                "Weight %", help="Allocation weight (sum must be 100%)",
                min_value=0, max_value=100, step=1, required=True,
            ),
        },
        hide_index=True,
        key="portfolio_editor",
    )
    st.session_state["portfolio_df"] = portfolio_data.to_dict("records")

    total_weight = int(portfolio_data["Weight (%)"].sum())
    if abs(total_weight - 100) > 1:
        st.warning(f"Weights sum to **{total_weight}%** — must be 100%")
    else:
        st.success(f"✅ Weights sum to **{total_weight}%**")

    start_date = st.date_input(
        "Backtest Start Date",
        value=pd.Timestamp("2020-01-01"),
        min_value=pd.Timestamp("2010-01-01"),
    )
    initial_inv = st.number_input(
        "Initial Investment (USD)", value=10_000, min_value=100, step=1_000
    )

    if st.button("🚀 Simulate Portfolio", use_container_width=True, type="primary"):
        if abs(total_weight - 100) <= 1:
            allocations = {
                row["Ticker"].upper(): row["Weight (%)"] / 100
                for _, row in portfolio_data.iterrows()
                if row["Ticker"]
            }
            alloc_str = ", ".join(f"{t} {w*100:.0f}%" for t, w in allocations.items())
            st.session_state["pending_message"] = (
                f"Simulate and analyze this portfolio: {alloc_str}. "
                f"Start date: {start_date}, initial investment: ${initial_inv:,}."
            )
        else:
            st.error("Fix portfolio weights before simulating.")

    st.divider()

    # --- Example prompts ---
    st.subheader("💡 Example Prompts")
    examples = [
        "Analyze NVDA stock with technical indicators",
        "Compare AAPL, MSFT, and GOOGL over 2 years",
        "What sectors are leading the market this week?",
        "Technical analysis of JPMorgan (JPM)",
        "How has Amazon performed in the last 5 years?",
        "Find me healthcare stocks to research",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True, key=f"ex_{ex[:20]}"):
            st.session_state["pending_message"] = ex


# ---------------------------------------------------------------------------
# Main chat area
# ---------------------------------------------------------------------------

st.title("NYSE Stock Analyzer & Portfolio Simulator")
st.caption(
    "Ask anything about NYSE stocks — quotes, technical analysis, portfolio simulation, "
    "sector trends, and more. Powered by Claude claude-opus-4-6."
)

# Render existing conversation
for msg in st.session_state.display_messages:
    with st.chat_message(msg["role"]):
        if msg["content"]:
            st.markdown(msg["content"])
        for chart_data in msg.get("charts", []):
            fig = render_chart(chart_data)
            if fig:
                st.plotly_chart(fig, use_container_width=True)

# Handle new messages (from chat input OR sidebar buttons)
user_input = st.chat_input("Ask about NYSE stocks, portfolio simulation, or market trends…")
prompt = st.session_state.pop("pending_message", None) or user_input

if prompt:
    # Show user message
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.display_messages.append({"role": "user", "content": prompt})

    # Stream assistant response
    with st.chat_message("assistant"):
        text_placeholder = st.empty()
        tool_status = st.empty()
        charts_area = st.container()

        full_text = ""
        collected_charts: list[dict] = []

        try:
            for event in stream_agent(prompt):
                if event["type"] == "text":
                    full_text += event["content"]
                    text_placeholder.markdown(full_text + "▌")

                elif event["type"] == "tool_start":
                    friendly = event["name"].replace("_", " ").title()
                    tool_status.status(f"🔧 {friendly}…", state="running")

                elif event["type"] == "tool_end":
                    tool_status.empty()

                elif event["type"] == "chart":
                    collected_charts.append(event["data"])

        except anthropic.AuthenticationError:
            full_text = "❌ Authentication failed — check your `ANTHROPIC_API_KEY`."
        except anthropic.RateLimitError:
            full_text = "⏳ Rate limit reached. Please wait a moment and try again."
        except anthropic.APIStatusError as exc:
            full_text = f"❌ API error ({exc.status_code}): {exc.message}"
        except Exception as exc:
            full_text = f"❌ Unexpected error: {exc}"

        text_placeholder.markdown(full_text)

        for chart_data in collected_charts:
            with charts_area:
                fig = render_chart(chart_data)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)

    st.session_state.display_messages.append({
        "role": "assistant",
        "content": full_text,
        "charts": collected_charts,
    })
