"""
Builds the Milestone-1 Project Card PDF: title, author, structured
sections/subsections, and embedded prototype screenshots.
"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak,
    Table, TableStyle, HRFlowable, ListFlowable, ListItem
)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PDF = os.path.join(HERE, "Project_Card_Dehradun_Traffic_DSS.pdf")

# ---------- EDIT THESE ----------
AUTHOR_NAME = "Student Name"
COURSE_INFO = "Generative AI Project — Milestone 1: Project Card"
SUBMISSION_DATE = "20 September 2026"
# ---------------------------------

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleBig", fontSize=20, leading=26, alignment=TA_CENTER,
                           spaceAfter=6, textColor=colors.HexColor("#1a1a2e"), fontName="Helvetica-Bold"))
styles.add(ParagraphStyle(name="SubTitle", fontSize=12, leading=16, alignment=TA_CENTER,
                           spaceAfter=4, textColor=colors.HexColor("#555555")))
styles.add(ParagraphStyle(name="H1", fontSize=15, leading=19, spaceBefore=18, spaceAfter=8,
                           textColor=colors.HexColor("#1a1a2e"), fontName="Helvetica-Bold"))
styles.add(ParagraphStyle(name="H2", fontSize=12, leading=16, spaceBefore=10, spaceAfter=6,
                           textColor=colors.HexColor("#0f4c81"), fontName="Helvetica-Bold"))
styles.add(ParagraphStyle(name="BodyText2", fontSize=10.3, leading=15, alignment=TA_JUSTIFY,
                           spaceAfter=6))
styles.add(ParagraphStyle(name="Caption", fontSize=9, leading=12, alignment=TA_CENTER,
                           textColor=colors.HexColor("#666666"), spaceAfter=14, fontName="Helvetica-Oblique"))
styles.add(ParagraphStyle(name="NoteBox", fontSize=9.5, leading=13.5, alignment=TA_JUSTIFY,
                           textColor=colors.HexColor("#7a4b00"), backColor=colors.HexColor("#fff6e0"),
                           borderColor=colors.HexColor("#f0c36d"), borderWidth=0.7, borderPadding=8,
                           spaceAfter=10, spaceBefore=4))

story = []

# ---------------- TITLE PAGE ----------------
story.append(Spacer(1, 1.6 * inch))
story.append(Paragraph("Doon Traffic Twin", styles["TitleBig"]))
story.append(Paragraph("AI-Powered Smart Traffic Decision Support System for Dehradun",
                        styles["SubTitle"]))
story.append(Spacer(1, 0.5 * inch))
story.append(HRFlowable(width="60%", thickness=1, color=colors.HexColor("#cccccc"), hAlign="CENTER"))
story.append(Spacer(1, 0.3 * inch))
story.append(Paragraph(COURSE_INFO, styles["SubTitle"]))
story.append(Paragraph(f"Author: {AUTHOR_NAME}", styles["SubTitle"]))
story.append(Paragraph(f"Submission Date: {SUBMISSION_DATE}", styles["SubTitle"]))
story.append(PageBreak())

# ---------------- 1. TITLE & PROBLEM STATEMENT ----------------
story.append(Paragraph("1. Project Title &amp; Problem Statement", styles["H1"]))
story.append(Paragraph("<b>Title:</b> Doon Traffic Twin — AI-Powered Smart Traffic Decision "
                        "Support System for Dehradun", styles["BodyText2"]))
story.append(Paragraph(
    "Dehradun's rapid urbanization, rising vehicle ownership, and seasonal tourist inflow "
    "(especially during the Char Dham Yatra season) have made congestion a persistent problem "
    "on corridors such as Rajpur Road, Clock Tower, ISBT, and Ballupur Chowk. Traffic authorities "
    "currently rely on manual observation and past experience, with no reliable way to predict how "
    "a road closure, diversion, or demand surge will actually affect the network before it happens. "
    "This leads to unplanned bottlenecks, wasted fuel, and slower emergency response.",
    styles["BodyText2"]))
story.append(Paragraph(
    "This project builds a simulation-backed decision support system that models Dehradun's major "
    "road network as a graph, predicts congestion using machine learning, simulates the impact of "
    "\"what-if\" scenarios using a capacity-based traffic assignment model, and exposes the whole "
    "system through a natural-language Generative AI interface so a non-technical planner can ask "
    "questions in plain English and get an explained, evidence-based recommendation.",
    styles["BodyText2"]))

# ---------------- 2. TARGET USERS ----------------
story.append(Paragraph("2. Target Users / Use Case", styles["H1"]))
story.append(ListFlowable([
    ListItem(Paragraph("<b>Traffic police &amp; municipal traffic authorities</b> — evaluating a "
                        "planned road closure or diversion before implementing it.", styles["BodyText2"])),
    ListItem(Paragraph("<b>Urban planners (Dehradun Smart City Ltd / Nagar Nigam)</b> — assessing "
                        "the traffic impact of new commercial developments or infrastructure projects.",
                        styles["BodyText2"])),
    ListItem(Paragraph("<b>Emergency services</b> — identifying the fastest routes during peak "
                        "congestion or when a primary route is blocked.", styles["BodyText2"])),
    ListItem(Paragraph("<b>Event/tourism planners</b> — anticipating congestion during the Char Dham "
                        "Yatra season or major festivals.", styles["BodyText2"])),
], bulletType="bullet", start="circle"))

# ---------------- 3. WHAT THE GENAI SYSTEM DOES ----------------
story.append(Paragraph("3. What the GenAI System Will Do", styles["H1"]))
story.append(Paragraph(
    "The Generative AI layer sits on top of a deterministic simulation engine — it does not "
    "predict traffic numbers itself. Its jobs are:", styles["BodyText2"]))
story.append(ListFlowable([
    ListItem(Paragraph("<b>Query understanding:</b> convert a plain-English \"what-if\" question "
                        "into a structured scenario (which roads close, by how much demand grows, etc.)",
                        styles["BodyText2"])),
    ListItem(Paragraph("<b>Orchestration:</b> route the structured scenario to the traffic simulation "
                        "engine and the ML forecasting module.", styles["BodyText2"])),
    ListItem(Paragraph("<b>Explanation generation:</b> turn the simulator's numeric output (travel "
                        "times, congestion ratios, rerouted paths) into a short, readable recommendation "
                        "for a human decision-maker.", styles["BodyText2"])),
], bulletType="bullet", start="circle"))
story.append(Paragraph(
    "This separation is a deliberate design choice: the actual congestion prediction is handled by "
    "a traffic-engineering model (BPR travel-time function) and a trained ML regressor, both of which "
    "are more accurate and auditable than asking an LLM to \"guess\" traffic numbers.",
    styles["BodyText2"]))

# ---------------- 4. INPUT / OUTPUT ----------------
story.append(Paragraph("4. Expected Input &amp; Output", styles["H1"]))
data = [
    ["Stage", "Input", "Output"],
    ["Network model", "Road/junction list, lengths, lane counts",
     "Graph object (12 nodes, 15 road segments modeled)"],
    ["Simulation engine", "Baseline demand + scenario (closures, demand multiplier)",
     "Per-segment travel time, congestion ratio, rerouted shortest path, % delay impact"],
    ["ML forecasting", "Hour of day, day type, tourist-season flag",
     "Predicted congestion index (0 = free flow, 1 = at capacity)"],
    ["GenAI interface", "Natural-language question, e.g. \"What if Rajpur Road closes "
     "for construction during tourist season?\"",
     "Structured scenario JSON + plain-English recommendation"],
]
t = Table(data, colWidths=[3.1 * cm, 6.3 * cm, 6.8 * cm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f4c81")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8.6),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7fb")]),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ("LEFTPADDING", (0, 0), (-1, -1), 5),
]))
story.append(t)
story.append(Spacer(1, 8))

# ---------------- 5. TOOLS / MODELS ----------------
story.append(Paragraph("5. Tools / Models Used", styles["H1"]))
story.append(ListFlowable([
    ListItem(Paragraph("<b>NetworkX</b> — road network graph representation and shortest-path routing",
                        styles["BodyText2"])),
    ListItem(Paragraph("<b>BPR (Bureau of Public Roads) travel-time function</b> — standard traffic "
                        "engineering congestion model used for the simulation engine", styles["BodyText2"])),
    ListItem(Paragraph("<b>scikit-learn (RandomForestRegressor)</b> — congestion forecasting model",
                        styles["BodyText2"])),
    ListItem(Paragraph("<b>Anthropic Claude API</b> — natural-language scenario parsing and "
                        "explanation generation (LangChain-style agentic orchestration planned for "
                        "next milestone)", styles["BodyText2"])),
    ListItem(Paragraph("<b>Matplotlib</b> — network congestion visualization", styles["BodyText2"])),
    ListItem(Paragraph("<b>Planned next milestone:</b> Flask/Streamlit web interface; vector-store "
                        "(RAG) layer for retrieving past incident precedents", styles["BodyText2"])),
], bulletType="bullet", start="circle"))

# ---------------- 6. UNCERTAINTY ----------------
story.append(Paragraph("6. One Thing I Am Currently Unsure About", styles["H1"]))
story.append(Paragraph(
    "The biggest open question is <b>data realism</b>: the current network topology, road capacities, "
    "and traffic demand are all built from publicly known geography and standard traffic-engineering "
    "estimates, not from Dehradun's actual ITMS/CCTV sensor data (which requires institutional access "
    "via Dehradun Smart City Ltd). I'm unsure how far a simplified/synthetic-data prototype can go "
    "before the results stop being credible for a real decision-support claim — and whether, for this "
    "course's evaluation, it's better to (a) keep improving the synthetic model's realism, or "
    "(b) find a public proxy dataset (e.g. Google traffic layer sampling, OSM-based demand estimation) "
    "to partially validate it against. I plan to raise this with my mentor before the next milestone.",
    styles["BodyText2"]))

story.append(PageBreak())

# ---------------- 7. PROTOTYPE SCREENSHOTS ----------------
story.append(Paragraph("7. Current Prototype — Screenshots", styles["H1"]))
story.append(Paragraph(
    "The following are real terminal outputs and visualizations generated by the working code in "
    "this milestone (not mockups). Source code is organized into network/, simulation/, ml/, and "
    "genai/ modules.", styles["BodyText2"]))

def add_shot(img_path, caption, max_w=16 * cm):
    from PIL import Image as PILImage
    with PILImage.open(img_path) as im:
        w, h = im.size
    ratio = h / w
    disp_w = max_w
    disp_h = disp_w * ratio
    story.append(Image(img_path, width=disp_w, height=disp_h))
    story.append(Paragraph(caption, styles["Caption"]))

story.append(Paragraph("7.1 Road Network Model", styles["H2"]))
add_shot(os.path.join(HERE, "terminal_network_model.png"),
         "Fig 1. Network model build output — 12 junctions, 15 road segments, ~77.8 km modeled.")

story.append(Paragraph("7.2 Traffic Simulation — Road Closure Scenario", styles["H2"]))
add_shot(os.path.join(HERE, "terminal_simulation.png"),
         "Fig 2. Baseline vs. Rajpur Road closure scenario — simulator computes rerouting and "
         "a +57.5% travel time impact automatically.")

story.append(PageBreak())
story.append(Paragraph("7.3 Network Visualization", styles["H2"]))
add_shot(os.path.join(HERE, "network_baseline.png"), "Fig 3. Baseline peak-hour network (color = congestion level).", max_w=13*cm)
story.append(Spacer(1, 6))
add_shot(os.path.join(HERE, "network_scenario_closure.png"),
         "Fig 4. Same network under the Rajpur Road closure scenario (dashed = closed segment).", max_w=13*cm)

story.append(PageBreak())
story.append(Paragraph("7.4 ML Congestion Forecasting", styles["H2"]))
add_shot(os.path.join(HERE, "terminal_ml_forecast.png"),
         "Fig 5. RandomForest model trained on synthetic historical data (R\u00b2 = 0.93 on held-out test set).")

story.append(Paragraph("7.5 GenAI Natural-Language Interface", styles["H2"]))
add_shot(os.path.join(HERE, "terminal_genai.png"),
         "Fig 6. End-to-end pipeline: NL query \u2192 structured scenario \u2192 simulation \u2192 "
         "explanation. Shown in rule-based fallback mode (no API key configured in this dev "
         "environment); the same code path calls the live Claude API when a key is present.")

story.append(Spacer(1, 10))
story.append(Paragraph(
    "<b>Note on Milestone 1 scope:</b> This is an early-stage prototype meant to demonstrate that "
    "each architectural piece (network model, simulation, ML forecasting, GenAI interface) works "
    "independently and connects end-to-end. Calibration against real traffic data, a proper web "
    "interface, and rigorous benchmarking are planned for subsequent milestones.",
    styles["NoteBox"]))

doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                         topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                         leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                         title="Project Card - Doon Traffic Twin", author=AUTHOR_NAME)
doc.build(story)
print(f"PDF built: {OUT_PDF}")
