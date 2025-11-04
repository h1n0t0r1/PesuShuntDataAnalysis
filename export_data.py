import csv

import psycopg2

# path to your CSV file
csv_path = 'data/PesuShunt_31.10.2025.txt'

dsn = "host=localhost dbname=imi_pesu user=postgres password=123456"

# open it for reading
with open(csv_path, "r", encoding="utf-8", newline="") as f:
    reader = csv.reader(f)          # reader returns each row as a list
    con = psycopg2.connect("host=localhost dbname=imi_pesu user=postgres password=123456")
    cur = con.cursor()

    for r in reader:
        row = r[0].split(';')
        sn = row[2]
        p_1_x = row[3]
        p_1_y = row[4]
        p_1_z = row[5]

        p_2_x = row[6]
        p_2_y = row[7]
        p_2_z = row[8]

        p_3_x = row[9]
        p_3_y = row[10]
        p_3_z = row[11]

        p_4_x = row[12]
        p_4_y = row[13]
        p_4_z = row[14]

        p_5_x = row[15]
        p_5_y = row[16]
        p_5_z = row[17]

        p_6_x = row[18]
        p_6_y = row[19]
        p_6_z = row[20]

        p_7_x = row[21]
        p_7_y = row[22]
        p_7_z = row[23]

        p_8_x = row[24]
        p_8_y = row[25]
        p_8_z = row[26]

        p_9_x = row[27]
        p_9_y = row[28]
        p_9_z = row[29]

        p_10_x = row[30]
        p_10_y = row[31]
        p_10_z = row[32]

        fmk_1 = row[33]
        fmk_2 = row[34]
        fmk_3 = row[35]
        
        query = f"""
            INSERT INTO pesu_shunt(
            sn, pin_1_x, pin_1_y, pin_1_z,
            pin_2_x, pin_2_y, pin_2_z,
            pin_3_x, pin_3_y, pin_3_z,
            pin_4_x, pin_4_y, pin_4_z,
            pin_5_x, pin_5_y, pin_5_z,
            pin_6_x, pin_6_y, pin_6_z,
            pin_7_x, pin_7_y, pin_7_z,
            pin_8_x, pin_8_y, pin_8_z,
            pin_9_x, pin_9_y, pin_9_z,
            pin_10_x, pin_10_y, pin_10_z,
            fmk_1, fmk_2, fmk_3)
            VALUES ('{sn}', {p_1_x}, {p_1_y}, {p_1_z}, {p_2_x}, {p_2_y}, {p_2_z}, {p_3_x}, {p_3_y}, {p_3_z}, {p_4_x}, {p_4_y}, {p_4_z}, {p_5_x}, {p_5_y}, {p_5_z}, {p_6_x}, {p_6_y}, {p_6_z}, {p_7_x}, {p_7_y}, {p_7_z}, {p_8_x}, {p_8_y}, {p_8_z}, {p_9_x}, {p_9_y}, {p_9_z}, {p_10_x}, {p_10_y}, {p_10_z}, {fmk_1}, {fmk_2}, {fmk_3})             
        """
        cur.execute(query)
    con.commit()
    cur.close()
    con.close()
