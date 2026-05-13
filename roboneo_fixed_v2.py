#!/usr/bin/env python3
"""
АЛЬТЕРНАТИВНЫЙ СКРИПТ: Playwright напрямую (без подключения к системному Chrome)
"""

import time
import random
import csv
import string
import os
import re
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

# ==================== КОНФИГУРАЦИЯ ====================
class Config:
    SITE_URL = "https://www.roboneo.com/ai_flow?room_id=MTI2NTkwNDMzNg-f51b925c344a4772b1a011ac112c5d07-17785720735252"
    ACCOUNTS_CSV = "roboneo_playwright_accounts.csv"
    
    # Реферальная структура
    REFERRAL_STRUCTURE = {
        1: [2, 3, 4],    # Акк 1 → 2,3,4
        2: [5, 6, 7],    # Акк 2 → 5,6,7  
        3: [8, 9, 10]    # Акк 3 → 8,9,10
    }
    
    # Тайминги
    MIN_DELAY = 1
    MAX_DELAY = 3
    CAPTCHA_TIMEOUT = 120

# ==================== СЕЛЕКТОРЫ ====================
SELECTORS = {
    # Авторизация
    'login_button': 'button:has-text("Log in")',
    'continue_email': 'button:has-text("Continue with email")',
    'register_link': 'a:has-text("Register now")',
    
    # Форма регистрации
    'email_field': 'input[placeholder="Enter your email address"]',
    'password_field': 'input[placeholder="Enter a password"]',
    'register_button': 'button.meitu-account-button.meitu-account-button-primary.meitu-account-register-email-form-submit',
    
    # Верификация
    'code_field': 'input[placeholder="Enter code"]',
    'send_button': 'button.meitu-account-button.meitu-account-button-default.meitu-account-verify-code-input-button',
    'next_button': 'button:has-text("Next")',
    
    # Invite система
    'invite_friends': 'div:has-text("Invite Friends")',
    'redeem_invite': 'div:has-text("Redeem Invitation Code")',
    'invite_input': 'input[placeholder="Enter invitation code"]',
}

# ==================== УТИЛИТЫ ====================
class Utils:
    @staticmethod
    def random_delay(min_sec=None, max_sec=None):
        min_val = min_sec if min_sec is not None else Config.MIN_DELAY
        max_val = max_sec if max_sec is not None else Config.MAX_DELAY
        time.sleep(random.uniform(min_val, max_val))
    
    @staticmethod
    def generate_password():
        upper = random.choice(string.ascii_uppercase)
        lower = random.choice(string.ascii_lowercase)
        digits = random.choice(string.digits)
        special = random.choice("!@#$%")
        rest = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        password = upper + lower + digits + special + rest
        return ''.join(random.sample(password, len(password)))
    
    @staticmethod
    def log(message, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [{level}] {message}")
    
    @staticmethod
    def print_banner(message):
        print(f"\n{'='*60}")
        print(f"  {message}")
        print(f"{'='*60}")
    
    @staticmethod
    def wait_for_manual_captcha(account_num):
        Utils.print_banner(f"🧩 ПАЗЛ-КАПЧА ДЛЯ АККАУНТА #{account_num}")
        print("Реши капчу вручную в браузере")
        print(f"У тебя {Config.CAPTCHA_TIMEOUT} секунд")
        print("После решения нажми ENTER здесь...")
        input("Нажми ENTER после решения капчи...")
        Utils.log(f"Капча решена для аккаунта #{account_num}")

# ==================== СЕРВИС ВРЕМЕННОЙ ПОЧТЫ ====================
class TempEmailService:
    """Сервис временной почты через requests - ТОЛЬКО RoboNeo"""
    
    def __init__(self):
        self.email = None
        self.session = None
    
    def start(self):
        """Запуск сервиса почты"""
        self.session = requests.Session()
        
        # Получаем страницу 10minutemail
        response = self.session.get("https://10minutemail.net")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Ищем email в кнопке
            copy_button = soup.find('button', {'id': 'copy-button'})
            if copy_button and 'data-clipboard-text' in copy_button.attrs:
                self.email = copy_button['data-clipboard-text']
                Utils.log(f"Email получен из кнопки: {self.email}")
                return self
            
            # Ищем email в input
            email_input = soup.find('input', {'id': 'mailAddress'})
            if email_input and 'value' in email_input.attrs:
                self.email = email_input['value']
                Utils.log(f"Email получен из input: {self.email}")
                return self
        
        # Если не нашли, генерируем тестовый
        username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
        self.email = f"{username}@testmail.com"
        Utils.log(f"Используется тестовый email: {self.email}", "WARNING")
        
        return self
    
    def get_new_email(self):
        """Получение нового email (нажимает кнопку 'Получить другой почтовый ящик')"""
        if not self.session:
            Utils.log("Сессия не инициализирована", "ERROR")
            return None
        
        try:
            # Нажимаем кнопку для получения нового email
            response = self.session.get("https://10minutemail.net/new.html")
            
            if response.status_code == 200:
                # Получаем новый email со страницы
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Ищем email в кнопке
                copy_button = soup.find('button', {'id': 'copy-button'})
                if copy_button and 'data-clipboard-text' in copy_button.attrs:
                    self.email = copy_button['data-clipboard-text']
                    Utils.log(f"Новый email получен из кнопки: {self.email}")
                    return self.email
                
                # Ищем email в input
                email_input = soup.find('input', {'id': 'mailAddress'})
                if email_input and 'value' in email_input.attrs:
                    self.email = email_input['value']
                    Utils.log(f"Новый email получен из input: {self.email}")
                    return self.email
            
            Utils.log("Не удалось получить новый email", "WARNING")
            return None
            
        except Exception as e:
            Utils.log(f"Ошибка при получении нового email: {e}", "ERROR")
            return None
    
    def get_email(self):
        """Получение email адреса"""
        return self.email
    
    def wait_for_verification_code(self, timeout=90):
        """Ожидание кода подтверждения - ТОЛЬКО RoboNeo"""
        if not self.session:
            Utils.log("Сессия не инициализирована", "ERROR")
            return None
        
        Utils.log(f"Ожидание кода из email ({timeout} сек)...")
        
        start_time = time.time()
        attempts = 0
        
        while time.time() - start_time < timeout:
            attempts += 1
            Utils.log(f"Проверка почты #{attempts}...")
            
            try:
                # Получаем страницу с письмами
                response = self.session.get("https://10minutemail.net")
                
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Ищем новые письма (жирные строки)
                    mail_rows = soup.find_all('tr', style=lambda x: x and 'font-weight: bold' in x)
                    
                    if mail_rows:
                        Utils.log(f"Найдено писем: {len(mail_rows)}")
                        
                        # Ищем письмо от RoboNeo
                        for row in mail_rows:
                            subject_link = row.find('a')
                            if subject_link:
                                subject_text = subject_link.get_text(strip=True)
                                
                                # Проверяем только письма от RoboNeo
                                if 'roboneo' in subject_text.lower():
                                    Utils.log(f"Найдено письмо от RoboNeo: {subject_text}")
                                    
                                    # Получаем ссылку на письмо
                                    link = row.find('a', href=True)
                                    if link:
                                        # Исправляем URL если нужно
                                        href = link['href']
                                        if href.startswith('readmail.html'):
                                            href = '/' + href
                                        
                                        mail_url = f"https://10minutemail.net{href}"
                                        Utils.log(f"Открываю письмо: {mail_url}")
                                        
                                        # Получаем содержимое письма
                                        mail_response = self.session.get(mail_url)
                                        
                                        if mail_response.status_code == 200:
                                            mail_content = mail_response.text
                                            
                                            # Сохраняем для анализа
                                            debug_file = f'roboneo_email_{attempts}.html'
                                            with open(debug_file, 'w', encoding='utf-8') as f:
                                                f.write(mail_content)
                                            Utils.log(f"Письмо сохранено в {debug_file}")
                                            
                                            # Парсим письмо
                                            mail_soup = BeautifulSoup(mail_content, 'html.parser')
                                            
                                            # СПОСОБ 1: Ищем код в div с цифрами
                                            for div in mail_soup.find_all('div'):
                                                text = div.get_text(strip=True)
                                                if text.isdigit() and 4 <= len(text) <= 6:
                                                    Utils.log(f"Код найден в div: {text}")
                                                    return text
                                            
                                            # СПОСОБ 2: Ищем код в span с цифрами
                                            for span in mail_soup.find_all('span'):
                                                text = span.get_text(strip=True)
                                                if text.isdigit() and 4 <= len(text) <= 6:
                                                    Utils.log(f"Код найден в span: {text}")
                                                    return text
                                            
                                            # СПОСОБ 3: Ищем код в td с цифрами
                                            for td in mail_soup.find_all('td'):
                                                text = td.get_text(strip=True)
                                                if text.isdigit() and 4 <= len(text) <= 6:
                                                    Utils.log(f"Код найден в td: {text}")
                                                    return text
                                            
                                            # СПОСОБ 4: Ищем 4-6 цифр в тексте
                                            text = mail_soup.get_text()
                                            codes = re.findall(r'\b\d{4,6}\b', text)
                                            if codes:
                                                code = max(codes, key=len)
                                                Utils.log(f"Код найден в тексте: {code}")
                                                return code
                                            
                                            # СПОСОБ 5: Ищем в таблицах
                                            for table in mail_soup.find_all('table'):
                                                table_text = table.get_text()
                                                codes = re.findall(r'\b\d{4,6}\b', table_text)
                                                if codes:
                                                    code = max(codes, key=len)
                                                    Utils.log(f"Код найден в таблице: {code}")
                                                    return code
                                            
                                            Utils.log("Код не найден в письме", "WARNING")
                                else:
                                    Utils.log(f"Пропускаю письмо (не от RoboNeo): {subject_text}")
                
                # Ждем перед следующей проверкой
                wait_time = 5
                Utils.log(f"Ждем {wait_time} сек...")
                time.sleep(wait_time)
                
            except Exception as e:
                Utils.log(f"Ошибка при проверке почты: {e}", "WARNING")
                time.sleep(5)
        
        Utils.log("Таймаут ожидания кода", "WARNING")
        
        # Просим ввести код вручную
        Utils.log("\n[⚠] Код не найден автоматически")
        Utils.log("Открой файл roboneo_email_*.html в браузере")
        Utils.log("Найди код в письме и введи его вручную")
        
        return None
    
    def close(self):
        """Закрытие сервиса"""
        if self.session:
            self.session.close()
        Utils.log("Сервис почты закрыт")

# ==================== ОСНОВНОЙ КЛАСС ====================
class RoboneoPlaywrightCreator:
    def __init__(self):
        self.accounts = []
        self.invite_codes = {}  # Словарь для хранения invite-кодов
        self.email_service = TempEmailService()
        self.playwright = None
        self.browser = None
        self.current_context = None
        self.current_page = None


    def reopen_login_and_select_account(self, page):
        """После регистрации нажимает Log in и выбирает аккаунт"""

        try:
            Utils.log("Повторное открытие Log in...")

            page.locator(
                'button.Button_button_box__iXdKv'
            ).filter(has_text="Log in").first.click(force=True)

            Utils.log("Второй Log in нажат")
            Utils.random_delay(2, 3)

            page.wait_for_selector(
                '.meitu-account-login-history-method-item',
                timeout=15000
            )

            accounts = page.locator(
                '.meitu-account-login-history-method-item'
            )

            count = accounts.count()
            Utils.log(f"Найдено аккаунтов: {count}")

            if count > 0:
                accounts.first.click(force=True)
                Utils.log("Аккаунт выбран")
                Utils.random_delay(3, 5)
            else:
                Utils.log("Аккаунт не найден", "WARNING")

        except Exception as e:
            Utils.log(f"Ошибка выбора аккаунта: {e}", "ERROR")
    
    def start_services(self):
        """Запуск всех сервисов"""
        Utils.log("Запуск Playwright...")
        
        try:
            self.playwright = sync_playwright().start()
            
            # Запускаем браузер в не-скрытом режиме
            self.browser = self.playwright.chromium.launch(
                headless=False,
                args=[
                    '--start-maximized',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                ]
            )
            
            Utils.log("Playwright браузер запущен")
            
        except Exception as e:
            Utils.log(f"Ошибка при запуске Playwright: {e}", "ERROR")
            return False
        
        Utils.log("Запуск сервиса временной почты...")
        self.email_service.start()
        
        return True
    
    def create_new_context(self):
        """Создание нового контекста (очистка куки)"""
        if self.current_context:
            self.current_context.close()
            Utils.log("Старый контекст закрыт (куки очищены)")
        
        self.current_context = self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        self.current_page = self.current_context.new_page()
        Utils.log("Создан новый контекст (чистые куки)")
        return self.current_page
    
    def create_account(self, account_num, parent_account=None):
        """Создание одного аккаунта"""
        Utils.print_banner(f"СОЗДАНИЕ АККАУНТА #{account_num}")
        
        # Создаем новый контекст (очищаем куки)
        page = self.create_new_context()
        
        # Для каждого нового аккаунта получаем НОВЫЙ email
        if account_num > 1:
            Utils.log("Получение нового email для аккаунта...")
            # Получаем новый email (нажимаем кнопку на сайте)
            new_email = self.email_service.get_new_email()
            if new_email:
                email = new_email
            else:
                # Если не удалось получить новый, создаем новый сервис
                self.email_service.close()
                self.email_service = TempEmailService()
                self.email_service.start()
                email = self.email_service.get_email()
        else:
            # Для первого аккаунта просто получаем email
            email = self.email_service.get_email()
        if not email:
            username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
            email = f"{username}@testmail.com"
            Utils.log(f"Используется тестовый email: {email}", "WARNING")
        
        password = Utils.generate_password()
        
        # Получаем invite-код от родительского аккаунта
        invite_code = self.invite_codes.get(parent_account) if parent_account else ""
        
        Utils.log(f"Email: {email}")
        Utils.log(f"Пароль: {password}")
        if invite_code:
            Utils.log(f"Invite от аккаунта {parent_account}: {invite_code}")
        else:
            Utils.log("Invite-код: НЕТ (первый аккаунт или код не сохранен)")
        
        try:
            # 1. Переход на сайт
            Utils.log("Переход на сайт...")
            page.goto(Config.SITE_URL)
            Utils.random_delay(3, 5)
            
            # 2. Авторизация
            self.navigate_to_registration(page)
            
            # 3. Ввод invite-кода (если есть)
            if invite_code:
                self.enter_invite_code(page, invite_code)
            
            # 4. Заполнение формы
            self.fill_registration_form(page, email, password)
            
            # 5. Капча
            Utils.wait_for_manual_captcha(account_num)
            Utils.random_delay(2, 3)
            
            # 6. Верификация по email
            verification_success = self.handle_email_verification(page, account_num)

            # Повторный логин и выбор аккаунта
            self.reopen_login_and_select_account(page)
            
            if not verification_success:
                Utils.log("Верификация не удалась", "WARNING")
            
            # 7. Получение и сохранение invite-кода
            own_invite_code = self.get_own_invite_code(page, account_num)
            if own_invite_code:
                self.invite_codes[account_num] = own_invite_code
                Utils.log(f"Invite-код аккаунта #{account_num} сохранен: {own_invite_code}")
            else:
                Utils.log(f"Не удалось получить invite-код для аккаунта #{account_num}", "WARNING")
            
            # 8. Сохранение данных
            account_data = {
                'account_number': account_num,
                'email': email,
                'password': password,
                'own_invite_code': own_invite_code or "",
                'invited_by': parent_account or 0,
                'status': 'created',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            self.accounts.append(account_data)
            self.save_accounts()
            
            Utils.log(f"Аккаунт #{account_num} создан успешно!")
            
            # 9. Показываем сохраненные invite-коды
            if self.invite_codes:
                Utils.log("Сохраненные invite-коды:")
                for acc, code in self.invite_codes.items():
                    Utils.log(f"  Аккаунт #{acc}: {code}")
            
            return True
            
        except Exception as e:
            Utils.log(f"Ошибка при создании аккаунта #{account_num}: {e}", "ERROR")
            return False
        
        finally:
            Utils.random_delay(5, 10)  # Пауза между аккаунтами
    
    def navigate_to_registration(self, page):
        """Навигация к формы регистрации"""
        if page.locator(SELECTORS['login_button']).count() > 0:
            page.click(SELECTORS['login_button'])
            Utils.log("Log in нажата")
            Utils.random_delay()
        
        if page.locator(SELECTORS['continue_email']).count() > 0:
            page.click(SELECTORS['continue_email'])
            Utils.log("Continue with email нажата")
            Utils.random_delay()
        
        if page.locator(SELECTORS['register_link']).count() > 0:
            page.click(SELECTORS['register_link'])
            Utils.log("Register now нажата")
            Utils.random_delay()
    
    def enter_invite_code(self, page, invite_code):
        """Ввод invite-кода"""

        if not invite_code:
            return

        try:
            Utils.log("Открываю Redeem Invitation Code...")

            redeem = page.locator(
                '.Navbar_redeemInviteCode__8mUvx'
            ).first

            redeem.wait_for(timeout=10000)
            redeem.click(force=True)

            Utils.log("Redeem Invitation Code открыт")
            Utils.random_delay(2, 3)

            invite_input = page.locator(
                'input[placeholder="Enter invitation code"]'
            ).first

            invite_input.wait_for(timeout=10000)
            invite_input.click(force=True)
            invite_input.fill(invite_code)

            Utils.log(f"Invite-код введен: {invite_code}")
            Utils.random_delay(1, 2)

            page.keyboard.press("Enter")
            Utils.log("Invite-код подтвержден")

        except Exception as e:
            Utils.log(f"Ошибка invite-кода: {e}", "ERROR")

    def fill_registration_form(self, page, email, password):
        """Заполнение формы регистрации"""
        if page.locator(SELECTORS['email_field']).count() > 0:
            page.fill(SELECTORS['email_field'], email)
            Utils.log("Email введен")
            Utils.random_delay()
        
        if page.locator(SELECTORS['password_field']).count() > 0:
            page.fill(SELECTORS['password_field'], password)
            Utils.log("Пароль введен")
            Utils.random_delay()
        
        if page.locator(SELECTORS['register_button']).count() > 0:
            page.click(SELECTORS['register_button'])
            Utils.log("Кнопка Register нажата")
        else:
            page.click('button:has-text("Register")')
            Utils.log("Кнопка Register нажата (альтернативный селектор)")
        
        Utils.random_delay()
    
    def handle_email_verification(self, page, account_num):
        """Обработка верификации по email"""
        # Ждем появления поля для кода
        try:
            page.wait_for_selector(SELECTORS['code_field'], timeout=10000)
        except:
            Utils.log("Поле для кода не появилось, возможно верификация не требуется", "INFO")
            return True
        
        Utils.log("Требуется верификация по email")
        
        # Нажимаем кнопку Send если есть
        if page.locator(SELECTORS['send_button']).count() > 0:
            page.click(SELECTORS['send_button'])
            Utils.log("Кнопка Send нажата - код отправлен")
            Utils.random_delay(3, 5)
        
        # Ждем код
        code = self.email_service.wait_for_verification_code()
        
        if code:
            page.fill(SELECTORS['code_field'], code)
            Utils.log(f"Код введен: {code}")
            Utils.random_delay()
            
            # Пробуем разные кнопки для подтверждения
            if page.locator(SELECTORS['next_button']).count() > 0:
                page.click(SELECTORS['next_button'])
                Utils.log("Код подтвержден (Next button)")
            elif page.locator('button:has-text("Verify")').count() > 0:
                page.click('button:has-text("Verify")')
                Utils.log("Код подтвержден (Verify button)")
            elif page.locator('button:has-text("Submit")').count() > 0:
                page.click('button:has-text("Submit")')
                Utils.log("Код подтвержден (Submit button)")
            else:
                # Пробуем нажать Enter
                page.keyboard.press('Enter')
                Utils.log("Нажата Enter для подтверждения")
            
            Utils.random_delay(3, 5)
            return True
        else:
            Utils.log("Код не найден автоматически", "WARNING")
            Utils.log("Открой файл roboneo_email_*.html в браузере и найди код вручную")
            code = input("Введи код вручную: ").strip()
            
            if code:
                page.fill(SELECTORS['code_field'], code)
                Utils.log(f"Код введен вручную: {code}")
                Utils.random_delay()
                
                # Пробуем разные кнопки для подтверждения
                if page.locator(SELECTORS['next_button']).count() > 0:
                    page.click(SELECTORS['next_button'])
                    Utils.log("Код подтвержден (Next button)")
                elif page.locator('button:has-text("Verify")').count() > 0:
                    page.click('button:has-text("Verify")')
                    Utils.log("Код подтвержден (Verify button)")
                elif page.locator('button:has-text("Submit")').count() > 0:
                    page.click('button:has-text("Submit")')
                    Utils.log("Код подтвержден (Submit button)")
                else:
                    # Пробуем нажать Enter
                    page.keyboard.press('Enter')
                    Utils.log("Нажата Enter для подтверждения")
                
                Utils.random_delay(3, 5)
                return True
        
        return False
    
    def get_own_invite_code(self, page, account_num):
        """Получение собственного invite-кода - УПРОЩЕННАЯ ВЕРСИЯ"""
        Utils.log(f"🔍 ПОИСК INVITE-КОДА ДЛЯ АККАУНТА #{account_num}")
        
        # Сохраняем текущий URL
        current_url = page.url
        
        # Пробуем открыть Invite Friends разными способами
        Utils.log("Пытаюсь открыть Invite Friends...")
        
        # СПОСОБ 1: Клик по тексту Invite Friends
        try:
            page.locator('text=Invite Friends').first.click()
            Utils.log("✅ Invite Friends открыт (текст)")
        except:
            # СПОСОБ 2: Клик по div с классом
            try:
                page.locator('div.SharePoints_container__MstAK').first.click()
                Utils.log("✅ Invite Friends открыт (div класс)")
            except:
                # СПОСОБ 3: Ищем любую кнопку/ссылку с Invite
                try:
                    page.locator('button:has-text("Invite")').first.click()
                    Utils.log("✅ Invite Friends открыт (кнопка)")
                except:
                    Utils.log("❌ Не удалось открыть Invite Friends", "WARNING")
                    return None
        
        Utils.random_delay(5, 7)  # Ждем загрузки
        
        # Делаем скриншот
        screenshot_file = f"account_{account_num}_invite.png"
        page.screenshot(path=screenshot_file)
        Utils.log(f"📸 Скриншот сохранен: {screenshot_file}")
        
        # Получаем содержимое страницы
        page_content = page.content()
        
        # Сохраняем HTML для анализа
        html_file = f'account_{account_num}_invite.html'
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(page_content)
        Utils.log(f"💾 HTML сохранен: {html_file}")
        
        # ========== ОСНОВНОЙ ПАРСИНГ ==========
        from bs4 import BeautifulSoup
        import re
        
        soup = BeautifulSoup(page_content, 'html.parser')
        
        # СПОСОБ 1: Ищем элементы с классом OverlayContent_code__xcc2o
        Utils.log("🔎 Ищу элементы с классом OverlayContent_code__xcc2o...")
        code_elements = soup.find_all(class_='OverlayContent_code__xcc2o')
        
        if code_elements:
            Utils.log(f"✅ Найдено {len(code_elements)} элементов с классом OverlayContent_code__xcc2o")
            
            for i, element in enumerate(code_elements):
                code_text = element.get_text(strip=True)
                Utils.log(f"  Элемент {i+1}: тег={element.name}, текст='{code_text}'")
                
                if len(code_text) == 8 and code_text.isalnum() and not code_text.isdigit() and not code_text.isalpha():
                    Utils.log(f"🎉 НАЙДЕН INVITE-КОД: {code_text}")
                    return code_text
        
        # СПОСОБ 2: Ищем все span элементы с 8-символьными кодами
        Utils.log("🔎 Ищу все span элементы с кодами...")
        all_spans = soup.find_all('span')
        
        for span in all_spans:
            text = span.get_text(strip=True)
            if len(text) == 8 and text.isalnum() and not text.isdigit() and not text.isalpha():
                # Проверяем контекст
                parent_html = str(span.parent) if span.parent else ''
                if 'invite' in parent_html.lower() or 'code' in parent_html.lower() or 'carrot' in parent_html.lower():
                    Utils.log(f"🎉 НАЙДЕН INVITE-КОД В SPAN: {text}")
                    return text
        
        # СПОСОБ 3: Ищем все 8-символьные коды в тексте
        Utils.log("🔎 Ищу все 8-символьные коды в тексте...")
        all_codes = re.findall(r'[A-Z0-9]{8}', page_content)
        
        if all_codes:
            Utils.log(f"Найдено {len(all_codes)} 8-символьных кодов")
            
            for code in all_codes:
                if code.isalnum() and not code.isdigit() and not code.isalpha():
                    # Ищем контекст кода
                    code_index = page_content.find(code)
                    if code_index != -1:
                        context_start = max(0, code_index - 200)
                        context_end = min(len(page_content), code_index + 200)
                        context = page_content[context_start:context_end].lower()
                        
                        # Проверяем контекст
                        if any(keyword in context for keyword in ['overlaycontent', 'code', 'invite', 'carrot', 'friend']):
                            Utils.log(f"🎉 НАЙДЕН INVITE-КОД В КОНТЕКСТЕ: {code}")
                            Utils.log(f"   Контекст: ...{context}...")
                            return code
        
        # СПОСОБ 4: Ищем код после "Your carrots are here!"
        Utils.log("🔎 Ищу код после 'Your carrots are here!'...")
        carrot_pattern = r'Your carrots are here![\s\S]*?([A-Z0-9]{8})'
        matches = re.findall(carrot_pattern, page_content, re.IGNORECASE)
        
        if matches:
            invite_code = matches[0]
            Utils.log(f"🎉 НАЙДЕН INVITE-КОД ПОСЛЕ 'Your carrots are here!': {invite_code}")
            return invite_code
        
        # СПОСОБ 5: Ищем кнопку Copy рядом с кодом
        Utils.log("🔎 Ищу кнопку Copy рядом с кодом...")
        copy_buttons = soup.find_all(string=re.compile('Copy', re.IGNORECASE))
        
        for button in copy_buttons:
            parent_text = button.parent.get_text() if button.parent else ''
            codes = re.findall(r'([A-Z0-9]{8})\s*Copy', parent_text, re.IGNORECASE)
            if codes:
                invite_code = codes[0]
                Utils.log(f"🎉 НАЙДЕН INVITE-КОД ПЕРЕД КНОПКОЙ COPY: {invite_code}")
                return invite_code
        
        # СПОСОБ 6: Ручной анализ сохраненного HTML
        Utils.log(f"🔍 РУЧНОЙ АНАЛИЗ ФАЙЛА: {html_file}")
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
            
            # Ищем все 8-символьные коды
            all_file_codes = re.findall(r'[A-Z0-9]{8}', html_content)
            Utils.log(f"В файле найдено {len(all_file_codes)} 8-символьных кодов")
            
            for code in all_file_codes:
                if code.isalnum() and not code.isdigit() and not code.isalpha():
                    # Ищем контекст
                    code_index = html_content.find(code)
                    if code_index != -1:
                        context_start = max(0, code_index - 300)
                        context_end = min(len(html_content), code_index + 300)
                        context = html_content[context_start:context_end]
                        
                        # Сохраняем контекст для анализа
                        context_file = f'account_{account_num}_invite_context.txt'
                        with open(context_file, 'w', encoding='utf-8') as cf:
                            cf.write(f"Код: {code}\n")
                            cf.write(f"Контекст:\n{context}\n")
                        
                        Utils.log(f"💾 Контекст кода сохранен в {context_file}")
                        
                        if 'overlaycontent' in context.lower() or 'code' in context.lower():
                            Utils.log(f"🎉 НАЙДЕН INVITE-КОД В ФАЙЛЕ: {code}")
                            return code
        
        Utils.log("❌ НЕ УДАЛОСЬ НАЙТИ INVITE-КОД", "WARNING")
        Utils.log(f"📁 Проверьте файлы: {html_file} и {screenshot_file}")
        Utils.log("🔍 Откройте HTML файл в браузере и найдите invite-коды вручную")
        
        # Возвращаемся на предыдущую страницу
        if page.url != current_url:
            page.go_back()
            Utils.random_delay(2, 3)
        
        return None
    
    def create_referral_structure(self):
        """Создание всей реферальной структуры"""
        Utils.print_banner("НАЧАЛО СОЗДАНИЯ РЕФЕРАЛЬНОЙ СТРУКТУРЫ")
        
        # Запускаем сервисы
        if not self.start_services():
            Utils.log("Не удалось запустить сервисы", "ERROR")
            return
        
        try:
            # Уровень 1: Аккаунт 1 (без invite-кода)
            Utils.log("\n=== УРОВЕНЬ 1: АККАУНТ 1 (без invite) ===")
            self.create_account(1)
            
            # Проверяем что invite-код аккаунта 1 сохранен
            if 1 not in self.invite_codes:
                Utils.log("ВНИМАНИЕ: Invite-код аккаунта 1 не сохранен!", "WARNING")
                Utils.log("Аккаунты 2,3,4 будут созданы без invite-кода", "WARNING")
            
            # Уровень 2: Аккаунты 2,3,4 (приглашает 1)
            Utils.log("\n=== УРОВЕНЬ 2: АККАУНТЫ 2,3,4 (приглашает 1) ===")
            
            # Проверяем что invite-код аккаунта 1 сохранен
            if 1 not in self.invite_codes:
                Utils.log("ВНИМАНИЕ: Invite-код аккаунта 1 не сохранен!", "WARNING")
                Utils.log("Попробуем получить invite-код для аккаунта 1 вручную...")
                
                # Создаем временную страницу для получения invite-кода
                temp_page = self.create_new_context()
                try:
                    # Нужно залогиниться в аккаунт 1 и получить invite-код
                    Utils.log("Открой браузер и залогинься в аккаунт 1 вручную")
                    Utils.log("Затем найди invite-код и введи его здесь")
                    manual_code = input("Введи invite-код аккаунта 1 вручную: ").strip()
                    
                    if manual_code and len(manual_code) == 8:
                        self.invite_codes[1] = manual_code
                        Utils.log(f"Invite-код аккаунта 1 сохранен вручную: {manual_code}")
                    else:
                        Utils.log("Invite-код не введен или неверный формат", "WARNING")
                except Exception as e:
                    Utils.log(f"Ошибка при получении invite-кода вручную: {e}", "ERROR")
                finally:
                    if temp_page:
                        temp_page.close()
            
            for acc_num in [2, 3, 4]:
                self.create_account(acc_num, parent_account=1)
                Utils.random_delay(8, 12)
            
            # Проверяем что invite-код аккаунта 2 сохранен
            if 2 not in self.invite_codes:
                Utils.log("ВНИМАНИЕ: Invite-код аккаунта 2 не сохранен!", "WARNING")
                Utils.log("Аккаунты 5,6,7 будут созданы без invite-кода", "WARNING")
            
            # Уровень 3: Аккаунты 5,6,7 (приглашает 2)
            Utils.log("\n=== УРОВЕНЬ 3: АККАУНТЫ 5,6,7 (приглашает 2) ===")
            for acc_num in [5, 6, 7]:
                self.create_account(acc_num, parent_account=2)
                Utils.random_delay(8, 12)
            
            # Проверяем что invite-код аккаунта 3 сохранен
            if 3 not in self.invite_codes:
                Utils.log("ВНИМАНИЕ: Invite-код аккаунта 3 не сохранен!", "WARNING")
                Utils.log("Аккаунты 8,9,10 будут созданы без invite-кода", "WARNING")
            
            # Уровень 4: Аккаунты 8,9,10 (приглашает 3)
            Utils.log("\n=== УРОВЕНЬ 4: АККАУНТЫ 8,9,10 (приглашает 3) ===")
            for acc_num in [8, 9, 10]:
                self.create_account(acc_num, parent_account=3)
                Utils.random_delay(8, 12)
            
            # Итоги
            self.print_summary()
            
        finally:
            # Закрываем сервисы
            self.email_service.close()
            
            if self.current_context:
                self.current_context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
            
            Utils.log("Все сервисы закрыты")
    
    def save_accounts(self):
        """Сохранение аккаунтов"""
        with open(Config.ACCOUNTS_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'account_number', 'email', 'password', 'own_invite_code', 
                'invited_by', 'status', 'timestamp'
            ])
            writer.writeheader()
            writer.writerows(self.accounts)
        
        Utils.log(f"Данные сохранены в {Config.ACCOUNTS_CSV}")
        
        # Дополнительно сохраняем в отдельный текстовый файл с бонусами
        self.save_accounts_with_bonuses()
    
    def save_accounts_with_bonuses(self):
        """Сохранение аккаунтов в отдельный файл с бонусами"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder_name = f"roboneo_accounts_{timestamp}"
        
        # Создаем папку для аккаунтов
        os.makedirs(folder_name, exist_ok=True)
        
        # Файл со всеми аккаунтами
        summary_file = os.path.join(folder_name, "all_accounts.txt")
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("="*60 + "\n")
            f.write(f"ROBONEO АККАУНТЫ - {timestamp}\n")
            f.write("="*60 + "\n\n")
            
            f.write("РЕФЕРАЛЬНАЯ СТРУКТУРА:\n")
            f.write("1 → 2,3,4\n")
            f.write("2 → 5,6,7\n")
            f.write("3 → 8,9,10\n\n")
            
            f.write("СОХРАНЕННЫЕ INVITE-КОДЫ:\n")
            for acc_num, code in self.invite_codes.items():
                f.write(f"Аккаунт #{acc_num}: {code}\n")
            f.write("\n")
            
            f.write("ВСЕ АККАУНТЫ:\n")
            f.write("="*40 + "\n")
            
            for acc in self.accounts:
                f.write(f"\nАККАУНТ #{acc['account_number']}:\n")
                f.write(f"Email: {acc['email']}\n")
                f.write(f"Пароль: {acc['password']}\n")
                f.write(f"Invite-код: {acc['own_invite_code'] or 'НЕТ'}\n")
                f.write(f"Приглашен от: {acc['invited_by'] or 'НЕТ'}\n")
                f.write(f"Статус: {acc['status']}\n")
                f.write(f"Время создания: {acc['timestamp']}\n")
                f.write(f"Бонусы: [ЗАПОЛНИТЬ ВРУЧНУЮ]\n")
                f.write("-"*40 + "\n")
        
        # Отдельные файлы для каждого аккаунта
        for acc in self.accounts:
            acc_file = os.path.join(folder_name, f"account_{acc['account_number']}.txt")
            
            with open(acc_file, 'w', encoding='utf-8') as f:
                f.write(f"АККАУНТ #{acc['account_number']}\n")
                f.write("="*40 + "\n\n")
                f.write(f"Email: {acc['email']}\n")
                f.write(f"Пароль: {acc['password']}\n\n")
                f.write(f"Invite-код: {acc['own_invite_code'] or 'НЕТ'}\n")
                f.write(f"Приглашен от: {acc['invited_by'] or 'НЕТ'}\n\n")
                f.write(f"Дата создания: {acc['timestamp']}\n\n")
                f.write("БОНУСЫ:\n")
                f.write("1. Приветственный бонус: [ ]\n")
                f.write("2. Реферальные бонусы: [ ]\n")
                f.write("3. Дополнительные бонусы: [ ]\n\n")
                f.write("ПРИМЕЧАНИЯ:\n")
                f.write("________________________________________\n")
                f.write("________________________________________\n")
        
        Utils.log(f"Аккаунты сохранены в папку: {folder_name}")
        Utils.log(f"Все аккаунты: {summary_file}")
        Utils.log(f"Отдельные файлы: {folder_name}/account_*.txt")
    
    def print_summary(self):
        """Печать итогов"""
        Utils.print_banner("ИТОГОВАЯ СТАТИСТИКА")
        
        successful = sum(1 for acc in self.accounts if acc['status'] == 'created')
        total = len(self.accounts)
        
        Utils.log(f"Всего аккаунтов: {total}")
        Utils.log(f"Успешно создано: {successful}")
        Utils.log(f"Процент успеха: {(successful/total*100):.1f}%")
        
        # Показываем реферальную структуру
        Utils.log("\nРЕФЕРАЛЬНАЯ СТРУКТУРА:")
        for acc in self.accounts:
            parent = acc['invited_by']
            invite_code = acc['own_invite_code'] or "НЕТ"
            if parent:
                Utils.log(f"Аккаунт #{acc['account_number']} → приглашен от #{parent}, invite-код: {invite_code}")
            else:
                Utils.log(f"Аккаунт #{acc['account_number']} → первый аккаунт, invite-код: {invite_code}")
        
        # Сохраняем сводку
        with open('roboneo_playwright_summary.txt', 'w', encoding='utf-8') as f:
            f.write("="*60 + "\n")
            f.write("СВОДКА ПО СОЗДАННЫМ АККАУНТАМ ROBONEO\n")
            f.write("="*60 + "\n\n")
            
            f.write("РЕФЕРАЛЬНАЯ СТРУКТУРА:\n")
            f.write("1 → 2,3,4\n")
            f.write("2 → 5,6,7\n")
            f.write("3 → 8,9,10\n\n")
            
            for acc in self.accounts:
                f.write(f"Аккаунт #{acc['account_number']}:\n")
                f.write(f"  Email: {acc['email']}\n")
                f.write(f"  Пароль: {acc['password']}\n")
                f.write(f"  Invite-код: {acc['own_invite_code'] or 'НЕТ'}\n")
                f.write(f"  Приглашен от: {acc['invited_by'] or 'НЕТ'}\n")
                f.write(f"  Время: {acc['timestamp']}\n\n")
        
        Utils.log("Сводка сохранена в roboneo_playwright_summary.txt")

# ==================== ЗАПУСК ====================
def main():
    print("="*70)
    print("ROBONEO PLAYWRIGHT DIRECT - Playwright напрямую (без системного Chrome)")
    print("="*70)
    
    print("\n[ℹ] Этот скрипт создаст 10 аккаунтов с структурой:")
    print("1 → 2,3,4")
    print("2 → 5,6,7")
    print("3 → 8,9,10")
    
    print("\n[✨] ПРЕИМУЩЕСТВА:")
    print("1. Не требует подключения к системному Chrome")
    print("2. Запускает свой экземпляр браузера")
    print("3. Запоминает invite-коды каждого аккаунта")
    print("4. Очищает куки после каждого аккаунта")
    print("5. Передает invite-коды по реферальной структуре")
    
    print("\n[⚠] ТРЕБОВАНИЯ:")
    print("1. Установи зависимости: pip install requests beautifulsoup4 playwright")
    print("2. Установи браузеры: playwright install chromium")
    print("3. Будь готов решать капчу для каждого аккаунта")
    
    response = input("\nПродолжить? (y/n): ")
    if response.lower() != 'y':
        print("Отменено.")
        return
    
    creator = RoboneoPlaywrightCreator()
    
    try:
        creator.create_referral_structure()
        
    except KeyboardInterrupt:
        Utils.log("Скрипт прерван пользователем", "WARNING")
        creator.save_accounts()
    except Exception as e:
        Utils.log(f"Критическая ошибка: {e}", "ERROR")
    finally:
        print("\n" + "="*70)
        print("СКРИПТ ЗАВЕРШЕН")
        print("="*70)

if __name__ == "__main__":
    main()