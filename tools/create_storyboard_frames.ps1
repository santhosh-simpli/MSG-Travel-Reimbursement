$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$Root = Split-Path -Parent (Split-Path -Parent $PSCommandPath)
$OutDir = Join-Path $Root "demo"
$Width = 1280
$Height = 720

function New-Bitmap($dark = $false) {
    $bitmap = New-Object System.Drawing.Bitmap($Width, $Height)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $bg = if ($dark) { [System.Drawing.ColorTranslator]::FromHtml("#17202a") } else { [System.Drawing.ColorTranslator]::FromHtml("#f3f6fa") }
    $graphics.Clear($bg)
    return @($bitmap, $graphics)
}

function Brush($hex) {
    return New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml($hex))
}

function Pen($hex, $width = 1) {
    return New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml($hex), $width)
}

function Font($size, $style = "Regular") {
    return New-Object System.Drawing.Font("Segoe UI", $size, [System.Drawing.FontStyle]::$style, [System.Drawing.GraphicsUnit]::Pixel)
}

function Draw-Text($g, $text, $x, $y, $w, $h, $size, $color, $style = "Regular") {
    $font = Font $size $style
    $brush = Brush $color
    $rect = New-Object System.Drawing.RectangleF($x, $y, $w, $h)
    $format = New-Object System.Drawing.StringFormat
    $format.Trimming = [System.Drawing.StringTrimming]::Word
    $g.DrawString($text, $font, $brush, $rect, $format)
    $font.Dispose()
    $brush.Dispose()
    $format.Dispose()
}

function Fill-Rect($g, $x, $y, $w, $h, $fill, $line = "#d0d7de") {
    $brush = Brush $fill
    $pen = Pen $line 2
    $g.FillRectangle($brush, $x, $y, $w, $h)
    $g.DrawRectangle($pen, $x, $y, $w, $h)
    $brush.Dispose()
    $pen.Dispose()
}

function Save-Frame($bitmap, $graphics, $name) {
    $graphics.Dispose()
    $path = Join-Path $OutDir $name
    $bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Jpeg)
    $bitmap.Dispose()
    Write-Output $path
}

function Draw-Title($g, $title, $sub, $dark = $false) {
    $ink = if ($dark) { "#ffffff" } else { "#17202a" }
    $muted = if ($dark) { "#dbeafe" } else { "#53606f" }
    Draw-Text $g $title 64 54 1100 70 46 $ink Bold
    Draw-Text $g $sub 66 124 970 80 24 $muted Regular
}

function Draw-Card($g, $x, $y, $w, $h, $title, $body, $fill = "#ffffff", $accent = "#1767d8") {
    Fill-Rect $g $x $y $w $h $fill "#d0d7de"
    Draw-Text $g $title ($x + 20) ($y + 18) ($w - 40) 36 25 $accent Bold
    Draw-Text $g $body ($x + 20) ($y + 60) ($w - 40) ($h - 70) 18 "#53606f" Regular
}

# Title
$pair = New-Bitmap $true; $bmp = $pair[0]; $g = $pair[1]
Fill-Rect $g 82 110 1110 440 "#20314a" "#36547a"
Draw-Text $g "Santhosh Travel Reimbursement Agent" 118 175 930 80 54 "#ffffff" Bold
Draw-Text $g "AI-assisted claim evaluation with policy-grounded decisions, audit trail, and structured JSON output." 122 276 860 90 28 "#dbeafe"
$chips = @("Claim JSON", "Policy Tools", "MCP-style Registry", "Audit Trail", "Final JSON")
for ($i = 0; $i -lt $chips.Count; $i++) {
    $x = 124 + ($i * 206)
    Fill-Rect $g $x 465 176 48 "#eef5ff" "#eef5ff"
    Draw-Text $g $chips[$i] ($x + 12) 477 150 26 17 "#1767d8" Bold
}
Save-Frame $bmp $g "story-title.jpg"

# Architecture
$pair = New-Bitmap; $bmp = $pair[0]; $g = $pair[1]
Draw-Title $g "Application Architecture" "A single notebook and generated browser UI share the same policy-grounded evaluation workflow."
$cards = @(
    @("Browser UI", "Claim upload, generated response, Policy Q&A, audit trail, and raw JSON output."),
    @("Notebook Core", "Policy rules, sample claims, tools, dashboard, design notes, and final results."),
    @("Policy Context", "Embedded Appendix A rules with stable POL-* references for traceability."),
    @("Tool Layer", "Receipts, category eligibility, per diem caps, airfare, timeliness, thresholds."),
    @("Decision Engine", "Approve, Partial Approve, Reject, or Manual Review based on grounded facts."),
    @("Validated Output", "Exact structured JSON plus dashboard and reviewer-friendly explanation.")
)
for ($i = 0; $i -lt $cards.Count; $i++) {
    $x = 70 + (($i % 3) * 390); $y = if ($i -lt 3) { 220 } else { 410 }
    Draw-Card $g $x $y 340 140 $cards[$i][0] $cards[$i][1]
}
Save-Frame $bmp $g "story-architecture.jpg"

# Tech stack
$pair = New-Bitmap; $bmp = $pair[0]; $g = $pair[1]
Draw-Title $g "Technology Stack" "A practical, local-first implementation with optional direct LLM API support."
$cards = @(
    @("Python", "Notebook orchestration, policy tools, output validation, and tests.", "#eef5ff", "#1767d8"),
    @("HTML / CSS / JS", "Generated browser interface, upload flow, claim summary, Q&A, audit panel.", "#e6f6ef", "#12805c"),
    @("Direct LLM API", "Optional tool planning and explanation layer. Amount math remains deterministic.", "#fff7ed", "#d97706"),
    @("MCP-style Registry", "Named tool adapter with descriptions, handlers, and structured results.", "#f6f8fa", "#57606a"),
    @("unittest", "Regression coverage for claims, edge cases, schema, and UI generation.", "#ffebe9", "#cf222e"),
    @("Local Demo", "Runs from a notebook or static HTML server without production infrastructure.", "#ffffff", "#1767d8")
)
for ($i = 0; $i -lt $cards.Count; $i++) {
    $x = 70 + (($i % 3) * 390); $y = if ($i -lt 3) { 220 } else { 410 }
    Draw-Card $g $x $y 340 140 $cards[$i][0] $cards[$i][1] $cards[$i][2] $cards[$i][3]
}
Save-Frame $bmp $g "story-tech.jpg"

# Flow
$pair = New-Bitmap; $bmp = $pair[0]; $g = $pair[1]
Draw-Title $g "Agentic Evaluation Flow" "The LLM can choose tools, while policy calculations and output validation stay deterministic."
$steps = @(
    @("1", "Intake", "JSON claim or file upload"),
    @("2", "Planner", "LLM tool plan or deterministic fallback"),
    @("3", "Context", "Retrieve POL-* policy rules"),
    @("4", "Tools", "Receipts, caps, airfare, timeliness, threshold"),
    @("5", "Synthesis", "Decision, amounts, confidence, explanation"),
    @("6", "Validator", "Exact required JSON schema")
)
for ($i = 0; $i -lt $steps.Count; $i++) {
    $x = 64 + ($i * 198); $y = 260
    Fill-Rect $g $x $y 154 170 "#ffffff" "#1767d8"
    Fill-Rect $g ($x + 18) ($y + 18) 44 44 "#1767d8" "#1767d8"
    Draw-Text $g $steps[$i][0] ($x + 32) ($y + 23) 24 30 22 "#ffffff" Bold
    Draw-Text $g $steps[$i][1] ($x + 18) ($y + 82) 120 34 22 "#17202a" Bold
    Draw-Text $g $steps[$i][2] ($x + 18) ($y + 116) 118 50 15 "#53606f"
}
Fill-Rect $g 178 548 924 56 "#17202a" "#17202a"
Draw-Text $g "Manual Review handles missing docs, policy exceptions, late claims, unknown categories, and high-value claims." 204 565 880 28 21 "#ffffff" Bold
Save-Frame $bmp $g "story-flow.jpg"

# Audit
$pair = New-Bitmap; $bmp = $pair[0]; $g = $pair[1]
Draw-Title $g "Audit Trail and MCP-Style Tools" "A separate audit structure records how each final recommendation was produced."
$rows = @(
    @("planning", "llm_tool_planner", "Selected policy tools for the claim."),
    @("context", "policy_lookup_tool", "Retrieved stable POL-* context."),
    @("check", "receipt_completeness_tool", "Checked missing receipts and documentation."),
    @("check", "per_diem_limit_tool", "Calculated capped deductions."),
    @("synthesis", "decision_synthesizer", "Built the decision, amount, confidence, and reason."),
    @("validation", "output_validator_tool", "Verified the final required JSON contract.")
)
for ($i = 0; $i -lt $rows.Count; $i++) {
    $y = 188 + ($i * 66)
    $fill = if ($i % 2 -eq 0) { "#eef5ff" } else { "#ffffff" }
    Fill-Rect $g 86 $y 1090 54 $fill "#d0d7de"
    Draw-Text $g $rows[$i][0] 108 ($y + 16) 210 26 18 "#1767d8" Bold
    Draw-Text $g $rows[$i][1] 384 ($y + 16) 300 26 18 "#17202a" Bold
    Draw-Text $g $rows[$i][2] 724 ($y + 16) 410 26 18 "#53606f"
}
Save-Frame $bmp $g "story-audit.jpg"

# Closing
$pair = New-Bitmap $true; $bmp = $pair[0]; $g = $pair[1]
Draw-Title $g "Ready for Demo" "Runnable notebook, live browser UI, policy-grounded results, audit trail, and passing tests." $true
$stats = @(
    @("5", "sample claims"),
    @("21", "tests passing"),
    @("9", "required fields"),
    @("POL-*", "grounded references")
)
for ($i = 0; $i -lt $stats.Count; $i++) {
    $x = 95 + ($i * 285)
    Fill-Rect $g $x 395 220 132 "#ffffff" "#ffffff"
    Draw-Text $g $stats[$i][0] ($x + 24) 420 170 60 46 "#1767d8" Bold
    Draw-Text $g $stats[$i][1] ($x + 24) 490 170 30 18 "#53606f" Bold
}
Save-Frame $bmp $g "story-closing.jpg"
