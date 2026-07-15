import pandas as pd
import math, re
from datetime import datetime
from tkinter import *
from tkinter import filedialog, messagebox
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm


# ─────────────────────── helpers ───────────────────────

def clean_col(s):
    if pd.isna(s): return ''
    s = str(s).strip().lower()
    s = re.sub(r'[\s\-\.\:\/\\]+', '_', s)
    return re.sub(r'[^0-9a-z_]', '', s)

def get_val(row, cmap, *names, default=0):
    for n in names:
        k = cmap.get(n)
        if k and k in row:
            v = row[k]
            if pd.isna(v) or v == '': return default
            try:
                if isinstance(v, str): v = v.replace(',', '').strip()
                return float(v)
            except: return default
    return default

def get_txt(row, cmap, *names, default=''):
    for n in names:
        k = cmap.get(n)
        if k and k in row:
            v = row[k]
            if pd.isna(v): return default
            if isinstance(v, float) and v == int(v): return str(int(v))
            return str(v)
    return default

def fmt(v):
    try: return f"{int(round(float(v))):,}"
    except: return "0"


# ─────────────────────── measure slip height ───────────────────────

def measure_slip_height(has_uan):
    """Calculate exact slip height in pts based on content."""
    # Header block
    h  = 6 * mm   # org name
    h += 5 * mm   # remark
    h += 4.5 * mm # timeframe
    h += 2.5 * mm # separator
    # Name/PF/Slip row
    h += 4.5 * mm
    h += 2.5 * mm # separator
    # UAN + column header row
    h += 4 * mm
    h += 2 * mm   # separator under header
    # 7 data rows
    h += 7 * 4.2 * mm
    h += 2.5 * mm # separator above footer
    # Footer: 4 disclaimer lines (6pt each) + timestamp
    h += 4 * 6    # 4 lines × 6pt
    h += 5        # timestamp
    h += 4 * mm   # top + bottom inner pad in footer
    return h


# ─────────────────────── draw one slip ───────────────────────

def draw_slip(c, rec, recs_uan, cmap, cmap_uan, keys,
              sx, sy, slip_w,
              org, remark, timeframe, slip_num):
    """
    Draw slip with bottom-left at (sx, sy).
    Height is computed from content — no wasted space.
    Returns the actual height drawn (pts).
    """
    PX  = 5 * mm
    tx  = sx + PX
    rx  = sx + slip_w - PX
    mid = sx + slip_w / 2

    # ── collect values first ──
    name_txt = get_txt(rec, cmap, *keys['name'])
    pf_txt   = get_txt(rec, cmap, *keys['pf_no'])
    dept_txt = get_txt(rec, cmap, *keys['dept'])
    slip_val = get_txt(rec, cmap, *keys['slip_no'])
    slip_txt = slip_val if slip_val else str(slip_num)

    uan_txt = ''
    for r2 in recs_uan:
        if get_txt(r2, cmap_uan, *keys['pf_no']) == pf_txt:
            uan_txt = get_txt(r2, cmap_uan, *keys['uan'])
            break

    obown   = get_val(rec, cmap, *keys['obown'])
    obcom   = get_val(rec, cmap, *keys['obcom'])
    contown = get_val(rec, cmap, *keys['contown'])
    contcom = get_val(rec, cmap, *keys['contcom'])
    intown  = get_val(rec, cmap, *keys['intown'])
    intcom  = get_val(rec, cmap, *keys['intcom'])
    trf_own = get_val(rec, cmap, *keys['trf_own'])
    trf_com = get_val(rec, cmap, *keys['trf_com'])
    nrown   = get_val(rec, cmap, *keys['nrown'])
    nrcom   = get_val(rec, cmap, *keys['nrcom'])
    ff_own  = get_val(rec, cmap, *keys['ff_own'])
    ff_com  = get_val(rec, cmap, *keys['ff_com'])
    cl_own  = get_val(rec, cmap, *keys['cl_own'],  default=None)
    cl_comp = get_val(rec, cmap, *keys['cl_comp'], default=None)
    if cl_own is None or cl_comp is None:
        cl_own  = obown  + contown + intown + trf_own + nrown + ff_own
        cl_comp = obcom  + contcom + intcom + trf_com + nrcom + ff_com
    loan_bal = get_val(rec, cmap, *keys['loan_bal'])
    int_bal  = get_val(rec, cmap, *keys['int_bal'])

    table_rows = [
        ("OPENING BALANCE",              obown,   obcom,   obown+obcom,     0,        0),
        ("CONTRIBUTION DURING THE YEAR", contown, contcom, contown+contcom, 0,        0),
        ("I N T E R E S T",              intown,  intcom,  intown+intcom,   0,        0),
        ("TRANSFER",                     trf_own, trf_com, trf_own+trf_com, 0,        0),
        ("NR.LOAN TAKEN DURING THE YR.", nrown,   nrcom,   nrown+nrcom,     0,        0),
        ("FF CLOSING",                   ff_own,  ff_com,  ff_own+ff_com,   0,        0),
        ("CLOSING BALANCE",              cl_own,  cl_comp, cl_own+cl_comp,  loan_bal, int_bal),
    ]

    # ── measure exact height ──
    ROW_H   = 4.2 * mm
    DISC    = [
        "THIS IS COMPUTER GENERATED STATEMENT DOES NOT REQUIRE ANY SIGNATURE",
        "N.B: THIS STATEMENT SHALL BE ACCEPTED AS CORRECT & BINDING UPON THE",
        "MEMBER UNLESS ANY ERROR IS FOUND HEREIN IS REPORTED TO THE",
        "BOARD OF TRUSTEES IN WRITING WITHIN FORTNIGHT FROM THE DATE OF ISSUE.",
    ]
    DISC_LINE_H = 5.5   # pts per disclaimer line
    TS_H        = 5     # timestamp line
    FOOT_PAD    = 3 * mm

    slip_h  = 0
    slip_h += 6 * mm    # org
    slip_h += 5 * mm    # remark
    slip_h += 4.5 * mm  # from
    slip_h += 2.5 * mm  # sep
    slip_h += 4.5 * mm  # name row
    slip_h += 2.5 * mm  # sep
    slip_h += 4   * mm  # uan+col header
    slip_h += 2   * mm  # sep under header
    slip_h += len(table_rows) * ROW_H
    slip_h += 2.5 * mm  # sep above footer
    slip_h += len(DISC) * DISC_LINE_H + 4 + TS_H + FOOT_PAD + 8

    # ── draw border ──
    c.setLineWidth(0.7)
    c.rect(sx, sy, slip_w, slip_h, stroke=1, fill=0)

    # ── draw top-down ──
    y = sy + slip_h   # start at top

    # 1. ORG
    y -= 6 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(mid, y, org)

    # 2. REMARK
    y -= 5 * mm
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(mid, y, remark)

    # 3. FROM
    y -= 4.5 * mm
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(mid, y, f"From : {timeframe}")

    # separator
    y -= 2.5 * mm
    c.setLineWidth(0.4)
    c.line(sx, y, sx + slip_w, y)

    # 4. DEPT / NAME / PF / SLIP
    y -= 4.5 * mm
    c.setFont("Helvetica-Bold", 7.5)
    if dept_txt:
        c.drawString(tx, y, f"DEPT. : {dept_txt}")
    c.drawCentredString(mid, y, f"NAME : {name_txt}")
    c.drawString(sx + slip_w * 0.63, y, f"PF/LBNo : {pf_txt}")
    c.drawRightString(rx, y, f"Slip No. : {slip_txt}")

    # separator
    y -= 2.5 * mm
    c.setLineWidth(0.4)
    c.line(sx, y, sx + slip_w, y)

    # 5. UAN row + column headers (same line)
    y -= 4 * mm
    c.setFont("Helvetica-Bold", 7.5)
    if uan_txt:
        c.drawString(tx, y, f"UAN.NO : {uan_txt}")

    desc_w = slip_w * 0.34
    num_w  = (slip_w - desc_w - PX) / 5
    PR     = 2
    e1 = sx + desc_w + num_w
    e2 = e1 + num_w
    e3 = e2 + num_w
    e4 = e3 + num_w
    e5 = e4 + num_w

    c.setFont("Helvetica-Bold", 7)
    c.drawString(tx, y, "PARTICULARS")
    c.drawRightString(e1 - PR, y, "EMPLOYEES")
    c.drawRightString(e2 - PR, y, "EMPLOYERS")
    c.drawRightString(e3 - PR, y, "TOTAL")
    c.drawRightString(e4 - PR, y, "LOAN BAL.")
    c.drawRightString(e5 - PR, y, "INT BAL.")

    # separator under header
    y -= 2 * mm
    c.setLineWidth(0.3)
    c.line(sx, y, sx + slip_w, y)

    # 6. TABLE ROWS
    c.setFont("Helvetica", 7)
    for label, ev, rv, tv, lb, ib in table_rows:
        y -= ROW_H
        c.drawString(tx, y, label)
        c.drawRightString(e1 - PR, y, fmt(ev))
        c.drawRightString(e2 - PR, y, fmt(rv))
        c.drawRightString(e3 - PR, y, fmt(tv))
        c.drawRightString(e4 - PR, y, fmt(lb))
        c.drawRightString(e5 - PR, y, fmt(ib))

    # separator above footer
    y -= 2.5 * mm
    c.setLineWidth(0.4)
    c.line(sx, y, sx + slip_w, y)
    footer_top = y

    # 7. FOOTER — height is exactly what the text needs
    footer_bot = sy   # bottom of slip
    vdiv = sx + slip_w * 0.60
    c.setLineWidth(0.4)
    c.line(vdiv, footer_bot, vdiv, footer_top)

    # Left: disclaimer lines
    c.setFont("Helvetica", 5.5)
    dy = footer_top - DISC_LINE_H
    for line in DISC:
        c.drawString(tx, dy, line)
        dy -= DISC_LINE_H

    # Printed timestamp — with a small gap above it
    c.setFont("Helvetica", 5)
    c.drawString(tx, dy - 4, f"Printed : {datetime.now().strftime('%d/%m/%Y')}   {datetime.now().strftime('%H:%M:%S')}")

    # Right: authority block
    auth_mid = (vdiv + sx + slip_w) / 2

    # Fund name near top of footer
    auth_y = footer_top - DISC_LINE_H - 2
    c.setFont("Helvetica-Bold", 6)
    c.drawCentredString(auth_mid, auth_y,     "THE INDIA JUTE COMPANY LTD PROVIDENT")
    c.drawCentredString(auth_mid, auth_y - 7, "FUND")

    # Signature line — leave ~14pt gap for physical signature
    sign_line_y = auth_y - 22
    c.setLineWidth(0.3)
    c.line(vdiv + 3, sign_line_y, sx + slip_w - 3, sign_line_y)

    # SECRETARY/TRUSTEE just below the line
    c.setFont("Helvetica-Bold", 6)
    c.drawCentredString(auth_mid, sign_line_y - 7, "SECRETARY/TRUSTEE")

    return slip_h


# ─────────────────────── main generator ───────────────────────

def generate_pdf(df_main, df_uan, org, remark, timeframe, output_path):
    page_w, page_h = A4
    c = canvas.Canvas(output_path, pagesize=A4)

    PM       = 10 * mm   # page margin
    SLIP_GAP = 5  * mm   # gap between slips

    cmap     = {clean_col(col): col for col in df_main.columns}
    cmap_uan = {clean_col(col): col for col in df_uan.columns}
    recs_uan = df_uan.to_dict(orient='records')
    slip_w   = page_w - 2 * PM

    keys = {
        'pf_no':    ['pf_no','pfno','pf_lbno','pf_lb_no'],
        'name':     ['name','employee_name','emp_name'],
        'uan':      ['uan','uan_no','uan_number'],
        'dept':     ['dept','department','dept_no','dept_name'],
        'slip_no':  ['slip_no','slipno','slip'],
        'obown':    ['obown','ob_own','ob_own_rs'],
        'contown':  ['contown','cont_own','cont_own_rs'],
        'intown':   ['intown','int_own','intown_rs'],
        'trf_own':  ['trf_own','trfown','trf_own_rs'],
        'nrown':    ['nrown','nr_own','nr_loan_taken_during_the_yr'],
        'ff_own':   ['ff_own','ffown','ff_closing'],
        'obcom':    ['obcom','ob_com','ob_comp','ob_com_rs'],
        'contcom':  ['contcom','cont_com','cont_comp','cont_com_rs'],
        'intcom':   ['intcom','int_com','intcom_rs'],
        'trf_com':  ['trf_com','trfcom','trf_comp','trf_com_rs'],
        'nrcom':    ['nrcom','nr_com','nr_comp'],
        'ff_com':   ['ff_com','ffcom','ff_closing_com'],
        'cl_own':   ['cl_own','closing_own'],
        'cl_comp':  ['cl_comp','closing_comp'],
        'loan_bal': ['loan_bal','loan_balance','loanbal'],
        'int_bal':  ['int_bal','int_balance','intbal','interest_balance'],
    }

    records  = df_main.to_dict(orient='records')
    total    = len(records)
    slip_num = 1
    idx      = 0

    # Pack slips onto pages greedily
    while idx < total:
        y_cursor = page_h - PM   # top of usable area on this page
        slips_on_page = 0

        while idx < total:
            # Estimate slip height to check if it fits
            est_h = measure_slip_height(True)
            if slips_on_page > 0 and y_cursor - est_h - SLIP_GAP < PM:
                break   # won't fit — start new page

            gap = SLIP_GAP if slips_on_page > 0 else 0
            y_cursor -= gap

            # Draw slip: sy = bottom-left y = y_cursor - slip_h
            # We don't know exact h yet, draw_slip returns it
            sy = y_cursor - est_h   # tentative; draw_slip uses same calc internally
            actual_h = draw_slip(c, records[idx], recs_uan, cmap, cmap_uan, keys,
                                 PM, sy, slip_w, org, remark, timeframe, slip_num)

            y_cursor = sy           # move cursor to bottom of this slip
            idx      += 1
            slip_num += 1
            slips_on_page += 1

        c.showPage()

    c.save()
    messagebox.showinfo("✅ Success", f"PDF saved:\n{output_path}")


# ─────────────────────── GUI ───────────────────────

def select_excel():
    excel_path.set(filedialog.askopenfilename(filetypes=[("Excel files","*.xlsx")]))

def create_pdf():
    try:
        f = excel_path.get()
        if not f:
            messagebox.showerror("Error","Please upload an Excel file first!"); return
        xls     = pd.ExcelFile(f)
        df_main = pd.read_excel(xls, xls.sheet_names[0], engine='openpyxl')
        df_uan  = pd.read_excel(xls, "Sheet3",           engine='openpyxl')
        ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = filedialog.asksaveasfilename(
            defaultextension=".pdf", initialfile=f"PF_STATEMENT_{ts}.pdf",
            filetypes=[("PDF Files","*.pdf")], title="Save PDF As")
        if not out:
            messagebox.showinfo("Cancelled","PDF generation cancelled."); return
        generate_pdf(df_main, df_uan, org_name.get(), remark_text.get(), timeframe.get(), out)
    except Exception as e:
        messagebox.showerror("Error", str(e))

root = Tk()
root.title("PF Statement Generator")
root.geometry("560x400")
root.configure(bg="#2c3e50")

def lbl(t): Label(root,text=t,fg="#ecf0f1",bg="#2c3e50",font=("Arial",10,"bold")).pack(pady=(8,0))
def ent(d):
    e = Entry(root,width=62,bg="#ecf0f1"); e.insert(0,d); e.pack(); return e

lbl("Organisation:")
org_name = ent("THE INDIA JUTE COMPANY LTD PROVIDENT FUND")
lbl("Remark:")
remark_text = ent("SUBSCRIBER'S STATEMENT OF ACCOUNT")
lbl("Time Frame:")
timeframe = ent("01/04/2024 To 31/03/2025")
lbl("Select Excel File:")
excel_path = StringVar()
Entry(root,textvariable=excel_path,width=62,bg="#ecf0f1").pack(pady=2)

for txt,col,cmd in [("📂 Upload Excel","#3498db",select_excel),
                    ("📄 Generate PDF","#2ecc71",create_pdf),
                    ("❌ Exit","#e74c3c",root.destroy)]:
    Button(root,text=txt,bg=col,fg="white",font=("Arial",10,"bold"),
           command=cmd,relief="raised").pack(pady=5)

root.mainloop()