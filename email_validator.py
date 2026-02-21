#!/usr/bin/env python3
"""
Email Domain Validator
Проверяет список email-адресов:
- наличие MX записей домена
- SMTP handshake для проверки существования пользователя
Выводит статус для каждого адреса.
"""

import  dns.resolver
import smtplib
import sys
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Конфигурация
SMTP_TIMEOUT = 10  # таймаут подключения к SMTP
MAX_WORKERS = 10   # количество потоков для параллельной проверки

def get_mx_record(domain):
    """Получает MX записи для домена. Возвращает список серверов или None."""
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        # Сортируем по приоритету (меньше = выше приоритет)
        mx_records = sorted([(r.exchange.to_text(), r.preference) for r in answers], key=lambda x: x[1])
        return [mx[0] for mx in mx_records]
    except dns.resolver.NoAnswer:
        logger.debug(f"No MX records for {domain}")
        return None
    except dns.resolver.NXDOMAIN:
        logger.debug(f"Domain {domain} does not exist")
        return None
    except Exception as e:
        logger.debug(f"DNS error for {domain}: {e}")
        return None

def smtp_check(email, mx_servers):
    """
    Проверяет существование пользователя через SMTP RCPT TO.
    Возвращает True, если пользователь существует, иначе False.
    """
    for mx in mx_servers:
        try:
            # Убираем точку в конце, если есть
            mx = mx.rstrip('.')
            # Подключаемся к 25 порту
            server = smtplib.SMTP(timeout=SMTP_TIMEOUT)
            server.set_debuglevel(0)  # отключаем подробный вывод
            server.connect(mx, 25)
            server.helo(server.local_hostname)
            server.mail('')  # пустой отправитель
            code, message = server.rcpt(email)
            server.quit()
            # Код 250 означает, что пользователь принят
            if code == 250:
                return True
            else:
                # Если отказано, пробуем следующий MX
                continue
        except Exception as e:
            logger.debug(f"SMTP error with {mx} for {email}: {e}")
            continue
    return False

def validate_email(email):
    """Основная функция проверки одного email."""
    try:
        local_part, domain = email.split('@')
    except ValueError:
        return (email, "некорректный формат")

    mx_list = get_mx_record(domain)
    if mx_list is None:
        return (email, "домен отсутствует")
    if not mx_list:
        return (email, "MX-записи отсутствуют или некорректны")

    # Проверяем существование пользователя
    if smtp_check(email, mx_list):
        return (email, "домен валиден")
    else:
        # Если SMTP проверка не удалась, но MX есть, возможно почтовый ящик не существует
        return (email, "почтовый ящик не существует (SMTP отказ)")

def main():
    if len(sys.argv) < 2:
        print("Использование: python email_validator.py <файл со списком email>")
        sys.exit(1)

    input_file = sys.argv[1]
    try:
        with open(input_file, 'r') as f:
            emails = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"Ошибка чтения файла: {e}")
        sys.exit(1)

    print(f"Начинаем проверку {len(emails)} email адресов...")
    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_email = {executor.submit(validate_email, email): email for email in emails}
        for future in as_completed(future_to_email):
            try:
                result = future.result()
                results.append(result)
                print(f"{result[0]}: {result[1]}")
            except Exception as e:
                email = future_to_email[future]
                print(f"{email}: ошибка проверки ({e})")

    # Сохраняем результаты в файл
    output_file = "results.txt"
    with open(output_file, 'w') as f:
        for email, status in results:
            f.write(f"{email}: {status}\n")
    print(f"\nРезультаты сохранены в {output_file}")

if __name__ == "__main__":
    main()