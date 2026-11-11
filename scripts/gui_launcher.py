"""
Autonomous Road Perception and Hazard Detection System [YOLO26]
Interactive Desktop Control Center & GUI Launcher.

Provides a graphical interface to browse, inspect, and evaluate any video or photo,
toggle individual perception layers, and launch evaluation benchmarks.
"""

import sys
import os
import subprocess
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

BASE_DIR = Path(__file__).resolve().parent.parent
PYTHON_EXE = BASE_DIR / ".venv" / "Scripts" / "python.exe"
if not PYTHON_EXE.exists():
    PYTHON_EXE = Path(sys.executable)

# Modern Dark Theme Palette
BG_DARK = "#090d16"
BG_CARD = "#131b2e"
BG_INPUT = "#1e293b"
TEXT_MAIN = "#f8fafc"
TEXT_MUTED = "#94a3b8"
ACCENT_CYAN = "#06b6d4"
ACCENT_GREEN = "#10b981"
ACCENT_AMBER = "#f59e0b"
ACCENT_RED = "#ef4444"
BORDER_COLOR = "#334155"


class AutonomousPerceptionGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Autonomous Road Perception Control Center [YOLO26]")
        self.root.geometry("880x720")
        self.root.minsize(780, 640)
        self.root.configure(bg=BG_DARK)

        self.selected_file = tk.StringVar(value=str(BASE_DIR / "data" / "videos" / "sample3.mp4"))
        self.chk_lanes = tk.BooleanVar(value=True)
        self.chk_road = tk.BooleanVar(value=True)
        self.chk_dividers = tk.BooleanVar(value=True)
        self.chk_intersections = tk.BooleanVar(value=True)
        self.chk_damage = tk.BooleanVar(value=True)
        self.chk_bev = tk.BooleanVar(value=True)
        self.chk_true_size = tk.BooleanVar(value=True)
        self.chk_headless = tk.BooleanVar(value=False)
        self.model_choice = tk.StringVar(value="yolo26n.pt")
        self.conf_threshold = tk.DoubleVar(value=0.35)

        self.active_proc = None

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        # Header Banner
        header = tk.Frame(self.root, bg=BG_CARD, padx=20, pady=16, highlightbackground=BORDER_COLOR, highlightthickness=1)
        header.pack(fill="x", side="top")

        lbl_badge = tk.Label(header, text="● ACADEMIC RESEARCH PROTOTYPE", font=("Segoe UI", 9, "bold"), fg=ACCENT_CYAN, bg=BG_CARD)
        lbl_badge.pack(anchor="w")

        lbl_title = tk.Label(header, text="Autonomous Road Perception & Hazard Detection System", font=("Segoe UI", 16, "bold"), fg=TEXT_MAIN, bg=BG_CARD)
        lbl_title.pack(anchor="w", pady=(2, 0))

        lbl_sub = tk.Label(header, text="12-Layer Scene Understanding • Bird's-Eye-View Radar • Multi-Resolution Decoupling", font=("Segoe UI", 10), fg=TEXT_MUTED, bg=BG_CARD)
        lbl_sub.pack(anchor="w")

        # Main Body Container
        main_frame = tk.Frame(self.root, bg=BG_DARK, padx=20, pady=14)
        main_frame.pack(fill="both", expand=True)

        # 1. Media Source Selection Card
        src_card = tk.LabelFrame(main_frame, text=" 📁 Media Source Selection (Videos, Photos, or Live Streams) ", font=("Segoe UI", 10, "bold"), fg=ACCENT_CYAN, bg=BG_CARD, padx=14, pady=12, highlightbackground=BORDER_COLOR, highlightthickness=1)
        src_card.pack(fill="x", pady=(0, 10))

        # Horizontal Split: Left controls + Right Thumbnail Preview
        src_split = tk.Frame(src_card, bg=BG_CARD)
        src_split.pack(fill="x")

        src_left = tk.Frame(src_split, bg=BG_CARD)
        src_left.pack(side="left", fill="both", expand=True)

        file_row = tk.Frame(src_left, bg=BG_CARD)
        file_row.pack(fill="x")

        self.txt_path = tk.Entry(file_row, textvariable=self.selected_file, font=("Segoe UI", 10), bg=BG_INPUT, fg=TEXT_MAIN, insertbackground=TEXT_MAIN, highlightbackground=BORDER_COLOR, highlightthickness=1)
        self.txt_path.pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=4)

        btn_browse = tk.Button(file_row, text="Browse Any File...", font=("Segoe UI", 9, "bold"), bg=ACCENT_CYAN, fg="#000", padx=14, pady=3, relief="flat", cursor="hand2", command=self._browse_file)
        btn_browse.pack(side="right")

        # Preset Quick Pick Row
        preset_row = tk.Frame(src_left, bg=BG_CARD)
        preset_row.pack(fill="x", pady=(8, 0))

        tk.Label(preset_row, text="Quick Presets:", font=("Segoe UI", 9), fg=TEXT_MUTED, bg=BG_CARD).pack(side="left", padx=(0, 8))

        presets = [
            ("Highway Video", "data/videos/sample3.mp4"),
            ("Pothole Hazard", "data/images/pothole_hazard.jpg"),
            ("Curved Road", "data/images/curved_road.jpg"),
            ("Intersection", "data/images/intersection.jpg"),
            ("Night Scene", "data/images/night_scene.jpg"),
            ("Webcam Live", "0")
        ]
        for name, rel_path in presets:
            btn_p = tk.Button(preset_row, text=name, font=("Segoe UI", 8), bg=BG_INPUT, fg=TEXT_MAIN, padx=6, pady=2, relief="flat", cursor="hand2", command=lambda p=rel_path: self._set_preset(p))
            btn_p.pack(side="left", padx=2)

        # Technical Metadata Banner
        self.lbl_file_meta = tk.Label(src_left, text="", font=("Segoe UI", 9, "bold"), fg=ACCENT_CYAN, bg=BG_CARD)
        self.lbl_file_meta.pack(anchor="w", pady=(8, 0))

        # Right Preview Box
        preview_box = tk.Frame(src_split, bg=BG_INPUT, width=180, height=100, highlightbackground=BORDER_COLOR, highlightthickness=1)
        preview_box.pack(side="right", padx=(14, 0))
        preview_box.pack_propagate(False)

        self.lbl_thumb = tk.Label(preview_box, text="Media\nPreview", font=("Segoe UI", 8), fg=TEXT_MUTED, bg=BG_INPUT)
        self.lbl_thumb.pack(fill="both", expand=True)
        self._current_thumb = None

        # 2. Perception Layers & Controls Card
        ctrl_card = tk.LabelFrame(main_frame, text=" ⚙️ Perception Layers & Sizing Configuration ", font=("Segoe UI", 10, "bold"), fg=ACCENT_CYAN, bg=BG_CARD, padx=14, pady=10, highlightbackground=BORDER_COLOR, highlightthickness=1)
        ctrl_card.pack(fill="x", pady=(0, 10))

        grid_frame = tk.Frame(ctrl_card, bg=BG_CARD)
        grid_frame.pack(fill="x")

        # Checkboxes - Row 0
        c1 = tk.Checkbutton(grid_frame, text="Lane Boundaries & Curves [L]", variable=self.chk_lanes, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c1.grid(row=0, column=0, sticky="w", padx=8, pady=3)

        c2 = tk.Checkbutton(grid_frame, text="Road Surface Segment [R]", variable=self.chk_road, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c2.grid(row=0, column=1, sticky="w", padx=8, pady=3)

        c3 = tk.Checkbutton(grid_frame, text="Dividers & Medians", variable=self.chk_dividers, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c3.grid(row=0, column=2, sticky="w", padx=8, pady=3)

        c4 = tk.Checkbutton(grid_frame, text="Side Roads & Junctions", variable=self.chk_intersections, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c4.grid(row=0, column=3, sticky="w", padx=8, pady=3)

        # Checkboxes - Row 1
        c5 = tk.Checkbutton(grid_frame, text="Pothole Damage [D]", variable=self.chk_damage, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c5.grid(row=1, column=0, sticky="w", padx=8, pady=3)

        c6 = tk.Checkbutton(grid_frame, text="Bird's-Eye-View (BEV) Radar", variable=self.chk_bev, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c6.grid(row=1, column=1, sticky="w", padx=8, pady=3)

        c7 = tk.Checkbutton(grid_frame, text="True-to-Size (1:1 Native)", variable=self.chk_true_size, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c7.grid(row=1, column=2, sticky="w", padx=8, pady=3)

        c8 = tk.Checkbutton(grid_frame, text="Headless (Bench/Save Only)", variable=self.chk_headless, font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_CARD, selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN)
        c8.grid(row=1, column=3, sticky="w", padx=8, pady=3)

        # 3. Primary Execution Actions
        action_bar = tk.Frame(main_frame, bg=BG_DARK)
        action_bar.pack(fill="x", pady=(0, 6))

        btn_run = tk.Button(action_bar, text="▶ START PERCEPTION PIPELINE", font=("Segoe UI", 11, "bold"), bg=ACCENT_GREEN, fg="#000", padx=20, pady=8, relief="flat", cursor="hand2", command=self._start_pipeline)
        btn_run.pack(side="left", fill="x", expand=True, padx=(0, 6))

        btn_dash = tk.Button(action_bar, text="📊 Evaluation Dashboard", font=("Segoe UI", 10, "bold"), bg=ACCENT_CYAN, fg="#000", padx=14, pady=8, relief="flat", cursor="hand2", command=self._open_dashboard)
        btn_dash.pack(side="left", padx=4)

        btn_all = tk.Button(action_bar, text="⚡ Run All 5 Scenarios", font=("Segoe UI", 10), bg=BG_INPUT, fg=TEXT_MAIN, padx=12, pady=8, relief="flat", cursor="hand2", command=self._run_all_scenarios)
        btn_all.pack(side="left", padx=4)

        btn_tests = tk.Button(action_bar, text="✓ Run 104 Tests", font=("Segoe UI", 10), bg=BG_INPUT, fg=TEXT_MAIN, padx=12, pady=8, relief="flat", cursor="hand2", command=self._run_tests)
        btn_tests.pack(side="left", padx=(4, 0))

        # 3b. Academic Defense & Asset Quick Tools
        doc_bar = tk.Frame(main_frame, bg=BG_DARK)
        doc_bar.pack(fill="x", pady=(0, 10))

        btn_health = tk.Button(doc_bar, text="🩺 Health Check", font=("Segoe UI", 9, "bold"), bg=BG_CARD, fg=ACCENT_GREEN, padx=10, pady=4, relief="flat", cursor="hand2", highlightbackground=BORDER_COLOR, highlightthickness=1, command=self._run_health_check)
        btn_health.pack(side="left", padx=(0, 4))

        btn_diag = tk.Button(doc_bar, text="🔍 Inspect Media", font=("Segoe UI", 9, "bold"), bg=BG_CARD, fg=ACCENT_CYAN, padx=10, pady=4, relief="flat", cursor="hand2", highlightbackground=BORDER_COLOR, highlightthickness=1, command=self._inspect_media)
        btn_diag.pack(side="left", padx=4)

        btn_batch = tk.Button(doc_bar, text="📦 Batch Process Folder", font=("Segoe UI", 9, "bold"), bg=BG_CARD, fg=ACCENT_AMBER, padx=10, pady=4, relief="flat", cursor="hand2", highlightbackground=BORDER_COLOR, highlightthickness=1, command=self._run_batch_folder)
        btn_batch.pack(side="left", padx=4)

        btn_pdf = tk.Button(doc_bar, text="📄 Research Paper (PDF)", font=("Segoe UI", 9), bg=BG_CARD, fg=TEXT_MAIN, padx=10, pady=4, relief="flat", cursor="hand2", highlightbackground=BORDER_COLOR, highlightthickness=1, command=self._open_pdf)
        btn_pdf.pack(side="left", padx=4)

        btn_ppt = tk.Button(doc_bar, text="📊 Defense Deck (PPTX)", font=("Segoe UI", 9), bg=BG_CARD, fg=TEXT_MAIN, padx=10, pady=4, relief="flat", cursor="hand2", highlightbackground=BORDER_COLOR, highlightthickness=1, command=self._open_ppt)
        btn_ppt.pack(side="left", padx=4)

        btn_viva = tk.Button(doc_bar, text="🎙️ Viva Q&A Guide", font=("Segoe UI", 9), bg=BG_CARD, fg=TEXT_MAIN, padx=10, pady=4, relief="flat", cursor="hand2", highlightbackground=BORDER_COLOR, highlightthickness=1, command=self._open_viva)
        btn_viva.pack(side="left", padx=4)

        btn_folder = tk.Button(doc_bar, text="📁 Open Output Folder", font=("Segoe UI", 9), bg=BG_CARD, fg=TEXT_MAIN, padx=10, pady=4, relief="flat", cursor="hand2", highlightbackground=BORDER_COLOR, highlightthickness=1, command=self._open_output_folder)
        btn_folder.pack(side="left", padx=4)

        # 4. Console Log Output Box
        log_frame = tk.LabelFrame(main_frame, text=" 💻 Real-Time Execution Console & Telemetry ", font=("Segoe UI", 9, "bold"), fg=TEXT_MUTED, bg=BG_CARD, padx=10, pady=8, highlightbackground=BORDER_COLOR, highlightthickness=1)
        log_frame.pack(fill="both", expand=True)

        self.txt_log = tk.Text(log_frame, bg="#050811", fg="#a5f3fc", font=("Consolas", 9), wrap="word", insertbackground=TEXT_MAIN)
        self.txt_log.pack(side="left", fill="both", expand=True)

        scroll = tk.Scrollbar(log_frame, command=self.txt_log.yview)
        scroll.pack(side="right", fill="y")
        self.txt_log.config(yscrollcommand=scroll.set)

        self._log("System initialized. Select a file or preset, customize perception layers, and click START.")
        self._log(f"Working Directory: {BASE_DIR}")
        self._log(f"Python Interpreter: {PYTHON_EXE}")
        self._update_meta(self.selected_file.get())

    def _log(self, text: str):
        self.txt_log.insert(tk.END, text + "\n")
        self.txt_log.see(tk.END)

    def _update_meta(self, path: str):
        if not path:
            self.lbl_file_meta.config(text="")
            return
        if path == "0" or path.isdigit():
            self.lbl_file_meta.config(text="📹 Live Stream: Laptop / USB Webcam Device Index " + path)
            return
        p = Path(path)
        if not p.exists():
            self.lbl_file_meta.config(text=f"⚠️ File not found: {p.name}")
            return
        size_mb = p.stat().st_size / (1024 * 1024)
        ext = p.suffix.lower()
        if ext in (".mp4", ".avi", ".mov", ".mkv", ".webm", ".ts", ".m4v"):
            try:
                import cv2
                cap = cv2.VideoCapture(str(p))
                w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
                total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                dur = total / fps if total > 0 and fps > 0 else 0
                cap.release()
                self.lbl_file_meta.config(text=f"🎥 Video: {w}x{h} @ {fps:.1f} FPS | Duration: {dur:.1f}s ({total} frames) | Size: {size_mb:.2f} MB")
            except Exception:
                self.lbl_file_meta.config(text=f"🎥 Video: {p.name} ({size_mb:.2f} MB)")
        elif ext in (".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".tiff"):
            try:
                from src.video_pipeline import read_image_robust
                img = read_image_robust(str(p))
                if img is not None:
                    h, w = img.shape[:2]
                    self.lbl_file_meta.config(text=f"📸 Photo: {w}x{h} ({w/max(1,h):.2f}:1 aspect) | Size: {size_mb:.2f} MB | Format: {ext.upper().lstrip('.')}")
                else:
                    self.lbl_file_meta.config(text=f"📸 Photo: {p.name} ({size_mb:.2f} MB)")
            except Exception:
                self.lbl_file_meta.config(text=f"📸 Photo: {p.name} ({size_mb:.2f} MB)")
        else:
            self.lbl_file_meta.config(text=f"📄 Media: {p.name} ({size_mb:.2f} MB)")

        self._update_thumbnail(path)

    def _update_thumbnail(self, path: str):
        """Generates and displays a thumbnail preview of the selected media."""
        try:
            from PIL import Image, ImageTk
            import cv2
            if not path or path == "0" or path.isdigit():
                self.lbl_thumb.config(image="", text="📹 Live\nWebcam", bg=BG_INPUT, fg=ACCENT_CYAN)
                self._current_thumb = None
                return
            p = Path(path)
            if not p.exists():
                self.lbl_thumb.config(image="", text="⚠️ Missing", bg=BG_INPUT, fg=ACCENT_RED)
                self._current_thumb = None
                return
            ext = p.suffix.lower()
            frame = None
            if ext in (".mp4", ".avi", ".mov", ".mkv", ".webm", ".ts", ".m4v"):
                cap = cv2.VideoCapture(str(p))
                ret, frame = cap.read()
                cap.release()
            elif ext in (".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".tiff"):
                from src.video_pipeline import read_image_robust
                frame = read_image_robust(str(p))

            if frame is not None and frame.size > 0:
                h, w = frame.shape[:2]
                scale = min(176.0 / max(1, w), 96.0 / max(1, h))
                nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
                thumb_bgr = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_AREA)
                thumb_rgb = cv2.cvtColor(thumb_bgr, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(thumb_rgb)
                tk_img = ImageTk.PhotoImage(pil_img)
                self._current_thumb = tk_img
                self.lbl_thumb.config(image=tk_img, text="")
            else:
                self.lbl_thumb.config(image="", text="📄 Media", bg=BG_INPUT, fg=TEXT_MUTED)
                self._current_thumb = None
        except Exception:
            self.lbl_thumb.config(image="", text="⚠️ Preview\nN/A", bg=BG_INPUT, fg=TEXT_MUTED)
            self._current_thumb = None

    def _browse_file(self):
        types = [
            ("All Supported Media", "*.mp4;*.avi;*.mov;*.mkv;*.webm;*.jpg;*.jpeg;*.png;*.webp;*.heic;*.heif;*.bmp"),
            ("Video Files", "*.mp4;*.avi;*.mov;*.mkv;*.webm;*.flv;*.ts;*.m4v"),
            ("Image Files", "*.jpg;*.jpeg;*.png;*.webp;*.heic;*.heif;*.bmp;*.tiff"),
            ("All Files", "*.*")
        ]
        filename = filedialog.askopenfilename(initialdir=str(BASE_DIR), title="Select Image or Video", filetypes=types)
        if filename:
            self.selected_file.set(filename)
            self._update_meta(filename)
            self._log(f"Selected media file: {filename}")

    def _set_preset(self, path: str):
        if path == "0":
            self.selected_file.set("0")
            self._update_meta("0")
            self._log("Preset selected: Device 0 (Laptop / USB Webcam)")
        else:
            full = str(BASE_DIR / path)
            self.selected_file.set(full)
            self._update_meta(full)
            self._log(f"Preset selected: {path}")

    def build_command(self) -> list:
        """Constructs CLI arguments based on current GUI state."""
        source = self.selected_file.get().strip()
        cmd = [str(PYTHON_EXE), str(BASE_DIR / "src" / "main.py"), "--source", source]

        if self.chk_lanes.get():
            cmd.append("--enable-lanes")
        if self.chk_road.get():
            cmd.append("--enable-road")
        if self.chk_dividers.get():
            cmd.append("--enable-dividers")
        if self.chk_intersections.get():
            cmd.append("--enable-intersections")
        if self.chk_damage.get():
            cmd.append("--enable-damage")
        if not self.chk_bev.get():
            cmd.append("--no-bev")
        if not self.chk_true_size.get():
            cmd.append("--fit-window")
        if self.chk_headless.get():
            cmd.append("--headless")

        return cmd

    def _start_pipeline(self):
        source = self.selected_file.get().strip()
        if not source:
            messagebox.showwarning("No Source", "Please select or enter an image, video, or webcam index.")
            return

        cmd = self.build_command()

        self._log("\n" + "=" * 60)
        self._log(f"LAUNCHING: {' '.join(cmd)}")
        self._log("=" * 60)

        threading.Thread(target=self._run_process_stream, args=(cmd,), daemon=True).start()

    def _on_close(self):
        """Cleanly terminates child processes before destroying window."""
        if self.active_proc and self.active_proc.poll() is None:
            try:
                self.active_proc.terminate()
            except Exception:
                pass
        self.root.destroy()

    def _open_dashboard(self):
        import webbrowser
        dash_path = BASE_DIR / "results" / "evaluation_dashboard.html"
        if dash_path.exists():
            webbrowser.open(dash_path.as_uri())
            self._log(f"Opened evaluation dashboard: {dash_path}")
        else:
            messagebox.showerror("Error", f"Dashboard file not found: {dash_path}")

    def _run_all_scenarios(self):
        script = BASE_DIR / "scripts" / "demo_all_scenarios.py"
        cmd = [str(PYTHON_EXE), str(script)]
        self._log("\n>>> RUNNING ALL 5 VERIFICATION SCENARIOS...")
        threading.Thread(target=self._run_process_stream, args=(cmd,), daemon=True).start()

    def _inspect_media(self):
        source = self.selected_file.get().strip()
        if not source:
            messagebox.showwarning("No Source", "Please select or enter a media file to inspect.")
            return
        cmd = [str(PYTHON_EXE), str(BASE_DIR / "scripts" / "validate_media.py"), source]
        self._log("\n>>> RUNNING MEDIA INGESTION & HARDWARE DIAGNOSTIC...")
        threading.Thread(target=self._run_process_stream, args=(cmd,), daemon=True).start()

    def _run_health_check(self):
        cmd = [str(PYTHON_EXE), str(BASE_DIR / "scripts" / "system_health_check.py")]
        self._log("\n>>> EXECUTING PREFLIGHT SYSTEM HEALTH CHECK...")
        threading.Thread(target=self._run_process_stream, args=(cmd,), daemon=True).start()

    def _run_batch_folder(self):
        folder = filedialog.askdirectory(initialdir=str(BASE_DIR), title="Select Folder of Images/Videos for Batch Processing")
        if folder:
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "scripts" / "batch_media_processor.py"), folder]
            self._log(f"\n>>> LAUNCHING BATCH MEDIA PROCESSOR ON: {folder}...")
            threading.Thread(target=self._run_process_stream, args=(cmd,), daemon=True).start()

    def _run_tests(self):
        cmd = [str(PYTHON_EXE), "-m", "pytest", "tests/", "-v"]
        self._log("\n>>> EXECUTING 104 AUTOMATED UNIT TESTS...")
        threading.Thread(target=self._run_process_stream, args=(cmd,), daemon=True).start()

    def _open_pdf(self):
        pdf_path = BASE_DIR / "Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.pdf"
        if pdf_path.exists():
            os.startfile(str(pdf_path))
            self._log(f"Opened research report PDF: {pdf_path.name}")
        else:
            messagebox.showwarning("File Missing", f"PDF not found: {pdf_path}")

    def _open_ppt(self):
        ppt_path = BASE_DIR / "Autonomous_Navigation_Perception_Defense_Deck.pptx"
        if ppt_path.exists():
            os.startfile(str(ppt_path))
            self._log(f"Opened defense slide deck: {ppt_path.name}")
        else:
            messagebox.showwarning("File Missing", f"Presentation deck not found: {ppt_path}")

    def _open_viva(self):
        viva_path = BASE_DIR / "docs" / "VIVA_QUESTIONS.md"
        if viva_path.exists():
            os.startfile(str(viva_path))
            self._log(f"Opened Viva defense Q&A guide: {viva_path.name}")
        else:
            messagebox.showwarning("File Missing", f"Viva guide not found: {viva_path}")

    def _open_output_folder(self):
        folder_path = BASE_DIR / "results" / "demo_output"
        folder_path.mkdir(parents=True, exist_ok=True)
        os.startfile(str(folder_path))
        self._log(f"Opened demo outputs folder in Explorer: {folder_path}")

    def _run_process_stream(self, cmd):
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(BASE_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                encoding="utf-8",
                errors="replace"
            )
            self.active_proc = proc
            for line in proc.stdout:
                line_str = line.strip()
                if line_str:
                    self.root.after(0, self._log, line_str)
            proc.wait()
            self.root.after(0, self._log, f"\n>>> Process finished with exit code: {proc.returncode}")
        except Exception as ex:
            self.root.after(0, self._log, f"ERROR launching process: {ex}")


def main():
    root = tk.Tk()
    app = AutonomousPerceptionGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
