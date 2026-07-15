from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
import math, pandas as pd
import re

def clean_col_name(s):
    if pd.isna(s): return ''
    s = str(s).strip().lower()
    s = re.sub(r'[\s\-\.\:\/\\]+', '_', s)
    s = re.sub(r'[^0-9a-z_]', '', s)
    return s

def get_value(row, cols_map, *names, default=0):
    for n in names:
        key = cols_map.get(n)
        if key and key in row:
            v = row[key]
            if pd.isna(v) or v == '': return default
            try:
                if isinstance(v, str): v = v.replace(',', '').strip()
                return float(v)
            except: return default
    return default

def get_text(row, cols_map, *names, default=''):
    for n in names:
        key = cols_map.get(n)
        if key and key in row:
            v = row[key]
            if pd.isna(v): return default
            return str(v)
    return default

def generate_pdf(df, output_path):
    page_w, page_h = A4
    c = canvas.Canvas(output_path, pagesize=A4)
    margin = 12 * mm
    gutter = 8 * mm
    usable_w = page_w - 2 * margin - gutter
    col_w = usable_w / 2.0
    rows = 4
    usable_h = page_h - 2 * margin
    row_h = usable_h / rows

    title_company = "THE INDIA JUTE COMPANY LTD PROVIDENT FUND"
    period_line = "From : 01/04/2024 To 31/03/2025"

    title_font = "Helvetica-Bold"
    regular_font = "Helvetica"
    title_size = 6
    header_size = 6.5
    table_font_size = 6
    small_size = 5.5

    cols_map = {clean_col_name(col): col for col in df.columns}

    keys = {
        'pf_no': ['pf_no', 'pfno', 'pf_lbno', 'pf_lb_no'],
        'name': ['name', 'employee_name', 'emp_name'],
        'obown': ['obown', 'ob_own'],
        'obcom': ['obcom', 'ob_com'],
        'contown': ['contown', 'cont_own'],
        'contcom': ['contcom', 'cont_com'],
        'intown': ['intown', 'int_own'],
        'intcom': ['intcom', 'int_com'],
        'trf_own': ['trf_own', 'trfown'],
        'trf_com': ['trf_com', 'trfcom'],
        'nrown': ['nrown', 'nr_own'],
        'nrcom': ['nrcom', 'nr_com'],
        'ff_own': ['ff_own'],
        'ff_com': ['ff_com'],
        'cl_own': ['cl_own', 'closing_own'],
        'cl_comp': ['cl_comp', 'closing_comp']
    }

    records = df.to_dict(orient='records')
    per_page = 8
    pages = math.ceil(len(records) / per_page)
    idx = 0

    for p in range(pages):
        for slot in range(per_page):
            if idx >= len(records):
                break
            rec = records[idx]
            col_idx = 0 if slot % 2 == 0 else 1
            row_idx = slot // 2
            x = margin + col_idx * (col_w + gutter)
            y_top = page_h - margin - row_idx * row_h
            y = y_top - row_h

            c.setLineWidth(0.6)
            c.rect(x, y, col_w, row_h, stroke=1, fill=0)

            pad = 4 * mm
            tx = x + pad
            ty = y_top - pad
            header_center_x = x + col_w / 2.0
            c.setFont(title_font, title_size)
            c.drawCentredString(header_center_x, ty - 6, title_company)
            c.setFont(regular_font, header_size)
            c.drawCentredString(header_center_x, ty - 18, "SUBSCRIBER’S STATEMENT OF ACCOUNT")
            c.setFont(regular_font, small_size)
            c.drawCentredString(header_center_x, ty - 30, period_line)

            name_text = get_text(rec, cols_map, *keys['name'])
            pf_text = get_text(rec, cols_map, *keys['pf_no'])
            left_y = ty - 44
            c.setFont("Helvetica-Bold", table_font_size)
            c.drawString(tx, left_y, f"NAME : {name_text}")
            c.drawRightString(x + col_w - pad, left_y, f"PF/LBNo : {pf_text}")

            table_top = left_y - 14
            
            # Changed from 0.52 to 0.46 to fix header overlap
            desc_w = col_w * 0.36
            
            amt_w = (col_w - desc_w - 2 * pad) / 3.0
            col_xs = [tx, tx + desc_w, tx + desc_w + amt_w, tx + desc_w + 2 * amt_w]
            c.setFont("Helvetica-Bold", table_font_size)
            c.drawString(col_xs[0], table_top, "PARTICULARS")
            c.drawRightString(col_xs[1] + amt_w - 2, table_top, "EMPLOYEES")
            c.drawRightString(col_xs[2] + amt_w - 2, table_top, "EMPLOYERS")
            c.drawRightString(col_xs[3] + amt_w - 2, table_top, "TOTAL")

            def fmt_num(v):
                try: return f"{int(round(float(v))):,}"
                except: return "0"

            obown = get_value(rec, cols_map, *keys['obown'])
            obcom = get_value(rec, cols_map, *keys['obcom'])
            contown = get_value(rec, cols_map, *keys['contown'])
            contcom = get_value(rec, cols_map, *keys['contcom'])
            intown = get_value(rec, cols_map, *keys['intown'])
            intcom = get_value(rec, cols_map, *keys['intcom'])
            trf_own = get_value(rec, cols_map, *keys['trf_own'])
            trf_com = get_value(rec, cols_map, *keys['trf_com'])
            nrown = get_value(rec, cols_map, *keys['nrown'])
            nrcom = get_value(rec, cols_map, *keys['nrcom'])
            ff_own = get_value(rec, cols_map, *keys['ff_own'])
            # This is the corrected line (no stray 'C')
            ff_com = get_value(rec, cols_map, *keys['ff_com'])
            cl_own = get_value(rec, cols_map, *keys['cl_own'], default=None)
            cl_comp = get_value(rec, cols_map, *keys['cl_comp'], default=None)

            if (cl_own is None or cl_comp is None):
                cl_own = obown + contown + intown + trf_own + nrown + ff_own
                cl_comp = obcom + contcom + intcom + trf_com + nrcom + ff_com

            rows_data = [
                ("OPENING BALANCE", obown, obcom, obown + obcom),
                ("CONTRIBUTION DURING THE YEAR", contown, contcom, contown + contcom),
                ("INTEREST", intown, intcom, intown + intcom),
                ("TRANSFER", trf_own, trf_com, trf_own + trf_com),
                ("NR. LOAN TAKEN DURING THE YR.", nrown, nrcom, nrown + nrcom),
                ("FF CLOSING", ff_own, ff_com, ff_own + ff_com),
                ("CLOSING BALANCE", cl_own, cl_comp, cl_own + cl_comp)
            ]

            c.setFont(regular_font, table_font_size)
            # This is the corrected line (no stray period)
            y_cursor = table_top - 14
            for label, emp_val, er_val, tot_val in rows_data:
                c.drawString(col_xs[0], y_cursor, label)
                c.drawRightString(col_xs[1] + amt_w - 2, y_cursor, fmt_num(emp_val))
                c.drawRightString(col_xs[2] + amt_w - 2, y_cursor, fmt_num(er_val))
                c.drawRightString(col_xs[3] + amt_w - 2, y_cursor, fmt_num(tot_val))
                y_cursor -= 12

            idx += 1
        c.showPage()
    c.save()
    print(f"✅ PDF Generated: {output_path}")

# -------------------------
# ✅ Read Excel + Generate PDF
# -------------------------
try:
    df = pd.read_excel("staff-pfslip-24-25 - Copy.xlsx", engine='openpyxl', header=1)
    
    if df.empty:
        print("❌ Error: The DataFrame is empty. Check the file path and sheet name.")
    else:
        print(f"👍 Successfully read {len(df)} rows from Excel.")
        generate_pdf(df, "PF_STATEMENT_2024_25.pdf")

except FileNotFoundError:
    print(f"❌ Error: File not found. Make sure 'staff-pfslip-24-25 - Copy.xlsx' is in the same directory.")
except Exception as e:
    print(f"An error occurred: {e}")