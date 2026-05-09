import os
import json
import logging
import requests
from dotenv import load_dotenv

# Настройка логирования для отслеживания процесса выполнения
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


class IpifyClient:
    """Класс для работы с сервисом ipify.org"""

    def __init__(self):
        self.base_url = "https://api.ipify.org"

    def get_ip(self) -> str:
        """Получает текущий публичный IP-адрес пользователя."""
        response = requests.get(f"{self.base_url}/?format=json", timeout=10)
        response.raise_for_status()
        return response.json().get("ip")


class IpinfoClient:
    """Класс для работы с сервисом ipinfo.io"""

    def __init__(self):
        self.base_url = "https://ipinfo.io"

    def get_geo_info(self, ip_address: str) -> dict:
        """Получает геоданные по переданному IP-адресу."""
        response = requests.get(f"{self.base_url}/{ip_address}/geo", timeout=10)
        response.raise_for_status()
        return response.json()


class YandexDiskClient:
    """Класс для работы с REST API Яндекс Диска"""

    def __init__(self, token: str):
        self.base_url = "https://cloud-api.yandex.net/v1/disk/resources"
        self.headers = {
            "Authorization": f"OAuth {token}"
        }

    def create_folder(self, folder_path: str) -> None:
        """Создает папку на Яндекс Диске, если она не существует."""
        params = {"path": folder_path}
        response = requests.put(self.base_url, headers=self.headers, params=params, timeout=10)

        if response.status_code == 201:
            logging.info(f"Папка '{folder_path}' успешно создана на Яндекс.Диске.")
        elif response.status_code == 409:
            logging.info(f"Папка '{folder_path}' уже существует.")
        else:
            response.raise_for_status()

    def _get_upload_link(self, file_path: str) -> str:
        """Получает URL для загрузки файла на Диск."""
        upload_url = f"{self.base_url}/upload"
        params = {
            "path": file_path,
            "overwrite": "true"
        }
        response = requests.get(upload_url, headers=self.headers, params=params, timeout=10)
        response.raise_for_status()
        return response.json().get("href")

    def upload_json_from_memory(self, disk_file_path: str, data: dict) -> None:
        """
        Загружает JSON-данные на Яндекс Диск напрямую из памяти,
        минуя создание локальных файлов на компьютере.
        """
        upload_link = self._get_upload_link(disk_file_path)

        # Преобразуем словарь в JSON-строку и кодируем в байты
        json_bytes = json.dumps(data, ensure_ascii=False, indent=4).encode('utf-8')

        response = requests.put(upload_link, data=json_bytes, timeout=10)
        response.raise_for_status()
        logging.info(f"Файл успешно загружен по пути: {disk_file_path}")


def main():
    # Загружаем переменные окружения из файла .env
    load_dotenv()
    yandex_token = os.getenv("YANDEX_DISK_TOKEN")

    if not yandex_token:
        logging.error("Токен Яндекс.Диска не найден! Добавьте YANDEX_DISK_TOKEN в файл .env")
        return

    folder_name = "IpDetectorData"

    try:
        # 1. Получение IP
        logging.info("Получение IP-адреса...")
        ip_client = IpifyClient()
        current_ip = ip_client.get_ip()
        logging.info(f"IP-адрес определен: {current_ip}")

        # 2. Получение геоданных
        logging.info("Сбор геоданных...")
        geo_client = IpinfoClient()
        geo_data = geo_client.get_geo_info(current_ip)
        logging.info("Геоданные успешно получены.")

        # 3 & 4. Создание папки и загрузка файла на Яндекс Диск
        logging.info("Подключение к Яндекс.Диску...")
        disk_client = YandexDiskClient(token=yandex_token)

        disk_client.create_folder(folder_name)

        file_name = f"{folder_name}/geo_info_{current_ip}.json"
        disk_client.upload_json_from_memory(disk_file_path=file_name, data=geo_data)

        logging.info("Программа успешно завершила работу. Ошибок нет.")

    except requests.exceptions.RequestException as e:
        logging.error(f"Сетевая ошибка при обращении к API: {e}")
    except Exception as e:
        logging.error(f"Произошла непредвиденная ошибка: {e}")


if __name__ == "__main__":
    main()