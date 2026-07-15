import pandas as pd
import math, re, os
from datetime import datetime
from tkinter import *
from tkinter import filedialog, messagebox
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm


# ---------------- Utility Functions ---------------- #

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
                # Attempt to clean and convert to float
                if isinstance(v, str): v = v.replace(',', '').strip()
                return float(v)
            except: return default
    return default

def get_text(row, cols_map, *names, default=''):
    """
    Retrieves text value, converting integer floats (e.g., 12345.0) to clean integers ('12345').
    This fixes the unwanted '.0' for ID numbers like PF/LBNo.
    """
    for n in names:
        key = cols_map.get(n)
        if key and key in row:
            v = row[key]
            if pd.isna(v): return default
            
            # --- FIX: Convert float integers to clean strings ---
            # Check if the value is a float (like 12345.0)
            if isinstance(v, float):
                # Check if the float is mathematically equivalent to an integer
                if v == int(v):
                    return str(int(v)) # Convert to int, then to string ('12345')
            # ----------------------------------------------------
            
            return str(v)
    return default


# ---------------- PDF Generation ---------------- #

def generate_pdf(df, org, remark, timeframe, output_path):
    page_w, page_h = A4
    c = canvas.Canvas(output_path, pagesize=A4)
    margin = 12 * mm
    usable_w = page_w - 2 * margin
    col_w = usable_w
    rows_per_page = 4
    usable_h = page_h - 2 * margin
    row_h = usable_h / rows_per_page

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
        'obown': ['obown', 'ob_own', 'ob_own_rs'],
        'contown': ['contown', 'cont_own', 'cont_own_rs'],
        'intown': ['intown', 'int_own', 'intown_rs'],
        'trf_own': ['trf_own', 'trfown', 'trf_own_rs'],
        'nrown': ['nrown', 'nr_own', 'nr_loan_taken_during_the_yr'],
        'ff_own': ['ff_own', 'ffown', 'ff_closing'],
        'obcom': ['obcom', 'ob_com', 'ob_comp', 'ob_com_rs'],
        'contcom': ['contcom', 'cont_com', 'cont_comp', 'cont_com_rs'],
        'intcom': ['intcom', 'int_com', 'intcom_rs'],
        'trf_com': ['trf_com', 'trfcom', 'trf_comp', 'trf_com_rs'],
        'nrcom': ['nrcom', 'nr_com', 'nr_comp'],
        'ff_com': ['ff_com', 'ffcom', 'ff_closing_com'],
        'cl_own': ['cl_own', 'closing_own'],
        'cl_comp': ['cl_comp', 'closing_comp']
    }

    records = df.to_dict(orient='records')
    per_page = rows_per_page
    pages = math.ceil(len(records) / per_page)
    idx = 0

    for p in range(pages):
        for slot in range(per_page):
            if idx >= len(records):
                break

            rec = records[idx]
            x = margin
            y_top = page_h - margin - slot * row_h
            y = y_top - row_h

            c.setLineWidth(0.6)
            c.rect(x, y, col_w, row_h, stroke=1, fill=0)

            pad = 4 * mm
            tx = x + pad
            ty = y_top - pad
            header_center_x = x + col_w / 2.0

            c.setFont(title_font, title_size)
            c.drawCentredString(header_center_x, ty - 6, org)
            c.setFont(regular_font, header_size)
            c.drawCentredString(header_center_x, ty - 18, remark)
            c.setFont(regular_font, small_size)
            c.drawCentredString(header_center_x, ty - 30, "From : " + timeframe)

            name_text = get_text(rec, cols_map, *keys['name'])
            # pf_text now correctly formats 12345.0 as '12345'
            pf_text = get_text(rec, cols_map, *keys['pf_no']) 
            left_y = ty - 44

            c.setFont("Helvetica-Bold", table_font_size)
            c.drawString(tx, left_y, f"NAME : {name_text}")
            c.drawRightString(x + col_w - pad, left_y, f"PF/LBNo : {pf_text}")

            table_top = left_y - 14
            desc_w = col_w * 0.50
            amt_cols_total_w = col_w - desc_w - pad
            amt_w = amt_cols_total_w / 3.0
            pad_right = 2
            x_desc_right = tx + desc_w
            x_emp_right = x_desc_right + amt_w
            x_er_right = x_emp_right + amt_w
            x_total_right = x_er_right + amt_w

            c.setFont("Helvetica-Bold", table_font_size)
            c.drawString(tx, table_top, "PARTICULARS")
            c.drawRightString(x_emp_right - pad_right, table_top, "EMPLOYEES")
            c.drawRightString(x_er_right - pad_right, table_top, "EMPLOYERS")
            c.drawRightString(x_total_right - pad_right, table_top, "TOTAL")

            def fmt_num(v):
                try:
                    # Use comma separation for financial figures
                    return f"{int(round(float(v))):,}"
                except:
                    return "0"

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
    messagebox.showinfo("✅ Success", f"PDF successfully saved at:\n{output_path}")


# ---------------- GUI ---------------- #

def select_excel():
    file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx")])
    excel_path.set(file_path)

def create_pdf():
    try:
        file = excel_path.get()
        if not file:
            messagebox.showerror("Error", "Please upload an Excel file first!")
            return

        # It's generally safer to specify a sheet name if the Excel has multiple.
        # Assuming the data is on the first sheet (index 0) or the default first sheet.
        df = pd.read_excel(file, engine='openpyxl', header=0)

        # Ask user where to save the PDF
        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"PF_STATEMENT_{now}.pdf"
        save_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF Files", "*.pdf")],
            title="Save PDF As"
        )

        if not save_path:
            messagebox.showinfo("Cancelled", "PDF generation cancelled.")
            return

        generate_pdf(
            df,
            org_name.get(),
            remark_text.get(),
            timeframe.get(),
            save_path
        )
    except Exception as e:
        messagebox.showerror("Error", str(e))

def close_app():
    root.destroy()


# ---------------- Main Window ---------------- #

root = Tk()
root.title("PF Statement Generator")
root.geometry("550x400")
# Using a slightly modern dark theme for better visibility
root.configure(bg="#2c3e50") # Dark Blue/Gray

# Define modern colors
color_fg = "#ecf0f1" # Off White
color_bg = "#2c3e50"
color_button_upload = "#3498db" # Blue
color_button_generate = "#2ecc71" # Green
color_button_exit = "#e74c3c" # Red

Label(root, text="Organisation:", fg=color_fg, bg=color_bg, font=("Arial", 10, "bold")).pack(pady=5)
org_name = Entry(root, width=60, bg="#ecf0f1")
org_name.insert(0, "THE INDIA JUTE COMPANY LTD PROVIDENT FUND")
org_name.pack()

Label(root, text="Remark:", fg=color_fg, bg=color_bg, font=("Arial", 10, "bold")).pack(pady=5)
remark_text = Entry(root, width=60, bg="#ecf0f1")
remark_text.insert(0, "SUBSCRIBER’S STATEMENT OF ACCOUNT")
remark_text.pack()

Label(root, text="Time Frame:", fg=color_fg, bg=color_bg, font=("Arial", 10, "bold")).pack(pady=5)
timeframe = Entry(root, width=60, bg="#ecf0f1")
timeframe.insert(0, "01/04/2024 To 31/03/2025")
timeframe.pack()

Label(root, text="Select Excel File:", fg=color_fg, bg=color_bg, font=("Arial", 10, "bold")).pack(pady=5)
excel_path = StringVar()
Entry(root, textvariable=excel_path, width=60, bg="#ecf0f1").pack(pady=2)

# Styled Buttons
Button(root, text="📂 Upload Excel", bg=color_button_upload, fg="white", font=("Arial", 10, "bold"),
       command=select_excel, relief="raised").pack(pady=8)

Button(root, text="📄 Generate PDF", bg=color_button_generate, fg="white", font=("Arial", 10, "bold"),
       command=create_pdf, relief="raised").pack(pady=10)

Button(root, text="❌ Exit", bg=color_button_exit, fg="white", font=("Arial", 10, "bold"),
       command=close_app, relief="raised").pack(pady=8)

root.mainloop()
