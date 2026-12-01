from io import BytesIO
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd


def build_uploaded_eda_pdf(raw, cleaned, quality, etl_actions, source_name):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.graphics.shapes import Drawing
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    palette = ["#18A999", "#3A86FF", "#FF9F1C", "#9B5DE5", "#EF476F", "#00B4D8"]
    dark = colors.HexColor("#123B45")
    accent = colors.HexColor("#087F73")
    pale = colors.HexColor("#E8F6F3")
    muted = colors.HexColor("#526B73")
    width = 7.0 * inch
    buffer = BytesIO()

    def safe_text(value):
        return str(value).encode("latin-1", "replace").decode("latin-1")

    def para(value, style):
        return Paragraph(escape(safe_text(value)), style)

    def style_table(table, header=True):
        commands = [
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C8D9D7")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        if header:
            commands.extend([
                ("BACKGROUND", (0, 0), (-1, 0), dark),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, pale]),
            ])
        table.setStyle(TableStyle(commands))
        return table

    def make_bar_chart(labels, values, chart_title, color):
        chart = VerticalBarChart()
        chart.x = 42
        chart.y = 42
        chart.width = 445
        chart.height = 145
        chart.data = [list(values)]
        chart.categoryAxis.categoryNames = [safe_text(label)[:18] for label in labels]
        chart.categoryAxis.labels.fontSize = 6
        chart.categoryAxis.labels.fillColor = muted
        chart.valueAxis.labels.fontSize = 7
        chart.valueAxis.labels.fillColor = muted
        chart.valueAxis.valueMin = 0
        chart.valueAxis.valueMax = max(1, max(values, default=0) * 1.15)
        chart.bars[0].fillColor = colors.HexColor(color)
        chart.bars[0].strokeColor = colors.HexColor(color)
        drawing = Drawing(520, 215)
        drawing.add(chart)
        return [para(chart_title, section_style), drawing, Spacer(1, 0.12 * inch)]

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="Uploaded Dataset EDA Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "UploadedReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=21,
        leading=25,
        textColor=dark,
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "UploadedReportSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=accent,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "UploadedReportBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=muted,
    )
    small_style = ParagraphStyle(
        "UploadedReportSmall",
        parent=body_style,
        fontSize=7.5,
        leading=9,
    )

    raw = raw if isinstance(raw, pd.DataFrame) else pd.DataFrame()
    cleaned = cleaned if isinstance(cleaned, pd.DataFrame) else pd.DataFrame()
    missing_cells = int(raw.isna().sum().sum())
    duplicate_rows = int(raw.duplicated().sum()) if not raw.empty else 0
    quality_score = quality.get("score", 0) if quality else 0

    story = [
        para("Uploaded Dataset | EDA Report", title_style),
        para(f"Source file: {source_name}", body_style),
        para(
            "A data-quality, profiling, and exploratory analysis report generated from the uploaded dataset.",
            body_style,
        ),
        Spacer(1, 0.16 * inch),
        para("Executive metrics", section_style),
    ]
    metric_data = [
        ["Metric", "Uploaded data", "After ETL"],
        ["Rows", f"{len(raw):,}", f"{len(cleaned):,}"],
        ["Columns", f"{len(raw.columns):,}", f"{len(cleaned.columns):,}"],
        ["Missing cells", f"{missing_cells:,}", f"{int(cleaned.isna().sum().sum()):,}"],
        ["Duplicate rows", f"{duplicate_rows:,}", f"{int(cleaned.duplicated().sum()):,}" if not cleaned.empty else "0"],
        ["Quality score", "—", f"{float(quality_score):.1f}/100"],
    ]
    story.append(style_table(Table(metric_data, colWidths=[2.6 * inch, 2.2 * inch, 2.2 * inch])))

    story.append(para("Column profile", section_style))
    profile_rows = [["Column", "Data type", "Missing", "Missing %", "Unique"]]
    for column in raw.columns:
        series = raw[column]
        count = int(series.isna().sum())
        profile_rows.append([
            safe_text(column),
            safe_text(series.dtype),
            f"{count:,}",
            f"{series.isna().mean() * 100:.2f}%",
            f"{series.nunique(dropna=True):,}",
        ])
    if len(profile_rows) == 1:
        profile_rows.append(["No columns", "-", "0", "0.00%", "0"])
    story.append(style_table(Table(
        profile_rows,
        colWidths=[2.1 * inch, 1.35 * inch, 0.85 * inch, 1.0 * inch, 1.7 * inch],
        repeatRows=1,
    )))

    numeric = raw.select_dtypes(include="number")
    if not numeric.empty:
        stats = numeric.describe().T
        stat_columns = ["count", "mean", "std", "min", "25%", "50%", "75%", "max"]
        stats_rows = [["Numeric field"] + stat_columns]
        for column, row in stats.iterrows():
            stats_rows.append([safe_text(column)] + [
                f"{row[name]:,.3f}" if pd.notna(row[name]) else "—"
                for name in stat_columns
            ])
        story.append(para("Numeric descriptive statistics", section_style))
        story.append(style_table(Table(
            stats_rows,
            colWidths=[1.12 * inch] + [0.735 * inch] * len(stat_columns),
            repeatRows=1,
        )))

    story.append(para("Data quality checks", section_style))
    check_rows = [["Check", "Result", "Details"]]
    for check in (quality or {}).get("checks", []):
        check_rows.append([
            safe_text(check.get("check", "")),
            "Passed" if check.get("passed") else "Needs attention",
            safe_text(check.get("detail", "")),
        ])
    if len(check_rows) == 1:
        check_rows.append(["No checks available", "—", ""])
    story.append(style_table(Table(
        check_rows,
        colWidths=[2.55 * inch, 1.35 * inch, 2.95 * inch],
        repeatRows=1,
    )))

    story.append(para("ETL transformation log", section_style))
    action_rows = [["Transformation", "Rows affected", "Status"]]
    for action in etl_actions or []:
        action_rows.append([
            safe_text(action.get("action", "")),
            f"{int(action.get('affected', 0)):,}",
            safe_text(action.get("status", "")),
        ])
    if len(action_rows) == 1:
        action_rows.append(["No transformation actions recorded", "0", ""])
    story.append(style_table(Table(
        action_rows,
        colWidths=[4.6 * inch, 1.15 * inch, 1.1 * inch],
        repeatRows=1,
    )))

    story.append(para("Exploratory data analysis charts", section_style))
    missing_counts = raw.isna().sum().sort_values(ascending=False)
    if not missing_counts.empty:
        story.extend(make_bar_chart(
            [safe_text(column) for column in missing_counts.index],
            [int(value) for value in missing_counts.values],
            "Missing values by column",
            palette[0],
        ))

    for index, column in enumerate(numeric.columns):
        values = pd.to_numeric(numeric[column], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if values.empty:
            continue
        bins = min(12, max(4, int(np.sqrt(len(values)))))
        counts, edges = np.histogram(values, bins=bins)
        labels = [
            f"{edges[i]:.3g}-{edges[i + 1]:.3g}"
            for i in range(len(edges) - 1)
        ]
        story.extend(make_bar_chart(
            labels,
            [int(value) for value in counts],
            f"Distribution: {safe_text(column)}",
            palette[index % len(palette)],
        ))

    categorical = raw.select_dtypes(exclude="number")
    for index, column in enumerate(categorical.columns):
        counts = categorical[column].astype("string").fillna("(Missing)").value_counts().head(10)
        if counts.empty:
            continue
        story.extend(make_bar_chart(
            [safe_text(label) for label in counts.index],
            [int(value) for value in counts.values],
            f"Top values: {safe_text(column)}",
            palette[(index + 2) % len(palette)],
        ))

    if numeric.shape[1] > 1:
        correlation = numeric.corr().replace([np.inf, -np.inf], np.nan)
        pairs = []
        for left_idx, left in enumerate(correlation.columns):
            for right in correlation.columns[left_idx + 1:]:
                value = correlation.loc[left, right]
                if pd.notna(value):
                    pairs.append((safe_text(left), safe_text(right), float(value)))
        pairs.sort(key=lambda item: abs(item[2]), reverse=True)
        story.append(para("Strongest numeric relationships (Pearson correlation)", section_style))
        corr_rows = [["Field A", "Field B", "Correlation"]]
        corr_rows.extend([
            [left, right, f"{value:.3f}"]
            for left, right, value in pairs[:25]
        ])
        if len(corr_rows) == 1:
            corr_rows.append(["No valid pairs", "", ""])
        story.append(style_table(Table(
            corr_rows,
            colWidths=[2.75 * inch, 2.75 * inch, 1.35 * inch],
            repeatRows=1,
        )))

    doc.build(story)
    return buffer.getvalue()
