from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import re


class AvtocodSeleniumParser:

    def __init__(self):
        self.setup_driver()

    def setup_driver(self):
        """Настраивает Chrome driver"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Фоновый режим
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

        self.driver = webdriver.Chrome(options=chrome_options)

    def decode_vehicle(self, vin):
        """Парсит с использованием Selenium"""
        vin = vin.strip().upper()

        print(f"🔍 Selenium парсинг для VIN: {vin}")

        url = f"https://avtocod.ru/proverkaavto/{vin}?rd=VIN"

        try:
            self.driver.get(url)
            print("📡 Страница открыта, ждем загрузку...")

            # Ждем загрузки основных элементов
            wait = WebDriverWait(self.driver, 20)

            # Ждем появления заголовка или блока с данными
            try:
                wait.until(
                    EC.presence_of_element_located((By.TAG_NAME, "h1"))
                )
                print("✅ Заголовок загружен")
            except:
                print("⚠️ Заголовок не найден, продолжаем...")

            # Дополнительное ожидание для JavaScript
            time.sleep(5)

            # Получаем полностью загруженный HTML
            html = self.driver.page_source

            return self._parse_selenium_html(html, vin)

        except Exception as e:
            print(f"💥 Ошибка Selenium: {e}")
            return {'error': str(e)}
        finally:
            self.driver.quit()

    def _parse_selenium_html(self, html, vin):
        """Парсит HTML от Selenium"""
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, 'html.parser')
        car_data = {
            'vin': vin,
            'api_source': 'avtocod_selenium'
        }

        # Извлекаем данные
        self._extract_make_model(soup, car_data)
        self._parse_characteristics(soup, car_data)

        if car_data.get('make') and car_data.get('model'):
            return car_data
        else:
            return {'error': 'Данные не загрузились'}

    def _extract_make_model(self, soup, car_data):
        """Извлекает марку и модель"""
        h1 = soup.find('h1')
        if h1:
            title_text = h1.get_text(strip=True)
            match = re.search(r'([А-ЯЁ]+)\s+([А-ЯЁ][А-ЯЁа-яё]*)', title_text)
            if match:
                car_data['make'] = match.group(1)
                car_data['model'] = match.group(2)

    def _parse_characteristics(self, soup, car_data):
        """Парсит характеристики"""
        info_block = soup.find('div', class_='short-report-fields__short-info')
        if info_block:
            items = info_block.find_all('li', class_='short-info__item')

            for item in items:
                key_element = item.find('span', class_='short-info__item-key')
                value_element = item.find('span', class_='short-info__item-val')

                if key_element and value_element:
                    key = key_element.get_text(strip=True)
                    value = value_element.get_text(strip=True)

                    if 'Год производства' in key:
                        car_data['year'] = value
                    elif 'Категория ТС' in key:
                        car_data['category'] = value
                    elif 'Мощность двигателя' in key:
                        power_match = re.search(r'(\d+)\s*л', value)
                        if power_match:
                            car_data['power'] = power_match.group(1)
                    elif 'Объем двигателя' in key:
                        volume_match = re.search(r'(\d+)\s*куб', value)
                        if volume_match:
                            car_data['displacement'] = volume_match.group(1)


def test_selenium():
    """Тестируем Selenium парсер"""
    parser = AvtocodSeleniumParser()

    test_vin = "WAUZZZ8K0BA011848"

    print("🚀 ТЕСТИРОВАНИЕ SELENIUM ПАРСЕРА")
    print("=" * 60)

    result = parser.decode_vehicle(test_vin)

    if 'error' not in result:
        print("\n✅ УСПЕХ! Найдены данные:")
        for key, value in result.items():
            if value:
                print(f"   {key}: {value}")
    else:
        print(f"❌ {result['error']}")


if __name__ == "__main__":
    test_selenium()