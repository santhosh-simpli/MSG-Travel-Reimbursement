import html
import struct
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "santhosh_travel_reimbursement_app_architecture.pptx"

SLIDE_W = 12192000
SLIDE_H = 6858000


def emu(inches):
    return int(inches * 914400)


def esc(text):
    return html.escape(str(text), quote=True)


def validate_image(path):
    data = Path(path).read_bytes()
    suffix = Path(path).suffix.lower()
    if suffix == ".png":
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Not a PNG: {path}")
        return struct.unpack(">II", data[16:24])
    if suffix in {".jpg", ".jpeg"}:
        if data[:2] != b"\xff\xd8":
            raise ValueError(f"Not a JPEG: {path}")
        return None
    raise ValueError(f"Unsupported image type: {path}")


def text_body(lines, font_size=22, color="17202a", bold_first=False):
    paragraphs = []
    for index, line in enumerate(lines):
        bold = "1" if bold_first and index == 0 else "0"
        paragraphs.append(
            f"""
            <a:p>
              <a:pPr marL="0" indent="0"/>
              <a:r>
                <a:rPr lang="en-US" sz="{font_size * 100}" b="{bold}">
                  <a:solidFill><a:srgbClr val="{color}"/></a:solidFill>
                </a:rPr>
                <a:t>{esc(line)}</a:t>
              </a:r>
              <a:endParaRPr lang="en-US" sz="{font_size * 100}"/>
            </a:p>
            """
        )
    return f"<p:txBody><a:bodyPr wrap=\"square\"/><a:lstStyle/>{''.join(paragraphs)}</p:txBody>"


def shape(shape_id, x, y, w, h, lines, font_size=22, fill="FFFFFF", line="D0D7DE", color="17202a", bold_first=False, radius="roundRect"):
    return f"""
    <p:sp>
      <p:nvSpPr>
        <p:cNvPr id="{shape_id}" name="TextBox {shape_id}"/>
        <p:cNvSpPr txBox="1"/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>
        <a:prstGeom prst="{radius}"><a:avLst/></a:prstGeom>
        <a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>
        <a:ln w="12700"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>
      </p:spPr>
      {text_body(lines, font_size, color, bold_first)}
    </p:sp>
    """


def title_shape(text, subtitle=None):
    lines = [text]
    if subtitle:
        lines.append(subtitle)
    return shape(2, emu(0.55), emu(0.28), emu(12.2), emu(0.78 if not subtitle else 1.05), lines, 30, "FFFFFF", "FFFFFF", "17202a", True, "rect")


def image_pic(pic_id, rel_id, x, y, w, h):
    return f"""
    <p:pic>
      <p:nvPicPr>
        <p:cNvPr id="{pic_id}" name="Picture {pic_id}"/>
        <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
        <p:nvPr/>
      </p:nvPicPr>
      <p:blipFill>
        <a:blip r:embed="{rel_id}"/>
        <a:stretch><a:fillRect/></a:stretch>
      </p:blipFill>
      <p:spPr>
        <a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:ln w="12700"><a:solidFill><a:srgbClr val="D0D7DE"/></a:solidFill></a:ln>
      </p:spPr>
    </p:pic>
    """


def slide_xml(elements, background="F6F8FA"):
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgPr><a:solidFill><a:srgbClr val="{background}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
      {''.join(elements)}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>
"""


def rels_xml(rels):
    items = []
    for rel_id, rel_type, target in rels:
        items.append(f'<Relationship Id="{rel_id}" Type="{rel_type}" Target="{target}"/>')
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
{''.join(items)}
</Relationships>
"""


def content_types(slide_count, image_names):
    overrides = [
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
        '<Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>',
        '<Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>',
        '<Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>',
    ]
    for idx in range(1, slide_count + 1):
        overrides.append(f'<Override PartName="/ppt/slides/slide{idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Default Extension="jpg" ContentType="image/jpeg"/>
  <Default Extension="jpeg" ContentType="image/jpeg"/>
  {''.join(overrides)}
</Types>
"""


def presentation_xml(slide_count):
    sld_ids = "".join(f'<p:sldId id="{255 + idx}" r:id="rId{idx + 1}"/>' for idx in range(1, slide_count + 1))
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
  <p:sldIdLst>{sld_ids}</p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}" type="wide"/>
  <p:notesSz cx="6858000" cy="9144000"/>
  <p:defaultTextStyle><a:defPPr><a:defRPr lang="en-US"/></a:defPPr></p:defaultTextStyle>
</p:presentation>
"""


def presentation_rels(slide_count):
    rels = [("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster", "slideMasters/slideMaster1.xml")]
    for idx in range(1, slide_count + 1):
        rels.append((f"rId{idx + 1}", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide", f"slides/slide{idx}.xml"))
    rels.extend(
        [
            (f"rId{slide_count + 2}", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps", "presProps.xml"),
            (f"rId{slide_count + 3}", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps", "viewProps.xml"),
            (f"rId{slide_count + 4}", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles", "tableStyles.xml"),
            (f"rId{slide_count + 5}", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme", "theme/theme1.xml"),
        ]
    )
    return rels_xml(rels)


def slide_master():
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
  <p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles>
</p:sldMaster>
"""


def slide_layout():
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>
"""


def theme():
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Santhosh Theme">
  <a:themeElements>
    <a:clrScheme name="Santhosh">
      <a:dk1><a:srgbClr val="17202A"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="24292F"/></a:dk2><a:lt2><a:srgbClr val="F6F8FA"/></a:lt2>
      <a:accent1><a:srgbClr val="1F6FEB"/></a:accent1><a:accent2><a:srgbClr val="12805C"/></a:accent2>
      <a:accent3><a:srgbClr val="D97706"/></a:accent3><a:accent4><a:srgbClr val="CF222E"/></a:accent4>
      <a:accent5><a:srgbClr val="6E7781"/></a:accent5><a:accent6><a:srgbClr val="0969DA"/></a:accent6>
      <a:hlink><a:srgbClr val="0969DA"/></a:hlink><a:folHlink><a:srgbClr val="8250DF"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Segoe UI"><a:majorFont><a:latin typeface="Segoe UI"/></a:majorFont><a:minorFont><a:latin typeface="Segoe UI"/></a:minorFont></a:fontScheme>
    <a:fmtScheme name="Office"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>
  </a:themeElements>
</a:theme>
"""


def build_slides():
    images = {
        "home": ROOT / "demo" / "santhosh-live-home.jpg",
        "evaluated": ROOT / "demo" / "santhosh-live-evaluated.jpg",
        "qa": ROOT / "demo" / "santhosh-live-policy-qa.jpg",
    }
    slides = []

    slides.append(
        {
            "xml": slide_xml(
                [
                    shape(2, emu(0.6), emu(0.72), emu(12.0), emu(1.35), ["Santhosh Travel Reimbursement Agent", "Live app, architecture, agentic flow, audit trail"], 32, "FFFFFF", "FFFFFF", "17202a", True, "rect"),
                    shape(3, emu(0.82), emu(2.35), emu(3.65), emu(1.45), ["Purpose", "Evaluate employee travel reimbursement claims against policy, receipts, limits, and approval rules."], 20, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(4, emu(4.85), emu(2.35), emu(3.65), emu(1.45), ["Prototype Surface", "Single notebook plus generated browser UI with claim upload, policy Q&A, dashboard, and JSON output."], 20, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(5, emu(8.88), emu(2.35), emu(3.65), emu(1.45), ["AI Boundary", "LLM plans tools and explains results; deterministic tools calculate amounts and routing."], 20, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(6, emu(0.82), emu(4.35), emu(11.7), emu(1.4), ["Key deliverables", "- santhoshguptam.ipynb", "- santhosh_Travel_Reimbursement_Agent.html", "- Policy-grounded final JSON for all five claims", "- Tests, audit trail, and lightweight MCP-style tool registry"], 19, "EEF5FF", "B6D7FF", "17202a", True),
                ]
            ),
            "images": [],
        }
    )

    slides.append(
        {
            "xml": slide_xml(
                [
                    title_shape("Live App: Claim Intake and Policy Q&A"),
                    image_pic(3, "rId1", emu(0.55), emu(1.1), emu(7.65), emu(4.8)),
                    shape(4, emu(8.45), emu(1.15), emu(4.15), emu(4.65), ["What the user can do", "- Paste or upload one claim JSON file", "- Load a sample claim", "- Evaluate claim and see generated response", "- Ask policy questions in the same UI", "- Review raw structured JSON"], 21, "FFFFFF", "D0D7DE", "17202a", True),
                ]
            ),
            "images": [images["home"]],
        }
    )

    slides.append(
        {
            "xml": slide_xml(
                [
                    title_shape("Evaluation Output: Summary, Audit, JSON"),
                    image_pic(3, "rId1", emu(0.55), emu(1.1), emu(7.65), emu(4.8)),
                    shape(4, emu(8.45), emu(1.15), emu(4.15), emu(4.65), ["Response panel", "- Claim ID", "- Decision", "- Reason / explanation", "- Auto-approval next step", "- Audit trail with context, tools, checks", "- Raw JSON with exact required fields"], 21, "FFFFFF", "D0D7DE", "17202a", True),
                ]
            ),
            "images": [images["evaluated"]],
        }
    )

    slides.append(
        {
            "xml": slide_xml(
                [
                    title_shape("Policy Q&A: Grounded, Brief Answers"),
                    image_pic(3, "rId1", emu(0.55), emu(1.1), emu(7.65), emu(4.8)),
                    shape(4, emu(8.45), emu(1.15), emu(4.15), emu(4.65), ["Answer format", "- Answer: recommended handling", "- Reason: specific policy rationale", "- Next step: action to resolve or auto-approve", "- Policy: stable POL-* references", "", "Example: business-class airfare routes to Manual Review unless pre-approval exists."], 20, "FFFFFF", "D0D7DE", "17202a", True),
                ]
            ),
            "images": [images["qa"]],
        }
    )

    flow_y = emu(1.35)
    slides.append(
        {
            "xml": slide_xml(
                [
                    title_shape("Architecture and Agentic Flow"),
                    shape(3, emu(0.55), flow_y, emu(1.9), emu(0.9), ["1. Intake", "JSON / file upload"], 17, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(4, emu(2.75), flow_y, emu(1.9), emu(0.9), ["2. Planner", "LLM or fallback tool plan"], 17, "EEF5FF", "B6D7FF", "17202a", True),
                    shape(5, emu(4.95), flow_y, emu(1.9), emu(0.9), ["3. MCP registry", "Named tool adapter"], 17, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(6, emu(7.15), flow_y, emu(1.9), emu(0.9), ["4. Policy tools", "Receipts, limits, thresholds"], 17, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(7, emu(9.35), flow_y, emu(1.9), emu(0.9), ["5. Synthesis", "Decision and amounts"], 17, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(8, emu(11.25), flow_y, emu(1.45), emu(0.9), ["6. Output", "Validated JSON"], 16, "DAFBE1", "8FD19E", "17202a", True),
                    shape(9, emu(0.7), emu(3.0), emu(3.0), emu(1.5), ["Policy context", "- Appendix A rules", "- Stable POL-* IDs", "- Category and limit tables"], 18, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(10, emu(4.0), emu(3.0), emu(3.0), emu(1.5), ["Tool layer", "- policy_lookup_tool", "- receipt_completeness_tool", "- per_diem_limit_tool", "- approval_threshold_tool"], 18, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(11, emu(7.3), emu(3.0), emu(2.9), emu(1.5), ["Audit trail", "- Retrieved context", "- Tools called", "- Intermediate checks", "- Validation result"], 18, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(12, emu(10.5), emu(3.0), emu(2.0), emu(1.5), ["UI / notebook", "- Dashboard", "- Claim result", "- Policy Q&A"], 18, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(13, emu(0.8), emu(5.2), emu(11.6), emu(0.75), ["Flow summary: Claim -> Planner -> MCP-style tools -> Policy checks -> Decision synthesis -> Validator -> Dashboard and JSON output"], 20, "17202A", "17202A", "FFFFFF", False, "roundRect"),
                ]
            ),
            "images": [],
        }
    )

    slides.append(
        {
            "xml": slide_xml(
                [
                    title_shape("Tools, Checks, and Auditability"),
                    shape(3, emu(0.7), emu(1.25), emu(3.75), emu(4.9), ["Meaningful tools", "- policy_lookup_tool", "- category_eligibility_tool", "- receipt_completeness_tool", "- per_diem_limit_tool", "- airfare_class_tool", "- timeliness_tool", "- approval_threshold_tool", "- output_validator_tool"], 20, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(4, emu(4.85), emu(1.25), emu(3.75), emu(4.9), ["Intermediate checks", "- Missing receipts route to Manual Review", "- Meals capped at $75/day", "- Lodging capped at $200/night", "- Ground transport capped at $50/day", "- Business/first airfare is an exception", "- Over $2,000 needs director review"], 20, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(5, emu(9.0), emu(1.25), emu(3.35), emu(4.9), ["Audit trail", "- Records retrieved policy context", "- Records each tool call", "- Stores structured tool output", "- Shows synthesis and validation", "- Kept outside final JSON so assignment schema remains exact"], 20, "FFFFFF", "D0D7DE", "17202a", True),
                ]
            ),
            "images": [],
        }
    )

    slides.append(
        {
            "xml": slide_xml(
                [
                    title_shape("Sample Claim Outcomes"),
                    shape(3, emu(0.7), emu(1.25), emu(12.0), emu(4.8), [
                        "Results from the five provided Appendix B claims",
                        "CLM-001: APPROVE - $1,110 approved, $0 deducted",
                        "CLM-002: REJECT - ineligible items, $380 deducted",
                        "CLM-003: PARTIAL_APPROVE - $840 approved, $100 deducted",
                        "CLM-004: MANUAL_REVIEW - premium airfare, missing lodging receipt, director threshold",
                        "CLM-005: MANUAL_REVIEW - missing meal receipt and meal cap overage",
                        "",
                        "Manual Review is used for uncertainty, missing documents, exceptions, late claims, unknown categories, and high-value cases."
                    ], 22, "FFFFFF", "D0D7DE", "17202a", True),
                ]
            ),
            "images": [],
        }
    )

    slides.append(
        {
            "xml": slide_xml(
                [
                    title_shape("How to Run and Demo"),
                    shape(3, emu(0.7), emu(1.25), emu(5.6), emu(4.9), ["Notebook", "1. Open santhoshguptam.ipynb", "2. Run all cells top-to-bottom", "3. Review Dashboard, Sample Outputs, Design Notes, and Final Structured Results", "", "Final cell prints JSON array with exactly the required fields."], 20, "FFFFFF", "D0D7DE", "17202a", True),
                    shape(4, emu(6.65), emu(1.25), emu(5.85), emu(4.9), ["Browser app commands", "cd C:\\AI_Engineer\\TravelClaim", "python run_notebook_as_html.py", "python -m http.server 8011 --bind 127.0.0.1", "", "Open: http://127.0.0.1:8011/santhosh_Travel_Reimbursement_Agent.html"], 17, "FFFFFF", "D0D7DE", "17202a", True),
                ]
            ),
            "images": [],
        }
    )
    return slides


def main():
    slides = build_slides()
    media_items = []
    for idx, slide in enumerate(slides, 1):
        for img_idx, image in enumerate(slide["images"], 1):
            if not image.exists():
                raise FileNotFoundError(image)
            validate_image(image)
            media_items.append((idx, img_idx, image))

    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types(len(slides), media_items))
        z.writestr("_rels/.rels", rels_xml([("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument", "ppt/presentation.xml")]))
        z.writestr("ppt/presentation.xml", presentation_xml(len(slides)))
        z.writestr("ppt/_rels/presentation.xml.rels", presentation_rels(len(slides)))
        z.writestr("ppt/slideMasters/slideMaster1.xml", slide_master())
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", rels_xml([
            ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout", "../slideLayouts/slideLayout1.xml"),
            ("rId2", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme", "../theme/theme1.xml"),
        ]))
        z.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout())
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", rels_xml([
            ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster", "../slideMasters/slideMaster1.xml"),
        ]))
        z.writestr("ppt/theme/theme1.xml", theme())
        z.writestr("ppt/presProps.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentationPr xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>')
        z.writestr("ppt/viewProps.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:viewPr xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>')
        z.writestr("ppt/tableStyles.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>')

        for slide_idx, slide in enumerate(slides, 1):
            z.writestr(f"ppt/slides/slide{slide_idx}.xml", slide["xml"])
            rels = []
            for img_idx, image in enumerate(slide["images"], 1):
                media_name = f"image{slide_idx}_{img_idx}{image.suffix.lower()}"
                rels.append((f"rId{img_idx}", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image", f"../media/{media_name}"))
                z.write(image, f"ppt/media/{media_name}")
            if rels:
                z.writestr(f"ppt/slides/_rels/slide{slide_idx}.xml.rels", rels_xml(rels))
            else:
                z.writestr(f"ppt/slides/_rels/slide{slide_idx}.xml.rels", rels_xml([]))

    print(OUT)


if __name__ == "__main__":
    main()
