from pathlib import Path
import duckdb
import streamlit as st

st.set_page_config(page_title="Website Sessions Dashboard", page_icon="📊", layout="wide")

DATA_FILE = Path(__file__).resolve().parent / "silver_sessions.parquet"


def query(sql, params=None):
    """Execute raw DuckDB SQL and return ordinary Python dictionaries."""
    with duckdb.connect() as con:
        result = con.execute(sql, params or [])
        columns = [column[0] for column in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]


def chart(rows, mark, encoding, height=240):
    """Render SQL results directly as a Vega-Lite chart (no pandas)."""
    if not rows:
        st.info("No data for the selected filters.")
        return
    st.vega_lite_chart(
        spec={
            "data": {"values": rows},
            "mark": mark,
            "encoding": encoding,
            "height": height,
        },
        use_container_width=True,
    )


st.title("📊 Website Sessions Dashboard")
st.caption("Website engagement and purchase performance | Streamlit + DuckDB SQL")

if not DATA_FILE.is_file():
    st.error("Place silver_sessions.parquet in the same folder as app.py.")
    st.stop()

source = "read_parquet(?)"
base_params = [str(DATA_FILE)]

st.sidebar.header("Filters")
filters = {
    "year_month": "Month",
    "device_type": "Device type",
    "quality_tier": "Quality tier",
    "purchase_status": "Purchase status",
}
conditions = []
params = base_params.copy()

for field, label in filters.items():
    options = query(
        f"SELECT DISTINCT {field} AS value FROM {source} "
        f"WHERE {field} IS NOT NULL ORDER BY {field}", base_params
    )
    selected = st.sidebar.selectbox(
        label, [None] + [row["value"] for row in options],
        format_func=lambda value: "All" if value is None else value,
        key=field,
    )
    if selected is not None:
        conditions.append(f"{field} = ?")
        params.append(selected)

where = " WHERE " + " AND ".join(conditions) if conditions else ""
filtered = f"FROM {source}{where}"

kpi = query(f"""
    SELECT
        COUNT(*) AS total_sessions,
        COUNT(*) FILTER (WHERE purchase_status = 'Purchased') AS purchases,
        ROUND(100.0 * COUNT(*) FILTER (WHERE purchase_status = 'Purchased')
              / NULLIF(COUNT(*), 0), 2) AS conversion_rate,
        ROUND(AVG(pages_visited), 2) AS avg_pages,
        ROUND(AVG(quality_score), 2) AS avg_quality
    {filtered}
""", params)[0]


def number(value, suffix=""):
    return "N/A" if value is None else f"{value:,.2f}{suffix}"


cols = st.columns(5)
cols[0].metric("Total sessions", f"{kpi['total_sessions']:,}")
cols[1].metric("Purchases", f"{kpi['purchases']:,}")
cols[2].metric("Conversion rate", number(kpi["conversion_rate"], "%"))
cols[3].metric("Avg. pages visited", number(kpi["avg_pages"]))
cols[4].metric("Avg. quality score", number(kpi["avg_quality"]))
st.caption("Session totals and conversion rate are calculated per record in the filtered dataset.")

st.divider()

monthly = query(f"""
    SELECT COALESCE(year_month, 'Unknown') AS month, COUNT(*) AS sessions
    {filtered}
    GROUP BY 1 ORDER BY 1
""", params)

devices = query(f"""
    SELECT device_type AS device, COUNT(*) AS sessions
    {filtered}
    GROUP BY device_type ORDER BY sessions DESC
""", params)

left, right = st.columns(2)
with left:
    st.subheader("Monthly session trend")
    chart(monthly, {"type": "line", "point": True, "color": "#2563eb"}, {
        "x": {"field": "month", "type": "ordinal", "title": "Month", "sort": "ascending"},
        "y": {"field": "sessions", "type": "quantitative", "title": "Sessions", "scale": {"zero": True}},
        "tooltip": [{"field": "month", "type": "nominal"}, {"field": "sessions", "type": "quantitative"}],
    })
with right:
    st.subheader("Sessions by device")
    chart(devices, {"type": "bar", "color": "#0d9488", "cornerRadiusEnd": 4}, {
        "x": {"field": "sessions", "type": "quantitative", "title": "Sessions"},
        "y": {"field": "device", "type": "nominal", "title": "Device", "sort": "-x"},
        "tooltip": [{"field": "device", "type": "nominal"}, {"field": "sessions", "type": "quantitative"}],
    })

purchases = query(f"""
    SELECT purchase_status AS status, COUNT(*) AS sessions
    {filtered}
    GROUP BY purchase_status ORDER BY purchase_status
""", params)

quality = query(f"""
    SELECT quality_tier AS tier, COUNT(*) AS sessions
    {filtered}
    GROUP BY quality_tier
    ORDER BY CASE quality_tier WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END
""", params)

left, right = st.columns(2)
with left:
    st.subheader("Purchase distribution")
    chart(purchases, {"type": "arc", "innerRadius": 55}, {
        "theta": {"field": "sessions", "type": "quantitative"},
        "color": {"field": "status", "type": "nominal", "title": "Purchase status",
                  "scale": {"domain": ["Purchased", "No Purchase"], "range": ["#16a34a", "#94a3b8"]}},
        "tooltip": [{"field": "status", "type": "nominal"}, {"field": "sessions", "type": "quantitative"}],
    })
with right:
    st.subheader("Sessions by quality tier")
    chart(quality, {"type": "bar", "cornerRadiusEnd": 4}, {
        "x": {"field": "tier", "type": "ordinal", "title": "Quality tier", "sort": ["High", "Medium", "Low"]},
        "y": {"field": "sessions", "type": "quantitative", "title": "Sessions"},
        "color": {"field": "tier", "type": "nominal", "legend": None,
                  "scale": {"domain": ["High", "Medium", "Low"], "range": ["#16a34a", "#eab308", "#ef4444"]}},
        "tooltip": [{"field": "tier", "type": "nominal"}, {"field": "sessions", "type": "quantitative"}],
    })

st.divider()
st.subheader("Session records")
st.caption("Preview of up to 100 matching records, ordered by most recent date.")
records = query(f"""
    SELECT session_id, CAST(session_date AS VARCHAR) AS session_date,
           year_month, device_type, purchase_status, pages_visited,
           CAST(quality_score AS DOUBLE) AS quality_score, quality_tier
    {filtered}
    ORDER BY session_date DESC NULLS LAST, session_id
    LIMIT 100
""", params)
if records:
    st.dataframe(records, hide_index=True, use_container_width=True)
else:
    st.info("No matching records. Try changing the filters in the sidebar.")

with st.expander("How this dashboard works"):
    st.markdown("The dashboard reads the Silver Parquet file directly with DuckDB. "
                "All filtering, counting, averaging and grouping are done in SQL. "
                "The query results are converted into ordinary Python dictionaries for display. "
                "No pandas code is used.")
    st.code("SELECT device_type, COUNT(*) AS sessions\n"
            "FROM read_parquet('silver_sessions.parquet')\n"
            "GROUP BY device_type;", language="sql")
