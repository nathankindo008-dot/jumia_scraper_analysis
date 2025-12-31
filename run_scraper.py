import sys
from config.settings import PAGES_TO_SCRAPE
from scraper.db_init import init_db,get_db_session
from scraper.jumia_scraper import JumiaScraper
from services.chatbot import get_chatbot

def main():
    print("\n"+"="*60)
    print("JUMIA SCRAPER - JOUR 1")
    print("="*60+"\n")
    try:
        print("Initializing database...")
        engine=init_db()
        db=get_db_session(engine)
        print("OK Database ready\n")
        print("Initializing scraper...")
        scraper=JumiaScraper()
        print("OK Scraper ready\n")
        print(f"Starting scrape for {PAGES_TO_SCRAPE} pages...\n")
        total_products=scraper.scrape(num_pages=PAGES_TO_SCRAPE,db=db)
        print("\n"+"="*60)
        print("OK SCRAPING COMPLETE!")
        print("="*60)
        print(f"Total products saved: {total_products}")
        print(f"Database location: jumia_phones.db")
        print(f"Logs location: logs/scraper.log")
        print("="*60+"\n")
        db.close()
        return 0
    except Exception as e:
        print(f"\nERROR: {e}")
        print("Check logs/scraper.log for details")
        return 1

if __name__=="__main__":
    sys.exit(main())
