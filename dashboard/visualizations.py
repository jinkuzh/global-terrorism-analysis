"""
GTD Analytics - Visualization Module

Provides reusable Plotly charts with consistent styling
for historical analysis and data governance.
"""

import plotly.express as px
import plotly.graph_objects as go

from .styles import COLORS, CHART_COLORS


def apply_chart_theme(fig, height=400):
    """Apply the shared dashboard theme to a Plotly figure."""

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=COLORS["surface"],
        plot_bgcolor=COLORS["surface"],
        font=dict(
            family="Arial",
            size=13,
            color=COLORS["text"],
        ),
        colorway=CHART_COLORS,
        height=height,
        margin=dict(l=30, r=30, t=60, b=30),
        title=dict(
            font=dict(size=18),
            x=0.03,
        ),
        legend=dict(
            orientation="h",
            y=-0.2,
        ),
        hoverlabel=dict(
            bgcolor=COLORS["surface"],
            font_color=COLORS["text"],
        ),
    )

    fig.update_xaxes(
        gridcolor=COLORS["border"],
        zeroline=False,
    )

    fig.update_yaxes(
        gridcolor=COLORS["border"],
        zeroline=False,
    )

    return fig


# ==========================================
# 1. EMPTY RESULT HANDLING
# ==========================================

def empty_chart(title):
    """Display a meaningful message when no records are available."""

    fig = go.Figure()

    fig.add_annotation(
        text="No data available for the selected filters.",
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(
            size=15,
            color=COLORS["secondary"],
        ),
    )

    fig.update_layout(title=title)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)

    return apply_chart_theme(fig)


# ==========================================
# 2. HISTORICAL TREND CHARTS
# ==========================================

def line_chart(data, x, y, title,
               x_label=None, y_label=None, color=None):
    """Create an interactive historical trend chart."""

    if data.empty:
        return empty_chart(title)

    fig = px.line(
        data,
        x=x,
        y=y,
        color=color,
        title=title,
        markers=True,
        labels={
            x: x_label or x,
            y: y_label or y,
        },
        color_discrete_sequence=CHART_COLORS,
    )

    fig.update_traces(
        line=dict(width=2.5),
        marker=dict(size=5),
        connectgaps=False,
    )

    return apply_chart_theme(fig)


def area_chart(data, x, y, title):
    """Create a filled historical trend chart."""

    if data.empty:
        return empty_chart(title)

    fig = px.area(
        data,
        x=x,
        y=y,
        title=title,
        color_discrete_sequence=[COLORS["primary"]],
    )

    fig.update_traces(connectgaps=False)

    return apply_chart_theme(fig)


# ==========================================
# 3. COMPARISON CHARTS
# ==========================================

def bar_chart(data, x, y, title,
              x_label=None, y_label=None,
              horizontal=False, color=None):
    """Create an interactive comparison bar chart."""

    if data.empty:
        return empty_chart(title)

    fig = px.bar(
        data,
        x=x,
        y=y,
        color=color,
        title=title,
        orientation="h" if horizontal else "v",
        labels={
            x: x_label or x,
            y: y_label or y,
        },
        color_discrete_sequence=CHART_COLORS,
    )

    return apply_chart_theme(fig)


def donut_chart(data, names, values, title):
    """Create a proportional distribution chart."""

    if data.empty or data[values].sum() == 0:
        return empty_chart(title)

    fig = px.pie(
        data,
        names=names,
        values=values,
        title=title,
        hole=0.65,
        color_discrete_sequence=CHART_COLORS,
    )

    fig.update_traces(
        textinfo="percent",
        hovertemplate=(
            "%{label}<br>"
            "Records: %{value:,.0f}<br>"
            "Share: %{percent}"
            "<extra></extra>"
        ),
    )

    return apply_chart_theme(fig, height=380)


# ==========================================
# 4. GEOGRAPHICAL VISUALIZATION
# ==========================================

def country_map(data, location, value, title):
    """Create a country-level geographical visualization."""

    if data.empty:
        return empty_chart(title)

    fig = px.choropleth(
        data,
        locations=location,
        locationmode="country names",
        color=value,
        hover_name=location,
        title=title,
        color_continuous_scale="Blues",
    )

    fig.update_geos(
        projection_type="natural earth",
        showframe=False,
        showcoastlines=True,
        coastlinecolor=COLORS["border"],
        showland=True,
        landcolor=COLORS["background"],
        showocean=True,
        oceancolor=COLORS["background"],
        bgcolor=COLORS["surface"],
    )

    return apply_chart_theme(fig, height=500)


# ==========================================
# 5. DATA QUALITY VISUALIZATION
# ==========================================

def completeness_chart(data, title="Data Completeness"):
    """Compare completeness percentages across data fields."""

    if data.empty:
        return empty_chart(title)

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            y=data["field"],
            x=data["completeness"],
            orientation="h",
            marker_color=COLORS["success"],
            text=data["completeness"].map(
                lambda value: f"{value:.1f}%"
            ),
            textposition="auto",
            name="Available",
        )
    )

    fig.add_trace(
        go.Bar(
            y=data["field"],
            x=100 - data["completeness"],
            orientation="h",
            marker_color=COLORS["border"],
            name="Missing / Unknown",
        )
    )

    fig.update_layout(
        title=title,
        barmode="stack",
    )

    fig.update_xaxes(
        range=[0, 100],
        ticksuffix="%",
    )

    fig.update_yaxes(autorange="reversed")

    return apply_chart_theme(fig, height=420)
