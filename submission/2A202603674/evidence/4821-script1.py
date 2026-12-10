import csv

def calculate_fee(weight, distance):
    base_fee = 15000
    fee_per_kg = 2000
    fee_per_km = 300
    return base_fee + (weight * fee_per_kg) + (distance * fee_per_km)

with open('workspace/data/shipments.csv', mode='r', encoding='utf-8') as infile, \
     open('workspace/out/fees.csv', mode='w', newline='', encoding='utf-8') as outfile:
    reader = csv.DictReader(infile)
    fieldnames = reader.fieldnames + ['fee']
    writer = csv.DictWriter(outfile, fieldnames=fieldnames)
    writer.writeheader()
    
    for row in reader:
        weight = float(row['can_nang_kg'])
        distance = int(row['khoang_cach_km'])
        fee = calculate_fee(weight, distance)
        row['fee'] = fee
        writer.writerow(row)