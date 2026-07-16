
    const frames = [{"type":"architecture","title":"Agent Architecture Flow","text":"Claim JSON moves through validation, policy lookup, deterministic tools, decision logic, and structured reviewer output.","badge":"architecture: end-to-end policy evaluation","duration":8},{"image":"01-home.png","title":"Santhosh Travel Reimbursement Agent","text":"Live claim intake screen: the user can paste JSON, upload a claim file, or load a sample.","duration":8},{"image":"02-evaluated.png","title":"Structured Claim Recommendation","text":"The agent evaluates CLM-001 and returns decision, approved amount, deductions, policy refs, confidence, explanation, and tools used.","badge":"decision: APPROVE","duration":11},{"image":"03-question-typed.png","title":"Policy Q&A","text":"The same interface supports natural-language policy questions grounded in the embedded travel policy document.","duration":7},{"image":"04-policy-answer.png","title":"Policy-Based Reasoning","text":"Business or first-class airfare is routed to Manual Review with policy references, making the recommendation easy to audit.","badge":"handling: Manual Review","duration":10},{"image":"02-evaluated.png","title":"Ready For Demo","text":"The prototype works as an AI-assisted reimbursement reviewer with deterministic policy math and structured JSON output.","duration":14}];
    const audioFile = "voiceover.wav";
    const totalDuration = 58;
    const fps = 30;
    const canvas = document.getElementById("stage");
    const ctx = canvas.getContext("2d");
    const statusEl = document.getElementById("status");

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

    function drawArchitecture(progress) {
      ctx.fillStyle = "#f3f6fa";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#17202a";
      ctx.font = "800 42px Inter, Arial, sans-serif";
      ctx.fillText("Santhosh Travel Reimbursement Agent", 58, 88);
      ctx.fillStyle = "#53606f";
      ctx.font = "400 22px Inter, Arial, sans-serif";
      ctx.fillText("Architecture flow from claim intake to auditable recommendation", 60, 124);

      const nodes = [
        ["Claim JSON", "User submits claim details", 80, 210],
        ["Input Validation", "Required fields and expense items", 300, 210],
        ["Policy Lookup", "Embedded POL-* document rules", 520, 210],
        ["Policy Tools", "Receipts, caps, airfare, timing", 740, 210],
        ["Decision Logic", "Approve, reject, partial, review", 960, 210],
        ["Structured Output", "Decision, explanation, refs", 520, 430],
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
      if (frame.type === "architecture") {
        drawArchitecture(progress);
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
        const image = new Image();
        image.onload = () => {
          loaded.set(frame.image, image);
          resolve();
        };
        image.onerror = reject;
        image.src = frame.image;
      })));
    }

    async function loadAudioTrack() {
      const audioContext = new AudioContext();
      await audioContext.resume();
      const response = await fetch(audioFile);
      if (!response.ok) throw new Error("Unable to load voiceover audio.");
      const audioBuffer = await audioContext.decodeAudioData(await response.arrayBuffer());
      const source = audioContext.createBufferSource();
      source.buffer = audioBuffer;
      const gain = audioContext.createGain();
      gain.gain.value = 1;
      const destination = audioContext.createMediaStreamDestination();
      source.connect(gain);
      gain.connect(destination);
      return { audioContext, source, destination };
    }

    async function run() {
      await loadImages();
      const audio = await loadAudioTrack();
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
      for (const track of audio.destination.stream.getAudioTracks()) {
        stream.addTrack(track);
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
      audio.source.start(0);
      const start = performance.now();
      function tick(now) {
        const elapsed = Math.min((now - start) / 1000, totalDuration);
        draw(elapsed);
        statusEl.textContent = "Recording " + elapsed.toFixed(1) + "s / " + totalDuration + "s";
        if (elapsed < totalDuration) {
          requestAnimationFrame(tick);
        } else {
          draw(totalDuration);
          recorder.stop();
        }
      }
      requestAnimationFrame(tick);
    }

    run().catch((error) => {
      console.error(error);
      statusEl.textContent = error.message;
      document.title = "santhosh demo video failed";
    });
  
