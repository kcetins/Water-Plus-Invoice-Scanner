# -*- coding: utf-8 -*-
"""
Created on Wed Jul 30 21:34:20 2025

@author: KenanCetin-Smith
"""

import pandas as pd
import re
import pdfplumber
from datetime import datetime
import os
import time

######      Scanning Methodology       ######
#Run the code
#Inside the console, the code will ask you to enter either '1' to extract PDFs from a single folder or '2' to extract PDFs from a parent folder.
#Then, it'll ask you to enter where the PDFs are located.
#Then, it'll ask you to enter where you want your data and fails file.

#The code will run through the folder(s), scanning the PDF(s) and assigning the values to the ouput csv.
#The code will detect some specified errors and write these into fails_csv.
#The specified errors are:
    #Calculated total cost does not match the bill's stated total cost
    #Missing invoice no., missing account no., or missing issue date.
#Any other errors will not be displayed in the cosole but also sent to the fails_csv.






#Columns to the CSV file.

columns = [
    "Account Number", 
    "Account Name",
    "Water SPID", 
    "Sewerage SPID",
    "DPID",
    "Customer Reference 1",
    "Customer Reference 2",
    "Supply Address","Bill Number",
    "Original Bill Number",
    "Bill date",
    "Bill period start date",
    "Bill period end date",
    "Non-primary charge type",
    "Water Tariff",
    "Sewerage Tariff",
    "Water chargeable meter size",
    "Sewerage chargeable meter size",
    "Water Special Agreement %",
    "Sewerage Special Agreement %",
    "Meter Serial Number",
    "RTS %",
    "RV",
    "Live RV (Scotland)",
    "RV Rate",
    "MDD Volume m3 (Anglian)",
    "Trade Effluent Chargeable Volume (Scotland)",
    "Number of days (TE)",
    "sBODI (Scotland)","TSSI (Scotland)",
    "Ot/COD",
    "St/SS",
    "TE actual volume discharged (ADV)",
    "Previous Meter Reading",
    "Date of previous reading",
    "Type of previous meter reading",
    "Actual Meter Reading This Period",
    "Date of actual reading this period",
    "Type of actual reading this period",
    "Latest Meter Reading",
    "Date of latest meter reading",
    "Type of latest reading",
    "Water volume used (m3)",
    "Volume used year to date (m3)",
    "Sub-meter consumption (m3)",
    "Chargeable sewerage volume (m3)",
    "Unmetered water volumetric rate Â£",
    "Unmetered water volumetric uplift Â£",
    "Metered water volumetric rate £",
    "Metered water volumetric uplift Â£",
    "Water volumetric Charge £",
    "Unmetered water fixed rate Â£",
    "Unmetered water fixed uplift Â£",
    "Metered water fixed rate Â£",
    "Metered water fixed uplift Â£",
    "Number of days (Water)",
    "Water fixed charge £",
    "MDD rate Â£",
    "MDD uplift Â£",
    "MDD charge Â£",
    "Water discount Â£",
    "Total water charge £",
    "Water VAT Â£",
    "Unmetered sewerage volumetric rate Â£",
    "Unmetered sewerage volumetric uplift Â£",
    "Metered sewerage volumetric rate £",
    "Metered sewerage volumetric uplift Â£",
    "Sewerage volumetric charge £",
    "Unmetered sewerage fixed rate Â£",
    "Unmetered sewerage fixed uplift Â£",
    "Metered sewerage fixed rate Â£",
    "Metered sewerage fixed uplift Â£",
    "Number of days (Sewerage)",
    "Sewerage fixed charge £",
    "Sewerage discount £",
    "Total sewerage charge £",
    "Surface Area (m2)",
    "Surface area band",
    "Surface water rate Â£",
    "Surface water uplift Â£",
    "Number of days (Surface Water)",
    "Surface Water Special Agreement %",
    "Total surface water charge £",
    "Highway drainage area",
    "Highway drainage band",
    "Highway drainage rate Â£",
    "Highway drainage uplift Â£",
    "Number of days (Highway Drainage)",
    "Highway Drainage Special agreement %",
    "Total highway drainage charge £",
    "Drainage discount Â£",
    "Total drainage charge Â£",
    "Trade effluent fixed charge rate Â£",
    "Trade effluent fixed charge uplift Â£",
    "Trade effluent fixed charge Â£",
    "Trade effluent availability rate Â£",
    "Trade effluent availability uplift Â£",
    "Trade effluent availability charge Â£",
    "Trade effluent operating rate Â£",
    "Trade effluent operating uplift Â£",
    "Trade effluent operating charge Â£",
    "Trade effluent discount Â£",
    "Total trade effluent charges Â£",
    "Value Added Services charges (excl VAT) Ã‚£",
    "Other charges (excl VAT) £",
    "Total trade effluent charges Â£",
    "Value Added Services charges VAT Â£",
    "Total charge (excl VAT) £",
    "Total VAT £",
    "Total charge (inc VAT) £"
]


def extract_pdf_to_row(pdf_path, columns):
    
    result = {col: "" for col in columns}
    
    
    
    # Initialize sums
    issue_date = ""
    account_number = ""
    invoice_number = ""
    fresh_fixed_total = 0.0
    fresh_cost_total = 0.0
    fresh_usage_total = 0.0
    fresh_rate = ""
    inside_fresh = False
    date_matches = []
    open_date = ""
    open_read = ""
    open_type = ""
    close_date = ""
    close_read = ""
    close_type = ""
    msn = ""
    spid = ""
    

    sewerage_usage_total = 0.0
    sewerage_fixed_total = 0.0
    sewerage_rate = 0.0
    sewerage_volumetric_total = 0.0
    non_return_total = 0.0
    surface_total = 0.0
    highway_total = 0.0
    retail_fee = 0.0
    bill_total = 0.0
    vat = 0.0
    
    #Begin extraction of data
    
    with pdfplumber.open(pdf_path) as pdf:
        all_text = ""
        for page in pdf.pages:
            all_text += page.extract_text() + "\n"
    
        for line in all_text.splitlines():
            line_nospace = line.replace(" ", "")
            # FRESH - Fixed
            if ("MeteredPotableWaterMeter" in line_nospace or "MeteredPotableWaterSupply" in line_nospace
                or "UnmeasuredWaterFixed" in line_nospace or "MeasuredWaterFixed" in line_nospace):
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    fresh_fixed_total += float(val.group(1).replace(",", ""))
    
            # FRESH - Main block tariff (cost, usage, readings, msn, rate)
            if ("MeteredPotableWaterBlockTariff" in line_nospace or "MeasuredWaterVolume" in line_nospace):
                # Cost
                cost = re.search(r"£([\d\.,]+)", line)
                if cost:
                    fresh_cost_total += float(cost.group(1).replace(",", ""))
                # Usage (volume)
                usage = re.findall(r"(\d+\.\d{2})", line)
                if usage:
                    fresh_usage_total += float(usage[0])
                # Rate (e.g., 175.79)
                rate = re.findall(r"\b(\d{2,3}\.\d{2})\b", line)
                if rate:
                    fresh_rate = rate[-2] if len(rate) > 1 else rate[-1]
                # Meter readings (NNNN (X))
                readings = re.findall(r"(\d+)\s*\(([A-Z])\)", line)
                if readings:
                    if not open_read:
                        open_read, open_type = readings[0]
                    close_read, close_type = readings[-1]
                # MSN
                msn_match = re.search(r"BlockTariff([A-Za-z0-9\-]+)", line_nospace)
                if msn_match and not msn:
                    msn = msn_match.group(1)
            if "MeasuredWaterCapacity" in line_nospace:
                cost = re.search(r"£([\d\.,]+)", line)
                if cost:
                    fresh_cost_total += float(cost.group(1).replace(",", ""))
                rate = re.findall(r"\b(\d{2,3}\.\d{2})\b", line)

                
            if "PropertyNumber" in line_nospace:
                val = re.search(r"PropertyNumber:(\d+)", line_nospace)
                if val:
                    spid = val.group(1)
            if "UnmeasuredWaterVolume" in line_nospace:
                cost = re.search(r"£([\d\.,]+)", line)
                if cost:
                    fresh_cost_total += float(cost.group(1).replace(",", ""))
                    
            # Open and close dates: pick up on 'Charge period: dd mmmm yyyy to dd mmmm yyyy'
            # Enter fresh section
            if "WaterSupply-newcharges" in line_nospace:
                inside_fresh = True
                continue
            # Exit fresh section
            if "UsedWater-newcharges" in line_nospace or "Sewerage-newcharges" in line_nospace:
                inside_fresh = False
            if inside_fresh:
                match = re.search(r"Chargeperiod:(\d{2}[A-Za-z]+[0-9]{4})to(\d{2}[A-Za-z]+[0-9]{4})", line_nospace)
                if match:
                    date_matches.append((match.group(1), match.group(2)))
                    
                    
            # SEWERAGE - Fixed
            if ("MeteredSewerageSupplyPoint" in line_nospace or "UnmeasuredSewerageFixed" in line_nospace
                or "MeteredSewerageMeterFixed" in line_nospace or "MeasuredSewerageFixed" in line_nospace):
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    sewerage_fixed_total += float(val.group(1).replace(",", ""))
    
            # SEWERAGE - Volumetric
            if "MeteredSewerageBlockTariff" in line_nospace or "MeasuredSewerageVolume" in line_nospace:
                usage = re.findall(r"(\d+\.\d{2})", line)
                if usage:
                    sewerage_usage_total += float(usage[0])
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    sewerage_volumetric_total += float(val.group(1).replace(",", ""))
                rate = re.findall(r"\b(\d{2,3}\.\d{2})\b", line)
                if rate:
                    sewerage_rate = rate[-2] if len(rate) > 1 else rate[-1]
                    
            if "MeasuredSewerageCapacity" in line_nospace:
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    sewerage_volumetric_total += float(val.group(1).replace(",", ""))

    
            # SEWERAGE - Non return to sewer
            if "Nonreturntosewerallowance" in line_nospace:
                val = re.search(r"-?£([\d\.,]+)", line)
                if val:
                    amt = float(val.group(1).replace(",", ""))
                    if "-" in line: amt *= -1
                    non_return_total += amt
            if "UnmeasuredSewerageVolume" in line_nospace:
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    sewerage_volumetric_total += float(val.group(1).replace(",", ""))               
            # SURFACE
            if ("SurfaceWaterFixedCharge" in line_nospace or "SurfaceWaterBandCharge" in line_nospace
                or "PropertyDrainage" in line_nospace or "SurfaceWaterMeterFixed" in line_nospace
                or "SurfaceWaterBlockTariff" in line_nospace):
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    surface_total += float(val.group(1).replace(",", ""))
            
    
            # HIGHWAY
            if ("HighwayDrainageFixedCharge" in line_nospace or "RoadDrainage" in line_nospace
                or "HighwayDrainageBlockTariff" in line_nospace):
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    highway_total += float(val.group(1).replace(",", ""))
            #Retail Fee
            if "RetailServiceat" in line_nospace and "£" in line:
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    retail_fee += float (val.group(1).replace(",", ""))
                    
                    
    #Extracting the total charges and printing the text of the invoice into the console
    
    with pdfplumber.open(pdf_path) as pdf:
        all_text = ""
        for page in pdf.pages:
            all_text += page.extract_text() + "\n"
    
        for line in all_text.splitlines():
            # Remove spaces in search keys for robustness
            line_nospace = line.replace(" ", "")
            if "Totalchargesforthisperiod" in line_nospace:
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    bill_total = float(val.group(1).replace(",", ""))
            if "VAT" in line_nospace:
                val = re.search(r"£([\d\.,]+)", line)
                if val:
                    vat = float(val.group(1).replace(",", ""))
                    
    #Extracting the metadata for the invoice
                    
    lines = all_text.splitlines()
    for i, line in enumerate(lines):
        if "Issuedate:" in line.replace(" ", "") and i+1 < len(lines):
            issue_date = lines[i+1]
            break
    
    #Acquire Account Number
    for line in lines:
        # Account number logic
        if not account_number and re.search(r"\b(Ltd|Limited)\b", line, re.IGNORECASE):
            matches = re.findall(r"\b\d{6,}\b", line)
            if matches:
                account_number = matches[-1]
        # Invoice number 
        if not invoice_number and "invoicewp-" in line.replace(" ", ""):
            match = re.search(r"INV\d+", line)
            if match:
                invoice_number = match.group(0)
        # Break early if both found
        if account_number and invoice_number:
            break
        
        
    
    #Fixing the issue date formatting
    def fix_issue_date(issue_date):
        issue_date = re.sub(r'(\d{2})([A-Za-z]+)', r'\1 \2', issue_date)
        try:
            parsed = datetime.strptime(issue_date.strip(), "%d %B %Y")
            return parsed.strftime("%d/%m/%Y")
        except Exception:
            return issue_date
    issue_date_fixed = fix_issue_date(issue_date)
    
    #---- Open & Close dates ----
    
    
    for line in lines:
        line_nospace = line.replace(" ", "").lower()
        if "watersupply" in line_nospace and "newcharges" in line_nospace:
            # Find all date pairs in the same line
            matches = re.findall(r"billperiod:(\d{2}[A-Za-z]+[0-9]{4})to(\d{2}[A-Za-z]+[0-9]{4})", line_nospace)
            date_matches.extend(matches)
        elif "usedwater" in line_nospace and "newcharges" in line_nospace:
            matches = re.findall(r"billperiod:(\d{2}[A-Za-z]+[0-9]{4})to(\d{2}[A-Za-z]+[0-9]{4})", line_nospace)
            date_matches.extend(matches)
        elif "surfacewaterdrainage" in line_nospace and "newcharges" in line_nospace:
            matches = re.findall(r"billperiod:(\d{2}[A-Za-z]+[0-9]{4})to(\d{2}[A-Za-z]+[0-9]{4})", line_nospace)
            date_matches.extend(matches)          
    
    def parse_compact_date(s):
        s = re.sub(r"(\d{2})([A-Za-z]+)(\d{4})", r"\1 \2 \3", s)
        try:
            return datetime.strptime(s, "%d %B %Y").strftime("%d/%m/%Y")
        except Exception:
            return s
    
    if date_matches:
        open_date = date_matches[0][0]
        close_date = date_matches[-1][1]
        open_date_formatted = parse_compact_date(open_date)
        close_date_formatted = parse_compact_date(close_date)
    
        # --- Calculate number of days ---
        try:
            dt_open = datetime.strptime(open_date_formatted, "%d/%m/%Y")
            dt_close = datetime.strptime(close_date_formatted, "%d/%m/%Y")
            num_days = (dt_close - dt_open).days
        except Exception:
            num_days = ""
    else:
        open_date_formatted = close_date_formatted = ""
        num_days = ""
    
    #---- Open & Close Type Corrections -----
    if open_type == "E":
        open_type ="[V] Estimate - Last Period"
    elif open_type == "C":
        open_type = "[M] Regular Cyclic Read - Customer"
    elif open_type =="F":
        open_type = "[M] Final Read"
    else:
        open_type = "[M] Regular Cyclic Read - Visual"
    
    if close_type == "E":
        close_type ="[V] Estimate - Last Period"
    elif close_type == "C":
        close_type = "[M] Regular Cyclic Read - Customer"
    elif close_type =="F":
        close_type = "[M] Final Read"
    else:
        close_type = "[M] Regular Cyclic Read - Visual"
    
    mid_date = close_date
    mid_read = close_read
    mid_type = close_type
                  
    
    # OPTIONAL - Print results 

    
    # Assign results
    result["Account Number"] =  str(account_number) if account_number else ""
    result["Water SPID"] = spid
    result["Sewerage SPID"] = spid
    result["Bill Number"] = invoice_number
    result["Bill date"] = issue_date_fixed
    result["Bill period start date"] = open_date_formatted
    result["Date of previous reading"] = open_date_formatted
    result["Bill period end date"] = close_date_formatted
    result["Date of latest meter reading"] = close_date_formatted
    result["Meter Serial Number"] = msn
    result["Previous Meter Reading"] = open_read
    result["Type of previous meter reading"] = open_type
    result["Latest Meter Reading"] = close_read
    result["Type of latest reading"] = close_type
    result["Actual Meter Reading This Period"] = mid_read
    result["Date of actual reading this period"] = mid_date
    result["Type of actual reading this period"] = mid_type
    result["Water volume used (m3)"] = fresh_usage_total
    result["Chargeable sewerage volume (m3)"] = sewerage_usage_total
    result["Metered water volumetric rate £"] = fresh_rate
    result["Water volumetric Charge £"] = fresh_cost_total
    result["Number of days (Water)"] = num_days
    result["Water fixed charge £"] = fresh_fixed_total
    result["Total water charge £"] = fresh_cost_total + fresh_fixed_total
    result["Metered sewerage volumetric rate £"] = sewerage_rate
    result["Sewerage volumetric charge £"] = sewerage_volumetric_total
    result["Number of days (Sewerage)"] = num_days
    result["Sewerage fixed charge £"] = sewerage_fixed_total
    result["Sewerage discount £"] = non_return_total
    result["Total sewerage charge £"] = sewerage_volumetric_total + sewerage_fixed_total + non_return_total
    result["Total surface water charge £"] = surface_total
    result["Total highway drainage charge £"] = highway_total
    result["Other charges (excl VAT) £"] = retail_fee
    result["Total charge (excl VAT) £"] = bill_total
    result["Total charge (inc VAT) £"] = bill_total
    result["Total VAT £"] = vat
    
    calculated = (
            fresh_cost_total+
            fresh_fixed_total+
            sewerage_fixed_total+
            sewerage_volumetric_total+
            non_return_total+
            surface_total+
            highway_total+
            retail_fee)
    difference = calculated - bill_total

    #Detect and reject files with specified and unspecified errors.
    fail_reason = []
    if not invoice_number:
        fail_reason.append("invoice number missing")
    if not account_number:
        fail_reason.append("account number missing")
    if not issue_date_fixed:
        fail_reason.append("issue date missing")
    if abs(difference) > 0.01:
        fail_reason.append("calculated total != bill total")
    return result, "; ".join(fail_reason), difference



def extract_credit_invoice_number(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text: continue
            # The line will look like "Credit Note WP-CRN01684492 ... Invoice ... wp-INV09624791 £xxx CR ..."
            match = re.search(r'wp-(INV\d+)', text, re.IGNORECASE)
            if match:
                return match.group(1)
    return None

def process_credits(pending_credits, results, columns):
    credit_rows = []
    for credit_pdf in pending_credits:
        # --- Inline helper for issue date extraction ---
        def extract_issue_date_from_pdf(pdf_path):
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if not text:
                        continue
                    match = re.search(r"Issuedate:\s*\n?(\d{1,2}\s*[A-Za-z]+\s*\d{4})", text, re.IGNORECASE)
                    if match:
                        date_str = match.group(1).replace(" ", "")
                        try:
                            parsed = datetime.strptime(date_str, "%d%B%Y")
                            return parsed.strftime("%d/%m/%Y")
                        except Exception:
                            return match.group(1)
            return ""
        # --- end inline helper ---

        credit_invoice = extract_credit_invoice_number(credit_pdf)
        if not credit_invoice:
            print(f"⚠️ Could not find referenced invoice in {credit_pdf}")
            continue
        # Find the original invoice by invoice number in results
        matched = None
        for row in results:
            if str(row.get("Bill Number", "")).upper() == credit_invoice.upper():
                matched = row
                break
        if not matched:
            print(f"⚠️ Could not match credit to invoice {credit_invoice}")
            continue
        credit_row = matched.copy()
        # Multiply numeric fields by -1 where applicable (as before)
        credit_fields = [
            "Water volume used (m3)", "Water volumetric Charge £", "Water fixed charge £",
            "Total water charge £", "Chargeable sewerage volume (m3)", "Sewerage volumetric charge £",
            "Sewerage fixed charge £", "Sewerage discount £", "Total sewerage charge £",
            "Total surface water charge £", "Total highway drainage charge £",
            "Other charges (excl VAT) £", "Total charge (excl VAT) £", "Total charge (inc VAT) £"
        ]
        for f in credit_fields:
            try:
                val = float(credit_row.get(f, 0))
                credit_row[f] = -val
            except Exception:
                pass
        # Swap readings/dates
        credit_row["Previous Meter Reading"], credit_row["Latest Meter Reading"] = credit_row["Latest Meter Reading"], credit_row["Previous Meter Reading"]
        credit_row["Date of previous reading"], credit_row["Date of latest meter reading"] = credit_row["Date of latest meter reading"], credit_row["Date of previous reading"]
        # Update fields to mark as credit:
        credit_row["Original Bill Number"] = credit_row["Bill Number"]
        credit_row["Bill Number"] = os.path.splitext(os.path.basename(credit_pdf))[0].replace(".pdf", "").replace("wp-","")
        # --- Now set the Bill date to the credit's issue date ---
        credit_row["Bill date"] = extract_issue_date_from_pdf(credit_pdf)
        # Optionally, flag this as a credit note
        credit_row["Non-primary charge type"] = "Credit Note"
        credit_rows.append(credit_row)
    results.extend(credit_rows)





def one_folder(input_folder, output_csv, fails_csv):
    results = []
    fails = []
    pending_credits = []
    start_time = time.time()
    for filename in os.listdir(input_folder):
        if not filename.lower().endswith(".pdf"):
            print(f"Skipping non-pdf: {filename}")
            continue
        pdf_path = os.path.join(input_folder, filename)
        print(f"Processing: {filename}")
        if filename.lower()[:6] == "wp-crn":
            print(f"Identified credit: {filename}")
            pending_credits.append(pdf_path)
        elif filename.lower()[:6] == "wp-inv":
            try:
                result, fail_reason, difference = extract_pdf_to_row(pdf_path, columns)
                if fail_reason:
                    print(f"Fail for {filename}: {fail_reason}")
                    fails.append({"Filename": filename, "Reason": fail_reason, "Total cost difference": difference})
                else:
                    print(f"Success for {filename}")
                    results.append(result)
            except Exception as e:
                print(f"Exception for {filename}: {e}")
                fails.append({"Filename": filename, "Reason": f"Extraction error: {e}"})
        else:
            print(f"Uknown PDF - skipping {filename}")
    
    # Write to CSV
    process_credits(pending_credits, results, columns)
    if results:
        pd.DataFrame(results, columns=columns).to_csv(output_csv, index=False)
    if fails:
        pd.DataFrame(fails).to_csv(fails_csv, index=False)
    
    elapsed = time.time() - start_time
    mins, secs = divmod(int(elapsed), 60)
    print(f"""✅ Extraction complete. Results: {len(results)} Successes, {len(fails)} Fails. Time taken: {mins} minutes and {secs} seconds.""")



def parent_folder(parent_folder_path, output_csv, fails_csv):
    start_time = time.time()
    results = []
    fails = []
    pending_credits = []
    for root, dirs, files in os.walk(parent_folder_path):
        print(f"\nOpening folder: {root}\n")
        for file in files:
            if file.lower().endswith(".pdf"):
                print(f"Processing: {file}")
                pdf_path = os.path.join(root, file)
                account_folder = os.path.basename(root)
                if file.lower().startswith("wp-crn"):
                    pending_credits.append(pdf_path)
                elif file.lower().startswith("wp-inv"):
                    try:
                        result, fail_reason, difference = extract_pdf_to_row(pdf_path, columns)
                        # Only add to fails, not results
                        if fail_reason:
                            fails.append({
                                "Account Folder": account_folder,
                                "Filename": file,
                                "Reason": fail_reason,
                                "Total cost difference": difference
                            })
                        else:
                            results.append(result)  
                    except Exception as e:
                        fails.append({
                            "Account Folder": account_folder,
                            "Filename": file,
                            "Reason": f"Extraction error: {e}",
                        })
    process_credits(pending_credits, results, columns)
    pd.DataFrame(results, columns=columns).to_csv(output_csv, index=False)
    if fails:
        fail_columns = ["Account Folder", "Filename", "Reason", "Total cost difference"]
        pd.DataFrame(fails, columns=fail_columns).to_csv(fails_csv, index=False)
    else:
        pd.DataFrame([], columns=["Account Folder", "Filename", "Reason", "Total cost difference"]).to_csv(fails_csv, index=False)
    elapsed = time.time() - start_time
    mins, secs = divmod(int(elapsed), 60)
    print(f"""✅ Extraction complete. Results: {len(results)} Successes, {len(fails)} Fails. Time taken: {mins} minutes and {secs} seconds.""")







mode = input("Type '1' to process a single folder, '2' to process a parent folder with child folders: ").strip()

if mode == '1':
    input_folder = input("Paste path to the folder containing PDFs: ").strip()
    output_folder = input("Paste output CSV path: ").strip()
    output_csv = os.path.join(output_folder, "extracted_data.csv")
    fails_csv = os.path.join(output_folder, "fails.csv")
    one_folder(input_folder, output_csv, fails_csv)
elif mode == '2':
    parent_folder_path = input("Paste path to the PARENT folder: ").strip()
    output_folder = input("Paste output CSV path: ").strip()
    output_csv = os.path.join(output_folder, "extracted_data.csv")
    fails_csv = os.path.join(output_folder, "fails.csv")
    parent_folder(parent_folder_path, output_csv, fails_csv)
else:
    print("Invalid mode selected.")




#C:\Users\KenanCetin-Smith\OneDrive - Concept Energy\Documents\First Bus\Python Water\Test set











