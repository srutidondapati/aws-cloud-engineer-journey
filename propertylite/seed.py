import csv
import os

import pymysql

conn = pymysql.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ.get("DB_NAME", "training_data"),
)

with conn.cursor() as cur:
    cur.execute(
        """CREATE TABLE IF NOT EXISTS rets_property (
            L_ListingID VARCHAR(20) PRIMARY KEY,
            L_City VARCHAR(100),
            L_Keyword2 INT,
            LM_Dec_3 DECIMAL(3,1),
            LM_Int2_3 INT,
            L_SystemPrice INT,
            L_Status VARCHAR(20)
        )"""
    )
    with open("rets_property_sample.csv", newline="", encoding="utf-8-sig") as f:
        for raw in csv.DictReader(f):
            r = {(k or "").strip(): (v or "").strip() for k, v in raw.items()}
            if not r.get("L_ListingID"):
                continue
            cur.execute(
                "REPLACE INTO rets_property "
                "(L_ListingID, L_City, L_Keyword2, LM_Dec_3, LM_Int2_3, "
                "L_SystemPrice, L_Status) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (r.get("L_ListingID"), r.get("L_City"),
                 r.get("L_Keyword2") or None, r.get("LM_Dec_3") or None,
                 r.get("LM_Int2_3") or None, r.get("L_SystemPrice") or None,
                 r.get("L_Status")),
            )
    conn.commit()
    cur.execute("SELECT COUNT(*) FROM rets_property")
    print("rows in rets_property:", cur.fetchone()[0])

conn.close()
