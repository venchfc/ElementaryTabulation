from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer


def _use_landscape(column_count, row_count):
    return column_count > 6 or row_count > 18


def _table_font_size(column_count, row_count):
    if column_count > 10:
        return 6
    if column_count > 7 or row_count > 24:
        return 7
    return 8


def _build_results_table(criteria, results, page_size, doc, styles):
    column_count = 4 + len(criteria)
    row_count = len(results)
    font_size = _table_font_size(column_count, row_count)

    header_cell_style = ParagraphStyle(
        "header_cell",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=8,
        alignment=1,
    )

    header_row = [
        Paragraph("Rank", header_cell_style),
        Paragraph("Contestant No.", header_cell_style),
        Paragraph("Name", header_cell_style),
    ]
    for criterion in criteria:
        header_row.append(
            Paragraph(f"{criterion.name} ({criterion.weight:.1f}%)", header_cell_style)
        )
    header_row.append(Paragraph("Total Score", header_cell_style))

    table_data = [header_row]
    for index, row in enumerate(results, start=1):
        line = [str(index), str(row.get("number", "")), row.get("name", "")]
        for value in row.get("criteria_scores", []):
            weighted = value.get("weighted", 0)
            raw = value.get("raw", 0)
            line.append(
                f"{weighted:.2f}"
                + f" ({raw:.2f})"
            )
        line.append(f"{row.get('score', 0):.2f}")
        table_data.append(line)

    page_width = page_size[0] - doc.leftMargin - doc.rightMargin
    name_width = 140
    fixed_widths = [36, 62, name_width]
    total_width = 60
    remaining_columns = column_count - 4
    remaining_width = page_width - sum(fixed_widths) - total_width
    if remaining_columns > 0:
        per_col = max(52, remaining_width / remaining_columns)
        col_widths = fixed_widths + [per_col] * remaining_columns + [total_width]
    else:
        col_widths = fixed_widths + [total_width]

    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("ALIGN", (2, 1), (2, -1), "LEFT"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
            ]
        )
    )

    return table


def build_results_pdf(title, criteria, results):
    buffer = BytesIO()
    column_count = 4 + len(criteria)
    row_count = len(results)

    page_size = landscape(letter) if _use_landscape(column_count, row_count) else letter
    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()
    header_style = styles["Heading3"]
    header_style.alignment = 1
    title_para = Paragraph(title, header_style)

    table = _build_results_table(criteria, results, page_size, doc, styles)
    doc.build([title_para, Spacer(1, 10), table])
    buffer.seek(0)
    return buffer


def _grouped_row_count(grouped_results):
    total = 0
    for group in grouped_results.values():
        if isinstance(group, dict):
            for rows in group.values():
                total += len(rows)
        else:
            total += len(group)
    return total


def build_gender_results_pdf(title, criteria, gender_results):
    buffer = BytesIO()
    column_count = 4 + len(criteria)
    row_count = _grouped_row_count(gender_results)

    page_size = landscape(letter) if _use_landscape(column_count, row_count) else letter
    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()
    header_style = styles["Heading3"]
    header_style.alignment = 1
    section_style = ParagraphStyle(
        "section_header",
        parent=styles["Heading4"],
        spaceAfter=6,
    )

    title_para = Paragraph(title, header_style)
    elements = [title_para, Spacer(1, 10)]

    sections = [
        ("Female Division", gender_results.get("female", [])),
        ("Male Division", gender_results.get("male", [])),
        ("Other", gender_results.get("other", [])),
    ]

    for label, rows in sections:
        if not rows:
            continue
        elements.append(Paragraph(label, section_style))
        elements.append(Spacer(1, 6))
        elements.append(_build_results_table(criteria, rows, page_size, doc, styles))
        elements.append(Spacer(1, 12))

    doc.build(elements)
    buffer.seek(0)
    return buffer


def build_grouped_results_pdf(title, criteria, grouped_results):
    buffer = BytesIO()
    column_count = 4 + len(criteria)
    row_count = _grouped_row_count(grouped_results)

    page_size = landscape(letter) if _use_landscape(column_count, row_count) else letter
    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()
    header_style = styles["Heading3"]
    header_style.alignment = 1
    section_style = ParagraphStyle(
        "section_header",
        parent=styles["Heading4"],
        spaceAfter=6,
    )

    title_para = Paragraph(title, header_style)
    elements = [title_para, Spacer(1, 10)]

    groups = [
        ("Primary (Contestants 1-3)", grouped_results.get("primary", {})),
        ("Intermediate (Contestants 4-6)", grouped_results.get("intermediate", {})),
        ("Other Contestants", grouped_results.get("other", {})),
    ]

    for group_label, gender_group in groups:
        if not gender_group:
            continue
        elements.append(Paragraph(group_label, section_style))
        elements.append(Spacer(1, 6))

        sections = [
            ("Female Division", gender_group.get("female", [])),
            ("Male Division", gender_group.get("male", [])),
            ("Other", gender_group.get("other", [])),
        ]

        for label, rows in sections:
            if not rows:
                continue
            elements.append(Paragraph(label, styles["Heading5"]))
            elements.append(Spacer(1, 4))
            elements.append(_build_results_table(criteria, rows, page_size, doc, styles))
            elements.append(Spacer(1, 10))

        elements.append(Spacer(1, 6))

    doc.build(elements)
    buffer.seek(0)
    return buffer
