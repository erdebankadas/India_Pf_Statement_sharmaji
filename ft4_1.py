import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
import math, re, os
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox

# -----------------------------
# Utility Functions
# -----------------------------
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
            except:
                return default
    return default

def get_text(row, cols_map, *names, default=''):
    for n in names:
        key = cols_map.get(n)
        if key and key in row:
            v = row[key]
            if pd.isna(v): return default
            return str(v)
    return default


# -----------------------------
# PDF GENERATOR FUNCTION
# -----------------------------
def generate_pdf(df, output_path):
    page_w, page_h = A4
    c = canvas.Canvas(output_path, pagesize=A4)
    margin = 12 * mm
    usable_w = page_w - 2 * margin 
    rows_per_page = 4
    usable_h = page_h - 2 * margin
    row_h = usable_h / rows_per_page

    # --- HEADER TEXT ---
    title_company = "THE INDIA JUTE COMPANY LTD PROVIDENT FUND"
    period_line = "From : 01/04/2024 To 31/03/2025"
    remark_line = "SUBSCRIBER’S STATEMENT OF ACCOUNT"

    title_font = "Helvetica-Bold"
    regular_font = "Helvetica"
    title_size = 8
    header_size = 7
    table_font_size = 7
    small_size = 6.5

    cols_map = {clean_col_name(col): col for col in df.columns}

    keys = {
        'pf_no': ['pf_no', 'pfno', 'pf_lbno', 'pf_lb_no'], 
        'name': ['name', 'employee_name', 'emp_name'],   
        'obown': ['obown', 'ob_own'],
        'contown': ['contown', 'cont_own'],
        'intown': ['intown', 'int_own'],
        'trf_own': ['trf_own', 'trfown'],
        'nrown': ['nrown', 'nr_own'],
        'ff_own': ['ff_own', 'ffown'], 
        'obcom': ['obcom', 'ob_com'],
        'contcom': ['contcom', 'cont_com'],
        'intcom': ['intcom', 'int_com'],
        'trf_com': ['trf_com', 'trfcom'],
        'nrcom': ['nrcom', 'nr_com'],
        'ff_com': ['ff_com', 'ffcom'],
        'cl_own': ['cl_own', 'closing_own'],
        'cl_comp': ['cl_comp', 'closing_comp']
    }

    records = df.to_dict(orient='records')
    per_page = rows_per_page
    pages = math.ceil(len(records) / per_page)
    idx = 0

    for p in range(pages):
        for slot in range(per_page):
            if idx >= len(records): break
            rec = records[idx]
            x = margin
            y_top = page_h - margin - slot * row_h
            y = y_top - row_h
            c.setLineWidth(0.6)
            c.rect(x, y, usable_w, row_h, stroke=1, fill=0)

            pad = 4 * mm
            tx = x + pad
            ty = y_top - pad
            header_center_x = x + usable_w / 2.0

            # HEADER
            c.setFont(title_font, title_size)
            c.drawCentredString(header_center_x, ty - 6, title_company)
            c.setFont(regular_font, header_size)
            c.drawCentredString(header_center_x, ty - 18, remark_line)
            c.setFont(regular_font, small_size)
            c.drawCentredString(header_center_x, ty - 30, period_line)

            # NAME & PF No
            name_text = get_text(rec, cols_map, *keys['name'])
            pf_text = get_text(rec, cols_map, *keys['pf_no'])
            left_y = ty - 44
            c.setFont("Helvetica-Bold", table_font_size)
            c.drawString(tx, left_y, f"NAME : {name_text}")
            c.drawRightString(x + usable_w - pad, left_y, f"PF/LBNo : {pf_text}")

            # COLUMN SETUP
            table_top = left_y - 14
            desc_w = usable_w * 0.50
            amt_cols_total_w = usable_w - desc_w - pad
            amt_w = amt_cols_total_w / 3.0
            pad_right = 2

            x_emp_right = tx + desc_w + amt_w
            x_er_right = x_emp_right + amt_w
            x_total_right = x_er_right + amt_w

            # HEADERS
            c.setFont("Helvetica-Bold", table_font_size)
            c.drawString(tx, table_top, "PARTICULARS") 
            c.drawRightString(x_emp_right - pad_right, table_top, "EMPLOYEES")
            c.drawRightString(x_er_right - pad_right, table_top, "EMPLOYERS")
            c.drawRightString(x_total_right - pad_right, table_top, "TOTAL")

            # DATA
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
            ff_com = get_value(rec, cols_map, *keys['ff_com'])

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
            y_cursor = table_top - 14
            for label, emp_val, er_val, tot_val in rows_data:
                c.drawString(tx, y_cursor, label)
                c.drawRightString(x_emp_right - pad_right, y_cursor, fmt_num(emp_val))
                c.drawRightString(x_er_right - pad_right, y_cursor, fmt_num(er_val))
                c.drawRightString(x_total_right - pad_right, y_cursor, fmt_num(tot_val))
                y_cursor -= 12

            idx += 1
        c.showPage()
    c.save()


# -----------------------------
# GUI
# -----------------------------
def select_file():
    filepath = filedialog.askopenfilename(
        title="Select Excel File",
        filetypes=[("Excel Files", "*.xlsx *.xls")]
    )
    if filepath:
        file_path_var.set(filepath)

def generate_button_click():
    filepath = file_path_var.get()
    if not filepath:
        messagebox.showerror("Error", "Please select an Excel file first.")
        return
    try:
        df = pd.read_excel(filepath, engine='openpyxl', header=0)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_pdf = f"PF_Statement_{timestamp}.pdf"
        generate_pdf(df, output_pdf)
        messagebox.showinfo("Success", f"PDF Generated:\n{output_pdf}")
        os.startfile(output_pdf)
    except Exception as e:
        messagebox.showerror("Error", f"Failed to generate PDF:\n{e}")

# -----------------------------
# MAIN GUI WINDOW
# -----------------------------
root = tk.Tk()
root.title("PF Statement Generator")
root.geometry("500x250")
root.config(bg="black")

title_label = tk.Label(root, text="THE INDIA JUTE COMPANY LTD PROVIDENT FUND", 
                       bg="black", fg="gold", font=("Helvetica", 12, "bold"))
title_label.pack(pady=10)

remark_label = tk.Label(root, text="SUBSCRIBER’S STATEMENT OF ACCOUNT", 
                        bg="black", fg="white", font=("Helvetica", 10))
remark_label.pack()

period_label = tk.Label(root, text="From : 01/04/2024 To 31/03/2025", 
                        bg="black", fg="white", font=("Helvetica", 10))
period_label.pack(pady=5)

file_path_var = tk.StringVar()
tk.Entry(root, textvariable=file_path_var, width=50).pack(pady=10)
tk.Button(root, text="Upload Excel File", command=select_file, bg="cyan", fg="black").pack()
tk.Button(root, text="Generate PDF", command=generate_button_click, bg="gold", fg="black").pack(pady=15)

root.mainloop()
