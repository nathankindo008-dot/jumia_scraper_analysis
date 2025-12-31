import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / 'jumia_phones.db'
print('DB Path:', DB)
conn = sqlite3.connect(str(DB))
cur = conn.cursor()

def fetch(sql):
    cur.execute(sql)
    return cur.fetchall()

count_na = fetch("select count(*) from products where title='N/A'")[0][0]
count_null = fetch("select count(*) from products where title is null or trim(title)='' ")[0][0]
print('count_title_N/A =', count_na)
print('count_title_null_or_empty =', count_null)

print('\nSample rows with title N/A:')
for r in fetch("select id,jumia_product_id,title,brand,product_url from products where title='N/A' limit 10"):
    print(r)

print('\nSample rows with empty/null title:')
for r in fetch("select id,jumia_product_id,title,brand,product_url from products where title is null or trim(title)='' limit 10"):
    print(r)

conn.close()
