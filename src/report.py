"""Build reports/*.md and PDFs from the pipeline outputs."""
import json
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,Spacer
ROOT=Path(__file__).resolve().parents[1]; O=ROOT/'outputs'; R=ROOT/'reports'
r=json.loads((O/'results.json').read_text(encoding='utf-8')); w=pd.read_csv(O/'weekly_lift.csv'); ex=pd.read_csv(O/'experiment.csv').set_index('metric')
cm=ex.loc['All-hours variable margin per user (INR)']
memo=f"""# CFO memo: Night Owl
## Decision
Do not roll out free night delivery. Do not expand night delivery; give it 4 weeks to approach break-even, and plan to pause Hyderabad and Gurugram night stores if they do not.
## Evidence
- Night contribution is INR {r['night_cm']:.2f} per order against INR {r['day_cm']:.2f} by day: a loss of INR {-r['total_night_loss']/1e5:.2f} lakh over 8 weeks.
- A store-night averages {r['orders_per_store_night']:.1f} orders; break-even at current variable margin is {r['breakeven']:.1f}.
- Free delivery raised night orders per user {r['lift']:.1f}%, but all-hours variable margin per user fell INR {-cm.difference:.2f} (95% CI {cm.ci_low:.2f} to {cm.ci_high:.2f}). Weekly lift fell from {w.lift_pct.iloc[0]:.1f}% to {w.lift_pct.iloc[-1]:.1f}%.
## Risks
- Pausing stores may lose day-time loyalty; this data does not measure that.
- Refunds are outside the margin formula. Deducting lost goods margin gives INR {r['cm_refund_margin']:.2f}; deducting full refunded value gives INR {r['cm_refund_full']:.2f} per night order.
- Eight weeks is short, and the final-week lift is a single observation.
"""
method=f"""# Methodology and data notes
## Cleaning
Timestamps (legacy_pos UTC + 5h30) and city names are normalised before deduplication on order_id. The build stops if duplicates disagree on any business field, so the retained row does not depend on order. Test and cancelled rows are excluded. Refund IDs end in -R and are attached to the original order, so they take its date and city.
## Store-nights
16 night-enabled stores x 56 nights (28 Sep to 22 Nov) = {r['grid']} combinations, built as a full cross join. Zero-order combinations: {r['zero_store_nights']}. Full grid: outputs/store_night_grid.csv.
## Margin and refunds
cost_sheet.json defines net revenue as 22% of (GMV - discount) plus delivery fee, with no refund term. Margin therefore excludes refunds; this is an interpretation of that definition. Refund rates are reported separately and the CFO memo shows the sensitivity.
## Experiment
Balance: sample ratio p = {r['srm_p']:.2f}; pre-launch orders per user are compared in the table. Welch t-tests for means, two-proportion z-test for conversion, 95% intervals. AOV covers buyers only, so it is conditional on ordering. Variable margin excludes the shared fixed store cost. No multiple-testing correction.
"""
ai="""# AI usage and validation
## Where AI helped
Claude (AI) profiled the data and drafted the pipeline, SQL, dashboard and reports.
## Validation
All 12 answers are computed twice, in pandas and in DuckDB SQL from the raw CSVs; the build fails on any mismatch. Duplicate agreement, refund matching and the 896-row grid are asserted. Both implementations were AI-written, so they can share a wrong assumption.
## AI mistake caught
The first refund check assumed refund rows reuse the order_id, as "linked by order_id" suggests. It matched 0 of 10,128 refund rows. Inspecting the IDs showed a -R suffix; stripping it matched every unique refund.
## Human review
Add the checks you performed yourself before submitting.
"""
for name,text in [('cfo_memo',memo),('methodology',method),('ai_usage',ai)]: (R/f'{name}.md').write_text(text,encoding='utf-8')
S=getSampleStyleSheet(); 
def md(text):
    for l in text.strip().split('\n'):
        yield Paragraph(l.lstrip('#- '),S['Heading1' if l.startswith('# ') else 'Heading2' if l.startswith('##') else 'BodyText'],bulletText='•' if l.startswith('- ') else None)
def table(f,cols=None,widths=None):
    t=pd.read_csv(O/f); t=t[cols] if cols else t
    cell=lambda v:Paragraph(f'{v:,.4g}' if isinstance(v,float) else str(v),S['BodyText'])
    return Table([[cell(c) for c in t.columns]]+[[cell(v) for v in row] for row in t.itertuples(index=False)],colWidths=widths,repeatRows=1,style=[('LINEBELOW',(0,0),(-1,-1),.3,colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP')])
def pdf(name,story): SimpleDocTemplate(str(R/name),leftMargin=40,rightMargin=40).build(story)
pdf('cfo_memo.pdf',list(md(memo)))
pdf('zippto_report.pdf',[*md(memo),Spacer(1,20),*md(method),Paragraph('Data quality audit',S['Heading2']),table('data_quality.csv',widths=[140,60,60,255]),
 Paragraph('12 business answers (SQL in outputs/answers.md)',S['Heading2']),table('answers.csv',['q','question','result'],[40,225,250]),
 Paragraph('Experiment',S['Heading2']),table('experiment.csv',widths=[125,55,60,60,55,55,105]),table('weekly_lift.csv'),*md(ai)])
print('Reports written')
