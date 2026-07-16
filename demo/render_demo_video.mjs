import { createReadStream, existsSync } from "node:fs";
import { mkdir, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, join, resolve } from "node:path";

const root = resolve(import.meta.dirname);
const outputDir = join(root, "output");
const includeAudio = process.env.INCLUDE_AUDIO !== "0";
const outputPath = join(
  outputDir,
  includeAudio
    ? "santhosh_Travel_Reimbursement_Agent_Demo_With_Audio_Architecture_TechStack_Flow.webm"
    : "santhosh_Travel_Reimbursement_Agent_Demo_Architecture_Silent.webm"
);
const port = Number(process.env.PORT || 8020);
const audioFile = "voiceover.wav";

const frames = [
  {
    type: "title",
    title: "Santhosh Travel Reimbursement Agent",
    text: "AI-assisted reimbursement review with policy-grounded decisions, audit trail, and structured JSON output.",
    badge: "demo: live app + architecture + flow",
    duration: 8,
  },
  {
    type: "architecture",
    title: "Application Architecture",
    text: "The browser UI and single notebook share one policy-grounded evaluation workflow with deterministic tools and optional LLM reasoning.",
    badge: "architecture: notebook + generated UI",
    duration: 14,
  },
  {
    type: "techStack",
    title: "Technology Stack",
    text: "Python powers the notebook and policy tools. HTML, CSS, and JavaScript power the local browser app. The optional direct LLM API layer handles planning and explanations only.",
    badge: "stack: Python, JS, HTML, direct LLM API",
    duration: 14,
  },
  {
    type: "agentFlow",
    title: "Agentic Evaluation Flow",
    text: "The workflow plans tools, retrieves policy context, runs checks, synthesizes a decision, validates the schema, and records an audit trail.",
    badge: "flow: planner -> tools -> validator",
    duration: 15,
  },
  {
    image: "santhosh-live-home.jpg",
    title: "Live App: Claim Intake",
    text: "The user can paste a claim JSON object, upload a JSON file, load a sample, or ask a policy question from the same interface.",
    duration: 11,
  },
  {
    image: "santhosh-live-evaluated.jpg",
    title: "Generated Response",
    text: "The output panel shows claim ID, decision, reason, auto-approval next step, audit trail, and the required raw JSON result.",
    badge: "decision: APPROVE",
    duration: 14,
  },
  {
    type: "audit",
    title: "Audit Trail and MCP-Style Tools",
    text: "Every claim records retrieved policy context, tools called, intermediate checks, synthesis, and output validation outside the required final JSON schema.",
    badge: "audit: context + tools + checks",
    duration: 13,
  },
  {
    image: "santhosh-live-policy-qa.jpg",
    title: "Policy Q&A",
    text: "Policy questions return a brief answer, reason, next step, and stable POL-* references for reviewer traceability.",
    badge: "handling: Manual Review",
    duration: 13,
  },
  {
    type: "closing",
    title: "Ready For Demo",
    text: "The prototype is runnable, lightweight, policy-grounded, tested, and designed for a browser-based walkthrough.",
    badge: "validated: 21 tests passing",
    duration: 14,
  },
];

const totalDuration = frames.reduce((sum, frame) => sum + frame.duration, 0);

function mimeFor(filePath) {
  if (extname(filePath) === ".png") return "image/png";
  if (extname(filePath) === ".jpg" || extname(filePath) === ".jpeg") return "image/jpeg";
  if (extname(filePath) === ".wav") return "audio/wav";
  if (extname(filePath) === ".js") return "text/javascript";
  return "text/html; charset=utf-8";
}

function recorderPage() {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>santhosh Travel Demo Recorder</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #17202a;
      --muted: #53606f;
      --blue: #1767d8;
      --green: #12805c;
      --panel: rgba(255, 255, 255, 0.94);
    }
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: #eef2f6;
      font-family: Inter, Arial, sans-serif;
    }
    canvas {
      width: min(100vw, 1280px);
      aspect-ratio: 16 / 9;
      background: white;
      box-shadow: 0 24px 70px rgba(17, 24, 39, 0.22);
    }
    .status {
      position: fixed;
      left: 16px;
      bottom: 14px;
      color: var(--muted);
      font-size: 14px;
    }
    #startRecording {
      position: fixed;
      right: 16px;
      bottom: 14px;
      border: 0;
      border-radius: 8px;
      padding: 10px 16px;
      background: #1767d8;
      color: white;
      font: 700 14px Inter, Arial, sans-serif;
      cursor: pointer;
    }
    #startRecording:disabled {
      cursor: wait;
      opacity: 0.55;
    }
  </style>
</head>
<body>
  <canvas id="stage" width="1280" height="720"></canvas>
  <div class="status" id="status">Preparing recorder...</div>
  <button type="button" id="startRecording" disabled>Start Recording</button>
  <script>
    const frames = ${JSON.stringify(frames)};
    const audioFile = ${JSON.stringify(audioFile)};
    const includeAudio = ${JSON.stringify(includeAudio)};
    const totalDuration = ${totalDuration};
    const fps = 30;
    const canvas = document.getElementById("stage");
    const ctx = canvas.getContext("2d");
    const statusEl = document.getElementById("status");
    const startButton = document.getElementById("startRecording");
    window.onerror = (message) => {
      statusEl.textContent = "Recorder error: " + message;
      document.title = "santhosh demo video failed";
    };
    statusEl.textContent = "Recorder script loaded.";

    function roundRect(ctx, x, y, w, h, r) {
      ctx.beginPath();
      ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r);
      ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r);
      ctx.arcTo(x, y, x + w, y, r);
      ctx.closePath();
    }

    function wrapText(text, x, y, maxWidth, lineHeight) {
      const words = text.split(" ");
      let line = "";
      for (const word of words) {
        const test = line ? line + " " + word : word;
        if (ctx.measureText(test).width > maxWidth && line) {
          ctx.fillText(line, x, y);
          line = word;
          y += lineHeight;
        } else {
          line = test;
        }
      }
      if (line) ctx.fillText(line, x, y);
      return y;
    }

    function ease(t) {
      return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    }

    function drawArrow(fromX, fromY, toX, toY, color) {
      const angle = Math.atan2(toY - fromY, toX - fromX);
      ctx.save();
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(fromX, fromY);
      ctx.lineTo(toX, toY);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(toX, toY);
      ctx.lineTo(toX - 14 * Math.cos(angle - Math.PI / 6), toY - 14 * Math.sin(angle - Math.PI / 6));
      ctx.lineTo(toX - 14 * Math.cos(angle + Math.PI / 6), toY - 14 * Math.sin(angle + Math.PI / 6));
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    function drawSceneBase(title, subtitle) {
      ctx.fillStyle = "#f3f6fa";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#17202a";
      ctx.font = "800 42px Inter, Arial, sans-serif";
      ctx.fillText(title, 58, 88);
      ctx.fillStyle = "#53606f";
      ctx.font = "400 22px Inter, Arial, sans-serif";
      wrapText(subtitle, 60, 124, 1040, 28);
    }

    function drawTitleScene(progress) {
      ctx.fillStyle = "#17202a";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      const pulse = 0.5 + 0.5 * Math.sin(progress * Math.PI * 3);
      ctx.fillStyle = "rgba(31, 111, 235, 0.18)";
      roundRect(ctx, 70, 70, 1140, 580, 20);
      ctx.fill();
      ctx.fillStyle = "rgba(18, 128, 92, " + (0.10 + pulse * 0.08) + ")";
      roundRect(ctx, 780, 120, 310, 310, 155);
      ctx.fill();

      ctx.fillStyle = "#ffffff";
      ctx.font = "800 58px Inter, Arial, sans-serif";
      wrapText("Santhosh Travel Reimbursement Agent", 110, 185, 860, 68);
      ctx.fillStyle = "#dbeafe";
      ctx.font = "400 28px Inter, Arial, sans-serif";
      wrapText("AI-assisted claim evaluation with policy-grounded decisions, audit trail, and structured JSON output.", 114, 345, 840, 36);

      const chips = ["Claim JSON", "Policy Tools", "MCP-style Registry", "Audit Trail", "Final JSON"];
      chips.forEach((chip, index) => {
        const x = 116 + index * 206;
        const y = 500 + Math.sin(progress * Math.PI * 2 + index) * 4;
        roundRect(ctx, x, y, 178, 46, 8);
        ctx.fillStyle = index % 2 ? "#e6f6ef" : "#eef5ff";
        ctx.fill();
        ctx.fillStyle = index % 2 ? "#12805c" : "#1767d8";
        ctx.font = "700 17px Inter, Arial, sans-serif";
        ctx.fillText(chip, x + 16, y + 30);
      });
    }

    function drawArchitecture(progress) {
      drawSceneBase("Application Architecture", "The notebook and generated browser UI share the same policy-grounded evaluation workflow.");

      const nodes = [
        ["Browser UI", "Claim upload, summary, Q&A", 80, 210],
        ["Notebook Core", "Single runnable .ipynb source", 300, 210],
        ["Policy Context", "Embedded Appendix A POL-* rules", 520, 210],
        ["Tool Layer", "Receipts, caps, airfare, timing", 740, 210],
        ["Decision Engine", "Approve, partial, reject, review", 960, 210],
        ["Dashboard + JSON", "Validated output and charts", 520, 430],
      ];

      const visible = Math.max(1, Math.ceil(progress * nodes.length));
      for (let i = 0; i < nodes.length; i += 1) {
        const [title, detail, x, y] = nodes[i];
        const nodeAlpha = i < visible ? 1 : 0.22;
        ctx.save();
        ctx.globalAlpha = nodeAlpha;
        ctx.shadowColor = "rgba(16, 24, 40, 0.12)";
        ctx.shadowBlur = 18;
        ctx.shadowOffsetY = 8;
        roundRect(ctx, x, y, 180, 104, 8);
        ctx.fillStyle = "rgba(255, 255, 255, 0.96)";
        ctx.fill();
        ctx.shadowColor = "transparent";
        ctx.strokeStyle = i === visible - 1 ? "#1767d8" : "rgba(23, 32, 42, 0.16)";
        ctx.lineWidth = i === visible - 1 ? 3 : 1;
        ctx.stroke();
        ctx.fillStyle = "#17202a";
        ctx.font = "700 20px Inter, Arial, sans-serif";
        ctx.fillText(title, x + 18, y + 36);
        ctx.fillStyle = "#53606f";
        ctx.font = "400 15px Inter, Arial, sans-serif";
        wrapText(detail, x + 18, y + 64, 144, 20);
        ctx.restore();
      }

      const arrows = [
        [260, 262, 300, 262],
        [480, 262, 520, 262],
        [700, 262, 740, 262],
        [920, 262, 960, 262],
        [1050, 314, 660, 430],
      ];
      arrows.forEach((arrow, index) => {
        if (index < visible - 1) drawArrow(...arrow, index === 4 ? "#12805c" : "#1767d8");
      });

      roundRect(ctx, 380, 592, 520, 52, 8);
      ctx.fillStyle = "#e6f6ef";
      ctx.fill();
      ctx.fillStyle = "#12805c";
      ctx.font = "700 20px Inter, Arial, sans-serif";
      ctx.fillText("Reviewer receives clear JSON plus policy-backed explanation", 410, 625);
    }

    function drawTechStack(progress) {
      drawSceneBase("Technology Stack", "A lightweight local-first implementation with optional direct LLM API support.");
      const cards = [
        ["Python", "Notebook orchestration, policy tools, validation, tests", "#eef5ff", "#1767d8"],
        ["HTML / CSS / JavaScript", "Generated browser UI, claim upload, Policy Q&A, audit panel", "#e6f6ef", "#12805c"],
        ["Direct LLM API", "Optional planner and explanation layer; deterministic math remains local", "#fff7ed", "#d97706"],
        ["MCP-style Tool Registry", "Named local tool adapter for policy lookup and checks", "#f6f8fa", "#57606a"],
        ["unittest", "21 regression tests for claims, schema, edge cases, and UI generation", "#ffebe9", "#cf222e"],
      ];
      cards.forEach(([title, body, fill, color], index) => {
        const x = 76 + (index % 3) * 390;
        const y = index < 3 ? 205 : 415;
        const w = index < 3 ? 340 : 520;
        const alpha = Math.min(1, Math.max(0.25, progress * 4 - index * 0.45));
        ctx.save();
        ctx.globalAlpha = alpha;
        roundRect(ctx, x, y, w, 138, 10);
        ctx.fillStyle = fill;
        ctx.fill();
        ctx.strokeStyle = "rgba(23, 32, 42, 0.14)";
        ctx.stroke();
        ctx.fillStyle = color;
        ctx.font = "800 25px Inter, Arial, sans-serif";
        ctx.fillText(title, x + 22, y + 42);
        ctx.fillStyle = "#344054";
        ctx.font = "400 18px Inter, Arial, sans-serif";
        wrapText(body, x + 22, y + 78, w - 44, 25);
        ctx.restore();
      });
    }

    function drawAgentFlow(progress) {
      drawSceneBase("Agentic Evaluation Flow", "The LLM can choose tools, but policy calculations and output validation remain deterministic.");
      const steps = [
        ["1", "Intake", "JSON claim or file upload"],
        ["2", "Planner", "LLM tool plan or deterministic fallback"],
        ["3", "Context", "Retrieve POL-* rules"],
        ["4", "Tools", "Receipts, caps, airfare, timeliness, threshold"],
        ["5", "Synthesis", "Decision, amounts, confidence, explanation"],
        ["6", "Validator", "Exact required JSON schema"],
      ];
      const y = 265;
      steps.forEach(([num, title, body], index) => {
        const x = 64 + index * 198;
        const active = progress * steps.length >= index;
        ctx.save();
        ctx.globalAlpha = active ? 1 : 0.25;
        roundRect(ctx, x, y, 154, 148, 12);
        ctx.fillStyle = active ? "#ffffff" : "#eef2f6";
        ctx.fill();
        ctx.strokeStyle = active ? "#1767d8" : "#d0d7de";
        ctx.lineWidth = active ? 3 : 1;
        ctx.stroke();
        roundRect(ctx, x + 18, y + 18, 44, 44, 22);
        ctx.fillStyle = active ? "#1767d8" : "#d0d7de";
        ctx.fill();
        ctx.fillStyle = "#ffffff";
        ctx.font = "800 22px Inter, Arial, sans-serif";
        ctx.fillText(num, x + 33, y + 48);
        ctx.fillStyle = "#17202a";
        ctx.font = "800 22px Inter, Arial, sans-serif";
        ctx.fillText(title, x + 18, y + 88);
        ctx.fillStyle = "#53606f";
        ctx.font = "400 15px Inter, Arial, sans-serif";
        wrapText(body, x + 18, y + 115, 118, 20);
        ctx.restore();
        if (index < steps.length - 1 && progress * steps.length >= index + 0.5) {
          drawArrow(x + 158, y + 74, x + 190, y + 74, "#1767d8");
        }
      });
      roundRect(ctx, 178, 528, 924, 70, 10);
      ctx.fillStyle = "#17202a";
      ctx.fill();
      ctx.fillStyle = "#ffffff";
      ctx.font = "700 22px Inter, Arial, sans-serif";
      ctx.fillText("Manual Review is used for missing docs, policy exceptions, high-value claims, late submissions, and uncertainty.", 210, 571);
    }

    function drawAudit(progress) {
      drawSceneBase("Audit Trail and MCP-Style Tools", "A separate audit structure records how each final recommendation was produced.");
      const left = 86;
      const rows = [
        ["planning", "llm_tool_planner", "Selected tools for the claim"],
        ["context_retrieval", "policy_lookup_tool", "Retrieved POL-* context"],
        ["intermediate_check", "receipt_completeness_tool", "Checked missing receipts"],
        ["intermediate_check", "per_diem_limit_tool", "Calculated capped deductions"],
        ["synthesis", "decision_synthesizer", "Built decision and explanation"],
        ["validation", "output_validator_tool", "Verified exact final schema"],
      ];
      rows.forEach(([phase, tool, detail], index) => {
        const y = 188 + index * 68;
        ctx.save();
        ctx.globalAlpha = Math.min(1, Math.max(0.2, progress * 6 - index * 0.7));
        roundRect(ctx, left, y, 1090, 50, 8);
        ctx.fillStyle = index % 2 ? "#ffffff" : "#eef5ff";
        ctx.fill();
        ctx.strokeStyle = "#d0d7de";
        ctx.stroke();
        ctx.fillStyle = "#1767d8";
        ctx.font = "700 18px Inter, Arial, sans-serif";
        ctx.fillText(phase, left + 22, y + 31);
        ctx.fillStyle = "#17202a";
        ctx.font = "700 18px Inter, Arial, sans-serif";
        ctx.fillText(tool, left + 300, y + 31);
        ctx.fillStyle = "#53606f";
        ctx.font = "400 18px Inter, Arial, sans-serif";
        ctx.fillText(detail, left + 640, y + 31);
        ctx.restore();
      });
      roundRect(ctx, 258, 625, 764, 44, 8);
      ctx.fillStyle = "#e6f6ef";
      ctx.fill();
      ctx.fillStyle = "#12805c";
      ctx.font = "700 19px Inter, Arial, sans-serif";
      ctx.fillText("The final JSON remains exact; audit details live beside it for reviewers.", 298, 653);
    }

    function drawClosing(progress) {
      ctx.fillStyle = "#17202a";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#ffffff";
      ctx.font = "800 52px Inter, Arial, sans-serif";
      ctx.fillText("Ready for Demo", 88, 155);
      ctx.fillStyle = "#dbeafe";
      ctx.font = "400 27px Inter, Arial, sans-serif";
      wrapText("Runnable notebook, live browser UI, policy-grounded results, useful audit trail, and 21 passing tests.", 92, 212, 900, 38);
      const stats = [
        ["5", "sample claims"],
        ["21", "tests passing"],
        ["9", "required JSON fields"],
        ["POL-*", "grounded references"],
      ];
      stats.forEach(([value, label], index) => {
        const x = 95 + index * 285;
        const y = 400;
        roundRect(ctx, x, y, 220, 116, 12);
        ctx.fillStyle = index % 2 ? "#e6f6ef" : "#eef5ff";
        ctx.fill();
        ctx.fillStyle = index % 2 ? "#12805c" : "#1767d8";
        ctx.font = "800 42px Inter, Arial, sans-serif";
        ctx.fillText(value, x + 24, y + 58);
        ctx.fillStyle = "#344054";
        ctx.font = "700 18px Inter, Arial, sans-serif";
        ctx.fillText(label, x + 24, y + 88);
      });
    }

    function findFrame(time) {
      let cursor = 0;
      for (const frame of frames) {
        const end = cursor + frame.duration;
        if (time <= end) {
          return { frame, local: time - cursor, progress: (time - cursor) / frame.duration };
        }
        cursor = end;
      }
      const frame = frames[frames.length - 1];
      return { frame, local: frame.duration, progress: 1 };
    }

    function drawCaption(frame, progress) {
      const eased = ease(Math.min(progress * 1.8, 1));
      const panelX = 54;
      const panelY = 478 - (1 - eased) * 18;
      const panelW = 780;
      const panelH = frame.badge ? 166 : 138;

      ctx.save();
      ctx.globalAlpha = eased;
      ctx.shadowColor = "rgba(16, 24, 40, 0.20)";
      ctx.shadowBlur = 24;
      ctx.shadowOffsetY = 8;
      roundRect(ctx, panelX, panelY, panelW, panelH, 8);
      ctx.fillStyle = "rgba(255,255,255,0.96)";
      ctx.fill();
      ctx.shadowColor = "transparent";
      ctx.strokeStyle = "rgba(23, 32, 42, 0.10)";
      ctx.stroke();

      ctx.fillStyle = "#17202a";
      ctx.font = "700 30px Inter, Arial, sans-serif";
      ctx.fillText(frame.title, panelX + 28, panelY + 48);
      ctx.fillStyle = "#475467";
      ctx.font = "400 20px Inter, Arial, sans-serif";
      wrapText(frame.text, panelX + 28, panelY + 84, panelW - 56, 28);

      if (frame.badge) {
        ctx.font = "700 18px Inter, Arial, sans-serif";
        const badgeW = ctx.measureText(frame.badge).width + 34;
        roundRect(ctx, panelX + 28, panelY + 122, badgeW, 34, 8);
        ctx.fillStyle = frame.badge.includes("APPROVE") ? "#e6f6ef" : "#ebf3ff";
        ctx.fill();
        ctx.fillStyle = frame.badge.includes("APPROVE") ? "#12805c" : "#1767d8";
        ctx.fillText(frame.badge, panelX + 45, panelY + 145);
      }
      ctx.restore();
    }

    function drawProgress(time) {
      ctx.save();
      ctx.fillStyle = "rgba(23, 103, 216, 0.18)";
      roundRect(ctx, 54, 42, 1172, 8, 4);
      ctx.fill();
      ctx.fillStyle = "#1767d8";
      roundRect(ctx, 54, 42, 1172 * Math.min(time / totalDuration, 1), 8, 4);
      ctx.fill();
      ctx.restore();
    }

    function draw(time) {
      const { frame, progress } = findFrame(time);
      if (frame.type === "title") {
        drawTitleScene(progress);
      } else if (frame.type === "architecture") {
        drawArchitecture(progress);
      } else if (frame.type === "techStack") {
        drawTechStack(progress);
      } else if (frame.type === "agentFlow") {
        drawAgentFlow(progress);
      } else if (frame.type === "audit") {
        drawAudit(progress);
      } else if (frame.type === "closing") {
        drawClosing(progress);
      } else {
        const image = loaded.get(frame.image);
        ctx.fillStyle = "#f3f6fa";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
        ctx.fillStyle = "rgba(8, 13, 23, 0.10)";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }
      drawProgress(time);
      drawCaption(frame, progress);
    }

    const loaded = new Map();
    async function loadImages() {
      await Promise.all(frames.filter((frame) => frame.image).map((frame) => new Promise((resolve, reject) => {
        const image = document.createElement("img");
        image.onload = () => {
          loaded.set(frame.image, image);
          resolve();
        };
        image.onerror = reject;
        image.src = frame.image;
      })));
    }

    let voiceoverPcm = null;
    function readAscii(view, offset, length) {
      let text = "";
      for (let i = 0; i < length; i += 1) text += String.fromCharCode(view.getUint8(offset + i));
      return text;
    }

    async function loadVoiceoverPcm() {
      const response = await fetch(audioFile);
      if (!response.ok) throw new Error("Unable to load voiceover audio.");
      const buffer = await response.arrayBuffer();
      const view = new DataView(buffer);
      if (readAscii(view, 0, 4) !== "RIFF" || readAscii(view, 8, 4) !== "WAVE") {
        throw new Error("Voiceover must be a WAV file.");
      }

      let offset = 12;
      let fmt = null;
      let dataOffset = 0;
      let dataSize = 0;
      while (offset + 8 <= view.byteLength) {
        const id = readAscii(view, offset, 4);
        const size = view.getUint32(offset + 4, true);
        const chunkStart = offset + 8;
        if (id === "fmt ") {
          fmt = {
            audioFormat: view.getUint16(chunkStart, true),
            channels: view.getUint16(chunkStart + 2, true),
            sampleRate: view.getUint32(chunkStart + 4, true),
            bitsPerSample: view.getUint16(chunkStart + 14, true),
          };
        } else if (id === "data") {
          dataOffset = chunkStart;
          dataSize = size;
        }
        offset = chunkStart + size + (size % 2);
      }

      if (!fmt || !dataOffset) throw new Error("Voiceover WAV is missing required chunks.");
      if (fmt.audioFormat !== 1 || fmt.bitsPerSample !== 16) {
        throw new Error("Voiceover WAV must be 16-bit PCM.");
      }
      return {
        channels: fmt.channels,
        sampleRate: fmt.sampleRate,
        bytesPerFrame: fmt.channels * 2,
        pcm: new Uint8Array(buffer, dataOffset, dataSize),
      };
    }

    async function feedAudio(writer, pcmInfo) {
      const chunkFrames = 1024;
      let frameOffset = 0;
      while (frameOffset * pcmInfo.bytesPerFrame < pcmInfo.pcm.byteLength) {
        const frameCount = Math.min(
          chunkFrames,
          Math.floor((pcmInfo.pcm.byteLength - frameOffset * pcmInfo.bytesPerFrame) / pcmInfo.bytesPerFrame)
        );
        const byteStart = frameOffset * pcmInfo.bytesPerFrame;
        const byteEnd = byteStart + frameCount * pcmInfo.bytesPerFrame;
        const chunk = pcmInfo.pcm.slice(byteStart, byteEnd);
        const audioData = new AudioData({
          format: "s16",
          sampleRate: pcmInfo.sampleRate,
          numberOfFrames: frameCount,
          numberOfChannels: pcmInfo.channels,
          timestamp: Math.round((frameOffset / pcmInfo.sampleRate) * 1000000),
          data: chunk,
        });
        await writer.write(audioData);
        audioData.close();
        frameOffset += frameCount;
        await new Promise((resolve) => setTimeout(resolve, (frameCount / pcmInfo.sampleRate) * 1000));
      }
      await writer.close();
    }

    async function setup() {
      statusEl.textContent = "Loading demo frames...";
      await loadImages();
      if (includeAudio) {
        statusEl.textContent = "Loading voiceover audio...";
        voiceoverPcm = await loadVoiceoverPcm();
      }
      draw(0);
      statusEl.textContent = "Ready. Select Start Recording.";
      startButton.disabled = false;
    }

    async function startRecording() {
      startButton.disabled = true;
      const preferred = [
        "video/webm;codecs=vp9,opus",
        "video/webm;codecs=vp8,opus",
        "video/webm;codecs=vp9",
        "video/webm;codecs=vp8",
        "video/webm",
      ].find((type) => MediaRecorder.isTypeSupported(type));
      if (!preferred) throw new Error("No supported MediaRecorder video format found.");

      const chunks = [];
      const stream = canvas.captureStream(fps);
      let audioWriter = null;
      if (includeAudio) {
        if (typeof MediaStreamTrackGenerator !== "function" || typeof AudioData !== "function") {
          throw new Error("This browser does not support generated audio tracks.");
        }
        const audioGenerator = new MediaStreamTrackGenerator({ kind: "audio" });
        audioWriter = audioGenerator.writable.getWriter();
        stream.addTrack(audioGenerator);
      }
      const recorder = new MediaRecorder(stream, { mimeType: preferred, videoBitsPerSecond: 5_000_000 });
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunks.push(event.data);
      };
      recorder.onstop = async () => {
        const blob = new Blob(chunks, { type: preferred });
        statusEl.textContent = "Saving video...";
        const response = await fetch("/save", { method: "POST", body: blob });
        if (!response.ok) throw new Error(await response.text());
        statusEl.textContent = "Saved video.";
        document.title = "santhosh demo video saved";
      };

      recorder.start(250);
      if (includeAudio) {
        feedAudio(audioWriter, voiceoverPcm).catch((error) => {
          console.error(error);
          statusEl.textContent = error.message;
        });
      }
      let frameIndex = 0;
      const totalFrames = Math.ceil(totalDuration * fps);
      const interval = setInterval(() => {
        const elapsed = Math.min(frameIndex / fps, totalDuration);
        draw(elapsed);
        statusEl.textContent = "Recording " + elapsed.toFixed(1) + "s / " + totalDuration + "s";
        frameIndex += 1;
        if (frameIndex > totalFrames) {
          clearInterval(interval);
          draw(totalDuration);
          recorder.stop();
        }
      }, 1000 / fps);
    }

    startButton.addEventListener("click", () => {
      startRecording().catch((error) => {
        console.error(error);
        statusEl.textContent = error.message;
        document.title = "santhosh demo video failed";
      });
    });

    setup().catch((error) => {
      console.error(error);
      statusEl.textContent = error.message;
      document.title = "santhosh demo video failed";
    });
  </script>
</body>
</html>`;
}

await mkdir(outputDir, { recursive: true });

for (const frame of frames) {
  if (frame.image && !existsSync(join(root, frame.image))) {
    throw new Error(`Missing frame: ${frame.image}`);
  }
}
if (!existsSync(join(root, audioFile))) {
  throw new Error(`Missing audio: ${audioFile}`);
}

const server = createServer(async (request, response) => {
  const requestUrl = new URL(request.url || "/", `http://127.0.0.1:${port}`);
  if (request.method === "POST" && requestUrl.pathname === "/save") {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    await writeFile(outputPath, Buffer.concat(chunks));
    response.writeHead(200, { "content-type": "text/plain" });
    response.end(outputPath);
    console.log(`Saved ${outputPath}`);
    server.close(() => process.exit(0));
    return;
  }

  if (request.method !== "GET") {
    response.writeHead(405);
    response.end("Method not allowed");
    return;
  }

  if (requestUrl.pathname === "/") {
    response.writeHead(200, { "content-type": "text/html; charset=utf-8" });
    response.end(recorderPage());
    return;
  }

  const fileName = decodeURIComponent(requestUrl.pathname.slice(1));
  const filePath = join(root, fileName);
  if (!existsSync(filePath) || !filePath.startsWith(root)) {
    response.writeHead(404);
    response.end("Not found");
    return;
  }

  response.writeHead(200, { "content-type": mimeFor(filePath) });
  createReadStream(filePath).pipe(response);
});

server.listen(port, "127.0.0.1", () => {
  console.log(`Recorder ready: http://127.0.0.1:${port}/`);
  console.log(`Output: ${outputPath}`);
});
