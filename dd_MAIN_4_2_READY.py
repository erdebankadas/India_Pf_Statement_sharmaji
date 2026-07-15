from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
import math, pandas as pd
import re

def clean_col_name(s):
    """Cleans a string for column mapping."""
    if pd.isna(s): return ''
    s = str(s).strip().lower()
    s = re.sub(r'[\s\-\.\:\/\\]+', '_', s)
    s = re.sub(r'[^0-9a-z_]', '', s)
    return s

def get_value(row, cols_map, *names, default=0):
    """Retrieves a numerical value from the row."""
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
    """Retrieves a text value from the row."""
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
    
    # --- Dimensions Setup ---
    margin = 12 * mm
    gutter = 8 * mm
    usable_w = page_w - 2 * margin - gutter
    col_w = usable_w / 2.0
    rows_per_page = 4
    usable_h = page_h - 2 * margin
    row_h = usable_h / rows_per_page
    
    # --- Static Text Setup ---
    title_company = "THE INDIA JUTE COMPANY LTD PROVIDENT FUND"
    period_line = "From : 01/04/2024 To 31/03/2025"

    # --- Font Setup ---
    title_font = "Helvetica-Bold"
    regular_font = "Helvetica"
    title_size = 8
    header_size = 7
    table_font_size = 7
    table_header_size = 5.5         # Smaller font size for table headers
    small_size = 6.5

    # --- Column Mapping ---
    cols_map = {clean_col_name(col): col for col in df.columns}
    
    # Debugging output helps confirm correct header row is loaded
    print("--- Column Mapping Debug ---")
    print(f"Original Excel Columns: {list(df.columns)}")
    print(f"Cleaned Keys from Excel: {list(cols_map.keys())}")
    print("--------------------------")
    
    # --- Comprehensive Keys Dictionary ---
    keys = {
        'pf_no': ['pf_no', 'pfno', 'pf_lbno', 'pf_lb_no'], 
        'name': ['name', 'employee_name', 'emp_name'],   
        'obown': ['obown', 'ob_own', 'ob_own_rs', 'ob_own_'],
        'contown': ['contown', 'cont_own', 'cont_own_rs', 'cont_own_'],
        'intown': ['intown', 'int_own', 'intown_rs', 'int_own_'],
        'trf_own': ['trf_own', 'trfown', 'trf_own_rs', 'trf_own_'],
        'nrown': ['nrown', 'nr_own', 'nr_loan_taken_during_the_yr', 'nr_own_rs'],
        'ff_own': ['ff_own', 'ffown', 'ff_closing', 'ff_closing_own'], 
        'obcom': ['obcom', 'ob_com', 'ob_comp', 'ob_com_rs', 'ob_com_'],
        'contcom': ['contcom', 'cont_com', 'cont_comp', 'cont_com_rs', 'cont_com_'],
        'intcom': ['intcom', 'int_com', 'intcom_rs', 'int_com_'],
        'trf_com': ['trf_com', 'trfcom', 'trf_comp', 'trf_com_rs', 'trf_com_'],
        'nrcom': ['nrcom', 'nr_com', 'nr_comp', 'nr_com_rs', 'nr_com_'],
        'ff_com': ['ff_com', 'ffcom', 'ff_closing_com', 'ff_closing_comp'],
        'cl_own': ['cl_own', 'closing_own', 'closing_balance_employees'],
        'cl_comp': ['cl_comp', 'closing_comp', 'closing_balance_employers']
    }

    records = df.to_dict(orient='records')
    per_page = rows_per_page * 2 
    pages = math.ceil(len(records) / per_page)
    idx = 0

    for p in range(pages):
        for slot in range(per_page):
            if idx >= len(records):
                break
            rec = records[idx]
            
            # --- PDF Layout & Content Drawing ---
            col_idx = 0 if slot % 2 == 0 else 1
            row_idx = slot // 2
            x = margin + col_idx * (col_w + gutter)
            y_top = page_h - margin - row_idx * row_h
            y = y_top - row_h

            # Draw Border
            c.setLineWidth(0.6)
            c.rect(x, y, col_w, row_h, stroke=1, fill=0)

            # Header Content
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

            # Name and PF No.
            name_text = get_text(rec, cols_map, *keys['name'])
            pf_text = get_text(rec, cols_map, *keys['pf_no'])
            left_y = ty - 44
            
            c.setFont("Helvetica-Bold", table_font_size)
            c.drawString(tx, left_y, f"NAME : {name_text}")
            c.drawRightString(x + col_w - pad, left_y, f"PF/LBNo : {pf_text}")

            # --- Column Width and Positioning ---
            table_top = left_y - 14
            
            desc_w = col_w * 0.45 
            amt_cols_total_w = col_w - desc_w - pad 
            amt_w = amt_cols_total_w / 3.0 
            pad_right = 2 

            x_desc_right = tx + desc_w
            x_emp_right = x_desc_right + amt_w
            x_er_right = x_emp_right + amt_w
            x_total_right = x_er_right + amt_w 
            
            # Table Header - Using smaller font size and full text
            c.setFont("Helvetica-Bold", table_header_size)
            # PARTICULARS (Left-aligned)
            c.drawString(tx, table_top, "PARTICULARS") 
            # EMPLOYEES (Restored full text)
            c.drawRightString(x_emp_right - pad_right, table_top, "EMPLOYEES")
            # EMPLOYERS (Restored full text)
            c.drawRightString(x_er_right - pad_right, table_top, "EMPLOYERS")
            # TOTAL (Right-aligned to its column end)
            c.drawRightString(x_total_right - pad_right, table_top, "TOTAL")
            
            # --- Data Retrieval and Calculation ---
            def fmt_num(v):
                """Formats a number as a comma-separated integer string."""
                try: return f"{int(round(float(v))):,}"
                except: return "0"

            # Retrieve values using the flexible keys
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
            ff_com = get_value(rec, cols_map, *keys['ff_com'])
            
            cl_own = get_value(rec, cols_map, *keys['cl_own'], default=None)
            cl_comp = get_value(rec, cols_map, *keys['cl_comp'], default=None)

            if (cl_own is None or cl_comp is None):
                # Calculation logic for Closing Balance
                cl_own = obown + contown + intown + trf_own + nrown + ff_own
                cl_comp = obcom + contcom + intcom + trf_com + nrcom + ff_com

            # Data Rows (aligned with your specified logic)
            rows_data = [
                ("OPENING BALANCE", obown, obcom, obown + obcom),
                ("CONTRIBUTION DURING THE YEAR", contown, contcom, contown + contcom),
                ("INTEREST", intown, intcom, intown + intcom),
                ("TRANSFER", trf_own, trf_com, trf_own + trf_com),
                ("NR. LOAN TAKEN DURING THE YR.", nrown, nrcom, nrown + nrcom),
                ("FF CLOSING", ff_own, ff_com, ff_own + ff_com),
                ("CLOSING BALANCE", cl_own, cl_comp, cl_own + cl_comp)
            ]

            # Draw Table Rows - Reverting to standard table font size
            c.setFont(regular_font, table_font_size) 
            y_cursor = table_top - 14
            for label, emp_val, er_val, tot_val in rows_data:
                c.drawString(tx, y_cursor, label)
                
                # Draw right-aligned numbers using the defined column end points
                c.drawRightString(x_emp_right - pad_right, y_cursor, fmt_num(emp_val))
                c.drawRightString(x_er_right - pad_right, y_cursor, fmt_num(er_val))
                c.drawRightString(x_total_right - pad_right, y_cursor, fmt_num(tot_val))
                
                y_cursor -= 12 

            idx += 1
            
        c.showPage()
    c.save()
    print(f"✅ PDF Generated: {output_path}")

# -------------------------
# ✅ Read Excel + Generate PDF (Crucial Fix Applied Here)
# -------------------------
try:
    # 💥 CRITICAL: This MUST match the 0-based index of your column header row (Row 1 is 0, Row 2 is 1, etc.)
    # We are setting it to header=0 now. If this fails, manually try header=1, then header=2.
    df = pd.read_excel("ready.xlsx", engine='openpyxl', header=0) 
    generate_pdf(df, "PF_STATEMENT_2024_25.pdf")
except FileNotFoundError:
    print("❌ Error: 'staff-pfslip-24-25 - Copy.xlsx' not found. Please ensure the file name and path are correct.")
except Exception as e:
    print(f"❌ An error occurred during processing: {e}")