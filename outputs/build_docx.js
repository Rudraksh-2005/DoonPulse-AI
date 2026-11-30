const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  ImageRun, PageBreak, LevelFormat, convertInchesToTwip
} = require("docx");
const fs = require("fs");
const sizeOf = (() => {
  try { return require("image-size"); } catch (e) { return null; }
})();

const HERE = "/home/claude/dehradun-traffic-dss/outputs";
const AUTHOR_NAME = "Student Name";
const COURSE_INFO = "Generative AI Project — Milestone 1: Project Card";
const SUBMISSION_DATE = "20 September 2026";

const NAVY = "1A1A2E";
const BLUE = "0F4C81";
const GREY = "555555";

function heading1(text) {
  return new Paragraph({
    text, heading: HeadingLevel.HEADING_1,
    spacing: { before: 300, after: 150 },
  });
}
function heading2(text) {
  return new Paragraph({
    text, heading: HeadingLevel.HEADING_2,
    spacing: { before: 200, after: 100 },
  });
}
function body(text) {
  return new Paragraph({
    children: [new TextRun({ text, size: 21 })],
    spacing: { after: 120 },
    alignment: AlignmentType.JUSTIFIED,
  });
}
function bodyRich(runs) {
  return new Paragraph({
    children: runs,
    spacing: { after: 120 },
    alignment: AlignmentType.JUSTIFIED,
  });
}
function bullet(runs, level = 0) {
  return new Paragraph({
    children: runs,
    numbering: { reference: "bullets", level },
    spacing: { after: 100 },
  });
}
function caption(text) {
  return new Paragraph({
    children: [new TextRun({ text, italics: true, size: 17, color: "666666" })],
    alignment: AlignmentType.CENTER,
    spacing: { after: 240 },
  });
}

function imageParagraph(path, maxWidthPx = 560) {
  const buf = fs.readFileSync(path);
  let w = maxWidthPx, h = maxWidthPx * 0.6;
  if (sizeOf) {
    const dim = sizeOf(path);
    const ratio = dim.height / dim.width;
    w = maxWidthPx;
    h = Math.round(maxWidthPx * ratio);
  }
  return new Paragraph({
    children: [new ImageRun({ data: buf, transformation: { width: w, height: h }, type: "png" })],
    alignment: AlignmentType.CENTER,
    spacing: { before: 100, after: 60 },
  });
}

function cell(text, opts = {}) {
  return new TableCell({
    width: { size: opts.width || 3000, type: WidthType.DXA },
    shading: opts.header
      ? { type: ShadingType.CLEAR, fill: BLUE }
      : (opts.alt ? { type: ShadingType.CLEAR, fill: "F4F7FB" } : undefined),
    children: [new Paragraph({
      children: [new TextRun({
        text, bold: !!opts.header, color: opts.header ? "FFFFFF" : "000000", size: 18,
      })],
    })],
    margins: { top: 80, bottom: 80, left: 80, right: 80 },
  });
}

function ioTable() {
  const rows = [
    ["Stage", "Input", "Output"],
    ["Network model", "Road/junction list, lengths, lane counts",
      "Graph object (12 nodes, 15 road segments modeled)"],
    ["Simulation engine", "Baseline demand + scenario (closures, demand multiplier)",
      "Per-segment travel time, congestion ratio, rerouted shortest path, % delay impact"],
    ["ML forecasting", "Hour of day, day type, tourist-season flag",
      "Predicted congestion index (0 = free flow, 1 = at capacity)"],
    ["GenAI interface", "Natural-language question, e.g. \"What if Rajpur Road closes for construction during tourist season?\"",
      "Structured scenario JSON + plain-English recommendation"],
  ];
  const widths = [2200, 4200, 4600];
  const trows = rows.map((r, i) => new TableRow({
    children: r.map((t, j) => cell(t, { width: widths[j], header: i === 0, alt: i > 0 && i % 2 === 0 })),
  }));
  return new Table({
    width: { size: 11000, type: WidthType.DXA },
    columnWidths: widths,
    rows: trows,
  });
}

const doc = new Document({
  numbering: {
    config: [{
      reference: "bullets",
      levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }],
    }],
  },
  styles: {
    default: {
      document: { run: { font: "Calibri", size: 21 } },
    },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal",
        run: { size: 30, bold: true, color: NAVY, font: "Calibri" } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal",
        run: { size: 24, bold: true, color: BLUE, font: "Calibri" } },
    ],
  },
  sections: [{
    properties: {},
    children: [
      // Title page
      new Paragraph({ text: "", spacing: { before: 2000 } }),
      new Paragraph({
        children: [new TextRun({ text: "Doon Traffic Twin", bold: true, size: 44, color: NAVY })],
        alignment: AlignmentType.CENTER, spacing: { after: 120 },
      }),
      new Paragraph({
        children: [new TextRun({ text: "AI-Powered Smart Traffic Decision Support System for Dehradun", size: 26, color: GREY })],
        alignment: AlignmentType.CENTER, spacing: { after: 400 },
      }),
      new Paragraph({
        border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "CCCCCC" } },
        alignment: AlignmentType.CENTER, spacing: { after: 400 },
        children: [new TextRun({ text: "                                                                                                " })],
      }),
      new Paragraph({ children: [new TextRun({ text: COURSE_INFO, size: 22, color: GREY })], alignment: AlignmentType.CENTER, spacing: { after: 80 } }),
      new Paragraph({ children: [new TextRun({ text: `Author: ${AUTHOR_NAME}`, size: 22, color: GREY })], alignment: AlignmentType.CENTER, spacing: { after: 80 } }),
      new Paragraph({ children: [new TextRun({ text: `Submission Date: ${SUBMISSION_DATE}`, size: 22, color: GREY })], alignment: AlignmentType.CENTER, spacing: { after: 80 } }),
      new Paragraph({ children: [new PageBreak()] }),

      // 1. Title & Problem statement
      heading1("1. Project Title & Problem Statement"),
      bodyRich([
        new TextRun({ text: "Title: ", bold: true }),
        new TextRun({ text: "Doon Traffic Twin — AI-Powered Smart Traffic Decision Support System for Dehradun" }),
      ]),
      body("Dehradun's rapid urbanization, rising vehicle ownership, and seasonal tourist inflow (especially during the Char Dham Yatra season) have made congestion a persistent problem on corridors such as Rajpur Road, Clock Tower, ISBT, and Ballupur Chowk. Traffic authorities currently rely on manual observation and past experience, with no reliable way to predict how a road closure, diversion, or demand surge will actually affect the network before it happens. This leads to unplanned bottlenecks, wasted fuel, and slower emergency response."),
      body("This project builds a simulation-backed decision support system that models Dehradun's major road network as a graph, predicts congestion using machine learning, simulates the impact of \"what-if\" scenarios using a capacity-based traffic assignment model, and exposes the whole system through a natural-language Generative AI interface so a non-technical planner can ask questions in plain English and get an explained, evidence-based recommendation."),

      // 2. Target users
      heading1("2. Target Users / Use Case"),
      bullet([new TextRun({ text: "Traffic police & municipal traffic authorities", bold: true }), new TextRun({ text: " — evaluating a planned road closure or diversion before implementing it." })]),
      bullet([new TextRun({ text: "Urban planners (Dehradun Smart City Ltd / Nagar Nigam)", bold: true }), new TextRun({ text: " — assessing the traffic impact of new commercial developments or infrastructure projects." })]),
      bullet([new TextRun({ text: "Emergency services", bold: true }), new TextRun({ text: " — identifying the fastest routes during peak congestion or when a primary route is blocked." })]),
      bullet([new TextRun({ text: "Event/tourism planners", bold: true }), new TextRun({ text: " — anticipating congestion during the Char Dham Yatra season or major festivals." })]),

      // 3. What GenAI does
      heading1("3. What the GenAI System Will Do"),
      body("The Generative AI layer sits on top of a deterministic simulation engine — it does not predict traffic numbers itself. Its jobs are:"),
      bullet([new TextRun({ text: "Query understanding: ", bold: true }), new TextRun({ text: "convert a plain-English \"what-if\" question into a structured scenario (which roads close, by how much demand grows, etc.)" })]),
      bullet([new TextRun({ text: "Orchestration: ", bold: true }), new TextRun({ text: "route the structured scenario to the traffic simulation engine and the ML forecasting module." })]),
      bullet([new TextRun({ text: "Explanation generation: ", bold: true }), new TextRun({ text: "turn the simulator's numeric output (travel times, congestion ratios, rerouted paths) into a short, readable recommendation for a human decision-maker." })]),
      body("This separation is a deliberate design choice: the actual congestion prediction is handled by a traffic-engineering model (BPR travel-time function) and a trained ML regressor, both of which are more accurate and auditable than asking an LLM to \"guess\" traffic numbers."),

      // 4. Input/output
      heading1("4. Expected Input & Output"),
      ioTable(),
      new Paragraph({ text: "", spacing: { after: 200 } }),

      // 5. Tools/models
      heading1("5. Tools / Models Used"),
      bullet([new TextRun({ text: "NetworkX", bold: true }), new TextRun({ text: " — road network graph representation and shortest-path routing" })]),
      bullet([new TextRun({ text: "BPR (Bureau of Public Roads) travel-time function", bold: true }), new TextRun({ text: " — standard traffic engineering congestion model used for the simulation engine" })]),
      bullet([new TextRun({ text: "scikit-learn (RandomForestRegressor)", bold: true }), new TextRun({ text: " — congestion forecasting model" })]),
      bullet([new TextRun({ text: "Anthropic Claude API", bold: true }), new TextRun({ text: " — natural-language scenario parsing and explanation generation (LangChain-style agentic orchestration planned for next milestone)" })]),
      bullet([new TextRun({ text: "Matplotlib", bold: true }), new TextRun({ text: " — network congestion visualization" })]),
      bullet([new TextRun({ text: "Planned next milestone:", bold: true }), new TextRun({ text: " Flask/Streamlit web interface; vector-store (RAG) layer for retrieving past incident precedents" })]),

      // 6. Uncertainty
      heading1("6. One Thing I Am Currently Unsure About"),
      bodyRich([
        new TextRun({ text: "The biggest open question is " }),
        new TextRun({ text: "data realism", bold: true }),
        new TextRun({ text: ": the current network topology, road capacities, and traffic demand are all built from publicly known geography and standard traffic-engineering estimates, not from Dehradun's actual ITMS/CCTV sensor data (which requires institutional access via Dehradun Smart City Ltd). I'm unsure how far a simplified/synthetic-data prototype can go before the results stop being credible for a real decision-support claim — and whether, for this course's evaluation, it's better to (a) keep improving the synthetic model's realism, or (b) find a public proxy dataset (e.g. Google traffic layer sampling, OSM-based demand estimation) to partially validate it against. I plan to raise this with my mentor before the next milestone." }),
      ]),

      new Paragraph({ children: [new PageBreak()] }),

      // 7. Screenshots
      heading1("7. Current Prototype — Screenshots"),
      body("The following are real terminal outputs and visualizations generated by the working code in this milestone (not mockups). Source code is organized into network/, simulation/, ml/, and genai/ modules."),

      heading2("7.1 Road Network Model"),
      imageParagraph(`${HERE}/terminal_network_model.png`, 540),
      caption("Fig 1. Network model build output — 12 junctions, 15 road segments, ~77.8 km modeled."),

      heading2("7.2 Traffic Simulation — Road Closure Scenario"),
      imageParagraph(`${HERE}/terminal_simulation.png`, 540),
      caption("Fig 2. Baseline vs. Rajpur Road closure scenario — simulator computes rerouting and a +57.5% travel time impact automatically."),

      new Paragraph({ children: [new PageBreak()] }),
      heading2("7.3 Network Visualization"),
      imageParagraph(`${HERE}/network_baseline.png`, 460),
      caption("Fig 3. Baseline peak-hour network (color = congestion level)."),
      imageParagraph(`${HERE}/network_scenario_closure.png`, 460),
      caption("Fig 4. Same network under the Rajpur Road closure scenario (dashed = closed segment)."),

      new Paragraph({ children: [new PageBreak()] }),
      heading2("7.4 ML Congestion Forecasting"),
      imageParagraph(`${HERE}/terminal_ml_forecast.png`, 540),
      caption("Fig 5. RandomForest model trained on synthetic historical data (R² = 0.93 on held-out test set)."),

      heading2("7.5 GenAI Natural-Language Interface"),
      imageParagraph(`${HERE}/terminal_genai.png`, 540),
      caption("Fig 6. End-to-end pipeline: NL query → structured scenario → simulation → explanation. Shown in rule-based fallback mode (no API key configured in this dev environment); the same code path calls the live Claude API when a key is present."),

      new Paragraph({
        shading: { type: ShadingType.CLEAR, fill: "FFF6E0" },
        border: {
          top: { style: BorderStyle.SINGLE, size: 4, color: "F0C36D" },
          bottom: { style: BorderStyle.SINGLE, size: 4, color: "F0C36D" },
          left: { style: BorderStyle.SINGLE, size: 4, color: "F0C36D" },
          right: { style: BorderStyle.SINGLE, size: 4, color: "F0C36D" },
        },
        spacing: { before: 200 },
        children: [
          new TextRun({ text: "Note on Milestone 1 scope: ", bold: true, color: "7A4B00", size: 19 }),
          new TextRun({ text: "This is an early-stage prototype meant to demonstrate that each architectural piece (network model, simulation, ML forecasting, GenAI interface) works independently and connects end-to-end. Calibration against real traffic data, a proper web interface, and rigorous benchmarking are planned for subsequent milestones.", color: "7A4B00", size: 19 }),
        ],
      }),
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(`${HERE}/Project_Card_Dehradun_Traffic_DSS.docx`, buf);
  console.log("DOCX written");
});
