"""
Builds the final submission-ready Course-Based Project (CBP) Academic Report
by populating 'CBP Sample report.docx' into 'output/CBP_Report_Final.docx'.

Preserves the exact font ('Times New Roman'), heading hierarchies, styles,
page layout, margins, college crest images, preliminary pages, and tables.
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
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


def add_formatted_p(parent, text="", style='Normal', font_name="Times New Roman", size_pt=12,
                    bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=6,
                    line_spacing=1.15):
    """Appends a cleanly styled paragraph to a document or cell."""
    p = parent.add_paragraph(style=style)
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing

    if text:
        run = p.add_run(text)
        set_run_font(run, font_name=font_name, size_pt=size_pt, bold=bold, italic=italic)
    return p


def add_heading_p(parent, text, level=1):
    """Adds a heading paragraph with proper Times New Roman hierarchy."""
    if level == 1:
        p = parent.add_paragraph(style='Heading 1')
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        set_run_font(run, font_name="Times New Roman", size_pt=16, bold=True, color_rgb=RGBColor(17, 24, 39))
    elif level == 2:
        p = parent.add_paragraph(style='Heading 2')
        p.paragraph_format.space_before = Pt(10)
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


def add_figure_with_caption(parent, image_path, fig_num_caption, width_inches=5.6):
    """Inserts a centered image with an IEEE standard figure caption beneath it."""
    if os.path.exists(image_path):
        p_img = parent.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(8)
        p_img.paragraph_format.space_after = Pt(4)
        run_img = p_img.add_run()
        run_img.add_picture(image_path, width=Inches(width_inches))

        p_cap = parent.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        p_cap.paragraph_format.keep_with_next = False
        run_cap = p_cap.add_run(fig_num_caption)
        set_run_font(run_cap, font_name="Times New Roman", size_pt=10.5, bold=False, italic=True, color_rgb=RGBColor(55, 65, 81))
    else:
        print(f"Warning: Image file not found: {image_path}")


def add_code_block(parent, code_text):
    """Formats a block of code using monospace Consolas font in a neat box."""
    p = parent.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.right_indent = Inches(0.3)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.05

    # XML borders for code box
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:left w:val="single" w:sz="18" w:space="8" w:color="3B82F6"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F3F4F6"/>')
    pPr.append(shd)

    run = p.add_run(code_text)
    set_run_font(run, font_name="Consolas", size_pt=9.5, color_rgb=RGBColor(31, 41, 55))


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets cell internal padding."""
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
    """Fills table cell with background color."""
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


def main():
    print("Loading template from:", TEMPLATE_PATH)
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
    doc.paragraphs[24].text = ""  # remove instructional text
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

    # Table 0: Student details in Certificate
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

    # Table 1: Signatures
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
    doc.paragraphs[43].text = ""  # remove instructional text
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

    # 5. Update Table of Contents (Paragraphs 47 to 61)
    doc.paragraphs[61].text = ""  # remove note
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
    # Replace existing TOC placeholder paragraphs
    for i in range(48, 61):
        doc.paragraphs[i].text = ""

    p_toc_base = doc.paragraphs[48]
    p_toc_base.text = ""
    for title, page in toc_entries:
        p_ent = doc.paragraphs[48].insert_paragraph_before()
        p_ent.paragraph_format.line_spacing = 1.15
        p_ent.paragraph_format.space_after = Pt(2)
        r_t = p_ent.add_run(title)
        set_run_font(r_t, font_name="Times New Roman", size_pt=11, bold=not title.startswith("   "))
        r_dots = p_ent.add_run(" " + "." * max(2, int((55 - len(title)) * 1.5)) + " ")
        set_run_font(r_dots, font_name="Times New Roman", size_pt=10, color_rgb=RGBColor(156, 163, 175))
        r_p = p_ent.add_run(page)
        set_run_font(r_p, font_name="Times New Roman", size_pt=11, bold=True)

    # 6. Update List of Figures (Paragraphs 63 to 69)
    doc.paragraphs[64].text = ""  # remove instructional text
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

    # 7. Update List of Tables (Paragraphs 71 to 76)
    doc.paragraphs[72].text = ""  # remove instructional text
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

    print("Preliminary pages updated successfully.")

    # Save initial progress
    doc.save(OUTPUT_PATH)
    print("Saved preliminary pass to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
