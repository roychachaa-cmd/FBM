import aiohttp
import asyncio
import feedparser
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import re

class LightweightScrapers:
    """Ultra-lightweight async scrapers optimized for free-tier hosting"""
    
    def __init__(self):
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    async def get_session(self):
        """Reuse single aiohttp session to save RAM"""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=10)
            self.session = aiohttp.ClientSession(headers=self.headers, timeout=timeout)
        return self.session
    
    async def close(self):
        """Clean session closure"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def fetch_rss(self, url):
        """Fetch and parse RSS feed"""
        try:
            session = await self.get_session()
            async with session.get(url) as response:
                if response.status == 200:
                    content = await response.text()
                    return feedparser.parse(content)
        except Exception as e:
            print(f"RSS fetch error ({url}): {e}")
        return None
    
    async def fetch_html(self, url):
        """Fetch HTML content"""
        try:
            session = await self.get_session()
            async with session.get(url) as response:
                if response.status == 200:
                    return await response.text()
        except Exception as e:
            print(f"HTML fetch error ({url}): {e}")
        return None
    
    async def get_economic_calendar(self):
        """Parse high-impact events from Investing.com RSS"""
        events = []
        try:
            # Using Investing.com economic calendar RSS
            feed = await self.fetch_rss('https://www.investing.com/rss/news_301.rss')
            
            if feed and feed.entries:
                for entry in feed.entries[:10]:  # Limit to 10 most recent
                    title = entry.get('title', '')
                    
                    # Filter for high-impact keywords
                    high_impact_keywords = [
                        'NFP', 'Non-Farm', 'CPI', 'Inflation', 'GDP', 
                        'Fed', 'FOMC', 'Interest Rate', 'Powell', 
                        'ECB', 'BoE', 'BoJ', 'Employment', 'Unemployment',
                        'Retail Sales', 'PMI', 'ISM'
                    ]
                    
                    if any(keyword.lower() in title.lower() for keyword in high_impact_keywords):
                        events.append({
                            'title': title,
                            'link': entry.get('link', ''),
                            'published': entry.get('published', 'N/A'),
                            'impact': 'HIGH'
                        })
            
            return events[:5]  # Return top 5
            
        except Exception as e:
            print(f"Economic calendar error: {e}")
            return []
    
    async def get_geopolitical_news(self):
        """Scrape geopolitical headlines from multiple RSS feeds"""
        all_news = []
        
        rss_feeds = [
            'https://www.reuters.com/rssFeed/worldNews',
            'https://feeds.bbci.co.uk/news/world/rss.xml',
            'https://rss.cnbc.com/rss/world-news'
        ]
        
        try:
            tasks = [self.fetch_rss(url) for url in rss_feeds]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            geo_keywords = [
                'war', 'conflict', 'tariff', 'sanction', 'trade war',
                'military', 'attack', 'crisis', 'tensions', 'dispute',
                'china', 'russia', 'ukraine', 'middle east', 'taiwan'
            ]
            
            for feed in results:
                if isinstance(feed, Exception) or not feed:
                    continue
                    
                for entry in feed.entries[:15]:
                    title = entry.get('title', '')
                    summary = entry.get('summary', '')
                    
                    if any(keyword.lower() in (title + summary).lower() for keyword in geo_keywords):
                        all_news.append({
                            'title': title,
                            'summary': BeautifulSoup(summary, 'html.parser').get_text()[:200],
                            'link': entry.get('link', ''),
                            'published': entry.get('published', 'N/A')
                        })
            
            # Remove duplicates and limit
            unique_news = {item['title']: item for item in all_news}.values()
            return list(unique_news)[:6]
            
        except Exception as e:
            print(f"Geopolitical news error: {e}")
            return []
    
    async def get_dxy_us10y(self):
        """Fetch DXY and US10Y data from Yahoo Finance"""
        data = {
            'DXY': {'price': 'N/A', 'change': 'N/A'},
            'US10Y': {'price': 'N/A', 'change': 'N/A'}
        }
        
        try:
            # Using Yahoo Finance RSS for market data
            urls = {
                'DXY': 'https://finance.yahoo.com/quote/DX-Y.NYB',
                'US10Y': 'https://finance.yahoo.com/quote/%5ETNX'
            }
            
            for key, url in urls.items():
                html = await self.fetch_html(url)
                if html:
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Parse price
                    price_elem = soup.find('fin-streamer', {'data-field': 'regularMarketPrice'})
                    if price_elem:
                        data[key]['price'] = price_elem.get('value', 'N/A')
                    
                    # Parse change
                    change_elem = soup.find('fin-streamer', {'data-field': 'regularMarketChangePercent'})
                    if change_elem:
                        change_val = change_elem.get('value', '0')
                        data[key]['change'] = f"{float(change_val):.2f}%" if change_val != '0' else 'N/A'
            
            return data
            
        except Exception as e:
            print(f"DXY/US10Y fetch error: {e}")
            return data
    
    async def get_central_bank_statements(self):
        """Parse recent central bank communications"""
        statements = []
        
        try:
            # Federal Reserve RSS
            fed_feed = await self.fetch_rss('https://www.federalreserve.gov/feeds/press_all.xml')
            
            if fed_feed and fed_feed.entries:
                for entry in fed_feed.entries[:3]:
                    statements.append({
                        'bank': 'Federal Reserve',
                        'title': entry.get('title', ''),
                        'link': entry.get('link', ''),
                        'date': entry.get('published', 'N/A')
                    })
            
            return statements
            
        except Exception as e:
            print(f"Central bank statements error: {e}")
            return []
    
    async def analyze_asset_bias(self, asset):
        """Generate fundamental bias for specific asset"""
        bias_data = {
            'asset': asset,
            'bias': 'NEUTRAL',
            'confidence': 'MEDIUM',
            'drivers': [],
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M UTC')
        }
        
        try:
            # Fetch market data
            market_data = await self.get_dxy_us10y()
            news = await self.get_geopolitical_news()
            
            # Asset-specific logic
            if asset == 'XAUUSD':
                # Gold bias logic
                dxy_change = market_data['DXY']['change']
                us10y_change = market_data['US10Y']['change']
                
                if dxy_change != 'N/A' and float(dxy_change.strip('%')) < -0.3:
                    bias_data['bias'] = 'BULLISH'
                    bias_data['drivers'].append('🟢 DXY weakening')
                elif dxy_change != 'N/A' and float(dxy_change.strip('%')) > 0.3:
                    bias_data['bias'] = 'BEARISH'
                    bias_data['drivers'].append('🔴 DXY strengthening')
                
                # Geopolitical risk check
                risk_count = sum(1 for n in news if any(word in n['title'].lower() 
                                  for word in ['war', 'conflict', 'crisis']))
                if risk_count >= 2:
                    bias_data['bias'] = 'BULLISH'
                    bias_data['drivers'].append('🟢 Elevated geopolitical risk')
                    bias_data['confidence'] = 'HIGH'
            
            elif asset in ['NAS100', 'US30']:
                # US Indices bias logic
                us10y_change = market_data['US10Y']['change']
                
                if us10y_change != 'N/A' and float(us10y_change.strip('%')) < -2:
                    bias_data['bias'] = 'BULLISH'
                    bias_data['drivers'].append('🟢 Yields falling (risk-on)')
                elif us10y_change != 'N/A' and float(us10y_change.strip('%')) > 2:
                    bias_data['bias'] = 'BEARISH'
                    bias_data['drivers'].append('🔴 Yields rising (risk-off)')
            
            elif asset in ['GBPUSD', 'USDJPY']:
                # Forex bias logic
                dxy_change = market_data['DXY']['change']
                
                if asset == 'GBPUSD':
                    if dxy_change != 'N/A' and float(dxy_change.strip('%')) < -0.3:
                        bias_data['bias'] = 'BULLISH'
                        bias_data['drivers'].append('🟢 USD weakness')
                    elif dxy_change != 'N/A' and float(dxy_change.strip('%')) > 0.3:
                        bias_data['bias'] = 'BEARISH'
                        bias_data['drivers'].append('🔴 USD strength')
                
                if asset == 'USDJPY':
                    if dxy_change != 'N/A' and float(dxy_change.strip('%')) > 0.3:
                        bias_data['bias'] = 'BULLISH'
                        bias_data['drivers'].append('🟢 USD strength')
            
            # Default driver if none found
            if not bias_data['drivers']:
                bias_data['drivers'].append('⚪ Limited directional signals')
            
            return bias_data
            
        except Exception as e:
            print(f"Asset bias analysis error: {e}")
            return bias_data


# Global scraper instance
scraper = LightweightScrapers()
