"""
Generate high-quality PowerPoint (.pptx) deck for Autonomous Navigation Perception Project.
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    COLOR_DARK = RGBColor(15, 23, 42)      # Slate 900
    COLOR_PRIMARY = RGBColor(14, 116, 144)  # Cyan 700
    COLOR_ACCENT = RGBColor(2, 132, 199)   # Sky 600
    COLOR_TEXT = RGBColor(30, 41, 59)      # Slate 800
    COLOR_MUTED = RGBColor(100, 116, 139)  # Slate 500
    COLOR_BG = RGBColor(248, 250, 252)     # Slate 50
    COLOR_CARD = RGBColor(255, 255, 255)   # White
    COLOR_BORDER = RGBColor(226, 232, 240) # Slate 200

    def add_header(slide, title_text, category_text="AUTONOMOUS NAVIGATION PERCEPTION [YOLO26]"):
        # Category Tracker
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.4))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(10)
        p_cat.font.bold = True
        p_cat.font.color.rgb = COLOR_PRIMARY

        # Action Title
        t_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(11.7), Inches(0.8))
        tf = t_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = COLOR_DARK

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    blank_layout = prs.slide_layouts[6]
    s1 = prs.slides.add_slide(blank_layout)

    # Background card
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = COLOR_DARK
    bg.line.fill.background()

    # Title box
    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(3.8))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "ACADEMIC CAPSTONE PROJECT DEFENSE 2026"
    p0.font.size = Pt(13)
    p0.font.bold = True
    p0.font.color.rgb = RGBColor(56, 189, 248) # Cyan 400
    p0.space_after = Pt(12)

    p1 = tf.add_paragraph()
    p1.text = "Deep Learning-Based Real-Time Object Detection\nfor Autonomous Navigation Systems"
    p1.font.size = Pt(36)
    p1.font.bold = True
    p1.font.color.rgb = RGBColor(255, 255, 255)
    p1.space_after = Pt(14)

    p2 = tf.add_paragraph()
    p2.text = "Ultralytics YOLO26 Upgrade: Monocular Obstacle Detection, Multi-Object Kinematics,\nRoad Segmentation, RDD2022 Pothole Tracking, and Explainable Safety Risk Arbitration"
    p2.font.size = Pt(15)
    p2.font.color.rgb = RGBColor(203, 213, 225) # Slate 300
    p2.space_after = Pt(24)

    p3 = tf.add_paragraph()
    p3.text = "Target Hardware: AMD Ryzen 7 AI (CPU Fallback) + NVIDIA GeForce RTX 5060 | Verified with 114 Automated Unit Tests"
    p3.font.size = Pt(12)
    p3.font.color.rgb = RGBColor(148, 163, 184)

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT & MOTIVATION
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "Problem Statement: The Monocular Perception Challenge in Autonomous ADAS")

    # 3 Cards Layout
    cards_data = [
        ("The Multi-Sensor Cost Barrier", 
         "Standard Level-4 autonomous vehicles rely heavily on multi-sensor arrays (3D LiDAR, RADAR, Stereo Cameras) costing $10,000–$50,000+. This introduces high deployment friction for mass-market Advanced Driver Assistance Systems (ADAS).",
         "HIGH SENSOR HARDWARE COST"),
        ("Monocular Vision Bottlenecks",
         "Optical cameras are inexpensive and ubiquitous but suffer from severe optical degradation: scale ambiguity (lack of metric depth), non-uniform aspect ratio distortions, transient shadow false alarms, and high memory thrashing on 4K streams.",
         "OPTICAL & KINEMATIC CHALLENGES"),
        ("Our Core Contribution",
         "A complete 8-stage perception pipeline leveraging Ultralytics YOLO26, ByteTrack 2D image-plane kinematics, single-pass semantic mask sharing, multi-frame temporal pothole tracking, and an explainable risk arbitration arbiter.",
         "SYSTEM LEVEL CONTRIBUTION")
    ]

    for i, (title, desc, tag) in enumerate(cards_data):
        x = Inches(0.8 + i * 3.95)
        card = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.8), Inches(3.8), Inches(5.0))
        card.fill.solid()
        card.fill.fore_color.rgb = COLOR_CARD
        card.line.color.rgb = COLOR_BORDER

        tb = s2.shapes.add_textbox(x + Inches(0.3), Inches(2.1), Inches(3.2), Inches(4.4))
        tf = tb.text_frame
        tf.word_wrap = True

        ptag = tf.paragraphs[0]
        ptag.text = tag
        ptag.font.size = Pt(10)
        ptag.font.bold = True
        ptag.font.color.rgb = COLOR_PRIMARY
        ptag.space_after = Pt(8)

        ptit = tf.add_paragraph()
        ptit.text = title
        ptit.font.size = Pt(16)
        ptit.font.bold = True
        ptit.font.color.rgb = COLOR_DARK
        ptit.space_after = Pt(14)

        pdesc = tf.add_paragraph()
        pdesc.text = desc
        pdesc.font.size = Pt(12)
        pdesc.font.color.rgb = COLOR_TEXT

    # =========================================================================
    # SLIDE 3: SYSTEM ARCHITECTURE
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "Perception System Architecture & 8-Stage Pipeline Flow")

    arch_img = "D:\\ML_CBP\\report_assets\\diagrams\\01_system_architecture.png"
    if os.path.exists(arch_img):
        s3.shapes.add_picture(arch_img, Inches(0.8), Inches(1.8), width=Inches(7.2))

    # Architecture Explanation Card on Right
    tb_arch = s3.shapes.add_textbox(Inches(8.3), Inches(1.8), Inches(4.2), Inches(5.0))
    tf_arch = tb_arch.text_frame
    tf_arch.word_wrap = True

    p = tf_arch.paragraphs[0]
    p.text = "CORE ARCHITECTURAL PILLARS"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(10)

    pillars = [
        ("1. Zero-Distortion Letterboxing", "Maintains exact native aspect ratios for 4K UHD, 1080p, and vertical 9:16 inputs with affine coordinate inverse restoration."),
        ("2. Single-Pass Semantic Mask Sharing", "Executes yolo26n-sem.pt once; raw semantic class mask is directly shared with the divider and median detector, slashing latency by 50%."),
        ("3. Kinematic Multi-Object Tracking", "ByteTrack integration calculates image-plane velocities (vx, vy in px/frame), speed, and scale-growth rate."),
        ("4. Zero-Copy HUD Blending", "Localized sub-array ROI slice blending replaces full-canvas copying, eliminating 99.4% of memory bandwidth overhead on 4K video.")
    ]

    for p_tit, p_desc in pillars:
        pt = tf_arch.add_paragraph()
        pt.text = p_tit
        pt.font.size = Pt(13)
        pt.font.bold = True
        pt.font.color.rgb = COLOR_DARK

        pd = tf_arch.add_paragraph()
        pd.text = p_desc
        pd.font.size = Pt(11)
        pd.font.color.rgb = COLOR_MUTED
        pd.space_after = Pt(8)

    # =========================================================================
    # SLIDE 4: YOLO26 DETECTOR & KINEMATIC TRACKING
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "Object Detection & Kinematic Tracking: Ultralytics YOLO26 + ByteTrack")

    det_img = "D:\\ML_CBP\\report_assets\\screenshots\\01_object_detection.jpg"
    if os.path.exists(det_img):
        s4.shapes.add_picture(det_img, Inches(0.8), Inches(1.8), width=Inches(6.4))

    tb_det = s4.shapes.add_textbox(Inches(7.5), Inches(1.8), Inches(5.0), Inches(5.0))
    tf_det = tb_det.text_frame
    tf_det.word_wrap = True

    p = tf_det.paragraphs[0]
    p.text = "DEEP LEARNING & KINEMATIC DYNAMICS"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(10)

    points_det = [
        ("Ultralytics YOLO26 Architecture", "Fine-tuned anchor-free detection heads with progressive downsampling. Wrapped in torch.inference_mode() with automated warm-up inference to eliminate JIT latency spikes."),
        ("2D Image-Plane Velocity Vectors (vx, vy)", "Computes instantaneous horizontal and vertical centroid displacement over time delta dt: vx = dx/dt, vy = dy/dt, speed = sqrt(vx^2 + vy^2)."),
        ("Approaching vs. Receding Differentiation", "Evaluates bounding box scale growth ratio: Area_t / Area_{t-1}. Ratios > 1.22 indicate closing distance (elevated hazard); ratios < 0.82 indicate receding traffic."),
        ("Vulnerable Road User (VRU) Elevation", "Dynamically derives 'cyclist' when a person box exhibits >40% spatial overlap with a bicycle/motorcycle for specialized safety arbitration.")
    ]

    for ptit, pdesc in points_det:
        pt = tf_det.add_paragraph()
        pt.text = ptit
        pt.font.size = Pt(13)
        pt.font.bold = True
        pt.font.color.rgb = COLOR_DARK

        pd = tf_det.add_paragraph()
        pd.text = pdesc
        pd.font.size = Pt(11)
        pd.font.color.rgb = COLOR_MUTED
        pd.space_after = Pt(8)

    # =========================================================================
    # SLIDE 5: ROAD GEOMETRY & NAVIGATION CORRIDOR
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "Road Surface Segmentation, Divider Clearance & Adaptive Driving Corridor")

    seg_img = "D:\\ML_CBP\\report_assets\\screenshots\\02_road_surface_boundaries.jpg"
    if os.path.exists(seg_img):
        s5.shapes.add_picture(seg_img, Inches(0.8), Inches(1.8), width=Inches(6.4))

    tb_seg = s5.shapes.add_textbox(Inches(7.5), Inches(1.8), Inches(5.0), Inches(5.0))
    tf_seg = tb_seg.text_frame
    tf_seg.word_wrap = True

    p = tf_seg.paragraphs[0]
    p.text = "ROAD GEOMETRY & CORRIDOR EXTRACTION"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(10)

    points_seg = [
        ("Single-Pass Semantic Mask Reuse", "RoadDetector runs yolo26n-sem.pt once to output asphalt and boundary contours. RoadDividerDetector reuses this exact mask to segment medians and guardrails with zero duplicate inference."),
        ("Adaptive Driving Corridor (Cyan Polygon)", "Dynamically constructs a driving corridor polygon by fusing detected lane lines with asphalt boundary edges, applying a 15 px clearance buffer from solid central medians."),
        ("Multi-Source Fallback Hierarchy", "If lane lines are faded or absent, the corridor automatically falls back to semantic asphalt boundaries. If segmentation confidence is degraded, a vanishing-point perspective trapezoid is constructed."),
        ("Lane Departure Monitoring", "Calculates lateral offset from lane centerline, raising real-time warnings: CENTERED, DEPARTING_LEFT, or DEPARTING_RIGHT.")
    ]

    for ptit, pdesc in points_seg:
        pt = tf_seg.add_paragraph()
        pt.text = ptit
        pt.font.size = Pt(13)
        pt.font.bold = True
        pt.font.color.rgb = COLOR_DARK

        pd = tf_seg.add_paragraph()
        pd.text = pdesc
        pd.font.size = Pt(11)
        pd.font.color.rgb = COLOR_MUTED
        pd.space_after = Pt(8)

    # =========================================================================
    # SLIDE 6: ROAD DAMAGE & POTHOLE TRACKING
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "Structural Road Defect Localization: RDD2022 Standards & Temporal Filtering")

    dmg_img = "D:\\ML_CBP\\report_assets\\screenshots\\05_road_damage_detection.jpg"
    if os.path.exists(dmg_img):
        s6.shapes.add_picture(dmg_img, Inches(0.8), Inches(1.8), width=Inches(6.4))

    tb_dmg = s6.shapes.add_textbox(Inches(7.5), Inches(1.8), Inches(5.0), Inches(5.0))
    tf_dmg = tb_dmg.text_frame
    tf_dmg.word_wrap = True

    p = tf_dmg.paragraphs[0]
    p.text = "ROAD DEFECT TAXONOMY & TEMPORAL FILTERING"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(10)

    points_dmg = [
        ("RDD2022 International Defect Standard", "Classifies asphalt defects into D00 (Longitudinal Cracks), D10 (Transverse Cracks), D20 (Alligator Fatigue Cracks), and D40 (Structural Potholes)."),
        ("Contrast-Limited Adaptive Equalization (CLAHE)", "Applies CLAHE on localized 8x8 tiles with contrast slope clipping (2.5) across the lower 60% road ROI, preventing overexposure and shadow washouts."),
        ("TemporalDamageTracker (2-Frame Persistence)", "Unlike naive detectors, defects must match active tracks within 65 px Euclidean distance across at least 2 consecutive frames before confirmation, eliminating shadow/oil-spill false alarms."),
        ("3-Tier Path Relation Assessment", "Categorizes confirmed defects into INSIDE_DRIVING_PATH (immediate evasion/STOP), NEAR_DRIVING_PATH (advisory caution), and OUTSIDE_DRIVING_PATH (monitoring).")
    ]

    for ptit, pdesc in points_dmg:
        pt = tf_dmg.add_paragraph()
        pt.text = ptit
        pt.font.size = Pt(13)
        pt.font.bold = True
        pt.font.color.rgb = COLOR_DARK

        pd = tf_dmg.add_paragraph()
        pd.text = pdesc
        pd.font.size = Pt(11)
        pd.font.color.rgb = COLOR_MUTED
        pd.space_after = Pt(8)

    # =========================================================================
    # SLIDE 7: EXPLAINABLE RISK ARBITER & DECISION LOGIC
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    add_header(s7, "Explainable Multi-Hazard Risk Arbiter & Safety Decision Matrix")

    hud_img = "D:\\ML_CBP\\report_assets\\screenshots\\06_full_integrated_perception.jpg"
    if os.path.exists(hud_img):
        s7.shapes.add_picture(hud_img, Inches(0.8), Inches(1.8), width=Inches(6.4))

    tb_risk = s7.shapes.add_textbox(Inches(7.5), Inches(1.8), Inches(5.0), Inches(5.0))
    tf_risk = tb_risk.text_frame
    tf_risk.word_wrap = True

    p = tf_risk.paragraphs[0]
    p.text = "TRANSPARENT COLLISION RISK ARBITRATION"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(10)

    points_risk = [
        ("Hierarchical Status Arbitration", "Evaluates all perception inputs to enforce the hierarchy: STOP > CAUTION > SAFE. Every decision includes a transparent, human-readable rationale displayed on the HUD."),
        ("Red Traffic Light Override", "HSV color-space analysis classifies illuminated traffic signal housings. Detected RED states immediately act as an absolute override, setting the system status to STOP."),
        ("Kinematic Hazard Weighting", "Vehicles inside the corridor are evaluated by velocity: approaching vehicles (closing distance) trigger STOP, while receding vehicles (traffic moving ahead) are downgraded to CAUTION."),
        ("Safety Hysteresis Filter", "Prevents high-frequency alarm flickering by requiring 3 consecutive clean frames before transitioning from STOP or CAUTION back to SAFE.")
    ]

    for ptit, pdesc in points_risk:
        pt = tf_risk.add_paragraph()
        pt.text = ptit
        pt.font.size = Pt(13)
        pt.font.bold = True
        pt.font.color.rgb = COLOR_DARK

        pd = tf_risk.add_paragraph()
        pd.text = pdesc
        pd.font.size = Pt(11)
        pd.font.color.rgb = COLOR_MUTED
        pd.space_after = Pt(8)

    # =========================================================================
    # SLIDE 8: EMPIRICAL BENCHMARKS (TABLE)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    add_header(s8, "Empirical System Performance & Latency Benchmarks")

    tb_bench = s8.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf_bench = tb_bench.text_frame
    tf_bench.word_wrap = True

    p = tf_bench.paragraphs[0]
    p.text = "HARDWARE TESTBED: AMD Ryzen 7 AI (CPU Fallback, FP32) | Target: NVIDIA GeForce RTX 5060 (8GB VRAM) | 16GB RAM"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(14)

    # Table layout
    rows = 7
    cols = 3
    table_shape = s8.shapes.add_table(rows, cols, Inches(0.8), Inches(2.4), Inches(11.7), Inches(4.2))
    table = table_shape.table

    table.columns[0].width = Inches(4.5)
    table.columns[1].width = Inches(3.6)
    table.columns[2].width = Inches(3.6)

    table_data = [
        ("Execution Metric", "Run A: 1080p Full HD (sample3.mp4)", "Run B: 4K UHD Skip-4 (sample2.mp4)"),
        ("Native Input Resolution", "1920 x 1080 @ 59.94 FPS", "3840 x 2160 @ 30.0 FPS (114.2 MB)"),
        ("Total Frames Executed", "976 frames", "1,143 frames"),
        ("Total Execution Time", "76.22 seconds", "44.75 seconds"),
        ("Average Processing Speed", "12.81 FPS (CPU Fallback)", "25.54 FPS (CPU Skip-4)"),
        ("Median (P50) Latency", "60.75 ms / frame", "57.31 ms / frame"),
        ("95th Percentile (P95) Latency", "69.82 ms / frame", "82.52 ms / frame")
    ]

    for r_idx, row in enumerate(table_data):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(11)
            if r_idx == 0:
                p.font.bold = True
                p.font.color.rgb = RGBColor(255, 255, 255)
                cell.fill.solid()
                cell.fill.fore_color.rgb = COLOR_DARK
            else:
                p.font.color.rgb = COLOR_TEXT
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(241, 245, 249) if r_idx % 2 == 1 else RGBColor(255, 255, 255)

    # =========================================================================
    # SLIDE 9: VERIFICATION & TESTING (114 TESTS)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    add_header(s9, "Automated Verification Suite: 114 Passing Unit Tests (100% Pass Rate across 27 Test Suites)")

    test_cards = [
        ("Video, GUI & Mobile Ingestion (21 Tests)",
         "Validates zero-distortion letterboxing across 4K and portrait (9:16), iPhone HEIC/HEIF decoding, EXIF orientation transposition, Desktop Control Center GUI flag synthesis, media validation, and live thumbnail extraction.",
         "tests/test_video_pipeline.py\ntests/test_input_handler.py\ntests/test_gui_launcher.py\ntests/test_validate_media.py"),
        ("Perception Contracts & Blocked Lanes (11 Tests)",
         "Validates central perception data contracts, ground-contact footprint derivation, stationary lane obstruction classification, and alternative evasive corridor candidate availability.",
         "tests/test_data_contract.py\ntests/test_blocked_lane_intelligence.py\ntests/test_data_contract_and_roadside.py"),
        ("Road Geometry & BEV Radar (12 Tests)",
         "Validates single-pass semantic mask sharing, drivable road boundary polynomial fitting, road curvature estimation, top-down Bird's-Eye-View (BEV) IPM projection, and metric range rings.",
         "tests/test_road_detection.py\ntests/test_road_dividers.py\ntests/test_bev_projection.py"),
        ("Damage, Kinematics & Risk Arbiter (22 Tests)",
         "Validates TemporalDamageTracker 2-frame persistence, transient shadow rejection, RDD2022 3-tier path relation, red traffic light override, safety hysteresis (3 clean frames), and explainable rationale formatting.",
         "tests/test_damage_temporal_tracking.py\ntests/test_navigation_and_risk.py\ntests/test_tracking_and_motion.py")
    ]

    for i, (title, desc, files) in enumerate(test_cards):
        row = i // 2
        col = i % 2
        x = Inches(0.8 + col * 5.95)
        y = Inches(1.8 + row * 2.55)

        card = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(5.75), Inches(2.35))
        card.fill.solid()
        card.fill.fore_color.rgb = COLOR_CARD
        card.line.color.rgb = COLOR_BORDER

        tb = s9.shapes.add_textbox(x + Inches(0.25), y + Inches(0.2), Inches(5.25), Inches(1.95))
        tf = tb.text_frame
        tf.word_wrap = True

        ptit = tf.paragraphs[0]
        ptit.text = title
        ptit.font.size = Pt(13)
        ptit.font.bold = True
        ptit.font.color.rgb = COLOR_DARK
        ptit.space_after = Pt(4)

        pdesc = tf.add_paragraph()
        pdesc.text = desc
        pdesc.font.size = Pt(10)
        pdesc.font.color.rgb = COLOR_TEXT
        pdesc.space_after = Pt(4)

        pfile = tf.add_paragraph()
        pfile.text = files
        pfile.font.size = Pt(9)
        pfile.font.color.rgb = COLOR_PRIMARY

    # =========================================================================
    # SLIDE 10: CONCLUSION & FUTURE SCOPE
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    add_header(s10, "Technical Governance, Ethical Declarations & Future Research Scope")

    tb_conc = s10.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf_conc = tb_conc.text_frame
    tf_conc.word_wrap = True

    p = tf_conc.paragraphs[0]
    p.text = "TECHNICAL HONESTY & ETHICAL ACADEMIC DECLARATIONS"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(8)

    statements = [
        ("1. Relative Proximity vs. Certified LiDAR Ranging",
         "The monocular depth pipeline outputs ordinal proximity categories (NEAR, MEDIUM, FAR) and directional depth trends (approaching, receding). It is designed as an explainable driver-assistance advisory metric, not a replacement for certified 3D automotive LiDAR rangefinding."),
        ("2. Driver Advisory State vs. ISO-26262 Brake Actuation",
         "Safety states (SAFE, CAUTION, STOP) represent transparent perception alerts to prevent driver cognitive overload. They do not constitute an ISO-26262 certified drive-by-wire autonomous brake controller."),
        ("3. Future Research & Expansion Scope",
         "Key future enhancements include: (a) Multi-sensor Extended Kalman Filter (EKF) fusion with 77 GHz automotive mmWave RADAR, (b) TensorRT INT8 quantization for embedded deployment on NVIDIA Jetson Orin Nano, and (c) V2X cooperative perception.")
    ]

    for stit, sdesc in statements:
        pt = tf_conc.add_paragraph()
        pt.text = stit
        pt.font.size = Pt(13)
        pt.font.bold = True
        pt.font.color.rgb = COLOR_DARK

        pd = tf_conc.add_paragraph()
        pd.text = sdesc
        pd.font.size = Pt(11)
        pd.font.color.rgb = COLOR_TEXT
        pd.space_after = Pt(10)

    # Save presentation
    output_path = "D:\\ML_CBP\\Autonomous_Navigation_Perception_Defense_Deck.pptx"
    prs.save(output_path)
    print(f"Presentation successfully created at: {output_path}")

if __name__ == "__main__":
    create_deck()
