import asyncio
import json
import re
from typing import List, Optional
from urllib.parse import urljoin, urlparse

import aiohttp
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from ..api.models.assessment import Assessment, TestType
from ..config import settings


class SHLCatalogScraper:
    """Scrapes SHL catalog for individual test solutions."""
    
    def __init__(self):
        self.catalog_url = settings.CATALOG_URL
        self.driver = None
        
    def _setup_driver(self):
        """Setup headless Chrome driver for JavaScript-rendered content."""
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        self.driver = webdriver.Chrome(options=chrome_options)
        
    def _extract_test_type(self, card_html: BeautifulSoup) -> TestType:
        """Extract test type letter from card."""
        # Look for type badge or indicator
        type_badge = card_html.select_one('.test-type, .assessment-type')
        if type_badge:
            text = type_badge.get_text(strip=True)
            if 'Ability' in text or 'Aptitude' in text:
                return TestType.ABILITY_APTITUDE
            elif 'Biodata' in text or 'Situational' in text:
                return TestType.BIODATA_SITUATIONAL
            elif 'Competency' in text:
                return TestType.COMPETENCIES
            elif 'Development' in text or '360' in text:
                return TestType.DEVELOPMENT_360
            elif 'Exercise' in text:
                return TestType.ASSESSMENT_EXERCISES
            elif 'Knowledge' in text or 'Skill' in text:
                return TestType.KNOWLEDGE_SKILLS
            elif 'Personality' in text or 'Behavior' in text:
                return TestType.PERSONALITY_BEHAVIOR
            elif 'Simulation' in text:
                return TestType.SIMULATIONS
        return TestType.KNOWLEDGE_SKILLS  # default
    
    def _extract_duration(self, card_html: BeautifulSoup) -> Optional[int]:
        """Extract duration in minutes from card."""
        duration_text = card_html.select_one('.duration, .time')
        if duration_text:
            text = duration_text.get_text(strip=True).lower()
            match = re.search(r'(\d+)\s*(?:min|minute)', text)
            if match:
                return int(match.group(1))
        return None
    
    def _extract_skills(self, card_html: BeautifulSoup) -> List[str]:
        """Extract skills/tags from card."""
        skills = []
        skill_elements = card_html.select('.skill, .tag, .keyword')
        for elem in skill_elements:
            skill = elem.get_text(strip=True)
            if skill:
                skills.append(skill)
        return skills
    
    async def scrape_catalog(self) -> List[Assessment]:
        """Main scraping method."""
        self._setup_driver()
        assessments = []
        
        try:
            self.driver.get(self.catalog_url)
            
            # Wait for content to load
            wait = WebDriverWait(self.driver, 30)
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".product-card, .assessment-card, [class*='card']")))
            
            # Scroll to load all dynamic content
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            while True:
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                await asyncio.sleep(2)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
            
            # Get page source and parse
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Find all assessment cards
            cards = soup.select('.product-card, .assessment-card, [class*="catalog-item"]')
            
            for card in cards:
                try:
                    # Extract name
                    name_elem = card.select_one('h3, h4, .title, .product-title')
                    if not name_elem:
                        continue
                    name = name_elem.get_text(strip=True)
                    
                    # Extract URL
                    link_elem = card.select_one('a')
                    url = None
                    if link_elem and link_elem.get('href'):
                        url = urljoin(self.catalog_url, link_elem['href'])
                    else:
                        # Generate slug-based URL
                        slug = name.lower().replace(' ', '-').replace('(', '').replace(')', '')
                        url = f"https://www.shl.com/solutions/products/{slug}/"
                    
                    # Extract description
                    desc_elem = card.select_one('p, .description')
                    description = desc_elem.get_text(strip=True) if desc_elem else f"{name} assessment from SHL"
                    
                    # Build assessment object
                    assessment = Assessment(
                        id=re.sub(r'[^a-z0-9-]', '-', name.lower()).strip('-'),
                        name=name,
                        url=url,
                        description=description[:500],
                        duration=self._extract_duration(card),
                        test_type=self._extract_test_type(card),
                        skills=self._extract_skills(card),
                        tags=[self._extract_test_type(card).value],
                        remote_testing=True,
                        adaptive_support=False
                    )
                    assessments.append(assessment)
                    
                except Exception as e:
                    print(f"Error parsing card: {e}")
                    continue
                    
        finally:
            if self.driver:
                self.driver.quit()
                
        return assessments
    
    async def get_assessment_details(self, url: str) -> Optional[dict]:
        """Get detailed information for a specific assessment."""
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, timeout=settings.SCRAPE_TIMEOUT) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Extract detailed info
                        details = {
                            'languages': [],
                            'remote_testing': False,
                            'adaptive_support': False,
                            'target_audience': None,
                            'certification': None
                        }
                        
                        # Check for language support
                        lang_elements = soup.select('.language')
                        details['languages'] = [l.get_text(strip=True) for l in lang_elements] or ['English']
                        
                        # Check remote testing capability
                        if soup.find(text=re.compile(r'remote.*test', re.I)):
                            details['remote_testing'] = True
                            
                        # Check adaptive support
                        if soup.find(text=re.compile(r'adapt', re.I)):
                            details['adaptive_support'] = True
                            
                        return details
            except Exception as e:
                print(f"Error fetching details for {url}: {e}")
                return None