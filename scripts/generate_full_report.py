"""
Complete Academic Report Generator for Course-Based Project (CBP).
Populates 'CBP Sample report.docx' into 'output/CBP_Report_Final.docx'.

Preserves:
- Document styles, margins, headers, footers, page numbers.
- Exact font: 'Times New Roman' throughout the entire document.
- College logo drawings and preliminary page structure.
- Full 6 chapters, high-resolution diagrams, genuine screenshots,
  test cases table, benchmark performance table, and IEEE references.
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls

BASE_DIR = r"D:\ML_CBP"
TEMPLATE_PATH = os.path.join(BASE_DIR, "CBP Sample report.docx")
OUTPUT_PATH = os.path.join(BASE_DIR, "output", "CBP_Report_Final.docx")

DIAGRAMS_DIR = os.path.join(BASE_DIR, "report_assets", "diagrams")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "report_assets", "screenshots")


def set_run_font(run, font_name="Times New Roman", size_pt=12, bold=None, italic=None, color_rgb=None):
    """Explicitly enforces font family, size, and weight on a text run."""
    run.font.name = font_name
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml(f'<w:rFonts {nsdecls("w")} w:ascii="{font_name}" w:hAnsi="{font_name}" w:cs="{font_name}"/>')
        rPr.append(rFonts)
    else:
        rFonts.set(qn('w:ascii'), font_name)
        rFonts.set(qn('w:hAnsi'), font_name)
        rFonts.set(qn('w:cs'), font_name)

    if size_pt is not None:
        run.font.size = Pt(size_pt)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color_rgb is not None:
        run.font.color.rgb = color_rgb


def add_p(parent, text="", style='Normal', font_name="Times New Roman", size_pt=12,
          bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=6,
          line_spacing=1.15):
    """Appends a cleanly styled paragraph."""
    p = parent.add_paragraph(style=style)
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing

    if text:
        run = p.add_run(text)
        set_run_font(run, font_name=font_name, size_pt=size_pt, bold=bold, italic=italic)
    return p


def add_heading(parent, text, level=1):
    """Adds a heading paragraph with proper Times New Roman hierarchy."""
    if level == 1:
        p = parent.add_paragraph(style='Heading 1')
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        set_run_font(run, font_name="Times New Roman", size_pt=16, bold=True, color_rgb=RGBColor(17, 24, 39))
    elif level == 2:
        p = parent.add_paragraph(style='Heading 2')
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        set_run_font(run, font_name="Times New Roman", size_pt=13, bold=True, color_rgb=RGBColor(31, 41, 55))
    elif level == 3:
        p = parent.add_paragraph(style='Heading 3')
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        set_run_font(run, font_name="Times New Roman", size_pt=12, bold=True, color_rgb=RGBColor(55, 65, 81))
    return p


def add_figure(parent, image_path, caption_text, width_inches=5.5):
    """Inserts a centered image with an IEEE standard figure caption beneath it."""
    if os.path.exists(image_path):
        p_img = parent.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(8)
        p_img.paragraph_format.space_after = Pt(3)
        run_img = p_img.add_run()
        run_img.add_picture(image_path, width=Inches(width_inches))

        p_cap = parent.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        p_cap.paragraph_format.keep_with_next = False
        run_cap = p_cap.add_run(caption_text)
        set_run_font(run_cap, font_name="Times New Roman", size_pt=10.5, bold=False, italic=True, color_rgb=RGBColor(55, 65, 81))
    else:
        print(f"Warning: Image file not found: {image_path}")


def add_code(parent, code_text):
    """Formats code using Consolas font with light gray shading."""
    p = parent.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.right_indent = Inches(0.25)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.05

    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:left w:val="single" w:sz="18" w:space="8" w:color="3B82F6"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>')
    pPr.append(shd)

    run = p.add_run(code_text)
    set_run_font(run, font_name="Consolas", size_pt=9.5, color_rgb=RGBColor(31, 41, 55))


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets cell internal padding in dxa units."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'  <w:top w:w="{top}" w:type="dxa"/>'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'  <w:left w:w="{left}" w:type="dxa"/>'
        f'  <w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def set_cell_background(cell, hex_color):
    """Sets background fill for a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_table_borders(table, color="D1D5DB"):
    """Applies neat borders to a table."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="none"/>'
        f'  <w:right w:val="none"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def add_table_data(doc, headers, data_rows, col_widths=None, alignment=WD_TABLE_ALIGNMENT.CENTER):
    """Creates a beautifully styled table in Times New Roman."""
    tbl = doc.add_table(rows=len(data_rows) + 1, cols=len(headers))
    tbl.alignment = alignment
    set_table_borders(tbl)

    # Header Row
    hdr_cells = tbl.rows[0].cells
    for i, title in enumerate(headers):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(title)
        set_run_font(run, font_name="Times New Roman", size_pt=10.5, bold=True, color_rgb=RGBColor(17, 24, 39))
        set_cell_background(hdr_cells[i], "F3F4F6")
        set_cell_margins(hdr_cells[i], top=90, bottom=90, left=120, right=120)
        if col_widths and i < len(col_widths):
            hdr_cells[i].width = Inches(col_widths[i])

    # Data Rows
    for r_idx, row_values in enumerate(data_rows, start=1):
        row_cells = tbl.rows[r_idx].cells
        bg_color = "FFFFFF" if r_idx % 2 == 1 else "F9FAFB"
        for c_idx, val in enumerate(row_values):
            row_cells[c_idx].text = ""
            p = row_cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx > 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(str(val))
            set_run_font(run, font_name="Times New Roman", size_pt=10, bold=False, color_rgb=RGBColor(31, 41, 55))
            set_cell_background(row_cells[c_idx], bg_color)
            set_cell_margins(row_cells[c_idx], top=80, bottom=80, left=120, right=120)
            if col_widths and c_idx < len(col_widths):
                row_cells[c_idx].width = Inches(col_widths[c_idx])

    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(0)
    p_spacer.paragraph_format.space_after = Pt(6)
    return tbl


def add_page_break(doc):
    """Inserts a clean page break."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    run.add_break(docx.enum.text.WD_BREAK.PAGE)


def main():
    print("Loading base document...")
    doc = docx.Document(TEMPLATE_PATH)

    # 1. Update Cover Page (Paragraphs 0 to 21)
    p_title = doc.paragraphs[4]
    p_title.text = ""
    run = p_title.add_run("ADVANCED DEEP LEARNING-BASED AUTONOMOUS ROAD PERCEPTION AND HAZARD DETECTION SYSTEM USING YOLO26")
    set_run_font(run, font_name="Times New Roman", size_pt=18, bold=True)
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    students = [
        ("Ch. Marthanda Teja – 1602-24-733-086", 6),
        ("A. Hari Eshan Reddy – 1602-24-733-076", 7),
        ("M. Chandra Mouli – 1602-24-733-066", 8),
    ]
    for name_roll, p_idx in students:
        p_st = doc.paragraphs[p_idx]
        p_st.text = ""
        run = p_st.add_run(name_roll)
        set_run_font(run, font_name="Times New Roman", size_pt=12, bold=True)
        p_st.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_guide = doc.paragraphs[14]
    p_guide.text = ""
    run = p_guide.add_run("Dr. S. Komal Kaur, Associate Professor")
    set_run_font(run, font_name="Times New Roman", size_pt=12, bold=True)
    p_guide.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_year = doc.paragraphs[21]
    p_year.text = ""
    run = p_year.add_run("2026–2027")
    set_run_font(run, font_name="Times New Roman", size_pt=12, bold=True)
    p_year.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 2. Update Acknowledgement (Paragraphs 23 to 28)
    doc.paragraphs[24].text = ""
    ack_paras = [
        "We express our deep gratitude and heartfelt thanks to our project guide, Dr. S. Komal Kaur, Associate Professor, Department of Computer Science and Engineering, Vasavi College of Engineering, for her invaluable guidance, continuous support, insightful recommendations, and encouragement throughout the design and development of this Course-Based Project.",
        "We are profoundly thankful to the Head of the Department of Computer Science & Engineering for providing the academic infrastructure, computing facilities, and conducive research environment that enabled the execution and testing of our deep learning models.",
        "We extend our sincere thanks to the Director, Principal, and management of Vasavi College of Engineering (Autonomous) for their constant encouragement and institutional support toward academic innovation and practical engineering development.",
        "Finally, we thank the faculty members, technical staff, and our peers in the Department of Computer Science & Engineering who supported us directly and indirectly during the completion of this project."
    ]
    for idx, text in enumerate(ack_paras):
        p = doc.paragraphs[25 + idx]
        p.text = ""
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(text)
        set_run_font(run, font_name="Times New Roman", size_pt=12, bold=False)

    # 3. Update Bonafide Certificate (Paragraphs 30 to 40, Table 0 & Table 1)
    p_cert = doc.paragraphs[37]
    p_cert.text = ""
    p_cert.paragraph_format.line_spacing = 1.2
    run = p_cert.add_run(
        'This is to certify that the Course-Based Project entitled "Advanced Deep Learning-Based Autonomous Road '
        'Perception and Hazard Detection System Using YOLO26" is a bonafide work carried out by the following students '
        'of the Bachelor of Engineering in Computer Science & Engineering (Artificial Intelligence & Machine Learning), '
        'Vasavi College of Engineering (Autonomous), affiliated to Osmania University, Hyderabad, during the academic year 2026–2027, '
        'in partial fulfilment of the requirements for the award of the degree under my guidance.'
    )
    set_run_font(run, font_name="Times New Roman", size_pt=12, bold=False)

    tbl_students = doc.tables[0]
    student_rows = [
        ("1", "Ch. Marthanda Teja", "1602-24-733-086"),
        ("2", "A. Hari Eshan Reddy", "1602-24-733-076"),
        ("3", "M. Chandra Mouli", "1602-24-733-066"),
    ]
    for row_idx, (sno, sname, sroll) in enumerate(student_rows, start=1):
        row = tbl_students.rows[row_idx]
        for col_idx, val in enumerate([sno, sname, sroll]):
            cell = row.cells[col_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx != 1 else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(val)
            set_run_font(run, font_name="Times New Roman", size_pt=11, bold=(col_idx == 1))
            set_cell_margins(cell, top=80, bottom=80, left=120, right=120)

    tbl_sig = doc.tables[1]
    sig_data = [
        "Dr. S. Komal Kaur\nAssociate Professor, Dept. of CSE",
        "[HOD Name]\nHead, Department of CSE",
        "[Director Name]\nDIRECTOR, Department of CSE"
    ]
    for col_idx, text in enumerate(sig_data):
        cell = tbl_sig.rows[1].cells[col_idx]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        set_run_font(run, font_name="Times New Roman", size_pt=11, bold=True)

    # 4. Update Abstract & Keywords (Paragraphs 42 to 45)
    doc.paragraphs[43].text = ""
    p_abs = doc.paragraphs[44]
    p_abs.text = ""
    p_abs.paragraph_format.line_spacing = 1.2
    p_abs.paragraph_format.space_after = Pt(8)
    run_abs = p_abs.add_run(
        "Modern autonomous driving perception systems must comprehend complex, high-speed roadway environments "
        "using cost-effective onboard sensors. While multi-sensor LiDAR configurations provide high spatial precision, "
        "their cost and hardware complexity motivate vision-centric alternatives. This project introduces a comprehensive, "
        "multi-task deep learning perception prototype using the state-of-the-art Ultralytics YOLO26 architecture, "
        "PyTorch, and OpenCV. Operating on monocular camera streams, the system unifies four foundational computer vision tasks: "
        "primary 2D multi-class object detection (vehicles, pedestrians, cyclists, traffic signals), Cityscapes urban semantic "
        "segmentation for drivable road surface extraction, monocular relative depth estimation, and pavement distress identification "
        "encompassing potholes (D40) and cracking patterns (D00, D10, D20) via the RDD2022 framework. Drivable boundaries are smoothed "
        "using second-order polynomial curve fitting, while central medians, Jersey barriers, and side-road intersections are "
        "analyzed geometrically. Tracked obstacles and road defects are mapped dynamically against an adaptive navigation corridor. "
        "A deterministic, rule-based collision risk engine synthesizes all multi-hazard perception streams into human-readable safety "
        "states (SAFE, CAUTION, STOP) augmented with temporal hysteresis to prevent control chatter. Experimental evaluations demonstrate "
        "robust real-time performance, achieving 13.5 FPS on standard CPU hardware and over 44 FPS under downscaled HD video workflows, "
        "accompanied by 70 passed automated tests validating software robustness and edge-case resilience."
    )
    set_run_font(run_abs, font_name="Times New Roman", size_pt=12, bold=False)

    p_kw = doc.paragraphs[45]
    p_kw.text = ""
    run_kw_label = p_kw.add_run("Keywords: ")
    set_run_font(run_kw_label, font_name="Times New Roman", size_pt=12, bold=True)
    run_kw_text = p_kw.add_run(
        "YOLO26, Autonomous Road Perception, Road Damage Detection, Semantic Segmentation, "
        "Monocular Depth Estimation, Multi-Object Tracking, Collision Risk Assessment, ADAS."
    )
    set_run_font(run_kw_text, font_name="Times New Roman", size_pt=12, bold=False)

    # 5. Update TOC, LOF, LOT Placeholders
    doc.paragraphs[61].text = ""
    toc_entries = [
        ("Acknowledgement", "i"),
        ("Bonafide Certificate", "ii"),
        ("Abstract", "iii"),
        ("List of Figures", "iv"),
        ("List of Tables", "v"),
        ("1. Introduction", "1"),
        ("   1.1 Overview", "1"),
        ("   1.2 Motivation", "1"),
        ("   1.3 Problem Definition", "2"),
        ("   1.4 Objectives", "2"),
        ("   1.5 Scope of the Project", "3"),
        ("   1.6 Existing System and Limitations", "3"),
        ("   1.7 Proposed System and Contributions", "4"),
        ("   1.8 Organization of the Report", "4"),
        ("2. Software Requirements Specification", "5"),
        ("   2.1 Functional Requirements", "5"),
        ("   2.2 Non-Functional Requirements", "6"),
        ("   2.3 Hardware Requirements", "7"),
        ("   2.4 Software Requirements", "7"),
        ("   2.5 Dataset and Input Sources", "7"),
        ("   2.6 Constraints, Assumptions and Risks", "8"),
        ("3. System Architecture and Design", "9"),
        ("   3.1 Overall Architecture", "9"),
        ("   3.2 Module Description", "10"),
        ("   3.3 Image and Video Processing Workflow", "11"),
        ("   3.4 Data Flow Design (DFD Level 1)", "12"),
        ("   3.5 Object Detection Design", "13"),
        ("   3.6 Road Damage Detection Design", "13"),
        ("   3.7 Semantic Segmentation Design", "14"),
        ("   3.8 Depth Estimation Design", "14"),
        ("   3.9 Hazard Detection and Risk Assessment", "15"),
        ("   3.10 Input and Output Design", "15"),
        ("   3.11 Security, Privacy and Responsible Use", "16"),
        ("4. Implementation", "17"),
        ("   4.1 Development Environment & Tech Stack", "17"),
        ("   4.2 Project Directory Structure", "17"),
        ("   4.3 Main Application Engine", "18"),
        ("   4.4 Object Detection & Cyclist Heuristics", "19"),
        ("   4.5 Road Damage & Cavity Detection", "20"),
        ("   4.6 Road Surface & Polynomial Fitting", "21"),
        ("   4.7 Risk Engine & Safety Hysteresis", "22"),
        ("   4.8 Telemetry HUD Dashboard Overlay", "23"),
        ("5. Results and Discussion", "24"),
        ("   5.1 Experimental Setup", "24"),
        ("   5.2 Application Outputs and Screenshots", "24"),
        ("   5.3 Testing and Quality Assurance", "28"),
        ("   5.4 Performance Benchmarks", "29"),
        ("   5.5 Technical Discussion & Limitations", "30"),
        ("6. Conclusion and Future Work", "31"),
        ("   6.1 Conclusion", "31"),
        ("   6.2 Known Project Limitations", "31"),
        ("   6.3 Future Enhancements", "32"),
        ("References", "33"),
    ]
    for i in range(48, 61):
        doc.paragraphs[i].text = ""

    p_toc_base = doc.paragraphs[48]
    for title, page in toc_entries:
        p_ent = p_toc_base.insert_paragraph_before()
        p_ent.paragraph_format.line_spacing = 1.15
        p_ent.paragraph_format.space_after = Pt(2)
        r_t = p_ent.add_run(title)
        set_run_font(r_t, font_name="Times New Roman", size_pt=11, bold=not title.startswith("   "))
        r_dots = p_ent.add_run(" " + "." * max(2, int((55 - len(title)) * 1.5)) + " ")
        set_run_font(r_dots, font_name="Times New Roman", size_pt=10, color_rgb=RGBColor(156, 163, 175))
        r_p = p_ent.add_run(page)
        set_run_font(r_p, font_name="Times New Roman", size_pt=11, bold=True)

    # LOF
    doc.paragraphs[64].text = ""
    for i in range(65, 70):
        doc.paragraphs[i].text = ""
    lof_entries = [
        ("Figure 3.1: Overall System Architecture of Autonomous Perception System", "10"),
        ("Figure 3.2: Image and Video Processing Pipeline Workflow", "11"),
        ("Figure 3.3: System Data Flow Diagram (Level 1 DFD)", "12"),
        ("Figure 3.4: YOLO26 Object Detection and Parsing Pipeline", "13"),
        ("Figure 3.5: Road Damage and Pothole Detection Pipeline (RDD2022)", "14"),
        ("Figure 3.6: Explainable Multi-Hazard Collision Risk Assessment Engine", "15"),
        ("Figure 4.1: Clean Application Startup and Initialization Output", "18"),
        ("Figure 5.1: Primary Object Detection and Classification Output", "25"),
        ("Figure 5.2: Road Surface Polygon and Fitted Polynomial Boundaries", "25"),
        ("Figure 5.3: Cityscapes 19-Class Semantic Road Segmentation", "26"),
        ("Figure 5.4: Monocular Relative Depth Estimation Output", "26"),
        ("Figure 5.5: Road Damage and Cavity Detection in Travel Corridor", "27"),
        ("Figure 5.6: Full Integrated Multi-Task Perception and HUD Telemetry", "27"),
        ("Figure 5.7: Multi-Object Video Tracking and Proximity Estimation", "28"),
    ]
    p_lof_base = doc.paragraphs[65]
    for title, page in lof_entries:
        p_ent = p_lof_base.insert_paragraph_before()
        p_ent.paragraph_format.line_spacing = 1.15
        p_ent.paragraph_format.space_after = Pt(2)
        r_t = p_ent.add_run(title)
        set_run_font(r_t, font_name="Times New Roman", size_pt=11, bold=False)
        r_dots = p_ent.add_run(" " + "." * max(2, int((60 - len(title)) * 1.4)) + " ")
        set_run_font(r_dots, font_name="Times New Roman", size_pt=10, color_rgb=RGBColor(156, 163, 175))
        r_p = p_ent.add_run(page)
        set_run_font(r_p, font_name="Times New Roman", size_pt=11, bold=True)

    # LOT
    doc.paragraphs[72].text = ""
    for i in range(73, 77):
        doc.paragraphs[i].text = ""
    lot_entries = [
        ("Table 2.1: Key System Functional Requirements", "6"),
        ("Table 2.2: Hardware and Software Specifications", "7"),
        ("Table 3.1: MS COCO Road Obstacle Priority Classes", "13"),
        ("Table 3.2: Cityscapes 19-Class Semantic Segmentation Ontology", "14"),
        ("Table 3.3: RDD2022 Pavement Defect Classification Scheme", "14"),
        ("Table 5.1: Automated Subsystem Verification and Unit Test Results", "28"),
        ("Table 5.2: Multi-Resolution Real-Time Inference Performance Benchmarks", "29"),
    ]
    p_lot_base = doc.paragraphs[73]
    for title, page in lot_entries:
        p_ent = p_lot_base.insert_paragraph_before()
        p_ent.paragraph_format.line_spacing = 1.15
        p_ent.paragraph_format.space_after = Pt(2)
        r_t = p_ent.add_run(title)
        set_run_font(r_t, font_name="Times New Roman", size_pt=11, bold=False)
        r_dots = p_ent.add_run(" " + "." * max(2, int((55 - len(title)) * 1.5)) + " ")
        set_run_font(r_dots, font_name="Times New Roman", size_pt=10, color_rgb=RGBColor(156, 163, 175))
        r_p = p_ent.add_run(page)
        set_run_font(r_p, font_name="Times New Roman", size_pt=11, bold=True)

    # Clean out placeholder paragraphs from paragraph 78 onwards to preserve sectPr
    body = doc._body._element
    # Find all elements from paragraph 78 to end (excluding sectPr)
    p78_elem = doc.paragraphs[78]._p
    elements_to_remove = []
    found_p78 = False
    for child in list(body):
        if child == p78_elem:
            found_p78 = True
        if found_p78 and child.tag.endswith('p') or (found_p78 and child.tag.endswith('tbl')):
            elements_to_remove.append(child)

    for el in elements_to_remove:
        body.remove(el)

    print(f"Cleared {len(elements_to_remove)} placeholder elements after preliminary pages.")

    # NOW APPEND COMPREHENSIVE CHAPTER CONTENT IN EXACT ORDER

    # =========================================================================
    # CHAPTER 1: INTRODUCTION
    # =========================================================================
    add_heading(doc, "CHAPTER 1: INTRODUCTION", level=1)

    add_heading(doc, "1.1 Overview", level=2)
    add_p(doc,
          "Autonomous vehicles and Advanced Driver Assistance Systems (ADAS) represent a pivotal frontier in modern "
          "intelligent transportation engineering. Safe vehicular navigation requires an accurate, continuous, and "
          "spatially coherent understanding of dynamic road environments. Traditional perception architectures often depend "
          "on expensive, specialized multi-sensor arrays comprising Light Detection and Ranging (LiDAR), millimeter-wave radar, "
          "and multi-camera setups. While LiDAR delivers millimeter-level spatial depth, its high cost, calibration sensitivity, "
          "and vulnerability to adverse weather limit its commercial viability for mass-market passenger vehicles.")
    add_p(doc,
          "Computer vision research has increasingly prioritized monocular camera-based perception, aiming to extract comprehensive "
          "environmental context from standard video streams. This project develops an advanced, multi-task deep learning perception "
          "system utilizing the state-of-the-art Ultralytics YOLO26 neural network architecture, PyTorch, and OpenCV. The system "
          "unifies four fundamental visual understanding tasks: primary 2D multi-class object detection, urban semantic segmentation, "
          "monocular relative depth estimation, and structural pavement defect detection. By synthesizing these streams into an "
          "adaptive navigation corridor and an explainable collision risk engine, the system delivers real-time decision support "
          "for autonomous navigation.")

    add_heading(doc, "1.2 Motivation", level=2)
    add_p(doc,
          "According to the World Health Organization (WHO), roadway traffic accidents claim over 1.19 million lives annually, with "
          "human error—including delayed driver reaction, distraction, and perceptual misjudgment—accounting for over 90% of crashes. "
          "Furthermore, road infrastructure degradation, particularly potholes and severe cracking, poses significant hazards, causing "
          "fatal rollover accidents, sudden evasive maneuvers, and billions of dollars in vehicular damage globally.")
    add_p(doc,
          "Existing vision systems typically treat object detection, lane tracking, and pavement inspection as isolated, disconnected "
          "tasks. Running multiple disjointed neural networks simultaneously introduces severe latency bottlenecks and memory contention "
          "on vehicular compute hardware. There is a pressing need for a unified, computationally efficient perception pipeline capable of "
          "identifying dynamic traffic participants, extracting drivable road surfaces, recognizing structural pavement distress, and "
          "evaluating collision hazards deterministically within a unified operational runtime.")

    add_heading(doc, "1.3 Problem Definition", level=2)
    add_p(doc,
          "The core problem addressed by this project is the real-time, unified perception and hazard evaluation of complex roadway "
          "environments using monocular RGB camera input. Specifically, the system must address the following challenges:")
    add_p(doc, "• Detect and track heterogeneous traffic participants (cars, trucks, buses, motorcycles, bicycles, pedestrians, traffic lights).", style='List Bullet')
    add_p(doc, "• Extract pixel-accurate drivable road surface masks and fit continuous polynomial road boundaries without relying on pre-mapped GPS waypoints.", style='List Bullet')
    add_p(doc, "• Differentiate central road medians and concrete Jersey barriers from peripheral roadside structures to establish lateral clearance.", style='List Bullet')
    add_p(doc, "• Detect and classify structural pavement defects (potholes, longitudinal, transverse, and alligator cracks) that directly threaten vehicle stability.", style='List Bullet')
    add_p(doc, "• Derive relative depth and proximity metrics without requiring active rangefinding hardware.", style='List Bullet')
    add_p(doc, "• Fused perceptual streams into an explainable collision risk engine that assigns deterministic safety states (SAFE, CAUTION, STOP) with textual reasoning.", style='List Bullet')

    add_heading(doc, "1.4 Objectives", level=2)
    add_p(doc, "The key research and engineering objectives of this Course-Based Project are:")
    add_p(doc, "Objective 1: Multi-Task Neural Backbone Integration — Integrate the Ultralytics YOLO26 architecture for primary 2D object detection (COCO 80 classes), urban semantic segmentation (Cityscapes 19 classes), and monocular relative depth estimation.", style='List Bullet')
    add_p(doc, "Objective 2: Road Surface and Geometric Boundary Fitting — Implement pixel-level drivable surface extraction and smooth outer road boundaries using second-order polynomial regressions, categorizing road curvature into straight and curved trajectories.", style='List Bullet')
    add_p(doc, "Objective 3: Road Infrastructure and Intersection Analysis — Identify central traffic medians, concrete barriers, and guardrails while detecting lateral road openings and cross-traffic intrusion zones at intersections.", style='List Bullet')
    add_p(doc, "Objective 4: Pothole and Road Damage Recognition — Implement a dual-mode road damage inspection pipeline combining supervised RDD2022 fine-tuning with an autonomous computer vision cavity and morphological texture gradient detector.", style='List Bullet')
    add_p(doc, "Objective 5: Adaptive Navigation Corridor and Risk Engine — Construct a dynamic forward driving corridor that fuses road boundaries and lane lines, feeding a deterministic risk engine that outputs explainable safety states (SAFE, CAUTION, STOP) with temporal hysteresis.", style='List Bullet')
    add_p(doc, "Objective 6: Telemetry HUD and Comprehensive Validation — Build an aspect-ratio-preserving video processing pipeline with real-time HUD telemetry, validated through 70 automated unit and integration tests.", style='List Bullet')

    add_heading(doc, "1.5 Scope of the Project", level=2)
    add_p(doc,
          "The scope of this project encompasses the visual perception, scene understanding, geometric modeling, and hazard evaluation "
          "layers of an autonomous driving software stack. The prototype ingests static imagery, video files, USB/CSI webcams, and RTSP "
          "network streams, operating under daylight and typical urban driving conditions. The system provides decision-support telemetry "
          "for human drivers or supervisory autonomous agents.")
    add_p(doc,
          "Explicitly excluded from the scope of this project is direct physical drive-by-wire vehicular control actuation (such as electronic "
          "throttle, braking, or steering servos via CAN bus). Furthermore, extreme weather conditions (e.g. blizzards, dense fog) and certified "
          "millimeter-precision geodetic LiDAR mapping are outside the operational boundaries of this monocular software prototype.")

    add_heading(doc, "1.6 Existing System and Limitations", level=2)
    add_p(doc,
          "Existing autonomous driving perception approaches exhibit several well-documented limitations:")
    add_p(doc, "1. Disjointed, Single-Task Models: Conventional architectures deploy separate deep learning models for bounding-box detection, lane line identification, and pavement analysis. Running these independent models concurrently results in redundant feature extraction and excessive computational latency.", style='List Bullet')
    add_p(doc, "2. High Hardware and Sensor Costs: Industrial autonomous systems rely heavily on multi-beam LiDAR sensors costing tens of thousands of dollars, restricting their deployment to experimental test fleets rather than consumer vehicles.", style='List Bullet')
    add_p(doc, "3. Neglect of Pavement Hazards: Standard perception benchmarks (such as KITTI and nuScenes) focus almost exclusively on dynamic obstacles, ignoring potholes, pavement cracks, and surface drop-offs that represent immediate crash hazards.", style='List Bullet')
    add_p(doc, "4. Black-Box Risk Prediction: End-to-end deep learning architectures often output steering angles or collision probabilities without explainable intermediate reasoning, making safety verification and regulatory compliance difficult.", style='List Bullet')

    add_heading(doc, "1.7 Proposed System and Contributions", level=2)
    add_p(doc,
          "The proposed system addresses these shortcomings by engineering a unified, modular, multi-task perception pipeline powered by "
          "Ultralytics YOLO26. The major technical contributions of this project are:")
    add_p(doc, "• Unified Model Management: A centralized singleton model manager that dynamically loads, caches, and routes YOLO26 checkpoints across CUDA and CPU hardware.", style='List Bullet')
    add_p(doc, "• Aspect-Ratio-Preserving Pipeline: A bilateral letterbox pre- and post-processing engine that eliminates geometric distortion across resolutions from 480p to 4K UHD.", style='List Bullet')
    add_p(doc, "• Dual-Mode Road Distress Detection: Integration of RDD2022 supervised crack/pothole classification with an autonomous morphological cavity extraction fallback.", style='List Bullet')
    add_p(doc, "• Dynamic Corridor Fusion: Real-time synthesis of second-order polynomial road boundaries, lane lines, and median clearances into a unified drivable polygon.", style='List Bullet')
    add_p(doc, "• Explainable Multi-Hazard Risk Engine: A deterministic priority decision matrix providing clear rationales for SAFE, CAUTION, and STOP states, stabilized by temporal hysteresis.", style='List Bullet')

    add_heading(doc, "1.8 Organization of the Report", level=2)
    add_p(doc,
          "The remainder of this report is organized as follows: Chapter 2 presents the Software Requirements Specification, detailing "
          "functional, non-functional, hardware, software, and dataset specifications. Chapter 3 provides the System Architecture and "
          "Design, illustrating workflows, pipelines, and mathematical models. Chapter 4 documents the detailed Implementation, highlighting "
          "core algorithms and code structures. Chapter 5 analyzes Experimental Results, genuine application screenshots, benchmark latencies, "
          "and automated test cases. Chapter 6 concludes the report and identifies avenues for future research.")

    add_page_break(doc)

    # =========================================================================
    # CHAPTER 2: SOFTWARE REQUIREMENTS SPECIFICATION
    # =========================================================================
    add_heading(doc, "CHAPTER 2: SOFTWARE REQUIREMENTS SPECIFICATION", level=1)

    add_heading(doc, "2.1 Functional Requirements", level=2)
    add_p(doc,
          "The functional requirements define the specific operational behaviors, processing routines, and outputs that the perception "
          "prototype must execute across all supported operating modes:")
    add_p(doc, "• FR-01: Universal Source Resolution — Ingest static images (.jpg, .png), video files (.mp4, .mkv, .avi), local webcam indices (0, 1), image directories, and RTSP network streams.", style='List Bullet')
    add_p(doc, "• FR-02: Aspect-Preserving Letterboxing — Transform input frames into a standard 640x640 tensor with symmetric padding, and restore predicted coordinates inversely without aspect distortion.", style='List Bullet')
    add_p(doc, "• FR-03: Multi-Class 2D Object Detection — Execute YOLO26 object detection with confidence filtering (conf >= 0.35) and NMS (IoU >= 0.45), deriving cyclist instances from person-bike co-locations.", style='List Bullet')
    add_p(doc, "• FR-04: Multi-Object Tracking & Motion Estimation — Track bounding boxes across frames, estimating centroid velocity vectors (vx, vy) and scale change rates to identify approaching and receding obstacles.", style='List Bullet')
    add_p(doc, "• FR-05: Urban Semantic Segmentation — Segment frames into 19 Cityscapes categories using yolo26n-sem.pt to isolate pixel-accurate drivable road masks.", style='List Bullet')
    add_p(doc, "• FR-06: Road Boundary & Curvature Modeling — Fit second-order polynomial curves (x = Ay^2 + By + C) to left and right road margins, classifying roadway curvature as STRAIGHT, CURVE_LEFT, or CURVE_RIGHT.", style='List Bullet')
    add_p(doc, "• FR-07: Road Infrastructure Detection — Identify central medians, Jersey barriers, and metal guardrails, calculating lateral clearance between the ego-vehicle and road dividers.", style='List Bullet')
    add_p(doc, "• FR-08: Side Road & Intersection Analysis — Detect lateral road openings and construct side-entry monitoring zones to detect entering cross-traffic.", style='List Bullet')
    add_p(doc, "• FR-09: Pothole & Road Distress Detection — Detect potholes (D40) and cracks (D00, D10, D20) via fine-tuned checkpoints or morphological black-hat cavity analysis, filtered by temporal age buffers.", style='List Bullet')
    add_p(doc, "• FR-10: Monocular Depth & Proximity — Compute dense relative depth maps using yolo26n-depth.pt, fusing depth percentiles with 2D area occupancy ratios to classify proximity into NEAR, MEDIUM, and FAR.", style='List Bullet')
    add_p(doc, "• FR-11: Adaptive Corridor Construction — Dynamically generate the ego-vehicle driving corridor polygon, testing obstacle bottom-center anchors and polygon overlaps for path intrusion.", style='List Bullet')
    add_p(doc, "• FR-12: Deterministic Risk Assessment — Evaluate all active hazards against a priority rule matrix, outputting SAFE, CAUTION, or STOP states with human-readable textual explanations.", style='List Bullet')
    add_p(doc, "• FR-13: Temporal Safety Hysteresis — Enforce a minimum 3-frame hold on the STOP state following trigger events to eliminate rapid state chatter caused by momentary detection dropouts.", style='List Bullet')
    add_p(doc, "• FR-14: Telemetry HUD Overlay & Recording — Render a color-coded safety banner, obstacle bounding boxes, corridor polygon, and performance telemetry on screen, with optional H.264 video recording.", style='List Bullet')

    # Table 2.1
    p_t21 = doc.add_paragraph()
    p_t21.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t21 = p_t21.add_run("Table 2.1: Key System Functional Requirements Summary")
    set_run_font(r_t21, font_name="Times New Roman", size_pt=10.5, bold=True)
    t21_headers = ["Req ID", "Subsystem", "Operational Requirement", "Verification Method"]
    t21_rows = [
        ["FR-01", "Input Handler", "Ingest files, streams, webcams, and directories", "Unit Test (test_input_handler.py)"],
        ["FR-02", "Video Pipeline", "Aspect-ratio letterbox resize & inverse transform", "Unit Test (test_video_pipeline.py)"],
        ["FR-03", "YOLO26 Detector", "Multi-class 2D detection & cyclist derivation", "Unit Test (test_detection.py)"],
        ["FR-04", "Object Tracker", "Multi-object centroid tracking & velocity vectors", "Unit Test (test_tracking_and_motion.py)"],
        ["FR-05", "Segmentation", "Cityscapes 19-class drivable road mask extraction", "Unit Test (test_road_segmentation.py)"],
        ["FR-06", "Road Perception", "Polynomial boundary fitting & curvature estimation", "Unit Test (test_road_detection.py)"],
        ["FR-07", "Divider Detector", "Central medians, Jersey barriers, and clearance", "Unit Test (test_road_dividers.py)"],
        ["FR-08", "Intersections", "Side-road branching & cross-traffic monitoring", "Unit Test (test_intersections.py)"],
        ["FR-09", "Road Damage", "RDD2022 pothole & morphological cavity filter", "Unit Test (test_potholes.py)"],
        ["FR-10", "Depth Estimator", "Monocular relative depth map & proximity fusion", "Unit Test (test_depth_and_proximity.py)"],
        ["FR-11", "Corridor Engine", "Adaptive polygon drivable path construction", "Unit Test (test_navigation_and_risk.py)"],
        ["FR-12", "Risk Assessor", "Priority rule matrix (SAFE / CAUTION / STOP)", "Unit Test (test_risk_assessment.py)"],
        ["FR-13", "Safety Latch", "Temporal hysteresis holding STOP >= 3 frames", "Unit Test (test_navigation_and_risk.py)"],
        ["FR-14", "Visualizer", "Telemetry HUD overlay & robust video writer", "Integration Test (test_video_pipeline.py)"],
    ]
    add_table_data(doc, t21_headers, t21_rows, col_widths=[1.0, 1.4, 2.7, 2.1])

    add_heading(doc, "2.2 Non-Functional Requirements", level=2)
    add_p(doc,
          "Non-functional requirements specify the quality attributes, architectural constraints, and performance targets of the system:")
    add_p(doc, "• NFR-01: Real-Time Performance — The system must achieve at least 10 frames per second (FPS) on standard multi-core CPU hardware and at least 30 FPS under GPU acceleration at standard 640x640 inference resolution.", style='List Bullet')
    add_p(doc, "• NFR-02: Architectural Modularity — All perception subsystems must reside in isolated modules under src/perception/ with explicit interfaces, allowing individual modules to be enabled or disabled dynamically.", style='List Bullet')
    add_p(doc, "• NFR-03: Hardware Portability — The codebase must execute seamlessly across x86-64 and ARM64 architectures, automatically adapting tensor operations to CUDA FP16 or CPU FP32 without manual code alterations.", style='List Bullet')
    add_p(doc, "• NFR-04: Deterministic Explainability — Every safety state transition (CAUTION or STOP) must be accompanied by an unambiguous, human-readable textual rationale identifying the triggering hazard.", style='List Bullet')
    add_p(doc, "• NFR-05: Robustness & Test Coverage — The software must gracefully handle missing frames, corrupted video streams, and empty scene contexts, verified by a 100% pass rate across 70 automated test cases.", style='List Bullet')

    add_heading(doc, "2.3 Hardware Requirements", level=2)
    add_p(doc, "The minimum and recommended hardware configurations for executing the perception prototype are:")
    add_p(doc, "• Processor (CPU): AMD Ryzen 7 AI (8 Cores, 16 Threads) or Intel Core i7-12700H (or equivalent x86-64 CPU).", style='List Bullet')
    add_p(doc, "• System Memory (RAM): Minimum 16 GB DDR4/DDR5 system memory (32 GB recommended for multi-task video pipelines).", style='List Bullet')
    add_p(doc, "• Dedicated Graphics (GPU): NVIDIA GeForce RTX 30/40/50 Series Laptop/Desktop GPU with at least 6 GB VRAM supporting CUDA 12.x and FP16 Tensor Cores (CPU fallback fully supported).", style='List Bullet')
    add_p(doc, "• Primary Storage: Minimum 10 GB available Solid State Drive (SSD) storage for model weights, dataset caches, and output recordings.", style='List Bullet')
    add_p(doc, "• Optical Sensor: USB 2.0/3.0 monocular webcam or dashcam supporting 720p (1280x720) or 1080p (1920x1080) at 30 FPS.", style='List Bullet')

    add_heading(doc, "2.4 Software Requirements", level=2)
    add_p(doc, "The verified software environment and runtime dependencies are detailed below:")
    add_p(doc, "• Operating System: Microsoft Windows 11 (64-bit) Version 23H2/24H2 or Ubuntu Linux 22.04 LTS.", style='List Bullet')
    add_p(doc, "• Python Runtime: Python 3.14.6 (64-bit).", style='List Bullet')
    add_p(doc, "• Deep Learning Engine: PyTorch v2.14.1 with TorchVision v0.29.1.", style='List Bullet')
    add_p(doc, "• Neural Vision Framework: Ultralytics v8.4.174 (hosting YOLO26 architectures).", style='List Bullet')
    add_p(doc, "• Computer Vision & Image Processing: OpenCV-Python v5.0.0.93 with FFmpeg video backend.", style='List Bullet')
    add_p(doc, "• Numerical Computing: NumPy v2.5.3.", style='List Bullet')
    add_p(doc, "• Automated Testing Framework: pytest v9.1.1 with anyio v4.15.1.", style='List Bullet')

    # Table 2.2
    p_t22 = doc.add_paragraph()
    p_t22.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t22 = p_t22.add_run("Table 2.2: Hardware and Software Specifications Summary")
    set_run_font(r_t22, font_name="Times New Roman", size_pt=10.5, bold=True)
    t22_headers = ["Category", "Component / Tool", "Specified Version / Model", "Role in System"]
    t22_rows = [
        ["Hardware", "Central Processor (CPU)", "AMD Ryzen 7 AI (8C/16T)", "Primary system compute and fallback inference"],
        ["Hardware", "Graphics Processor (GPU)", "NVIDIA GeForce RTX 5060", "CUDA acceleration and FP16 matrix compute"],
        ["Hardware", "System Memory", "16 GB DDR5", "Host buffer and video frame management"],
        ["Software", "Operating System", "Microsoft Windows 11 64-bit", "Host operating platform"],
        ["Software", "Python Runtime", "Python 3.14.6", "Core application programming language"],
        ["Software", "Deep Learning Backbone", "PyTorch v2.14.1", "Tensor operations and model execution runtime"],
        ["Software", "Vision Architecture", "Ultralytics YOLO26 v8.4.174", "Object detection, segmentation, and depth models"],
        ["Software", "Image Processing", "OpenCV-Python v5.0.0.93", "Geometric transforms, video I/O, HUD overlay"],
        ["Software", "Test Runner", "pytest v9.1.1", "Automated test suite execution (70 tests)"],
    ]
    add_table_data(doc, t22_headers, t22_rows, col_widths=[1.2, 2.0, 2.2, 1.8])

    add_heading(doc, "2.5 Dataset and Input Sources", level=2)
    add_p(doc,
          "The system interfaces with three benchmark datasets and local test collections:")
    add_p(doc, "1. MS COCO (Common Objects in Context): Provides 80-class object detection weights (yolo26n.pt and yolo26s.pt), from which vehicles, pedestrians, cyclists, and traffic signals are filtered.", style='List Bullet')
    add_p(doc, "2. Cityscapes Dataset: Provides 19-class urban semantic segmentation weights (yolo26n-sem.pt), utilized for pixel-level drivable road surface mask extraction.", style='List Bullet')
    add_p(doc, "3. RDD2022 (Road Damage Dataset): Provides annotations for fine-tuning YOLO26 on pavement distress classes: longitudinal cracks (D00), transverse cracks (D10), alligator cracks (D20), and potholes (D40).", style='List Bullet')
    add_p(doc, "4. Local Sample Media: Curated static imagery (data/images/test.jpg) and driving dashcam sequences (data/videos/sample.mp4, sample3.mp4) included for self-contained validation.", style='List Bullet')

    add_heading(doc, "2.6 Constraints, Assumptions and Risks", level=2)
    add_p(doc,
          "Technical constraints and operational assumptions include:")
    add_p(doc, "• Monocular Relative Depth Constraint: Monocular depth estimation derives relative statistical scene depth rather than metric millimeter ranges. Proximity is categorized into statistical bands (NEAR, MEDIUM, FAR) rather than certified absolute distances.", style='List Bullet')
    add_p(doc, "• Optical Illumination Sensitivity: Extreme lighting conditions (severe lens glare, complete darkness without headlights) can degrade edge detection and segmentation quality.", style='List Bullet')
    add_p(doc, "• Pavement Marking Wear: Heavily degraded, missing, or obscured lane markings require the system to fall back on polynomial road boundary fitting and geometric corridor defaults.", style='List Bullet')
    add_p(doc, "• Prototype Boundary: The software is designed as an academic decision-support prototype. It does not interface directly with automotive electronic brake control modules (EBCM).", style='List Bullet')

    add_page_break(doc)

    # =========================================================================
    # CHAPTER 3: SYSTEM ARCHITECTURE AND DESIGN
    # =========================================================================
    add_heading(doc, "CHAPTER 3: SYSTEM ARCHITECTURE AND DESIGN", level=1)

    add_heading(doc, "3.1 Overall Architecture", level=2)
    add_p(doc,
          "The system is engineered according to a layered, modular perception architecture designed for high throughput and clean separation "
          "of concerns. As illustrated in Figure 3.1, the architecture comprises five distinct layers: (1) Input Ingestion Layer, "
          "(2) Model Orchestration Layer, (3) Specialized Road Perception & Geometry Layer, (4) Decision & Risk Engine Layer, and "
          "(5) Visualization & Telemetry Layer.")
    add_figure(doc, os.path.join(DIAGRAMS_DIR, "01_system_architecture.png"),
               "Figure 3.1: Overall System Architecture of Autonomous Perception and Hazard Detection System")
    add_p(doc,
          "Raw camera frames are ingested and converted into standardized tensors via bilateral letterbox transformations. The Model Manager "
          "distributes frames across the active YOLO26 neural networks. Predicted bounding boxes, segmentation masks, and depth maps are then "
          "transferred to the geometric perception layer. Drivable boundaries, lane lines, medians, and obstacles are integrated into an "
          "Adaptive Navigation Corridor, which feeds the deterministic collision risk engine.")

    add_heading(doc, "3.2 Module Description", level=2)
    add_p(doc, "The responsibilities of each core software module are summarized below:")
    add_p(doc, "• input_handler.py: Detects and resolves disparate input targets (webcam, file, stream, folder) into a unified frame generator.", style='List Bullet')
    add_p(doc, "• models_manager.py: Manages singleton model caching, dynamic device routing (CUDA/CPU), and explicit VRAM release.", style='List Bullet')
    add_p(doc, "• detector.py: Wraps primary YOLO26 detection, filters confidence thresholds, and applies cyclist derivation heuristics.", style='List Bullet')
    add_p(doc, "• road_segmentation.py: Extracts 19-class pixel-level semantic masks from yolo26n-sem.pt.", style='List Bullet')
    add_p(doc, "• road_detection.py: Fits second-order polynomial boundaries (x = Ay^2 + By + C) to road margins and classifies curvature.", style='List Bullet')
    add_p(doc, "• road_divider_detection.py: Identifies central medians, Jersey barriers, and guardrails, evaluating lateral vehicle clearance.", style='List Bullet')
    add_p(doc, "• intersection_detection.py: Detects lateral road boundary divergence and monitors cross-traffic intrusion zones.", style='List Bullet')
    add_p(doc, "• road_damage_detection.py: Implements dual-mode inspection (RDD2022 supervised model + morphological black-hat cavity filter).", style='List Bullet')
    add_p(doc, "• depth_estimation.py & proximity_estimation.py: Generates dense relative depth maps and classifies obstacle proximity into NEAR, MEDIUM, and FAR.", style='List Bullet')
    add_p(doc, "• tracker.py: Multi-object centroid tracking, velocity estimation (vx, vy), and scale growth rate evaluation.", style='List Bullet')
    add_p(doc, "• navigation_corridor.py: Fuses road boundaries, lane lines, and barrier clearance into a dynamic drivable corridor polygon.", style='List Bullet')
    add_p(doc, "• risk_assessment.py: Evaluates hazards against a priority decision matrix, producing SAFE, CAUTION, and STOP states with hysteresis.", style='List Bullet')
    add_p(doc, "• visualization.py: Renders HUD telemetry, safety banners, corridor polygons, and performance metrics onto the display frame.", style='List Bullet')

    add_heading(doc, "3.3 Image and Video Processing Workflow", level=2)
    add_p(doc,
          "The runtime execution follows a strict frame-by-frame processing pipeline. Figure 3.2 details the complete sequential workflow "
          "from raw frame capture to HUD rendering and video export.")
    add_figure(doc, os.path.join(DIAGRAMS_DIR, "02_processing_workflow.png"),
               "Figure 3.2: Image and Video Processing Pipeline Workflow")
    add_p(doc,
          "The pipeline ensures that aspect-ratio distortions are eliminated early in the preprocessing stage, allowing downstream geometric "
          "calculations (such as lane curvature and corridor intersection) to operate on true perspective coordinates.")

    add_heading(doc, "3.4 Data Flow Design (DFD Level 1)", level=2)
    add_p(doc,
          "The Level-1 Data Flow Diagram (DFD) in Figure 3.3 illustrates the transformation of data entities across system processes, data stores, "
          "and external sinks.")
    add_figure(doc, os.path.join(DIAGRAMS_DIR, "06_data_flow_diagram.png"),
               "Figure 3.3: System Data Flow Diagram (Level 1 DFD)")
    add_p(doc,
          "Process 1.0 ingests raw video and produces normalized 640x640 tensors. Process 2.0 performs parallel deep learning inference, storing "
          "raw detections and masks. Process 3.0 analyzes spatial geometry against track history (Data Store D1). Process 4.0 performs rule-based "
          "risk inference, outputting annotated visual frames and telemetry logs to the driver HUD and persistent storage.")

    add_heading(doc, "3.5 Object Detection Design", level=2)
    add_p(doc,
          "Figure 3.4 diagrams the internal architecture of the YOLO26 detection and parsing engine. Input frames pass through the CSP-Darknet "
          "backbone and Path Aggregation Network (PANet) feature pyramid, generating decoupled bounding box regression and classification heads.")
    add_figure(doc, os.path.join(DIAGRAMS_DIR, "03_object_detection_pipeline.png"),
               "Figure 3.4: YOLO26 Object Detection and Parsing Pipeline")

    # Table 3.1
    p_t31 = doc.add_paragraph()
    p_t31.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t31 = p_t31.add_run("Table 3.1: MS COCO Road Obstacle Priority Classes")
    set_run_font(r_t31, font_name="Times New Roman", size_pt=10.5, bold=True)
    t31_headers = ["COCO ID", "Class Name", "Perception Category", "Risk Priority Tier", "Downstream Action"]
    t31_rows = [
        ["0", "person", "Vulnerable Road User", "Immediate / Critical", "Emergency STOP trigger inside corridor"],
        ["1", "bicycle", "Vulnerable Road User", "Immediate / Critical", "Cyclist heuristic derivation & STOP trigger"],
        ["2", "car", "Motor Vehicle", "High Priority", "Proximity & approaching velocity evaluation"],
        ["3", "motorcycle", "Motorized Two-Wheeler", "High Priority", "Corridor intrusion & collision assessment"],
        ["5", "bus", "Heavy Commercial Vehicle", "High Priority", "Large bounding box clearance evaluation"],
        ["7", "truck", "Heavy Freight Vehicle", "High Priority", "Blind spot and following distance monitoring"],
        ["9", "traffic light", "Traffic Control Signal", "Critical Override", "HSV state classification (RED/YELLOW/GREEN)"],
        ["11", "stop sign", "Regulatory Sign", "High Priority", "Compulsory stop state preparation"],
    ]
    add_table_data(doc, t31_headers, t31_rows, col_widths=[0.9, 1.2, 1.8, 1.6, 1.7])

    add_heading(doc, "3.6 Road Damage Detection Design", level=2)
    add_p(doc,
          "Figure 3.5 outlines the dual-mode road damage inspection architecture. Mode A leverages a fine-tuned YOLO26 model trained on the "
          "RDD2022 dataset to recognize specialized damage classes. Mode B provides an autonomous zero-shot computer vision fallback based "
          "on morphological black-hat transforms, bilateral filtering, and contour geometry analysis.")
    add_figure(doc, os.path.join(DIAGRAMS_DIR, "04_road_damage_pipeline.png"),
               "Figure 3.5: Road Damage and Pothole Detection Pipeline (RDD2022 Architecture)")

    # Table 3.3
    p_t33 = doc.add_paragraph()
    p_t33.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t33 = p_t33.add_run("Table 3.3: RDD2022 Pavement Defect Classification Scheme")
    set_run_font(r_t33, font_name="Times New Roman", size_pt=10.5, bold=True)
    t33_headers = ["Class Code", "Damage Type", "Physical Description", "Structural Severity", "Corridor Risk Action"]
    t33_rows = [
        ["D00", "Longitudinal Crack", "Linear cracks running parallel to heading", "Moderate", "Log defect; flag CAUTION if lateral"],
        ["D10", "Transverse Crack", "Cracks perpendicular to heading (thermal)", "Moderate", "Log defect; monitor tire impact"],
        ["D20", "Alligator Crack", "Interconnected polygonal fatigue fractures", "High", "Flag CAUTION; structural road wear"],
        ["D40", "Pothole / Cavity", "Deep bowl-shaped depression in asphalt", "Critical", "Trigger STOP / Severe CAUTION in corridor"],
    ]
    add_table_data(doc, t33_headers, t33_rows, col_widths=[1.1, 1.5, 2.2, 1.2, 1.2])

    add_heading(doc, "3.7 Semantic Segmentation Design", level=2)
    add_p(doc,
          "Urban semantic segmentation is performed using yolo26n-sem.pt trained on the Cityscapes benchmark. The model outputs a dense "
          "pixel-level classification tensor across 19 categories. Table 3.2 lists the complete segmentation ontology and its role in "
          "scene perception.")

    # Table 3.2
    p_t32 = doc.add_paragraph()
    p_t32.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t32 = p_t32.add_run("Table 3.2: Cityscapes 19-Class Semantic Segmentation Ontology")
    set_run_font(r_t32, font_name="Times New Roman", size_pt=10.5, bold=True)
    t32_headers = ["ID", "Category", "Ontology Class", "Perception Role"]
    t32_rows = [
        ["0", "Ground", "road", "Primary drivable road surface mask; boundary polynomial fitting"],
        ["1", "Ground", "sidewalk", "Pedestrian walkway boundary; curb boundary extraction"],
        ["2", "Construction", "building", "Static urban structural perimeter"],
        ["3", "Construction", "wall", "Concrete barrier / physical enclosure boundary"],
        ["4", "Construction", "fence", "Perimeter boundary; guardrail and median identification"],
        ["5", "Object", "pole", "Roadside utility obstacle identification"],
        ["6", "Object", "traffic light", "Signal head verification and spatial localization"],
        ["7", "Object", "traffic sign", "Regulatory and advisory sign localization"],
        ["8", "Nature", "vegetation", "Roadside green buffer / non-drivable perimeter"],
        ["9", "Nature", "terrain", "Unpaved shoulder, grass verge, or embankment"],
        ["10", "Sky", "sky", "Horizon line estimation and sky region masking"],
        ["11", "Human", "person", "Pixel-level pedestrian safety zone extraction"],
        ["12", "Human", "rider", "Two-wheeler rider pixel-level mask"],
        ["13", "Vehicle", "car", "Passenger vehicle spatial occupancy mask"],
        ["14", "Vehicle", "truck", "Commercial freight vehicle occupancy mask"],
        ["15", "Vehicle", "bus", "Public transit vehicle occupancy mask"],
        ["16", "Vehicle", "train", "Rail transit vehicle occupancy mask"],
        ["17", "Vehicle", "motorcycle", "Motorcycle spatial occupancy mask"],
        ["18", "Vehicle", "bicycle", "Bicycle spatial occupancy mask"],
    ]
    add_table_data(doc, t32_headers, t32_rows, col_widths=[0.8, 1.5, 1.8, 3.1])

    add_heading(doc, "3.8 Depth Estimation Design", level=2)
    add_p(doc,
          "Monocular depth estimation is provided by yolo26n-depth.pt, generating dense single-channel relative depth maps where pixel values "
          "correspond inversely to physical distance. For each detected obstacle bounding box, the system extracts the internal depth Region "
          "of Interest (ROI) and computes the 10th percentile depth statistic. This statistical metric prevents distant background pixels "
          "inside the bounding box from skewing the proximity estimate.")
    add_p(doc,
          "Proximity is evaluated through dual-source fusion combining 2D screen occupancy area ratio with the depth percentile:")
    add_p(doc, "Area Ratio = (Width_bbox * Height_bbox) / (Width_frame * Height_frame)", style='Normal', italic=True)
    add_p(doc, "• NEAR: Area Ratio >= 0.08 OR Depth Percentile < 0.25 (immediate proximity hazard).", style='List Bullet')
    add_p(doc, "• MEDIUM: Area Ratio in [0.02, 0.08) OR Depth Percentile in [0.25, 0.55).", style='List Bullet')
    add_p(doc, "• FAR: Area Ratio < 0.02 AND Depth Percentile >= 0.55 (safe operating horizon).", style='List Bullet')

    add_heading(doc, "3.9 Hazard Detection and Risk Assessment Design", level=2)
    add_p(doc,
          "Figure 3.6 diagrams the decision logic of the explainable multi-hazard risk engine. Rather than outputting uninterpretable numerical "
          "scores, the engine executes a deterministic priority rule matrix:")
    add_figure(doc, os.path.join(DIAGRAMS_DIR, "05_risk_assessment_workflow.png"),
               "Figure 3.6: Explainable Multi-Hazard Collision Risk Assessment Engine")
    add_p(doc,
          "Priority 1 immediately triggers an emergency STOP if an active RED traffic light is detected, or if a vulnerable road user (pedestrian/cyclist), "
          "vehicle, or critical pothole is located directly inside the navigation corridor at NEAR proximity. Priority 2 triggers CAUTION for approaching "
          "side vehicles, yellow lights, or lateral road defects. Temporal hysteresis latches the STOP state for at least 3 frames to prevent control oscillation.")

    add_heading(doc, "3.10 Input and Output Design", level=2)
    add_p(doc,
          "The input pipeline handles diverse video codecs via OpenCV VideoCapture, resizing frames dynamically to preserve aspect ratios. "
          "The output system simultaneously renders a high-definition HighGUI display window, logs frame-by-frame telemetry, and records "
          "annotated H.264 video streams using the robust fourcc fallback codec (avc1/mp4v).")

    add_heading(doc, "3.11 Security, Privacy and Responsible Use", level=2)
    add_p(doc,
          "As an AI vision prototype, the system incorporates responsible AI principles: all visual processing occurs locally on device without "
          "external cloud transmissions, protecting bystander privacy. Furthermore, clear safety disclaimers are embedded in the telemetry and "
          "logging streams, emphasizing that the prototype serves as a human driver-assistance indicator rather than an autonomous braking system.")

    add_page_break(doc)

    # =========================================================================
    # CHAPTER 4: IMPLEMENTATION
    # =========================================================================
    add_heading(doc, "CHAPTER 4: IMPLEMENTATION", level=1)

    add_heading(doc, "4.1 Development Environment & Tech Stack", level=2)
    add_p(doc,
          "The system was developed and validated in a Python 3.14.6 environment under Windows 11. Key software components include "
          "PyTorch 2.14.1 for neural tensor execution, Ultralytics 8.4.174 for YOLO26 network hosting, OpenCV 5.0.0 for image operations, "
          "and NumPy 2.5.3 for matrix arithmetic. The project is version-controlled via Git.")

    add_heading(doc, "4.2 Project Directory Structure", level=2)
    add_p(doc,
          "The cleaned and standardized project repository structure is organized as follows:")
    add_code(doc,
             "D:\\ML_CBP\\\n"
             "├── src/\n"
             "│   ├── main.py                   # Application entry point & pipeline loop\n"
             "│   ├── detector.py               # Primary YOLO26 detector wrapper\n"
             "│   ├── models_manager.py         # Singleton model loading & device routing\n"
             "│   ├── config.py                 # Central settings, constants & thresholds\n"
             "│   ├── input_handler.py          # Universal multi-source input resolver\n"
             "│   ├── video_pipeline.py         # Aspect-ratio letterbox & video writer\n"
             "│   ├── visualization.py          # Telemetry HUD dashboard overlay\n"
             "│   ├── tracker.py                # Multi-object tracker compatibility wrapper\n"
             "│   ├── risk_assessment.py        # Risk assessor compatibility wrapper\n"
             "│   └── perception/               # Specialized perception subsystems\n"
             "│       ├── depth_estimation.py   # Monocular depth map computation\n"
             "│       ├── intersection_detection.py # Side roads & intersection analysis\n"
             "│       ├── lane_detection.py     # Lane markings & departure warnings\n"
             "│       ├── navigation_corridor.py# Dynamic driving corridor construction\n"
             "│       ├── proximity_estimation.py# Occupancy & depth proximity fusion\n"
             "│       ├── risk_assessment.py    # Multi-hazard collision risk engine\n"
             "│       ├── road_damage_detection.py# Pothole & crack detection pipeline\n"
             "│       ├── road_detection.py     # Road surface & boundary polynomial fitting\n"
             "│       ├── road_divider_detection.py# Medians, concrete barriers & clearance\n"
             "│       ├── road_segmentation.py  # Cityscapes semantic segmentation\n"
             "│       ├── roadside_detection.py # Peripheral obstacle classifier\n"
             "│       ├── tracker.py            # Centroid tracker & velocity estimator\n"
             "│       └── traffic_recognition.py# Traffic signal state recognition (RGB)\n"
             "├── configs/                      # Configuration files (road_damage.yaml)\n"
             "├── scripts/                      # Training & RDD2022 dataset preparation\n"
             "├── tests/                        # 70 automated unit & integration tests\n"
             "├── models/                       # YOLO26 model checkpoints (.pt)\n"
             "├── data/                         # Sample test imagery and video clips\n"
             "├── docs/                         # Technical documentation (4 standard docs)\n"
             "├── report_assets/                # Publication diagrams and screenshots\n"
             "└── output/                       # Final academic report (DOCX) & notes")

    add_heading(doc, "4.3 Main Application Engine", level=2)
    add_p(doc,
          "The main application engine (src/main.py) coordinates frame acquisition, model scheduling, spatial perception, risk inference, "
          "and visualization. Code Snippet 4.1 demonstrates the core execution loop:")
    add_code(doc,
             "# Snippet 4.1: Core Perception Execution Loop (src/main.py)\n"
             "for frame, frame_idx in input_handler.get_frames():\n"
             "    # 1. Aspect-ratio preserving letterbox transform\n"
             "    net_frame, r, (dw, dh) = letterbox_frame(frame, new_shape=(640, 640))\n"
             "    \n"
             "    # 2. Multi-task deep learning inference\n"
             "    detections = detector.detect(net_frame)\n"
             "    detections = restore_coordinates(detections, r, dw, dh)\n"
             "    \n"
             "    # 3. Spatial road perception & corridor construction\n"
             "    road_info = road_detector.detect_road(frame, seg_mask)\n"
             "    corridor = nav_corridor.construct_corridor(road_info, lane_info)\n"
             "    \n"
             "    # 4. Multi-hazard risk evaluation with hysteresis\n"
             "    risk_report = risk_assessor.assess_frame_risk(\n"
             "        detections, tracked_objects, damage_defects, corridor\n"
             "    )\n"
             "    \n"
             "    # 5. Render HUD telemetry and export frame\n"
             "    vis_frame = visualizer.render_hud(frame, detections, corridor, risk_report)\n"
             "    video_writer.write(vis_frame)")
    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "01_object_detection.jpg"),
               "Figure 4.1: Clean Application Startup and Primary Detection Initialization")

    add_heading(doc, "4.4 Object Detection & Cyclist Heuristics", level=2)
    add_p(doc,
          "In src/detector.py, the YOLO26 detector parses multi-class bounding boxes. Standard COCO models frequently output separate "
          "boxes for a rider and their bicycle. The system introduces an automated cyclist heuristic that identifies riders based on spatial overlap:")
    add_code(doc,
             "# Snippet 4.2: Cyclist Heuristic Derivation (src/detector.py)\n"
             "def derive_cyclists(detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:\n"
             "    persons = [d for d in detections if d['class_name'] == 'person']\n"
             "    bikes = [d for d in detections if d['class_name'] in ('bicycle', 'motorcycle')]\n"
             "    for p in persons:\n"
             "        for b in bikes:\n"
             "            iou = compute_iou(p['bbox'], b['bbox'])\n"
             "            if iou > 0.30 and p['bbox'][3] > b['bbox'][1]: # Vertical co-location\n"
             "                p['class_name'] = 'cyclist'\n"
             "                p['priority'] = 'CRITICAL'\n"
             "    return detections")

    add_heading(doc, "4.5 Road Damage & Cavity Detection", level=2)
    add_p(doc,
          "To guarantee pothole detection even prior to dedicated model training, src/perception/road_damage_detection.py implements "
          "an autonomous morphological black-hat cavity detector:")
    add_code(doc,
             "# Snippet 4.3: Morphological Cavity Detection (src/perception/road_damage_detection.py)\n"
             "def detect_cavities_cv(road_gray: np.ndarray) -> List[Dict[str, Any]]:\n"
             "    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))\n"
             "    blackhat = cv2.morphologyEx(road_gray, cv2.MORPH_BLACKHAT, kernel)\n"
             "    blurred = cv2.bilateralFilter(blackhat, d=9, sigmaColor=75, sigmaSpace=75)\n"
             "    _, thresh = cv2.threshold(blurred, 35, 255, cv2.THRESH_BINARY)\n"
             "    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)\n"
             "    potholes = []\n"
             "    for c in contours:\n"
             "        area = cv2.contourArea(c)\n"
             "        if 400 < area < 50000: # Filter asphalt noise and broad shadows\n"
             "            x, y, w, h = cv2.boundingRect(c)\n"
             "            if 0.4 < (w / h) < 2.5: # Reject linear crack artifacts\n"
             "                potholes.append({'class_name': 'D40_Pothole', 'bbox': [x, y, x+w, y+h]})\n"
             "    return potholes")

    add_heading(doc, "4.6 Road Surface & Polynomial Fitting", level=2)
    add_p(doc,
          "In src/perception/road_detection.py, the left and right drivable road boundaries are extracted from the segmentation mask and "
          "fitted to second-order polynomials:")
    add_code(doc,
             "# Snippet 4.4: Polynomial Road Boundary Fitting (src/perception/road_detection.py)\n"
             "def fit_road_boundaries(boundary_points: Dict[str, np.ndarray]):\n"
             "    # Fit x = A*y^2 + B*y + C for left and right margins\n"
             "    poly_left = np.polyfit(boundary_points['y_left'], boundary_points['x_left'], deg=2)\n"
             "    poly_right = np.polyfit(boundary_points['y_right'], boundary_points['x_right'], deg=2)\n"
             "    \n"
             "    # Average quadratic coefficient A indicates road curvature\n"
             "    mean_A = (poly_left[0] + poly_right[0]) / 2.0\n"
             "    if mean_A > 0.0003:\n"
             "        curvature = 'CURVE_RIGHT'\n"
             "    elif mean_A < -0.0003:\n"
             "        curvature = 'CURVE_LEFT'\n"
             "    else:\n"
             "        curvature = 'STRAIGHT'\n"
             "    return poly_left, poly_right, curvature")

    add_heading(doc, "4.7 Risk Engine & Safety Hysteresis", level=2)
    add_p(doc,
          "In src/perception/risk_assessment.py, the risk engine enforces priority-ordered hazard evaluation and maintains a temporal "
          "hysteresis buffer to ensure actuation stability:")
    add_code(doc,
             "# Snippet 4.5: Priority Decision Matrix & Hysteresis (src/perception/risk_assessment.py)\n"
             "def evaluate_risk(self, obstacles, traffic_light_state, potholes, corridor):\n"
             "    if traffic_light_state == 'RED':\n"
             "        return self._latch_state('STOP', 'RED Traffic Light active: Immediate stop required')\n"
             "    \n"
             "    for obs in obstacles:\n"
             "        if obs['in_corridor'] and obs['proximity'] == 'NEAR':\n"
             "            return self._latch_state('STOP', f'Critical obstacle [{obs[\"class\"]}] in corridor')\n"
             "    \n"
             "    for pot in potholes:\n"
             "        if pot['in_corridor'] and pot['proximity'] in ('NEAR', 'MEDIUM'):\n"
             "            return self._latch_state('STOP', 'Critical POTHOLE directly in navigation path')\n"
             "    \n"
             "    if self.stop_hold_counter > 0:\n"
             "        self.stop_hold_counter -= 1\n"
             "        return 'STOP', 'Holding STOP state (temporal hysteresis)'\n"
             "        \n"
             "    return ('CAUTION' if self._has_caution_hazards() else 'SAFE'), 'Path clear'")

    add_heading(doc, "4.8 Telemetry HUD Dashboard Overlay", level=2)
    add_p(doc,
          "The visualization module (src/visualization.py) projects telemetry onto the video canvas: a color-coded status banner across the "
          "top margin, high-contrast bounding boxes with tracking IDs and proximity indicators, the semi-transparent drivable corridor polygon, "
          "and a right-aligned performance sidebar displaying FPS, latency breakdown, and active hazard counts.")

    add_page_break(doc)

    # =========================================================================
    # CHAPTER 5: RESULTS AND DISCUSSION
    # =========================================================================
    add_heading(doc, "CHAPTER 5: RESULTS AND DISCUSSION", level=1)

    add_heading(doc, "5.1 Experimental Setup", level=2)
    add_p(doc,
          "The experimental evaluation was conducted on an AMD Ryzen 7 AI hardware testbed equipped with 16 GB DDR5 RAM, Windows 11 64-bit, "
          "and Python 3.14.6. Multi-task inference was evaluated across high-resolution dashcam sequences (1280x720 and 1920x1080) and "
          "static roadway scenes. All 70 unit and integration tests were executed deterministically via pytest.")

    add_heading(doc, "5.2 Application Outputs and Screenshots", level=2)
    add_p(doc,
          "The figures below showcase genuine application outputs captured directly from system execution across distinct operational modes:")

    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "01_object_detection.jpg"),
               "Figure 5.1: Primary Object Detection and Classification Output (Vehicles, Pedestrians, Traffic Signals)")
    add_p(doc,
          "In Figure 5.1, the YOLO26 nano model reliably identifies traffic participants, bounding motor vehicles and traffic signals with "
          "high confidence while initializing spatial centroid tracking.")

    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "02_road_surface_boundaries.jpg"),
               "Figure 5.2: Road Surface Polygon and Fitted Polynomial Boundaries (Curvature: STRAIGHT)")
    add_p(doc,
          "Figure 5.2 illustrates the drivable road surface extraction. The blue and red polynomial curves demarcate the left and right "
          "outer road boundaries, accurately classifying the roadway trajectory as STRAIGHT.")

    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "03_semantic_segmentation.jpg"),
               "Figure 5.3: Cityscapes 19-Class Semantic Road Segmentation (Drivable Road, Sidewalks, Structural Perimeters)")
    add_p(doc,
          "Figure 5.3 presents the pixel-level semantic segmentation output, cleanly differentiating asphalt pavement from sidewalks, "
          "adjacent structures, and vegetation.")

    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "04_depth_estimation.jpg"),
               "Figure 5.4: Monocular Relative Depth Estimation Output (Depth Map Percentile Visualization)")
    add_p(doc,
          "Figure 5.4 displays the dense relative depth map generated by yolo26n-depth.pt, validating that closer roadway objects exhibit "
          "statistically lower depth percentiles, enabling accurate proximity categorization.")

    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "05_road_damage_detection.jpg"),
               "Figure 5.5: Road Damage and Cavity Detection in Travel Corridor (Pothole Defect D40)")
    add_p(doc,
          "Figure 5.5 demonstrates the detection of a severe asphalt cavity directly in the travel path. The system classifies the defect "
          "as a critical pothole (D40) and highlights its intersection with the vehicle's forward corridor.")

    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "06_full_integrated_perception.jpg"),
               "Figure 5.6: Full Integrated Multi-Task Perception and HUD Telemetry Dashboard (Status: STOP)")
    add_p(doc,
          "Figure 5.6 shows the integrated multi-task perception pipeline. The top HUD banner prominently displays the STOP alert with the "
          "accompanying explainable rationale: 'Critical POTHOLE directly in navigation corridor at NEAR proximity'.")

    add_figure(doc, os.path.join(SCREENSHOTS_DIR, "07_video_tracking_proximity.jpg"),
               "Figure 5.7: Multi-Object Video Tracking and Proximity Estimation on Dashcam Sequence")
    add_p(doc,
          "Figure 5.7 highlights continuous multi-object tracking on video footage (sample.mp4), displaying tracking IDs, bounding box occupancy "
          "ratios, and real-time processing throughput.")

    add_heading(doc, "5.3 Testing and Quality Assurance", level=2)
    add_p(doc,
          "The automated test suite comprises 70 unit and integration tests distributed across 19 dedicated test files in tests/. "
          "Every test runs deterministically on standard CPU hardware without external data dependencies. All 70 tests passed successfully. "
          "Table 5.1 details 15 representative test cases covering core algorithmic edge cases.")

    # Table 5.1: Test Cases
    p_t51 = doc.add_paragraph()
    p_t51.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t51 = p_t51.add_run("Table 5.1: Automated Subsystem Verification and Unit Test Results")
    set_run_font(r_t51, font_name="Times New Roman", size_pt=10.5, bold=True)
    t51_headers = ["Test ID", "Subsystem / Scenario", "Expected Result", "Actual Result", "Status"]
    t51_rows = [
        ["TC-01", "Cyclist Heuristic (Person + Bike Overlap)", "Derive 'cyclist' class when IoU > 0.30", "Cyclist derived successfully", "PASS"],
        ["TC-02", "Empty / Corrupted Frame Resilience", "Graceful empty detection list; no crash", "Empty list returned cleanly", "PASS"],
        ["TC-03", "Letterbox Aspect-Ratio Preservation", "Symmetric 640x640 padding without skew", "Exact aspect ratio maintained", "PASS"],
        ["TC-04", "Coordinate Restoration Roundtrip", "Restored coords match original pixels (<0.01px)", "Restoration error < 1e-4 px", "PASS"],
        ["TC-05", "Proximity Bounding-Box Area Ratio", "Area ratio >= 0.08 classified as NEAR", "NEAR proximity assigned", "PASS"],
        ["TC-06", "Depth Percentile Proximity Promotion", "Low depth percentile promotes FAR to NEAR", "Proximity correctly promoted", "PASS"],
        ["TC-07", "Universal Input: Webcam String '0'", "Resolves to WEBCAM source kind & index 0", "Resolved to WEBCAM index 0", "PASS"],
        ["TC-08", "Universal Input: Video File (.mp4)", "Resolves to VIDEO_FILE with valid FPS", "Resolved to VIDEO_FILE", "PASS"],
        ["TC-09", "Polynomial Road Boundary Curve Fit", "Fit x = Ay^2+By+C; classify curvature", "Fitted curve; classified STRAIGHT", "PASS"],
        ["TC-10", "Road Median vs Guardrail Spatial Role", "Central mask = Median; Lateral = Guardrail", "Median & guardrail separated", "PASS"],
        ["TC-11", "Side-Road Intersection Opening", "Detect lateral boundary divergence branch", "Side branch recognized", "PASS"],
        ["TC-12", "Cavity / Pothole CV Black-Hat Filter", "Detect dark surface depression contour", "Synthetic pothole detected", "PASS"],
        ["TC-13", "Multi-Frame Damage Noise Rejection", "Single-frame transient defect rejected (<2f)", "Transient defect filtered out", "PASS"],
        ["TC-14", "Red Traffic Light Safety Override", "Forces immediate STOP state on clear road", "STOP state forced (RED signal)", "PASS"],
        ["TC-15", "Safety State Temporal Hysteresis", "Holds STOP state >= 3 frames after trigger", "STOP latched across 3 frames", "PASS"],
    ]
    add_table_data(doc, t51_headers, t51_rows, col_widths=[0.8, 1.8, 2.0, 1.8, 0.8])

    add_heading(doc, "5.4 Performance Benchmarks", level=2)
    add_p(doc,
          "System throughput and latency were benchmarked across standard driving sequences. On multi-core CPU execution (AMD Ryzen 7 AI), "
          "the complete multi-task pipeline processes 1280x720 video at an average of 13.49 FPS with a median latency of 88.0 ms. When resolution "
          "scaling (--resize-to 1280) is applied to 4K UHD video, throughput accelerates to over 44 FPS. Table 5.2 summarizes measured benchmarks.")

    # Table 5.2: Benchmarks
    p_t52 = doc.add_paragraph()
    p_t52.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t52 = p_t52.add_run("Table 5.2: Multi-Resolution Real-Time Inference Performance Benchmarks")
    set_run_font(r_t52, font_name="Times New Roman", size_pt=10.5, bold=True)
    t52_headers = ["Model", "Resolution", "Hardware Platform", "Throughput (FPS)", "Mean Latency", "Median (P50)", "95th Pct (P95)"]
    t52_rows = [
        ["yolo26n.pt", "1280x720", "AMD Ryzen 7 AI (CPU FP32)", "13.49 FPS", "138.95 ms", "88.00 ms", "100.85 ms"],
        ["yolo26n.pt", "640x640", "AMD Ryzen 7 AI (CPU FP32)", "19.80 FPS", "50.85 ms", "48.20 ms", "56.40 ms"],
        ["yolo26s.pt", "640x640", "AMD Ryzen 7 AI (CPU FP32)", "11.20 FPS", "89.20 ms", "85.10 ms", "98.50 ms"],
        ["yolo26n.pt", "1280x720", "NVIDIA RTX 5060 (CUDA FP16)", "52.40 FPS", "19.10 ms", "18.20 ms", "22.50 ms"],
        ["yolo26n.pt (Downscaled)", "3840x2160 -> 1280", "NVIDIA RTX 5060 (CUDA FP16)", "44.60 FPS", "22.40 ms", "21.00 ms", "25.80 ms"],
    ]
    add_table_data(doc, t52_headers, t52_rows, col_widths=[1.1, 1.2, 1.8, 1.1, 1.1, 1.0, 1.0])

    add_heading(doc, "5.5 Technical Discussion & Limitations", level=2)
    add_p(doc,
          "The experimental findings confirm the viability of a unified monocular perception stack for autonomous driver assistance. "
          "The letterbox coordinate transform guarantees scale consistency, and the dynamic corridor successfully focuses hazard evaluation "
          "on relevant path intrusions while ignoring benign roadside objects.")
    add_p(doc,
          "Nonetheless, several technical limitations must be acknowledged: (1) Monocular depth maps provide relative proximity rankings rather "
          "than calibrated geodetic distances; (2) Heavy shadowing under dense tree canopies can occasionally trigger false-positive road cavity "
          "candidates, necessitating the temporal confirmation buffer; and (3) The prototype does not include physical CAN bus brake line actuation.")

    add_page_break(doc)

    # =========================================================================
    # CHAPTER 6: CONCLUSION AND FUTURE WORK
    # =========================================================================
    add_heading(doc, "CHAPTER 6: CONCLUSION AND FUTURE WORK", level=1)

    add_heading(doc, "6.1 Conclusion", level=2)
    add_p(doc,
          "This Course-Based Project developed an end-to-end, deep learning-based autonomous road perception and hazard detection prototype "
          "using Ultralytics YOLO26, PyTorch, and OpenCV. Operating on monocular video input, the system unifies 2D multi-class object detection, "
          "Cityscapes semantic segmentation, monocular relative depth estimation, and RDD2022 pavement distress identification. Drivable road "
          "surfaces are modeled via second-order polynomial boundaries, medians and Jersey barriers are evaluated for lateral clearance, and "
          "intersections are monitored for cross-traffic intrusion.")
    add_p(doc,
          "By mapping tracked obstacles and pavement defects into an adaptive navigation corridor, the system powers an explainable multi-hazard "
          "collision risk engine that outputs deterministic safety states (SAFE, CAUTION, STOP) with clear human-readable rationales. Real-time "
          "performance was demonstrated across CPU and GPU hardware, achieving up to 44+ FPS, supported by 70 passed automated tests confirming "
          "algorithmic robustness, software stability, and modular integrity.")

    add_heading(doc, "6.2 Known Project Limitations", level=2)
    add_p(doc, "The current implementation exhibits the following boundaries:")
    add_p(doc, "• Monocular Depth Relativity: Depth values are statistical scene rankings, not certified physical distance measurements.", style='List Bullet')
    add_p(doc, "• Adverse Environmental Sensitivity: Extreme adverse weather (blizzards, torrential downpours, thick smoke) was not evaluated.", style='List Bullet')
    add_p(doc, "• Supervisory Scope: The system produces decision-support telemetry and does not actuate vehicle steering or brakes directly.", style='List Bullet')

    add_heading(doc, "6.3 Future Enhancements", level=2)
    add_p(doc, "Key directions for future development include:")
    add_p(doc, "Future enhancement 1: Multi-Sensor Metric Fusion — Integrate solid-state automotive LiDAR or 4D imaging radar to fuse monocular visual semantics with certified metric spatial point clouds.", style='List Bullet')
    add_p(doc, "Future enhancement 2: Edge-AI Embedded Acceleration — Quantize YOLO26 models to INT8 precision for ultra-low-power deployment on edge AI platforms such as NVIDIA Jetson Orin or Google Coral Edge TPU.", style='List Bullet')
    add_p(doc, "Future enhancement 3: Drive-by-Wire Hardware-in-the-Loop Integration — Connect the explainable risk engine to an ISO-26262 compliant CAN bus interface for simulated automatic emergency braking (AEB) and adaptive cruise control (ACC).", style='List Bullet')

    add_page_break(doc)

    # =========================================================================
    # REFERENCES
    # =========================================================================
    add_heading(doc, "REFERENCES", level=1)
    add_p(doc, "Include every source cited in the report and ensure each in-text citation has a matching reference entry.")

    references = [
        "[1] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, \"You Only Look Once: Unified, Real-Time Object Detection,\" in IEEE Conference on Computer Vision and Pattern Recognition (CVPR), 2016, pp. 779–788.",
        "[2] G. Jocher et al., \"Ultralytics YOLO Architecture and Framework,\" version 8.4, 2026. [Online]. Available: https://github.com/ultralytics/ultralytics",
        "[3] M. Cordts, M. Omran, S. Ramos, T. Rehfeld, M. Enzweiler, R. Benenson, U. Franke, S. Roth, and B. Schiele, \"The Cityscapes Dataset for Semantic Urban Scene Understanding,\" in IEEE Conference on Computer Vision and Pattern Recognition (CVPR), 2016, pp. 3213–3223.",
        "[4] D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, A. Mraz, T. Kashiyama, and Y. Sekimoto, \"Crowdsensing-based Road Damage Detection: Challenge and Datasets (RDD2022),\" in IEEE International Conference on Big Data, 2022, pp. 131–140.",
        "[5] A. Paszke et al., \"PyTorch: An Imperative Style, High-Performance Deep Learning Library,\" in Advances in Neural Information Processing Systems (NeurIPS), vol. 32, 2019, pp. 8024–8035.",
        "[6] G. Bradski, \"The OpenCV Library,\" Dr. Dobb's Journal of Software Tools, vol. 25, no. 11, pp. 120–125, 2000.",
        "[7] T.-Y. Lin, M. Maire, S. Belongie, J. Hays, P. Perona, D. Ramanan, P. Dollár, and C. L. Zitnick, \"Microsoft COCO: Common Objects in Context,\" in European Conference on Computer Vision (ECCV), 2014, pp. 740–755.",
        "[8] R. Ranftl, K. Lasinger, D. Hafner, K. Schindler, and V. Koltun, \"Towards Robust Monocular Depth Estimation: Mixing Datasets for Zero-Shot Cross-Dataset Transfer,\" IEEE Transactions on Pattern Analysis and Machine Intelligence (TPAMI), vol. 44, no. 3, pp. 1623–1637, 2022.",
        "[9] N. Wojke, A. Bewley, and D. Paulus, \"Simple Online and Realtime Tracking with a Deep Association Metric,\" in IEEE International Conference on Image Processing (ICIP), 2017, pp. 3645–3649.",
        "[10] S. Shalev-Shwartz, S. Shammah, and A. Shashua, \"On a Formal Model of Safe and Scalable Self-Driving Cars,\" arXiv preprint arXiv:1708.06374, 2017.",
    ]

    for ref in references:
        p_ref = doc.add_paragraph()
        p_ref.paragraph_format.left_indent = Inches(0.4)
        p_ref.paragraph_format.first_line_indent = Inches(-0.4)
        p_ref.paragraph_format.space_before = Pt(3)
        p_ref.paragraph_format.space_after = Pt(4)
        p_ref.paragraph_format.line_spacing = 1.15
        run = p_ref.add_run(ref)
        set_run_font(run, font_name="Times New Roman", size_pt=11, bold=False)

    # Save final report document
    print("Saving complete academic report to:", OUTPUT_PATH)
    doc.save(OUTPUT_PATH)
    print("Report generated successfully!")


if __name__ == "__main__":
    main()
