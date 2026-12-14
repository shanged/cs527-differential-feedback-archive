"""Build the five-page course report from preserved experiment summaries.

Uses bundled python-docx and ReportLab; does not run Docker or a model.
"""
from pathlib import Path
import json
import shutil
import subprocess
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.graphics.shapes import Drawing, String, Rect
from reportlab.graphics.charts.barcharts import VerticalBarChart, HorizontalBarChart
from reportlab.graphics import renderPDF, renderSVG
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / 'differential-feedback'
WORK = ROOT / 'tmp/final-report-20261209'
DOCX = ROOT / 'output/docx/CS527_Final_Report_Edward_Shang.docx'
PDF = ROOT / 'output/pdf/CS527_Final_Report_Edward_Shang.pdf'
BLUE, ORANGE, GREEN, GRAY = map(HexColor, ['#21618C', '#D97732', '#307D54', '#B7BEC5'])
STUDIES = ['lite_mixed_100', 'matched_repeat_20261128_r2/limited',
           'lite_mixed_100_revision_limited', 'matched_repeat_20261128_r2/revision_limited']


def read(path):
    return json.loads(path.read_bytes())


def figure_files(drawing, name):
    pdf = WORK / (name + '.pdf')
    renderPDF.drawToFile(drawing, str(pdf))
    renderSVG.drawToFile(drawing, str(WORK / (name + '.svg')))
    poppler = shutil.which('pdftoppm.exe')
    if poppler is None:
        raise RuntimeError('Bundled Poppler is required')
    subprocess.run([poppler, '-r', '240', '-singlefile', '-png', str(pdf),
                    str(WORK / name)], check=True, capture_output=True)
    return WORK / (name + '.png')


def legend(d, x, y, color, text):
    d.add(Rect(x, y - 2, 8, 8, fillColor=color, strokeColor=None))
    d.add(String(x + 12, y, text, fontName='TNR', fontSize=10))


def results_figure(summaries):
    d = Drawing(468, 200)
    c = VerticalBarChart()
    c.x, c.y, c.width, c.height = 39, 39, 417, 135
    c.data = [[s['successes'][a] for s in summaries] for a in ('baseline', 'differential')]
    c.categoryAxis.categoryNames = ['4 calls\nOriginal', '4 calls\nRepeat', '3 revisions\nOriginal', '3 revisions\nRepeat']
    c.categoryAxis.labels.fontName = 'TNR'
    c.categoryAxis.labels.fontSize = 10
    c.categoryAxis.labels.boxAnchor = 'n'
    c.valueAxis.valueMin, c.valueAxis.valueMax, c.valueAxis.valueStep = 0, 100, 20
    c.valueAxis.labels.fontName, c.valueAxis.labels.fontSize = 'TNR', 9
    c.valueAxis.visibleGrid = True
    c.valueAxis.gridStrokeColor = HexColor('#E0E0E0')
    c.bars[0].fillColor, c.bars[1].fillColor = BLUE, ORANGE
    c.bars.strokeColor = None
    c.barLabels.fontName, c.barLabels.fontSize = 'TNR-Bold', 10
    c.barLabels.nudge = 5
    c.barLabelFormat = '%d'
    c.groupSpacing, c.barSpacing = 14, 3
    d.add(c)
    d.add(String(3, 187, 'Successful reproductions (%)', fontName='TNR', fontSize=10))
    legend(d, 283, 187, BLUE, 'Baseline')
    legend(d, 372, 187, ORANGE, 'Paired')
    return figure_files(d, 'reproduction-results')


def acceptance_figure(summary):
    d = Drawing(468, 137)
    c = HorizontalBarChart()
    c.x, c.y, c.width, c.height = 62, 27, 392, 76
    # ReportLab draws the first category at the bottom.
    arms = ['differential', 'baseline']
    c.data = [[summary['successes'][a] for a in arms],
              [summary['metrics'][a]['fixed_still_fails'] for a in arms],
              [100-summary['metrics'][a]['accepted'] for a in arms]]
    c.categoryAxis.categoryNames = ['Paired', 'Baseline']
    c.categoryAxis.style = 'stacked'
    c.categoryAxis.labels.fontName, c.categoryAxis.labels.fontSize = 'TNR', 11
    c.valueAxis.valueMin, c.valueAxis.valueMax, c.valueAxis.valueStep = 0, 100, 20
    c.valueAxis.labels.fontName, c.valueAxis.labels.fontSize = 'TNR', 9
    c.valueAxis.visibleGrid = True
    c.valueAxis.gridStrokeColor = HexColor('#E0E0E0')
    for i, color in enumerate([GREEN, ORANGE, GRAY]):
        c.bars[i].fillColor = color
    c.bars.strokeColor = None
    d.add(c)
    # Center labels on segments using the category centers of this chart.
    for index, values in enumerate(zip(*c.data)):
        start = 0
        y = c.y + c.height*(index + 0.5)/2 - 3
        for j, value in enumerate(values):
            d.add(String(c.x + c.width*(start+value/2)/100, y, str(value),
                         textAnchor='middle', fontName='TNR-Bold', fontSize=11,
                         fillColor=HexColor('#FFFFFF') if j < 2 else HexColor('#111111')))
            start += value
    legend(d, 63, 121, GREEN, 'Success')
    legend(d, 155, 121, ORANGE, 'Accepted, fixed check fails')
    legend(d, 344, 121, GRAY, 'Not accepted')
    d.add(String(222, 4, 'Number of issues (100 per arm)', fontName='TNR', fontSize=9))
    return figure_files(d, 'acceptance-outcomes')


def resource_figure(summary):
    d = Drawing(468, 122)
    panels = [(0, 'Total tokens (millions)', [sum(summary['metrics'][a][k] for k in ('input_tokens','output_tokens'))/1e6 for a in ('baseline','differential')], 3, '%.2f'),
              (240, 'Estimated API cost (USD)', [summary['metrics'][a]['estimated_cost_usd'] for a in ('baseline','differential')], 1, '$%.2f')]
    for offset, label, vals, maximum, fmt in panels:
        d.add(String(offset+8, 108, label, fontName='TNR', fontSize=10))
        c=VerticalBarChart()
        c.x,c.y,c.width,c.height = offset+32,26,180,65
        c.data=[vals]
        c.categoryAxis.categoryNames=['Baseline','Paired']
        c.categoryAxis.labels.fontName,c.categoryAxis.labels.fontSize='TNR',9
        c.valueAxis.valueMin,c.valueAxis.valueMax,c.valueAxis.valueStep=0,maximum,maximum/2
        c.valueAxis.labels.fontName,c.valueAxis.labels.fontSize='TNR',8
        c.bars[(0,0)].fillColor,c.bars[(0,1)].fillColor=BLUE,ORANGE
        c.bars.strokeColor=None
        c.barLabels.fontName,c.barLabels.fontSize='TNR-Bold',10
        c.barLabelFormat=fmt
        c.barLabels.nudge=4
        d.add(c)
    return figure_files(d, 'resource-use')


def font_style(style, size):
    style.font.name = 'Times New Roman'
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0,0,0)
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn('w:rFonts'))
    if fonts is None:
        fonts = OxmlElement('w:rFonts'); rpr.append(fonts)
    for key in list(fonts.attrib):
        if key.endswith('Theme'):
            del fonts.attrib[key]
    for key in ('ascii','hAnsi','eastAsia','cs'):
        fonts.set(qn('w:'+key), 'Times New Roman')


def paragraph(doc, text, style=None):
    p=doc.add_paragraph(text,style)
    p.paragraph_format.widow_control=True
    return p


def heading(doc, text, new_page=False):
    p=doc.add_paragraph(text,'Heading 1')
    p.paragraph_format.page_break_before=new_page
    return p


def subheading(doc,text):
    return doc.add_paragraph(text,'Heading 2')


def caption(doc,text):
    p=paragraph(doc,text,'Caption')
    p.paragraph_format.keep_with_next=False
    return p


def picture(doc,path):
    p=doc.add_paragraph()
    p.paragraph_format.space_after=Pt(0)
    p.paragraph_format.keep_with_next=True
    p.add_run().add_picture(str(path),width=Inches(6.5))


def table(doc,headers,rows,widths):
    t=doc.add_table(rows=1, cols=len(headers))
    t.autofit=False
    for i,w in enumerate(widths):t.columns[i].width=Inches(w)
    for i,value in enumerate(headers):t.rows[0].cells[i].text=value
    for row in rows:
        for cell,value in zip(t.add_row().cells,row):cell.text=str(value)
    for ri,row in enumerate(t.rows):
        props=row._tr.get_or_add_trPr()
        props.append(OxmlElement('w:cantSplit'))
        if ri==0:props.append(OxmlElement('w:tblHeader'))
        for ci,cell in enumerate(row.cells):
            cell.width=Inches(widths[ci])
            pr=cell._tc.get_or_add_tcPr()
            shd=OxmlElement('w:shd');shd.set(qn('w:fill'),'E9ECEF' if ri==0 else ('F8F8F8' if ri%2==0 else 'FFFFFF'));pr.append(shd)
            margins=OxmlElement('w:tcMar')
            for edge in ('top','bottom','left','right'):
                e=OxmlElement('w:'+edge);e.set(qn('w:w'),'60');e.set(qn('w:type'),'dxa');margins.append(e)
            pr.append(margins)
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0
                for r in p.runs:r.font.size=Pt(10.5);r.bold=ri==0
    return t


def reference(doc,number,text,url):
    p=paragraph(doc,f'[{number}] {text} ','References')
    link=OxmlElement('w:hyperlink')
    from docx.opc.constants import RELATIONSHIP_TYPE
    link.set(qn('r:id'),p.part.relate_to(url,RELATIONSHIP_TYPE.HYPERLINK,is_external=True))
    run=OxmlElement('w:r');pr=OxmlElement('w:rPr');fonts=OxmlElement('w:rFonts');fonts.set(qn('w:ascii'),'Times New Roman');fonts.set(qn('w:hAnsi'),'Times New Roman');pr.append(fonts)
    size=OxmlElement('w:sz');size.set(qn('w:val'),'19');pr.append(size);run.append(pr)
    txt=OxmlElement('w:t');txt.text=url;run.append(txt);link.append(run);p._p.append(link)


def main():
    WORK.mkdir(parents=True,exist_ok=True)
    DOCX.parent.mkdir(parents=True,exist_ok=True);PDF.parent.mkdir(parents=True,exist_ok=True)
    pdfmetrics.registerFont(TTFont('TNR',r'C:\Windows\Fonts\times.ttf'))
    pdfmetrics.registerFont(TTFont('TNR-Bold',r'C:\Windows\Fonts\timesbd.ttf'))
    ss=[read(PROJECT/'runs/final-evaluation'/s/'summary.json') for s in STUDIES]
    assert [(s['successes']['baseline'],s['successes']['differential']) for s in ss]==[(65,36),(61,41),(59,50),(62,49)]
    assert [(ss[2]['metrics'][a]['accepted'],ss[2]['metrics'][a]['fixed_still_fails']) for a in ('baseline','differential')]==[(88,29),(59,9)]
    figs=[results_figure(ss),acceptance_figure(ss[2]),resource_figure(ss[2])]
    doc=Document();sec=doc.sections[0]
    sec.page_width,sec.page_height=Inches(8.5),Inches(11)
    sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
    sec.footer_distance=Inches(.45)
    for name,size in [('Normal',12),('Title',17),('Heading 1',14),('Heading 2',12),('Caption',10),('Footer',10)]:font_style(doc.styles[name],size)
    from docx.enum.style import WD_STYLE_TYPE
    font_style(doc.styles.add_style('References',WD_STYLE_TYPE.PARAGRAPH),9.5)
    normal=doc.styles['Normal'].paragraph_format
    normal.line_spacing=1.08;normal.space_after=Pt(5)
    for name in ('Heading 1','Heading 2'):
        pf=doc.styles[name].paragraph_format;pf.keep_with_next=True;pf.space_before=Pt(8);pf.space_after=Pt(4)
        doc.styles[name].font.bold=True
    doc.styles['Caption'].paragraph_format.space_after=Pt(6)
    doc.styles['Caption'].paragraph_format.line_spacing=1.0
    doc.styles['References'].paragraph_format.space_after=Pt(4)
    doc.styles['References'].paragraph_format.line_spacing=1.0
    for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
    foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');foot._p.append(fld)

    # Page 1: context and attribution, without a separate cover page.
    p=paragraph(doc,'Differential Execution Feedback for LLM-Based Bug Reproduction Test Generation','Title')
    p.paragraph_format.space_after=Pt(6)
    paragraph(doc,'Edward Shang (NetID: ershang2)\nCS527 Final Project Report, December 10, 2026')
    subheading(doc,'Abstract')
    paragraph(doc,'A failing generated test may expose a reported bug, incorrect setup, or a mistaken assertion. This project tests whether a minimally changed passing control improves execution-guided bug reproduction. I implemented jointly revised target/control tests and compared them with an iterative single-target baseline on 100 selected SWT-Bench Lite issues. Across four comparisons, baseline achieved 59-65 successes and paired achieved 36-50. Paired had a lower fixed-check failure fraction among accepted targets, but accepted fewer targets and used more resources. The results identify control construction and review overhead as limitations of the tested implementation.')
    heading(doc,'1. Introduction')
    paragraph(doc,'Turning a natural-language bug report into an executable reproduction requires the correct setup, triggering input, operation, and expected behavior. An LLM can generate a plausible test that fails for an unrelated reason. Execution-guided revision can repair errors, but failure alone does not establish issue relevance.')
    paragraph(doc,'The revised proposal investigates a specific modification: run a target containing the suspected trigger beside a control that minimally changes it. Their contrast may reveal whether a failure depends on the trigger. The research question is whether this additional evidence improves successful reproduction under matched conditions. The hypothesis was that controls would reduce unrelated failures enough to improve overall delivery. The contribution is a working adaptation, matched experiments, and failure analysis; the measured results do not support the hypothesis for this implementation.')
    heading(doc,'2. Related work')
    paragraph(doc,'Issue2Test gathers issue-related context and refines candidates using execution feedback and failure-alignment checks [1]. My baseline adopts these principles without replicating its complete agent. SWT-Bench supplies real issues, fixes, reference tests, and the fail-to-pass evaluation setting [2].')
    paragraph(doc,'iCoRe motivates distinguishing production and test context during retrieval [3]; this project uses bounded lexical and source-structure heuristics, not its full iterative retriever. ReProAgent motivates reviewing the issue, test, and observed failure together [4]. Related-test construction also draws on metamorphic-testing ideas exemplified by MR-Scout [5]. The project implements neither its relation mining nor the complete published systems; it studies the additional target/control requirement.')

    # Page 2: methodology and resource definitions.
    heading(doc,'3. Approach and implementation',True)
    subheading(doc,'3.1 Common inputs and execution')
    paragraph(doc,'Benchmark records supply the public issue, repository, buggy commit, production fix, and reference tests. Published SWE-bench Docker images provide dependencies; small compatibility layers preserve the project source. Environment qualification verifies source identity, imports, and reference-test fail-to-pass behavior separately from generation.')
    paragraph(doc,'A Python controller retrieves identical buggy-source context for both arms: up to two production snippets and one existing-test snippet, each bounded to 1,800 UTF-8 bytes. Ranking uses lexical relevance, public identifiers and paths, and bounded function/test structure. GPT-5.6 Luna generates structured responses with low reasoning effort. No model fine-tuning is performed.')
    paragraph(doc,'Tests run separately in fresh Linux containers with pinned images, bounded resources, no runtime network, and no host mounts. The controller records pytest evidence, requests and replies, usage, and stopping reasons.')
    subheading(doc,'3.2 Baseline and paired revision')
    paragraph(doc,'The baseline generates one target, checks syntax and the test oracle (its expected-behavior assertion), and executes admitted code on the buggy revision. Structured feedback supports setup, API, and assertion repair. Acceptance requires an observed buggy failure and an in-loop LLM judgment that the failure matches the issue.')
    paragraph(doc,'Paired generation returns a complete target and a typed edit to an input, such as a string, integer, or Boolean. The controller constructs the control and screens operation changes, unsupported edits, and weakened assertions. Both tests execute on equivalent buggy states. Shared failures prompt setup/logic repair or reconsideration of the control; shared passes prompt trigger/oracle revision. A passing target with a failing control challenges the proposed distinction. Both members may change between iterations.')
    paragraph(doc,'Paired acceptance requires target failure, control success, and review approval. The control is diagnostic; only the selected target is the output. A useful target without a qualifying control is not counted as paired success. A passing control alone does not certify semantic relevance.')
    subheading(doc,'3.3 Stopping and held-out evaluation')
    table(doc,['Policy','Actual constraint'],[
        ['Four-call','Four total API calls including reviews; 60,000 cumulative input tokens, 16,000 output tokens, and a $0.05 local cap per arm.'],
        ['Three-revision','Initial candidate plus up to three revisions; reviews are additional. No independent cumulative per-issue call/spend cutoff; per-request and campaign limits remain.']
    ],[1.15,5.35])
    paragraph(doc,'Four calls generally allow only an initial candidate and one revision when each receives a review. The three-revision policy permits at most four candidate generations and twelve calls including review-format repair. Each request allows up to 60,000 input and 4,000 output tokens. Targets are frozen before campaign audit and official-fix evaluation. Neither the fix, golden tests, nor fixed outcomes enter model feedback. Success requires accepted-target failure on buggy code and a fixed-code pass; its rate uses all 100 issues, including rejections and stops.')

    # Page 3: all four final outcomes, not averages alone.
    heading(doc,'4. Evaluation settings and results',True)
    subheading(doc,'4.1 Cohort and matched comparisons')
    paragraph(doc,'The cohort contains 100 selected SWT-Bench Lite issues: SymPy 62, Sphinx 10, Matplotlib 9, xarray 5, scikit-learn 4, Seaborn 4, pytest 3, Flask 2, and Requests 1. SymPy is a symbolic-mathematics library. Declared ordering and environment qualification excluded prior development cases; 41 preparation exclusions covered old Python, pull timeouts, import failures, and reference applicability. Cases were not selected by generated success.')
    paragraph(doc,'Within a comparison, both arms share the issue, model settings, source context, image, and resource policy; arm order alternates by issue. The three-revision policy was a post-hoc follow-up after the original results, not a predeclared pure budget ablation. Each policy has two fresh runs without inherited model trajectories. All four revisit the same issues: 100 distinct cases and 800 issue/arm runs, not 800 independent cases.')
    subheading(doc,'4.2 Delivered reproductions')
    picture(doc,figs[0])
    caption(doc,'Figure 1. Accepted targets failing buggy code and passing the official fix. Every bar has a 100-issue denominator, including rejections and generation/infrastructure stops.')
    paragraph(doc,'Baseline wins all four comparisons (Figure 1). Four-call means are 63.0% baseline and 38.5% paired; three-revision means are 60.5% and 49.5%. The observed gap narrows from 24.5 to 11.0 percentage points. Fresh stochastic trajectories and policy-dependent scheduling prevent attributing this difference solely to additional calls.')
    paragraph(doc,'In the original three-revision run, 39 issues succeed in both arms, 20 only in baseline, 11 only in paired, and 30 in neither. Five paired-only wins recur in the repeat. Several paired targets use behavioral properties rather than exact-output guesses. For example, SymPy 13647 checks preserved and inserted matrix-column slices; its control changes insertion position from 3 to 0. The baseline hard-codes an incorrect expected matrix and fails fixed code. This selected example illustrates a useful alternative oracle, not a causal benefit established for control feedback.')

    # Page 4: acceptance and resources, scoped to one run.
    heading(doc,'4.3 Acceptance and resource tradeoff',True)
    paragraph(doc,'The original three-revision run illustrates the distinction between acceptance and delivery. Baseline accepts 88 targets and delivers 59 successes; paired accepts 59 and delivers 50 (Figure 2). Accepted-target fixed-failure fractions are 29/88 (33.0%) and 9/59 (15.3%). Equivalently, 67.0% and 84.7% of accepted targets pass the complete check.')
    picture(doc,figs[1])
    caption(doc,'Figure 2. Outcomes in the original three-revision run. Each arm totals 100 issues; orange segments are accepted targets that still fail after the official fix.')
    paragraph(doc,'Paired has a lower accepted-target fixed-failure fraction in every comparison: 21.7% versus 25.3% in four-call original, 12.8% versus 29.1% in its repeat, and 18.3% versus 30.3% in the three-revision repeat. These conditional mechanical rates do not establish semantic precision: the accepted sets differ and independent quality labels are missing.')
    picture(doc,figs[2])
    caption(doc,'Figure 3. Original three-revision resource use across all 100 issues per arm. Blue is baseline; orange is paired. Tokens include generation, revision, and review. Costs are local token-rate estimates.')
    paragraph(doc,'Baseline uses 282 calls, 949,377 input tokens, and 145,524 output tokens; paired uses 402 calls, 2,314,779 input tokens, and 302,540 output tokens. Paired therefore consumes about 2.4 times the total tokens and 2.3 times the estimated API cost. Summed model-request latency is 26.7 versus 56.8 minutes. Recorded generation-phase target/control execution totals 469 versus 1,096 seconds; these component sums exclude some orchestration and are not batch wall-clock time.')
    paragraph(doc,'Across the four final comparisons, response-based estimated API cost is $4.5711. Conservative accounting retains an additional $0.0122 debit for an uncertain HTTP 503 request. This is not exact provider-billing reconciliation. Raw responses, input/source hashes, stopping reasons, and results are preserved; accepted fixed checks have no unresolved outcomes, while generation stops remain in the original denominator.')

    # Page 5: limitations, extensions, conclusion and references all included.
    heading(doc,'5. Discussion',True)
    paragraph(doc,'Control completion is an additional synthesis task: a control may still trigger the bug, edit an unused input, or exceed the supported representation. The four-call runs contain 39 and 42 paired review-budget stops. Under three revisions, acceptance rises but 40 and 38 paired runs reach the revision limit. A budget-stop label does not prove a valid pair was merely awaiting review.')
    paragraph(doc,'A separate shared-seed diagnostic on 13 development cases compares target-only revision with hidden or visible control feedback. A fixed-source guard incorrectly rejected safe imports; all 52 endpoints were uniformly remeasured without new model calls or candidate changes. Corrected final-target fail-to-pass is 11/13 in each branch, regardless of workflow acceptance; each pair branch has only 5/13 fixed-passing targets with passing controls. Different initialization and stopping prevent substituting these diagnostic counts for the final results.')
    paragraph(doc,'Restricted edits and a similarity heuristic that rejects some valid small changes limit internal validity. The original scores retain that implementation. A separate repaired-profile cohort yields 15/20 baseline versus 9/20 paired successes; this post-study development result is not pooled. Independent semantic review of final target relevance, control validity, and issue-level control viability is missing. Model review is part of the method, not ground truth; unsuccessful construction does not establish that an issue lacks a meaningful control.')
    paragraph(doc,'Generalization is limited by 62% SymPy, environment-based selection, one backbone, two runs per policy, residual infrastructure stops, and adaptive development. Results are descriptive; repeated use of the same cases does not provide independent population samples. The custom pytest harness precludes direct leaderboard ranking. Future work should adjudicate semantic quality, repair accidental construction restrictions, and evaluate a broader predeclared cohort. Diverse control hypotheses might replace repeated repair of one control, but weak controls must not become positive evidence. Advisory-only controls change acceptance and require a separate matched experiment.')
    subheading(doc,'Conclusion')
    paragraph(doc,'Paired delivers fewer reproductions and uses more resources in these comparisons. Its accepted set has a lower observed fixed-failure fraction and includes exclusive successes, but these benefits do not offset lower delivery. Control construction and review must earn their additional cost.')
    subheading(doc,'References')
    reference(doc,1,'N. Nashid et al. Issue2Test: Generating Reproducing Test Cases from Issue Reports. 2025.','https://arxiv.org/abs/2503.16320')
    reference(doc,2,'N. Mündler et al. SWT-Bench: Testing and Validating Real-World Bug-Fixes with Code Agents. 2024.','https://arxiv.org/abs/2406.12952')
    reference(doc,3,'J. Wang et al. iCoRe: An Iterative Correlation-Aware Retriever for Bug Reproduction Test Generation. 2026.','https://arxiv.org/abs/2604.19224')
    reference(doc,4,'Q. Zhang et al. ReProAgent: Tool-Augmented Multi-Stage Agentic Generation of Bug Reproduction Tests from Issue Reports. 2026.','https://arxiv.org/abs/2607.09123')
    reference(doc,5,'C. Xu et al. MR-Scout: Automated Synthesis of Metamorphic Relations from Existing Test Cases. TOSEM, 2024.','https://arxiv.org/abs/2304.07548')
    doc.core_properties.author='Edward Shang'
    doc.core_properties.title='Differential Execution Feedback for LLM-Based Bug Reproduction Test Generation'
    doc.core_properties.subject='CS527 final report'
    doc.save(DOCX)
    evidence=dict(author='Edward Shang',netid='ershang2',source_summaries=[str(PROJECT/'runs/final-evaluation'/s/'summary.json') for s in STUDIES],
                  figures=[str(p) for p in figs],docx=str(DOCX),pdf=str(PDF),new_model_calls=0)
    (WORK/'build-manifest.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'docx':str(DOCX),'paragraph_words':sum(len(p.text.split()) for p in doc.paragraphs),'figures':3}))


if __name__=='__main__':
    main()
