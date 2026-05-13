import argparse
import time
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import urllib.parse
import csv

def parse_month(available_date, target_month):
    if not target_month or target_month.lower() == 'all':
        return True
    
    month_map = {
        'january': '-01-', 'february': '-02-', 'march': '-03-', 'april': '-04-',
        'may': '-05-', 'june': '-06-', 'july': '-07-', 'august': '-08-',
        'september': '-09-', 'october': '-10-', 'november': '-11-', 'december': '-12-',
        'jan': '-01-', 'feb': '-02-', 'mar': '-03-', 'apr': '-04-', 'aug': '-08-',
        'sep': '-09-', 'oct': '-10-', 'nov': '-11-', 'dec': '-12-'
    }
    month_query = target_month.lower()
    month_string = month_map.get(month_query, month_query)
    
    date_lower = available_date.lower()
    if month_string in date_lower or month_query in date_lower:
        return True
        
    if month_query in ['now', 'immediately'] and ('immediate' in date_lower or 'direct' in date_lower):
        return True
        
    return False

def scrape_pararius_like(page, base_url, city, min_price, max_price, property_type, target_month, source_name, use_path_price=True):
    url = f"{base_url}/{property_type}/{city.lower()}"
    
    if use_path_price and (min_price is not None or max_price is not None):
        min_p = min_price if min_price is not None else "0"
        max_p = max_price if max_price is not None else "700"
        url += f"/{min_p}-{max_p}"
        
    print(f"\n[{source_name}] Scraping URL: {url}")
    
    try:
        page.goto(url, wait_until="domcontentloaded")
        print(f"[{source_name}] Waiting for page to load...")
        try:
            page.wait_for_selector('.search-list__item, .listing-search-item', timeout=15000)
        except Exception:
            print(f"[{source_name}] Could not find listings. CAPTCHA or no results.")
        
        html = page.content()
        soup = BeautifulSoup(html, "html.parser")
        
        listings = soup.select('.search-list__item, .listing-search-item')
        if not listings:
            print(f"[{source_name}] No listings found.")
            return
            
        results = []
        for item in listings:
            title_elem = item.select_one('.listing-search-item__title a, .listing-title a')
            title = title_elem.text.strip() if title_elem else "N/A"
            link = title_elem['href'] if title_elem and 'href' in title_elem.attrs else "N/A"
            if link != "N/A" and not link.startswith("http"):
                parsed_base = urllib.parse.urlparse(base_url)
                link = f"{parsed_base.scheme}://{parsed_base.netloc}{link}"
            
            price_elem = item.select_one('.listing-search-item__price, .listing-price')
            price = price_elem.text.strip() if price_elem else "N/A"
            
            # Manually filter price if we didn't use path-based pricing
            if not use_path_price:
                parsed_price = None
                try:
                    num_str = ''.join(c for c in price if c.isdigit() or c in '.,')
                    if ',' in num_str and '.' not in num_str:
                        num_str = num_str.replace(',', '.')
                    elif '.' in num_str and ',' not in num_str:
                        pass
                    elif '.' in num_str and ',' in num_str:
                        num_str = num_str.replace('.', '').replace(',', '.')
                    parsed_price = float(num_str) if num_str else None
                except Exception:
                    pass
                    
                if parsed_price is not None:
                    if min_price is not None and parsed_price < min_price:
                        continue
                    if max_price is not None and parsed_price > max_price:
                        continue
            
            location_elem = item.select_one('.listing-search-item__sub-title, .listing-location')
            location = location_elem.text.strip() if location_elem else "N/A"
            
            features_elem = item.select('.listing-search-item__features .illustrated-features__item, .listing-features li')
            features = [f.text.strip() for f in features_elem]
            
            price = " ".join(price.split())
            title = " ".join(title.split())
            
            if title != "N/A" and price != "N/A":
                results.append({
                    "title": title,
                    "price": price,
                    "location": location,
                    "features": ", ".join(features),
                    "link": link,
                    "available_date": "Unknown",
                    "source": source_name
                })
        
        if target_month and results:
            print(f"[{source_name}] Fetching details for {len(results)} properties to check availability...")
            for idx, res in enumerate(results):
                try:
                    page.goto(res['link'], wait_until="domcontentloaded")
                    try:
                        page.wait_for_selector('dt', timeout=10000)
                    except:
                        pass
                        
                    html_detail = page.content()
                    soup_detail = BeautifulSoup(html_detail, "html.parser")
                    
                    available_date = "Unknown"
                    for dt in soup_detail.find_all('dt'):
                        if dt.text and ('Available' in dt.text or 'Beschikbaar' in dt.text):
                            dd = dt.find_next_sibling('dd')
                            if dd:
                                available_date = dd.text.strip()
                                res['available_date'] = available_date
                                break
                                
                    if parse_month(available_date, target_month):
                        yield res
                        
                    page.wait_for_timeout(1500)
                except Exception as e:
                    print(f"[{source_name}] Failed details for {res['title']}: {e}")
        else:
            for res in results:
                yield res
                
    except Exception as e:
        print(f"[{source_name}] Error: {e}")


def scrape_kamernet(page, city, min_price, max_price, property_type, target_month):
    # Kamernet properties: kamer, studio, appartement
    kamernet_type = 'kamer'
    if property_type == 'studios': kamernet_type = 'studio'
    elif property_type == 'apartments': kamernet_type = 'appartement'
    
    url = f"https://kamernet.nl/huren/{kamernet_type}-{city.lower()}"
    
    params = []
    if min_price is not None: params.append(f"minRent={min_price}")
    if max_price is not None: params.append(f"maxRent={max_price}")
    if params:
        url += "?" + "&".join(params)
        
    print(f"\n[Kamernet] Scraping URL: {url}")
    
    try:
        page.goto(url, wait_until="domcontentloaded")
        print("[Kamernet] Waiting for listings to load...")
        try:
            page.wait_for_selector('a[class*="SearchResultCard_root"]', timeout=15000)
        except Exception:
            print("[Kamernet] Could not find listings. Maybe no results.")
            
        html = page.content()
        soup = BeautifulSoup(html, "html.parser")
        
        cards = soup.find_all('a', class_=lambda c: c and 'SearchResultCard_root' in c)
        if not cards:
            print("[Kamernet] No listings found.")
            return
            
        results = []
        for card in cards:
            text = card.get_text(separator=' | ', strip=True)
            link = card.get('href')
            if link and not link.startswith("http"):
                link = "https://kamernet.nl" + link
            
            parts = [p.strip() for p in text.split('|') if p.strip()]
            
            price = "N/A"
            title = "Unknown"
            available_date = "Unknown"
            parsed_price = None
            
            try:
                comma_index = parts.index(',')
                title = parts[comma_index - 1] if comma_index > 0 else parts[0]
            except ValueError:
                title = parts[0] if parts else "Unknown"
            
            for p in parts:
                if '€' in p:
                    price = p
                    try:
                        num_str = p.replace('€', '').replace('.', '').replace(',', '').strip()
                        parsed_price = int(num_str)
                    except:
                        pass
                if 'Vanaf' in p or 'Available' in p:
                    available_date = p.replace('Vanaf ', '').strip()
                    
            if parsed_price is not None:
                if min_price is not None and parsed_price < min_price:
                    continue
                if max_price is not None and parsed_price > max_price:
                    continue
            
            res = {
                "title": title,
                "price": price,
                "location": city.capitalize(),
                "features": ", ".join(parts),
                "link": link,
                "available_date": available_date,
                "source": "Kamernet"
            }
            results.append(res)
            
        for res in results:
            if parse_month(res['available_date'], target_month):
                yield res
                
    except Exception as e:
        print(f"[Kamernet] Error: {e}")

def scrape_pararius(page, city, min_price, max_price, property_type, target_month):
    yield from scrape_pararius_like(page, "https://www.pararius.com", city, min_price, max_price, property_type, target_month, "Pararius")

def scrape_huurwoningen(page, city, min_price, max_price, property_type, target_month):
    hw_type = property_type
    if hw_type == 'apartments': hw_type = 'appartement/huren'
    elif hw_type == 'studios': hw_type = 'studio/huren'
    elif hw_type == 'rooms': hw_type = 'kamer/huren'
    
    yield from scrape_pararius_like(page, "https://www.huurwoningen.nl", city, min_price, max_price, hw_type, target_month, "Huurwoningen", use_path_price=False)

def scrape_funda(page, city, min_price, max_price, property_type, target_month):
    url = f"https://www.funda.nl/zoeken/huur/?selected_area=%5B%22{city.lower()}%22%5D"
    if min_price is not None or max_price is not None:
        min_p = min_price if min_price is not None else ""
        max_p = max_price if max_price is not None else ""
        url += f"&price=%22{min_p}-{max_p}%22"
        
    print(f"\n[Funda] Scraping URL: {url}")
    try:
        page.goto(url, wait_until="domcontentloaded")
        print("[Funda] Waiting for listings to load or CAPTCHA...")
        try:
            page.wait_for_selector('[data-test-id="search-result-item"]', timeout=45000)
        except Exception:
            print("[Funda] Could not find listings. Possible CAPTCHA or no results.")
            
        html = page.content()
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        
        cards = soup.select('[data-test-id="search-result-item"]')
        if not cards:
            print("[Funda] No listings found.")
            return
            
        results = []
        for card in cards:
            title_elem = card.select_one('[data-test-id="street-name-house-number"]')
            if not title_elem:
                title_elem = card.select_one('h2')
            title = title_elem.text.strip() if title_elem else "Unknown"
            
            link_elem = card.select_one('a[href]')
            link = link_elem['href'] if link_elem else "N/A"
            if link != "N/A" and not link.startswith("http"):
                link = "https://www.funda.nl" + link
                
            price_elem = card.select_one('[data-test-id="price-rent"]')
            price = price_elem.text.strip() if price_elem else "N/A"
            
            loc_elem = card.select_one('[data-test-id="postal-code-city"]')
            location = loc_elem.text.strip() if loc_elem else city.capitalize()
            
            features = []
            for li in card.select('ul li'):
                features.append(li.text.strip())
            
            res = {
                "title": title,
                "price": price,
                "location": location,
                "features": ", ".join(features),
                "link": link,
                "available_date": "Unknown",
                "source": "Funda"
            }
            results.append(res)
            
        for res in results:
            if parse_month(res['available_date'], target_month) or res['available_date'] == "Unknown":
                yield res
                
    except Exception as e:
        print(f"[Funda] Error: {e}")

def find_housing(sources, city, min_price, max_price, property_type, target_month=None):
    if property_type not in ['apartments', 'studios', 'rooms']:
        print("Invalid property type. Using 'studios' as default.")
        property_type = 'studios'
        
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True) 
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            viewport={'width': 1280, 'height': 800}
        )
        page = context.new_page()
        Stealth().apply_stealth_sync(page)
        
        if 'pararius' in sources or 'all' in sources:
            yield from scrape_pararius(page, city, min_price, max_price, property_type, target_month)
        
        if 'huurwoningen' in sources or 'all' in sources:
            yield from scrape_huurwoningen(page, city, min_price, max_price, property_type, target_month)
            
        if 'kamernet' in sources or 'all' in sources:
            yield from scrape_kamernet(page, city, min_price, max_price, property_type, target_month)
            
        if 'funda' in sources or 'all' in sources:
            yield from scrape_funda(page, city, min_price, max_price, property_type, target_month)
            
        browser.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find student housing / studios in Den Haag")
    parser.add_argument("--city", type=str, default="den-haag", help="Target city")
    parser.add_argument("--min", type=int, default=400, help="Minimum price in Euros")
    parser.add_argument("--max", type=int, default=700, help="Maximum price in Euros")
    parser.add_argument("--type", type=str, default="apartments", choices=['apartments', 'studios', 'rooms'], help="Type of housing")
    parser.add_argument("--month", type=str, default="august", help="Availability month (e.g. August, September)")
    parser.add_argument("--source", type=str, default="all", choices=['pararius', 'huurwoningen', 'kamernet', 'funda', 'all'], help="Housing platform to scrape")
    parser.add_argument("--csv", type=str, default=None, help="Optional CSV filename to save the results to (e.g. results.csv)")
    
    args = parser.parse_args()
    
    sources = [args.source] if args.source != 'all' else ['pararius', 'huurwoningen', 'kamernet', 'funda']
    
    print(f"Searching for {args.type} in {args.city} between €{args.min} and €{args.max} on {', '.join(sources)}...\n")
    print("-" * 50)
    
    count = 0
    all_results = []
    
    for lst in find_housing(sources, args.city, args.min, args.max, args.type, args.month):
        count += 1
        all_results.append(lst)
        print(f"\n✅ {count}. [{lst['source']}] {lst['title']}")
        print(f"   Price: {lst['price']}")
        print(f"   Location: {lst['location']}")
        print(f"   Features: {lst['features']}")
        if lst.get('available_date') and lst.get('available_date') != "Unknown":
            print(f"   Available: {lst['available_date']}")
        print(f"   Link: {lst['link']}")
        print("-" * 50)
        
    print(f"\n--- TOTAL MATCHES FOUND: {count} ---")
    
    if args.csv and all_results:
        with open(args.csv, mode='w', newline='', encoding='utf-8') as f:
            fieldnames = ['source', 'title', 'price', 'location', 'features', 'available_date', 'link']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in all_results:
                writer.writerow(row)
        print(f"✅ Results successfully saved to {args.csv}")
