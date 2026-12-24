from __future__ import annotations

import base64
import hashlib
import hmac
import html
import json
import logging
import os
import queue
import random
import re
import secrets
import shutil
import threading
import time
import uuid
import zipfile
from collections import deque
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

import requests

try:
    from bs4 import BeautifulSoup
except Exception:
    BeautifulSoup = None

try:
    from FunPayAPI import types as fp_types
except Exception:
    fp_types = None

try:
    from tg_bot import CBT as _CBT
except Exception:
    _CBT = None

try:
    from telebot import types as tg_types
except Exception:
    tg_types = None

NAME = 'Auto AI Seller'
VERSION = '1.0.1'
DESCRIPTION = 'Автоматическая продажа нейросетей.'
CREDITS = '@tinechelovec'
UUID = 'b7d94a2e-6f13-4c8b-9e41-2a5f8c3d7e10'

_CBT_PLUGIN_SETTINGS = getattr(_CBT, 'PLUGIN_SETTINGS', None) if _CBT else None
CBT_SETTINGS = f'{_CBT_PLUGIN_SETTINGS}:{UUID}:0' if _CBT_PLUGIN_SETTINGS is not None else ''
SETTINGS_PAGE = False

BLUM_BOT_URL = 'https://t.me/BlumStoreBot'
BLUM_SUPPORT_URL = 'https://t.me/SupBlum'
BLUM_DOCS_URL = 'https://blumstore.top/api/docs'
BLUM_DEFAULT_BASE_URL = 'https://blumstore.top/api/v1'
BANCA_BASE_URL = 'https://api.bancastore.xyz/v1'
BANCA_DOCS_URL = 'https://dok.bancastore.xyz/'
R1X_DEFAULT_BASE_URL = 'https://r1x3zyy.ru'
R1X_SUPPORT_URL = 'https://t.me/r1x3zyyshop_support'
GORD_BASE_URL = 'https://gordstore.vip/api/v1'
GORD_DOCS_URL = 'https://gordstore.vip/api/docs'
SNOW_BASE_URL = 'https://api.snowstore.xyz/api/v1'
UTCV_BASE_URL = 'https://utcv4.shop/api/v1'
UTCV_DOCS_URL = 'https://utcv4.shop/api-docs/index.html'
CREATOR_URL = 'https://t.me/tinechelovec'
CHANNEL_URL = 'https://t.me/by_thc'
GROUP_URL = 'https://t.me/dev_thc_chat'
INSTRUCTION_URL = 'https://teletype.in/@tinechelovec/Auto-AI-Seller'
REPOSITORY_URL = 'https://github.com/tinechelovec/Auto-AI-Seller'

CB_PLUGINS_LIST_OPEN = f"{getattr(_CBT, 'PLUGINS_LIST', '44')}:0" if _CBT else '44:0'

logger = logging.getLogger('FPC.Auto-AI')
LP = '[Auto-AI]'

BASE_DIR = os.getcwd()
STORAGE_DIR = os.path.join('storage', 'plugins', 'blum_store')
DATABASES_DIR = os.path.join(STORAGE_DIR, 'databases')
LOG_DIR = os.path.join(STORAGE_DIR, 'logs')
BACKUPS_DIR = os.path.join(STORAGE_DIR, 'backups')

CONFIG_FILE = os.path.join(STORAGE_DIR, 'settings.json')
BINDINGS_FILE = os.path.join(STORAGE_DIR, 'bindings.json')
PENDING_FILE = os.path.join(STORAGE_DIR, 'pending_orders.json')
PROCESSED_FILE = os.path.join(STORAGE_DIR, 'processed_orders.json')
ORDER_LOG_FILE = os.path.join(STORAGE_DIR, 'order_log.json')
STATS_FILE = os.path.join(STORAGE_DIR, 'stats.json')
AUTO_DISABLED_FILE = os.path.join(STORAGE_DIR, 'auto_disabled_lots.json')
DATABASES_META_FILE = os.path.join(STORAGE_DIR, 'databases.json')
COOLDOWN_FILE = os.path.join(STORAGE_DIR, 'funpay_cooldown.json')
LOG_FILE = os.path.join(LOG_DIR, 'plugin.log')

DEFAULT_BUYER_MESSAGES: Dict[str, str] = {
    'payment_received': (
        '➖➖➖➖➖➖➖➖\n'
        '✅ Оплата получена! Выдаю товар, обычно это занимает меньше минуты…\n'
        '➖➖➖➖➖➖➖➖'
    ),
    'ask_customer_data': (
        '➖➖➖➖➖➖➖➖\n'
        '📝 Для выполнения заказа #{order_id} ({product_title}) требуются ваши данные.\n'
        '{hint}\n'
        'Отправьте их следующим сообщением в этот чат.\n'
        '➖➖➖➖➖➖➖➖'
    ),
    'goods_header': '✅ Ваш товар по заказу #{order_id} ({product_title}):',
    'goods_footer': (
        '🙏 Проверьте товар и подтвердите заказ:\n'
        '{order_url}\n'
        '⭐ Будем рады отзыву!\n'
        '➖➖➖➖➖➖➖➖'
    ),
    'refund': (
        '➖➖➖➖➖➖➖➖\n'
        '😔 К сожалению, выдать товар по заказу #{order_id} не получилось.\n'
        '💸 Деньги возвращены. Приносим извинения!\n'
        '➖➖➖➖➖➖➖➖'
    ),
    'delay': (
        '➖➖➖➖➖➖➖➖\n'
        '⏳ Возникла задержка с выдачей заказа #{order_id}.\n'
        'Продавец уже уведомлён и решит вопрос в ближайшее время.\n'
        '➖➖➖➖➖➖➖➖'
    ),
}

BUYER_MESSAGE_LABELS: Dict[str, str] = {
    'payment_received': 'Оплата получена',
    'ask_customer_data': 'Запрос данных (customer_data)',
    'goods_header': 'Заголовок выдачи',
    'goods_footer': 'После выдачи',
    'refund': 'Возврат денег',
    'delay': 'Задержка / ручная проверка',
}

DEFAULT_CONFIG: Dict[str, Any] = {
    'api_key': '',
    'base_url': BLUM_DEFAULT_BASE_URL,
    'blum_proxy': '',
    'banca_api_key': '',
    'banca_proxy': '',
    'r1x_api_key': '',
    'r1x_api_secret': '',
    'r1x_base_url': R1X_DEFAULT_BASE_URL,
    'r1x_proxy': '',
    'gord_api_key': '',
    'gord_proxy': '',
    'snow_api_key': '',
    'snow_base_url': SNOW_BASE_URL,
    'snow_proxy': '',
    'utcv_api_key': '',
    'utcv_base_url': UTCV_BASE_URL,
    'utcv_proxy': '',
    'webhook_url': '',
    'plugin_enabled': True,
    'buyer_stock_command_enabled': True,
    'send_api_instruction': True,
    'auto_refund_enabled': False,
    'low_balance_threshold_rub': 200.0,
    'balance_check_interval_min': 10,
    'notifications_enabled': True,
    'notify_new_order': True,
    'notify_success': True,
    'notify_failure': True,
    'notify_errors': True,
    'notify_low_balance': True,
    'notify_out_of_stock': True,
    'buyer_messages': dict(DEFAULT_BUYER_MESSAGES),
    'hidden_categories': [],
    'auto_lots_by_stock': True,
    'auto_lots_by_balance': True,
    'auto_reenable_api_lots': True,
    'unlimited_stock_amount': 100,
    'fp_auto_sync_sec': 60,
    'max_order_qty': 50,
    'loss_protection': True,
    'loss_min_margin_percent': 0.0,
    'match_by_title': False,
    'lot_cache': [],
    'ignored_lot_ids': [],
}

DEFAULT_STATS: Dict[str, Any] = {
    'total_orders': 0,
    'total_failed': 0,
    'total_qty': 0,
    'total_revenue_rub': 0.0,
    'total_cost_rub': 0.0,
    'items': {},
    'last_order_at': '',
}

_STORAGE_TYPES: Dict[str, type] = {
    'settings.json': dict,
    'bindings.json': dict,
    'pending_orders.json': dict,
    'processed_orders.json': dict,
    'order_log.json': list,
    'stats.json': dict,
    'auto_disabled_lots.json': dict,
    'databases.json': dict,
}


cardinal = None
bot = None
admin_chat_id: Optional[int] = None
blum_client: Optional['BlumClient'] = None
r1x_client: Optional['R1xClient'] = None

_config: Dict[str, Any] = {}
_bindings: Dict[str, Dict[str, Any]] = {}
_pending: Dict[str, Dict[str, Any]] = {}
_processed: Dict[str, float] = {}
_seen: set = set()
_rejected: Dict[str, float] = {}
_auto_disabled: Dict[str, Any] = {}

_config_lock = threading.RLock()
_bindings_lock = threading.RLock()
_orders_lock = threading.RLock()
_stats_lock = threading.RLock()
_database_lock = threading.RLock()
_maintenance_lock = threading.RLock()

_stop_event = globals().get('_stop_event') or threading.Event()
_runtime_lock = globals().get('_runtime_lock') or threading.RLock()
_runtime_generation = int(globals().get('_runtime_generation', 0) or 0)
_telegram_handlers_target = globals().get('_telegram_handlers_target', None)
_stock_sync_lock = globals().get('_stock_sync_lock') or threading.RLock()
_stock_sync_state = globals().get('_stock_sync_state') if isinstance(globals().get('_stock_sync_state'), dict) else {}

_waiting: Dict[int, Dict[str, Any]] = {}
_last_balance_rub: Optional[float] = None
_last_balance_ts: float = 0.0
_low_balance_alerted = False
_r1x_last_balance_rub: Optional[float] = None
_r1x_last_balance_usd: Optional[float] = None
_r1x_last_balance_ts: float = 0.0
_r1x_low_balance_alerted = False
_oos_alerted: set = set()
_catalog_cache: Dict[str, Any] = {'ts': 0.0, 'items': []}
_r1x_catalog_cache: Dict[str, Any] = {'ts': 0.0, 'items': []}
_cat_idx: List[str] = []
_allcat_idx: List[str] = []
_lot_cat_idx: List[str] = []
_r1x_prod_idx: List[str] = []
_active_deposits: Dict[str, Dict[str, Any]] = {}

_lot_request_lock = threading.RLock()
_lot_retry_at = 0.0
_lot_next_at = 0.0
_stock_wake = threading.Event()
PROVIDER_UNREACHABLE_COOLDOWN_SEC = 3600.0
_provider_health_lock = threading.RLock()
_provider_health: Dict[str, Dict[str, Any]] = {}
_event_queues: Dict[str, queue.Queue] = {}
_event_keys: set = set()
_event_lock = threading.Lock()
_last_lot_discovery_ts = 0.0
_last_lot_discovery_report: Dict[str, Any] = {'found': 0, 'errors': 0}

MSG_SEP = '➖➖➖➖➖➖➖➖'
BUYER_MSG_LIMIT = 900
BUYER_MSG_MAX_LINES = 15
PROCESSED_MAX_ITEMS = 5000
PROCESSED_RETENTION_SEC = 30 * 24 * 60 * 60
STOCK_SYNC_VERIFY_SEC = 300.0
RUNTIME_EPHEMERAL_TTL_SEC = 3600.0
ORDER_POLL_MAX_SEC = 210.0
PAGE_SIZE = 8
NO_CATEGORY = 'Без категории'

TAG_RE = re.compile(r'bs:(?:(\d+):)?([A-Za-z0-9_-]+)')
ORDER_PAID_RE = re.compile(r'оплатил(?:а)? заказ\s*#([A-Za-z0-9]+)')
STOCK_COMMAND_RE = re.compile(r'[!/](?:сток|stock)(?:_|\s+)([0-9]{1,18})', re.IGNORECASE)
STOCK_COMMAND_HELP_RE = re.compile(r'[!/](?:сток|stock)_?', re.IGNORECASE)
_stock_command_lock = threading.Lock()
_stock_command_seen: Dict[str, float] = {}
INVISIBLE_RE = re.compile(r'[\u2061\u200b\u200c\u200d\ufeff]')
GOODS_INVISIBLE_RE = re.compile(r'[\u00ad\u034f\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]')



def _ensure_storage_layout() -> List[str]:
    errors = []
    for raw in (STORAGE_DIR, DATABASES_DIR, LOG_DIR, BACKUPS_DIR):
        try:
            Path(raw).mkdir(parents=True, exist_ok=True)
        except Exception as e:
            errors.append(f'{raw}: {e}')
    return errors


def _raw_json(path: Path, expected=None):
    try:
        with path.open('r', encoding='utf-8') as f:
            value = json.load(f)
        if expected is not None and not isinstance(value, expected):
            return None
        return value
    except Exception:
        return None


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    with tmp.open('r', encoding='utf-8') as f:
        json.load(f)
    os.replace(tmp, path)


def load_json(path: str, default: Any) -> Any:
    primary = Path(path)
    backup = Path(path + '.bak')
    primary_error = None
    if primary.exists():
        try:
            with primary.open('r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            primary_error = e
            logger.warning(f'{LP} load_json {primary.name}: {e}')
    if backup.exists():
        try:
            with backup.open('r', encoding='utf-8') as f:
                restored = json.load(f)
            if primary.exists() and primary_error is not None:
                stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
                corrupt = primary.with_name(primary.name + f'.corrupt.{stamp}')
                try:
                    os.replace(primary, corrupt)
                except Exception:
                    pass
            try:
                _atomic_write_json(primary, restored)
                logger.warning(f'{LP} {primary.name} restored from backup')
            except Exception as e:
                logger.warning(f'{LP} cannot restore {primary.name} from backup: {e}')
            return restored
        except Exception as e:
            logger.warning(f'{LP} load_json {backup.name}: {e}')
    return default


def save_json(path: str, data: Any) -> None:
    primary = Path(path)
    backup = Path(path + '.bak')
    try:
        if primary.exists():
            try:
                with primary.open('r', encoding='utf-8') as f:
                    json.load(f)
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(primary, backup)
            except Exception:
                pass
        _atomic_write_json(primary, data)
    except Exception as e:
        logger.error(f'{LP} save_json {primary.name}: {e}')


def _log_event(event: str, level: int = logging.INFO, **fields: Any) -> None:
    parts = [f'event={str(event or "event").replace(chr(10), " ")[:80]}']
    for key, value in fields.items():
        if value is None:
            continue
        name = str(key or 'field')[:60]
        if any(tok in name.lower() for tok in ('api_key', 'secret', 'token', 'password', 'customer_data')):
            text = '***'
        else:
            text = str(value).replace('\r', ' ').replace('\n', ' ')[:240]
        parts.append(f'{name}={text}')
    logger.log(level, f'{LP} ' + ' '.join(parts))


def _close_file_logging(target_path: Optional[str] = None) -> None:
    target = os.path.normcase(str(Path(target_path or LOG_FILE).resolve())) if (target_path or LOG_FILE) else ''
    for handler in list(logger.handlers):
        if not isinstance(handler, logging.FileHandler):
            continue
        current = os.path.normcase(str(Path(getattr(handler, 'baseFilename', '') or '').resolve()))
        if target and current != target:
            continue
        try:
            handler.acquire()
            try:
                if getattr(handler, 'stream', None):
                    handler.flush()
                logger.removeHandler(handler)
                handler.close()
            finally:
                handler.release()
        except Exception:
            try:
                logger.removeHandler(handler)
                handler.close()
            except Exception:
                pass


def _configure_file_logging() -> None:
    try:
        if _ensure_storage_layout():
            return
        target = os.path.normcase(str(Path(LOG_FILE).resolve()))
        for handler in list(logger.handlers):
            if isinstance(handler, logging.FileHandler):
                if os.path.normcase(str(Path(getattr(handler, 'baseFilename', '') or '').resolve())) == target:
                    return
        handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
        logger.addHandler(handler)
    except Exception as e:
        logger.warning(f'{LP} file logging disabled: {e}')



def _now_str() -> str:
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _esc(text: Any) -> str:
    return html.escape(str(text or ''), quote=False)


def _fmt_rub(value: Any) -> str:
    try:
        val = float(value or 0.0)
    except Exception:
        val = 0.0
    if abs(val - round(val)) < 1e-6:
        return f'{int(round(val))} ₽'
    return f'{val:.2f}'.rstrip('0').rstrip('.') + ' ₽'


def _mask_key(key: str) -> str:
    k = str(key or '').strip()
    if not k:
        return '❌ не задан'
    if len(k) <= 8:
        return 'blum_***'
    return f'{k[:5]}...{k[-4:]}'


def _norm_title(s: str) -> str:
    return re.sub(r'[^\wа-яё]', '', (s or '').lower())


def _clean_text(s: str) -> str:
    return INVISIBLE_RE.sub('', s or '').strip()


def _clean_goods_value(value: Any) -> str:
    return GOODS_INVISIBLE_RE.sub('', str(value) if value is not None else '').strip()


def _parse_price(raw: Any) -> float:
    try:
        if isinstance(raw, (int, float)):
            return float(raw)
        s = re.sub(r'[^\d.,]', '', str(raw or '')).replace(',', '.')
        return float(s) if s else 0.0
    except Exception:
        return 0.0


def cfg_get(key: str) -> Any:
    with _config_lock:
        return _config.get(key, DEFAULT_CONFIG.get(key))


def cfg_set(key: str, value: Any) -> None:
    with _config_lock:
        _config[key] = value
        save_json(CONFIG_FILE, _config)


def _buyer_messages() -> Dict[str, str]:
    merged = dict(DEFAULT_BUYER_MESSAGES)
    raw = cfg_get('buyer_messages')
    if isinstance(raw, dict):
        merged.update({str(k): str(v) for k, v in raw.items() if k in merged})
    return merged


def _buyer_message(key: str, **values: Any) -> str:
    template = _buyer_messages().get(key, DEFAULT_BUYER_MESSAGES.get(key, ''))
    context = {
        'order_id': '',
        'order_url': '',
        'product_title': '',
        'qty': '',
        'reason': '',
        'hint': '',
    }
    context.update({k: str(v) for k, v in values.items()})
    try:
        return template.format(**context)
    except Exception:
        return DEFAULT_BUYER_MESSAGES.get(key, '').format(**context)


def _reset_api_runtime() -> None:
    global blum_client, _last_balance_rub, _last_balance_ts, _low_balance_alerted
    blum_client = None
    _catalog_cache['ts'] = 0.0
    _catalog_cache['items'] = []
    _last_balance_rub = None
    _last_balance_ts = 0.0
    _low_balance_alerted = False
    _provider_clear_cooldown('blum')


def _reset_r1x_runtime() -> None:
    global r1x_client, _r1x_last_balance_rub, _r1x_last_balance_usd, _r1x_last_balance_ts, _r1x_low_balance_alerted
    r1x_client = None
    _r1x_catalog_cache['ts'] = 0.0
    _r1x_catalog_cache['items'] = []
    _r1x_last_balance_rub = None
    _r1x_last_balance_usd = None
    _r1x_last_balance_ts = 0.0
    _r1x_low_balance_alerted = False
    _provider_clear_cooldown('r1x')


def _clear_api_key() -> None:
    cfg_set('api_key', '')
    _reset_api_runtime()


def _clear_r1x_keys() -> None:
    cfg_set('r1x_api_key', '')
    cfg_set('r1x_api_secret', '')
    _reset_r1x_runtime()


def _provider_code(provider: Any) -> str:
    code = str(provider or '').strip().lower()
    return code if code in ('r1x', 'banca', 'gord', 'snow', 'utcv') else 'blum'


def _provider_label(provider):
    return {
        'r1x': 'R1X3ZYY',
        'banca': 'BancaStore',
        'gord': 'Gord Store',
        'snow': 'Snow Shop',
        'utcv': 'utcv shop',
        'blum': 'BLUM Store',
    }[_provider_code(provider)]


def _provider_mark_ok(provider: str) -> None:
    code = _provider_code(provider)
    with _provider_health_lock:
        _provider_health[code] = {
            'ok': True,
            'last_ok_ts': time.time(),
            'last_fail_ts': 0.0,
            'next_retry_at': 0.0,
            'last_error': '',
            'alerted': False,
        }


def _provider_mark_unreachable(provider: str, error: Any) -> bool:
    code = _provider_code(provider)
    now = time.time()
    err_str = str(error or '').strip()[:160]
    with _provider_health_lock:
        prev = _provider_health.get(code) or {}
        was_alerted = bool(prev.get('alerted'))
        _provider_health[code] = {
            'ok': False,
            'last_ok_ts': float(prev.get('last_ok_ts') or 0.0),
            'last_fail_ts': now,
            'next_retry_at': now + PROVIDER_UNREACHABLE_COOLDOWN_SEC,
            'last_error': err_str,
            'alerted': True,
        }
        return not was_alerted


def _provider_in_cooldown(provider: str) -> bool:
    code = _provider_code(provider)
    with _provider_health_lock:
        st = _provider_health.get(code)
        if not st or st.get('ok', True):
            return False
        return time.time() < float(st.get('next_retry_at') or 0.0)


def _provider_cooldown_remaining_min(provider: str) -> int:
    code = _provider_code(provider)
    with _provider_health_lock:
        st = _provider_health.get(code)
        if not st or st.get('ok', True):
            return 0
        rem = float(st.get('next_retry_at') or 0.0) - time.time()
        return max(0, int((rem + 59) // 60))


def _provider_clear_cooldown(provider: str) -> None:
    code = _provider_code(provider)
    with _provider_health_lock:
        _provider_health.pop(code, None)


def _provider_status_badge(provider: str, has_key: bool, has_balance: bool = False) -> str:
    if not has_key:
        return '⚪️ ключ не задан'
    code = _provider_code(provider)
    with _provider_health_lock:
        st = _provider_health.get(code)
    if st and st.get('ok') is False:
        rem = _provider_cooldown_remaining_min(code)
        return f'🔴 недоступен (повтор через {rem} мин)' if rem > 0 else '🔴 недоступен'
    if (st and st.get('ok') is True) or has_balance:
        return '🟢 работает'
    return '🟢 ключ задан'


def _normalize_proxy_url(raw: str) -> str:
    value = str(raw or '').strip()
    if not value:
        return ''
    if any(ch.isspace() for ch in value) or len(value) > 500:
        raise ValueError('Прокси не должен содержать пробелов.')
    if '://' not in value:
        if value.count(':') == 3 and '@' not in value and '[' not in value:
            host, port, login, pwd = value.split(':', 3)
            if not host or not port.isdigit() or not login or not pwd:
                raise ValueError('Формат прокси: host:port:login:password или http://user:pass@host:port')
            value = f'http://{login}:{pwd}@{host}:{port}'
        else:
            value = 'http://' + value
    scheme = value.split('://', 1)[0].lower()
    if scheme not in ('http', 'https', 'socks4', 'socks5', 'socks5h'):
        raise ValueError('Поддерживаются схемы http, https, socks4, socks5, socks5h.')
    return value


def _proxy_dict(proxy_url: Any) -> Optional[Dict[str, str]]:
    url = str(proxy_url or '').strip()
    if not url:
        return None
    return {'http': url, 'https': url}


def _mask_proxy_url(proxy_url: Any) -> str:
    url = str(proxy_url or '').strip()
    if not url:
        return 'не задан'
    if '@' in url and '://' in url:
        scheme, rest = url.split('://', 1)
        _, hostpart = rest.rsplit('@', 1)
        return f'{scheme}://***:***@{hostpart}'
    return url


def _normalize_binding(value: Any) -> Dict[str, Any]:
    b = dict(value) if isinstance(value, dict) else {}
    mode = str(b.get('delivery_mode') or 'api').lower()
    if mode not in ('api', 'database'):
        mode = 'api'
    if mode == 'database' and not str(b.get('database_id') or '').strip():
        mode = 'api'
    provider = _provider_code(b.get('api_provider'))
    product_code = str(b.get('product_code') or '').strip()
    if product_code and not b.get('api_provider'):
        provider = 'r1x'
    try:
        qty = max(1, int(b.get('qty_per_unit', b.get('qty', 1)) or 1))
    except Exception:
        qty = 1
    if provider == 'utcv':
        pid = str(b.get('product_id') or '').strip()
    else:
        try:
            pid = int(b.get('product_id') or 0)
        except Exception:
            pid = 0
    fq_raw = b.get('fixed_quantity')
    try:
        fq = int(fq_raw) if fq_raw is not None and int(fq_raw) > 0 else None
    except Exception:
        fq = None
    if fq is not None:
        qty = fq
    b['delivery_mode'] = mode
    b['api_provider'] = provider
    b['product_id'] = pid
    b['product_code'] = product_code
    fallback_title = f'товар {product_code}' if (provider == 'r1x' and product_code) else (f'товар {pid}' if pid else 'не выбран')
    b['product_title'] = str(b.get('product_title') or fallback_title)[:180]
    b['category'] = str(b.get('category') or '')[:80]
    b['subcategory'] = str(b.get('subcategory') or '')[:80]
    b['lot_name'] = str(b.get('lot_name') or '')[:160]
    b['qty_per_unit'] = qty
    b['qty'] = qty
    b['fixed_quantity'] = fq
    b['requires_customer_data'] = bool(b.get('requires_customer_data', False)) if provider == 'blum' else False
    b['static_customer_data'] = str(b.get('static_customer_data') or '').strip()
    b['product_description'] = str(b.get('product_description') or '')[:800]
    b['enabled'] = bool(b.get('enabled', True))
    b['database_id'] = str(b.get('database_id') or '') if mode == 'database' else ''
    b['created_at'] = str(b.get('created_at') or _now_str())
    return b


def _normalize_bindings(value: Any) -> Dict[str, Dict[str, Any]]:
    if not isinstance(value, dict):
        return {}
    return {str(k): _normalize_binding(v) for k, v in value.items() if isinstance(v, dict)}


def _save_bindings() -> None:
    with _bindings_lock:
        save_json(BINDINGS_FILE, _bindings)


def _prune_processed_locked() -> None:
    now = time.time()
    cutoff = now - PROCESSED_RETENTION_SEC
    for oid, ts in list(_processed.items()):
        try:
            if float(ts or 0) < cutoff:
                _processed.pop(oid, None)
        except Exception:
            _processed.pop(oid, None)
    if len(_processed) > PROCESSED_MAX_ITEMS:
        ordered = sorted(_processed.items(), key=lambda kv: float(kv[1] or 0))
        for oid, _ in ordered[:len(_processed) - PROCESSED_MAX_ITEMS]:
            _processed.pop(oid, None)


def _order_error_hold(od: Dict[str, Any]) -> bool:
    return bool(od.get('error_hold') or od.get('error') or od.get('delivery_uncertain')
                or od.get('database_uncertain')
                or str(od.get('step') or '') in ('failed', 'manual_check'))


def _save_orders_state() -> None:
    with _orders_lock:
        _prune_processed_locked()
        save_json(PENDING_FILE, _pending)
        if any(_order_error_hold(od) for od in _pending.values()):
            try:
                _atomic_write_json(Path(PENDING_FILE + '.bak'), _pending)
            except Exception:
                logger.exception(f'{LP} не удалось обновить резерв состояния проблемных заказов')
        save_json(PROCESSED_FILE, _processed)


def _append_order_log(entry: Dict[str, Any]) -> None:
    with _orders_lock:
        log = load_json(ORDER_LOG_FILE, [])
        if not isinstance(log, list):
            log = []
        log.append(entry)
        log = log[-200:]
        save_json(ORDER_LOG_FILE, log)


def _load_stats() -> Dict[str, Any]:
    with _stats_lock:
        raw = load_json(STATS_FILE, dict(DEFAULT_STATS))
        if not isinstance(raw, dict):
            return dict(DEFAULT_STATS)
        merged = dict(DEFAULT_STATS)
        merged.update(raw)
        if not isinstance(merged.get('items'), dict):
            merged['items'] = {}
        return merged


def _record_sale(product_id: int, title: str, qty: int, revenue_rub: float, cost_rub: float, provider: str = 'blum') -> None:
    with _stats_lock:
        stats = _load_stats()
        stats['total_orders'] = int(stats.get('total_orders', 0)) + 1
        stats['total_qty'] = int(stats.get('total_qty', 0)) + int(qty)
        stats['total_revenue_rub'] = round(float(stats.get('total_revenue_rub', 0.0)) + float(revenue_rub or 0.0), 2)
        stats['total_cost_rub'] = round(float(stats.get('total_cost_rub', 0.0)) + float(cost_rub or 0.0), 2)
        stats['last_order_at'] = _now_str()
        items = stats.setdefault('items', {})
        key = f'banca:{product_id}' if provider == 'banca' else (str(product_id) if product_id else title[:40])
        row = items.get(key) or {'title': title, 'orders': 0, 'qty': 0, 'revenue_rub': 0.0, 'cost_rub': 0.0}
        row['title'] = title or row.get('title') or key
        row['orders'] = int(row.get('orders', 0)) + 1
        row['qty'] = int(row.get('qty', 0)) + int(qty)
        row['revenue_rub'] = round(float(row.get('revenue_rub', 0.0)) + float(revenue_rub or 0.0), 2)
        row['cost_rub'] = round(float(row.get('cost_rub', 0.0)) + float(cost_rub or 0.0), 2)
        items[key] = row
        save_json(STATS_FILE, stats)


def _record_fail() -> None:
    with _stats_lock:
        stats = _load_stats()
        stats['total_failed'] = int(stats.get('total_failed', 0)) + 1
        save_json(STATS_FILE, stats)


def _save_auto_disabled() -> None:
    save_json(AUTO_DISABLED_FILE, _auto_disabled)



def _database_inventory_path(database_id: str) -> Path:
    clean = re.sub(r'[^A-Za-z0-9_-]', '', str(database_id or ''))[:64]
    if not clean:
        raise ValueError('Некорректный ID базы')
    return Path(DATABASES_DIR) / f'{clean}.json'


def _load_databases_meta() -> Dict[str, Any]:
    with _database_lock:
        raw = load_json(DATABASES_META_FILE, None)
        if not isinstance(raw, dict) or not isinstance(raw.get('databases'), list):
            raw = {'schema': 1, 'databases': []}
            save_json(DATABASES_META_FILE, raw)
        clean = []
        for item in raw.get('databases', []):
            if not isinstance(item, dict) or not item.get('id'):
                continue
            row = dict(item)
            row['id'] = str(row['id'])
            row['name'] = str(row.get('name') or row['id'])[:80]
            try:
                row['product_id'] = int(row.get('product_id') or 0)
            except Exception:
                row['product_id'] = 0
            row['product_title'] = str(row.get('product_title') or f"товар {row['product_id']}")[:160]
            row['total_added'] = max(0, int(row.get('total_added', 0) or 0))
            row['total_sold'] = max(0, int(row.get('total_sold', 0) or 0))
            row['created_at'] = str(row.get('created_at') or _now_str())
            row['updated_at'] = str(row.get('updated_at') or row['created_at'])
            clean.append(row)
        normalized = {'schema': 1, 'databases': clean}
        if normalized != raw:
            save_json(DATABASES_META_FILE, normalized)
        return normalized


def _save_databases_meta(value: Dict[str, Any]) -> None:
    with _database_lock:
        save_json(DATABASES_META_FILE, {'schema': 1, 'databases': list(value.get('databases', []))})


def _database_by_id(database_id: str) -> Optional[Dict[str, Any]]:
    meta = _load_databases_meta()
    for item in meta['databases']:
        if str(item.get('id')) == str(database_id):
            return dict(item)
    return None


def _empty_database_inventory() -> Dict[str, Any]:
    return {'available': [], 'reserved': {}, 'history': []}


def _load_database_inventory(database_id: str) -> Dict[str, Any]:
    with _database_lock:
        path = _database_inventory_path(database_id)
        if not path.exists():
            return _empty_database_inventory()
        raw = _raw_json(path, dict)
        if raw is None:
            raise ValueError('Файл базы повреждён')
        available = raw.get('available') if isinstance(raw.get('available'), list) else []
        reserved = raw.get('reserved') if isinstance(raw.get('reserved'), dict) else {}
        history = raw.get('history') if isinstance(raw.get('history'), list) else []
        clean_reserved = {}
        for order_id, values in reserved.items():
            if isinstance(values, list):
                clean_reserved[str(order_id)] = [str(v) for v in values if str(v)]
        return {
            'available': [str(v) for v in available if str(v)],
            'reserved': clean_reserved,
            'history': [x for x in history[-100:] if isinstance(x, dict)],
        }


def _save_database_inventory(database_id: str, value: Dict[str, Any]) -> None:
    with _database_lock:
        payload = {
            'available': [str(v) for v in value.get('available', []) if str(v)],
            'reserved': {
                str(k): [str(v) for v in vals if str(v)]
                for k, vals in (value.get('reserved', {}) or {}).items()
                if isinstance(vals, list)
            },
            'history': [x for x in (value.get('history', []) or [])[-100:] if isinstance(x, dict)],
        }
        _atomic_write_json(_database_inventory_path(database_id), payload)


def _validate_database_name(name: str, ignore_id: str = '') -> str:
    clean = re.sub(r'\s+', ' ', str(name or '')).strip()[:80]
    if len(clean) < 2:
        raise ValueError('Название базы должно быть от 2 до 80 символов')
    meta = _load_databases_meta()
    for item in meta['databases']:
        if str(item.get('id')) != str(ignore_id) and str(item.get('name', '')).casefold() == clean.casefold():
            raise ValueError('База с таким названием уже существует')
    return clean


def _create_database(name: str) -> Dict[str, Any]:
    with _database_lock:
        clean = _validate_database_name(name)
        meta = _load_databases_meta()
        database_id = uuid.uuid4().hex[:12]
        now = _now_str()
        item = {
            'id': database_id,
            'name': clean,
            'product_id': 0,
            'product_title': clean,
            'created_at': now,
            'updated_at': now,
            'total_added': 0,
            'total_sold': 0,
        }
        _save_database_inventory(database_id, _empty_database_inventory())
        meta['databases'].append(item)
        _save_databases_meta(meta)
        return dict(item)


def _rename_database(database_id: str, name: str) -> Dict[str, Any]:
    with _database_lock:
        clean = _validate_database_name(name, database_id)
        meta = _load_databases_meta()
        for item in meta['databases']:
            if str(item.get('id')) == str(database_id):
                item['name'] = clean
                item['updated_at'] = _now_str()
                _save_databases_meta(meta)
                return dict(item)
    raise ValueError('База не найдена')


def _database_references(database_id: str) -> List[str]:
    with _bindings_lock:
        return [
            str(lot_id) for lot_id, b in _bindings.items()
            if str(b.get('delivery_mode') or '') == 'database'
            and str(b.get('database_id') or '') == str(database_id)
        ]


def _database_stock(database_id: str) -> int:
    try:
        return len(_load_database_inventory(database_id).get('available', []))
    except Exception:
        return 0


def _database_reserved_count(database_id: str) -> int:
    try:
        inv = _load_database_inventory(database_id)
        return sum(len(v) for v in inv.get('reserved', {}).values())
    except Exception:
        return 0


def _delete_database(database_id: str) -> bool:
    refs = _database_references(database_id)
    if refs:
        raise ValueError('База используется лотами: ' + ', '.join(refs[:10]))
    reserved = _database_reserved_count(database_id)
    if reserved:
        raise ValueError(f'В базе есть зарезервированные позиции: {reserved}')
    with _orders_lock:
        pending_refs = [str(oid) for oid, od in _pending.items() if str(od.get('database_id') or '') == str(database_id)]
    if pending_refs:
        raise ValueError('База используется незавершёнными заказами: ' + ', '.join(pending_refs[:10]))
    with _database_lock:
        meta = _load_databases_meta()
        before = len(meta['databases'])
        meta['databases'] = [x for x in meta['databases'] if str(x.get('id')) != str(database_id)]
        if len(meta['databases']) == before:
            return False
        _save_databases_meta(meta)
        path = _database_inventory_path(database_id)
        if path.exists():
            path.unlink()
        return True


def _clear_database_data(database_id: str) -> None:
    with _orders_lock, _database_lock:
        if not _database_by_id(database_id):
            raise ValueError('База не найдена')
        if any(str(od.get('database_id') or '') == str(database_id) for od in _pending.values()):
            raise ValueError('Сначала завершите заказы, использующие эту базу.')
        inv = _load_database_inventory(database_id)
        if any(inv['reserved'].values()):
            raise ValueError('В базе есть резерв: сначала завершите или отмените выдачу.')
        _save_database_inventory(database_id, _empty_database_inventory())
        meta = _load_databases_meta()
        for db in meta['databases']:
            if str(db.get('id')) == str(database_id):
                db['total_added'] = 0
                db['total_sold'] = 0
                db['updated_at'] = _now_str()
        _save_databases_meta(meta)
    _request_stock_check()


def _import_database_items(database_id: str, values: List[str], source: str = 'manual_text') -> Dict[str, Any]:
    db = _database_by_id(database_id)
    if not db:
        raise ValueError('База не найдена')
    with _database_lock:
        inv = _load_database_inventory(database_id)
        existing = {_clean_goods_value(v) for v in inv.get('available', [])}
        for reserved_values in inv.get('reserved', {}).values():
            existing.update(_clean_goods_value(v) for v in reserved_values)
        added = []
        skipped = 0
        for raw in values:
            value = _clean_goods_value(raw)
            if not value or value in existing:
                skipped += 1
                continue
            existing.add(value)
            added.append(value)
        if added:
            inv['available'].extend(added)
            inv['history'].append({
                'ts': _now_str(),
                'event': 'import',
                'source': str(source or 'manual_text')[:40],
                'qty': len(added),
                'skipped': skipped,
            })
            _save_database_inventory(database_id, inv)
            meta = _load_databases_meta()
            for item in meta['databases']:
                if str(item.get('id')) == str(database_id):
                    item['total_added'] = int(item.get('total_added', 0) or 0) + len(added)
                    item['updated_at'] = _now_str()
                    break
            _save_databases_meta(meta)
        return {'ok': True, 'added': len(added), 'skipped': skipped, 'available': len(inv.get('available', []))}


def _reserve_database_items(database_id: str, order_id: str, qty: int) -> List[str]:
    with _database_lock:
        inv = _load_database_inventory(database_id)
        order_key = str(order_id)
        existing = inv['reserved'].get(order_key)
        if existing:
            return list(existing)
        need = max(1, int(qty))
        if len(inv['available']) < need:
            raise BlumApiError(409, 'DATABASE_STOCK', 'Недостаточно позиций в выбранной базе', {'available': len(inv['available'])})
        values = list(inv['available'][:need])
        inv['available'] = inv['available'][need:]
        inv['reserved'][order_key] = values
        inv['history'].append({'ts': _now_str(), 'event': 'reserve', 'order_id': order_key, 'qty': len(values)})
        _save_database_inventory(database_id, inv)
        return values


def _commit_database_reservation(database_id: str, order_id: str) -> int:
    with _database_lock:
        inv = _load_database_inventory(database_id)
        values = list(inv['reserved'].pop(str(order_id), []) or [])
        if not values:
            return 0
        inv['history'].append({'ts': _now_str(), 'event': 'sold', 'order_id': str(order_id), 'qty': len(values)})
        _save_database_inventory(database_id, inv)
        meta = _load_databases_meta()
        for item in meta['databases']:
            if str(item.get('id')) == str(database_id):
                item['total_sold'] = int(item.get('total_sold', 0) or 0) + len(values)
                item['updated_at'] = _now_str()
                break
        _save_databases_meta(meta)
        return len(values)


def _release_database_reservation(database_id: str, order_id: str) -> int:
    with _database_lock:
        inv = _load_database_inventory(database_id)
        values = list(inv['reserved'].pop(str(order_id), []) or [])
        if not values:
            return 0
        inv['available'] = values + inv['available']
        inv['history'].append({'ts': _now_str(), 'event': 'release', 'order_id': str(order_id), 'qty': len(values)})
        _save_database_inventory(database_id, inv)
        return len(values)


def _persistent_backup_files() -> List[Tuple[Path, str]]:
    root = Path(STORAGE_DIR)
    files: List[Tuple[Path, str]] = []
    for name in _STORAGE_TYPES:
        p = root / name
        if p.is_file():
            files.append((p, name))
    db_root = Path(DATABASES_DIR)
    if db_root.is_dir():
        for p in sorted(db_root.glob('*.json')):
            if p.is_file():
                files.append((p, f'databases/{p.name}'))
    return files


def _create_config_backup(prefix: str = 'backup') -> Path:
    with _maintenance_lock:
        _ensure_storage_layout()
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        target = Path(BACKUPS_DIR) / f'{prefix}-{stamp}.zip'
        with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            manifest = {'plugin': NAME, 'uuid': UUID, 'version': VERSION, 'created_at': _now_str()}
            zf.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
            for src, arcname in _persistent_backup_files():
                zf.write(src, arcname)
        return target


def _validate_backup_archive(zip_path: Path) -> Dict[str, Any]:
    with zipfile.ZipFile(zip_path, 'r') as zf:
        names = zf.namelist()
        if not names:
            raise ValueError('Архив пуст')
        parsed: Dict[str, Any] = {}
        for name in names:
            if name == 'manifest.json':
                continue
            if name in _STORAGE_TYPES:
                data = json.loads(zf.read(name).decode('utf-8'))
                if not isinstance(data, _STORAGE_TYPES[name]):
                    raise ValueError(f'Неверный формат {name}')
                parsed[name] = data
            elif name.startswith('databases/') and name.endswith('.json') and '/' not in name[len('databases/'):]:
                data = json.loads(zf.read(name).decode('utf-8'))
                if not isinstance(data, dict):
                    raise ValueError(f'Неверный формат {name}')
                parsed[name] = data
        if not parsed:
            raise ValueError('В архиве не найдено файлов конфигурации плагина')
        return parsed


def _restore_backup_archive(zip_path: Path) -> Dict[str, Any]:
    with _maintenance_lock:
        parsed = _validate_backup_archive(zip_path)
        pre_backup = _create_config_backup('pre-restore')
        root = Path(STORAGE_DIR)
        for name, data in parsed.items():
            dest = root / name
            _atomic_write_json(dest, data)
        with _config_lock:
            raw_cfg = load_json(CONFIG_FILE, {})
            merged = dict(DEFAULT_CONFIG)
            merged['buyer_messages'] = dict(DEFAULT_BUYER_MESSAGES)
            if isinstance(raw_cfg, dict):
                merged.update({k: v for k, v in raw_cfg.items() if k in DEFAULT_CONFIG})
                msgs = dict(DEFAULT_BUYER_MESSAGES)
                if isinstance(raw_cfg.get('buyer_messages'), dict):
                    msgs.update({str(k): str(v) for k, v in raw_cfg['buyer_messages'].items() if k in msgs})
                merged['buyer_messages'] = msgs
            _config.clear()
            _config.update(merged)
        with _bindings_lock:
            _bindings.clear()
            _bindings.update(_normalize_bindings(load_json(BINDINGS_FILE, {})))
        with _orders_lock:
            p = load_json(PENDING_FILE, {})
            _pending.clear()
            if isinstance(p, dict):
                _pending.update(p)
            pr = load_json(PROCESSED_FILE, {})
            _processed.clear()
            if isinstance(pr, dict):
                _processed.update(pr)
        ad = load_json(AUTO_DISABLED_FILE, {})
        _auto_disabled.clear()
        if isinstance(ad, dict):
            _auto_disabled.update(ad)
        _reset_api_runtime()
        _reset_r1x_runtime()
        _reset_banca_runtime()
        return {'restored': len(parsed), 'pre_backup': pre_backup.name}


def _check_restore_storage() -> List[str]:
    report = []
    root = Path(STORAGE_DIR)
    for name, expected in _STORAGE_TYPES.items():
        path = root / name
        val = _raw_json(path, expected)
        if val is not None:
            report.append(f'✅ {name}')
        else:
            bak = Path(str(path) + '.bak')
            bval = _raw_json(bak, expected)
            if bval is not None:
                _atomic_write_json(path, bval)
                report.append(f'♻️ {name} (восстановлен из .bak)')
            else:
                default_val = dict(DEFAULT_CONFIG) if name == 'settings.json' else (
                    dict(DEFAULT_STATS) if name == 'stats.json' else (
                        {'schema': 1, 'databases': []} if name == 'databases.json' else ([] if expected is list else {})
                    )
                )
                _atomic_write_json(path, default_val)
                report.append(f'🆕 {name} (пересоздан)')
    return report



def _tg_send(chat_id, text: str, reply_markup=None) -> None:
    if not bot or not chat_id:
        return
    try:
        bot.send_message(int(chat_id), text, parse_mode='HTML', reply_markup=reply_markup, disable_web_page_preview=True)
    except Exception as e:
        logger.error(f'{LP} tg send error: {e}')


def _tg_edit(chat_id, message_id, text: str, reply_markup=None) -> None:
    if not bot or not chat_id or not message_id:
        return
    try:
        bot.edit_message_text(text, int(chat_id), int(message_id), parse_mode='HTML', reply_markup=reply_markup, disable_web_page_preview=True)
    except Exception as e:
        if 'message is not modified' in str(e).lower():
            return
        _tg_send(chat_id, text, reply_markup)


def _send_document(chat_id, path: str, caption: str = '') -> bool:
    if not bot or not chat_id:
        return False
    try:
        with open(path, 'rb') as f:
            bot.send_document(int(chat_id), f, caption=caption[:1024] if caption else None, parse_mode='HTML')
        return True
    except Exception as e:
        logger.error(f'{LP} send_document error: {e}')
        return False


def _delete_user_message(message) -> bool:
    if not bot or message is None:
        return False
    chat_id = getattr(getattr(message, 'chat', None), 'id', None)
    message_id = getattr(message, 'message_id', None)
    if chat_id is None or message_id is None:
        return False
    try:
        bot.delete_message(int(chat_id), int(message_id))
        return True
    except Exception:
        return False


def _make_kb(rows: List[List[Tuple[str, str]]]):
    if not tg_types:
        return None
    kb = tg_types.InlineKeyboardMarkup()
    for row in rows:
        kb.row(*[tg_types.InlineKeyboardButton(text, callback_data=data) for text, data in row])
    return kb


def _is_authorized(user_id) -> bool:
    try:
        auth = getattr(getattr(cardinal, 'telegram', None), 'authorized_users', None)
        if isinstance(auth, dict):
            return user_id in auth or int(user_id) in auth
    except Exception:
        pass
    return True


NOTIFY_KEYS = {
    'new_order': 'notify_new_order',
    'success': 'notify_success',
    'failure': 'notify_failure',
    'error': 'notify_errors',
    'low_balance': 'notify_low_balance',
    'out_of_stock': 'notify_out_of_stock',
}


def _notify_admin(text: str, keyboard=None, etype: Optional[str] = None) -> None:
    if etype:
        if not cfg_get('notifications_enabled'):
            return
        key = NOTIFY_KEYS.get(etype)
        if key and not cfg_get(key):
            return
    if admin_chat_id:
        _tg_send(admin_chat_id, text, keyboard)


def _normalize_chat_id(raw: Any):
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw > 0 else None
    text = str(raw).strip()
    if not text:
        return None
    if text.isdigit():
        val = int(text)
        return val if val > 0 else None
    return text


def _fp_send(chat_id, text: str, buyer_username: Optional[str] = None) -> bool:
    if cardinal is None:
        return False
    cid = _normalize_chat_id(chat_id)
    if cid is None and buyer_username:
        try:
            chat = cardinal.account.get_chat_by_name(buyer_username, True)
            if chat:
                cid = _normalize_chat_id(getattr(chat, 'id', None))
        except Exception as e:
            logger.error(f'{LP} get_chat_by_name({buyer_username}): {e}')
    if cid is None:
        logger.error(f'{LP} нет chat_id для отправки покупателю')
        return False
    for attempt in range(3):
        try:
            try:
                cardinal.account.send_message(cid, text, chat_name=buyer_username)
            except TypeError:
                cardinal.account.send_message(cid, text)
            return True
        except Exception as e:
            logger.warning(f'{LP} fp send attempt {attempt + 1}: {e}')
            time.sleep(2 * (attempt + 1))
    return False


def _fp_send_goods_without_marker(chat_id, text: str, buyer_username: Optional[str] = None) -> bool:
    if cardinal is None:
        return False
    clean = _clean_goods_value(text)
    if not clean:
        return False
    cid = _normalize_chat_id(chat_id)
    if cid is None and buyer_username:
        try:
            chat = cardinal.account.get_chat_by_name(buyer_username, True)
            if chat:
                cid = _normalize_chat_id(getattr(chat, 'id', None))
        except Exception as e:
            logger.error(f'{LP} get_chat_by_name({buyer_username}): {e}')
    if cid is None:
        logger.error(f'{LP} нет chat_id для отправки товара')
        return False

    account = cardinal.account
    if not callable(getattr(account, 'abuse_runner', None)):
        logger.error(f'{LP} FunPayAPI не поддерживает отправку кода без невидимого маркера')
        return False

    for attempt in range(3):
        try:
            request = {
                'action': 'chat_message',
                'data': {'node': cid, 'last_message': -1, 'content': clean},
            }
            response = account.abuse_runner(chats_data={cid: buyer_username}, request=request)
            payload = response.json()
            reply = payload.get('response') if isinstance(payload, dict) else None
            if not isinstance(reply, dict) or not reply or reply.get('error') is not None:
                error = reply.get('error') if isinstance(reply, dict) else None
                raise RuntimeError(str(error or 'FunPay не подтвердил отправку товара'))

            runner = getattr(account, 'runner', None)
            msg_id = None
            if isinstance(cid, int) and runner is not None:
                for obj in payload.get('objects') or []:
                    if not isinstance(obj, dict) or obj.get('type') != 'chat_node':
                        continue
                    data = obj.get('data') or {}
                    node = data.get('node') or {}
                    if str(node.get('id')) != str(cid):
                        continue
                    msgs = data.get('messages') or []
                    if msgs and isinstance(msgs[-1], dict):
                        try:
                            msg_id = int(msgs[-1].get('id') or 0)
                        except (TypeError, ValueError):
                            msg_id = None
                    break
                if msg_id and callable(getattr(runner, 'mark_as_by_bot', None)):
                    try:
                        runner.mark_as_by_bot(cid, msg_id)
                    except Exception as e:
                        logger.warning(f'{LP} ошибка отметки отправленного товара в Runner: {e}')
                elif not msg_id:
                    logger.warning(f'{LP} FunPay принял товар, но не вернул ID сообщения для Runner')
            return True
        except Exception as e:
            logger.warning(f'{LP} goods send attempt {attempt + 1}: {e}')
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    return False


def _mark_order_delivered(order_id: str) -> None:
    oid = str(order_id)
    with _orders_lock:
        current = _pending.get(oid)
        if current is not None:
            current['step'] = 'delivered'
            current['delivered_at'] = time.time()
        _processed[oid] = time.time()
        _save_orders_state()
    _log_event('order_delivered_marker', order_id=oid)


def _split_text_chunks(text: str, limit: int = BUYER_MSG_LIMIT) -> List[str]:
    clean = str(text or '').strip()
    if not clean:
        return []
    if len(clean) <= limit:
        return [clean]
    chunks: List[str] = []
    cur: List[str] = []
    cur_len = 0
    for line in clean.splitlines():
        if len(line) > limit:
            if cur:
                chunks.append('\n'.join(cur))
                cur, cur_len = [], 0
            for i in range(0, len(line), limit):
                chunks.append(line[i:i + limit])
            continue
        if cur and cur_len + len(line) + 1 > limit:
            chunks.append('\n'.join(cur))
            cur, cur_len = [], 0
        cur.append(line)
        cur_len += len(line) + 1
    if cur:
        chunks.append('\n'.join(cur))
    return chunks


def _send_goods(
    order_id: str,
    chat_id,
    buyer_username: Optional[str],
    values: List[str],
    product_title: str = '',
    qty: int = 0,
    instruction: str = '',
) -> Dict[str, Any]:
    order_url = f'https://funpay.com/orders/{order_id}/'
    header = _buyer_message('goods_header', order_id=order_id, order_url=order_url, product_title=product_title, qty=qty)
    clean_values = [v for x in values if (v := _clean_goods_value(x))]

    chunks: List[str] = []
    cur: List[str] = []
    cur_len = 0
    for v in clean_values:
        if len(v) > BUYER_MSG_LIMIT:
            if cur:
                chunks.append('\n'.join(cur))
                cur, cur_len = [], 0
            chunks.extend(_split_text_chunks(v, BUYER_MSG_LIMIT))
            continue
        if cur and (cur_len + len(v) + 1 > BUYER_MSG_LIMIT or len(cur) >= BUYER_MSG_MAX_LINES):
            chunks.append('\n'.join(cur))
            cur, cur_len = [], 0
        cur.append(v)
        cur_len += len(v) + 1
    if cur:
        chunks.append('\n'.join(cur))

    header_sent = _fp_send(chat_id, header, buyer_username) if header.strip() else True
    results = []
    for ch in chunks if header_sent else []:
        sent = _fp_send_goods_without_marker(chat_id, ch, buyer_username)
        results.append(sent)
        if not sent:
            break
        if len(chunks) > 1:
            time.sleep(0.5)

    goods_sent = bool(results) and len(results) == len(chunks) and all(results)
    goods_partial = any(results) and not goods_sent
    if goods_sent:
        _mark_order_delivered(str(order_id))

    instr_sent = True
    clean_instr = str(instruction or '').strip()
    if goods_sent and clean_instr and cfg_get('send_api_instruction'):
        for part in _split_text_chunks(f'📖 Инструкция:\n{clean_instr}', BUYER_MSG_LIMIT):
            if not _fp_send(chat_id, part, buyer_username):
                instr_sent = False
            time.sleep(0.3)

    footer = _buyer_message('goods_footer', order_id=order_id, order_url=order_url, product_title=product_title, qty=qty)
    footer_sent = _fp_send(chat_id, footer, buyer_username) if (goods_sent and footer.strip()) else False

    _log_event(
        'funpay_delivery',
        order_id=order_id,
        goods_messages=len(chunks),
        goods_sent=goods_sent,
        goods_partial=goods_partial,
        header_sent=header_sent,
        instr_sent=instr_sent,
        footer_sent=footer_sent,
    )
    return {
        'goods_sent': goods_sent,
        'goods_partial': goods_partial,
        'header_sent': bool(header_sent),
        'footer_sent': bool(footer_sent),
        'goods_messages': len(chunks),
    }


def _try_refund(order_id: str) -> bool:
    try:
        cardinal.account.refund(str(order_id))
        logger.info(f'{LP} #{order_id} возврат выполнен')
        return True
    except Exception as e:
        logger.error(f'{LP} #{order_id} refund error: {e}')
        return False



class BlumApiError(Exception):
    def __init__(self, http: int, code: str, message: str, extra: Optional[dict] = None, message_ru: str = ''):
        super().__init__(f'{code}: {message_ru or message}')
        self.http = http
        self.code = str(code or '').upper()
        self.message = message or ''
        self.message_ru = message_ru or ''
        self.extra = extra or {}


class BlumNetworkError(Exception):
    pass


class BlumClient:

    def __init__(self, api_key: str, base_url: str = BLUM_DEFAULT_BASE_URL, proxy_url: str = ''):
        self.api_key = (api_key or '').strip()
        self.base_url = (base_url or BLUM_DEFAULT_BASE_URL).rstrip('/')
        self.proxy_url = str(proxy_url or '').strip()
        self.proxies = _proxy_dict(self.proxy_url)
        self._rate_lock = threading.Lock()
        self._req_times: deque = deque()

    def _throttle(self) -> None:
        while True:
            wait = 0.0
            with self._rate_lock:
                now = time.monotonic()
                while self._req_times and now - self._req_times[0] >= 1.05:
                    self._req_times.popleft()
                if len(self._req_times) < 9:
                    self._req_times.append(now)
                    return
                wait = max(0.05, 1.05 - (now - self._req_times[0]))
            time.sleep(wait)

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[dict] = None,
        params: Optional[dict] = None,
        timeout: int = 30,
        max_attempts: int = 4,
    ) -> dict:
        url = self.base_url + path
        headers = {
            'X-API-Key': self.api_key,
            'Accept': 'application/json',
            'User-Agent': f'blumstore-cardinal/{VERSION}',
        }
        if body is not None:
            headers['Content-Type'] = 'application/json'

        last_net: Optional[Exception] = None
        for attempt in range(1, max_attempts + 1):
            self._throttle()
            started = time.monotonic()
            try:
                r = requests.request(method, url, json=body, params=params, headers=headers, timeout=timeout, proxies=self.proxies)
                _log_event(
                    'api_request',
                    method=method,
                    path=path,
                    status=r.status_code,
                    attempt=attempt,
                    ms=int((time.monotonic() - started) * 1000),
                )
            except (requests.Timeout, requests.ConnectionError) as e:
                last_net = e
                _log_event(
                    'api_network_error',
                    level=logging.WARNING,
                    method=method,
                    path=path,
                    attempt=attempt,
                    error=type(e).__name__,
                )
                if attempt < max_attempts:
                    time.sleep(min(2 * attempt + random.uniform(0, 1), 12))
                continue
            except requests.RequestException as e:
                last_net = e
                _log_event(
                    'api_request_error',
                    level=logging.WARNING,
                    method=method,
                    path=path,
                    attempt=attempt,
                    error=type(e).__name__,
                )
                if attempt < max_attempts:
                    time.sleep(2)
                continue

            data: Optional[dict] = None
            try:
                raw = r.json()
                if isinstance(raw, dict):
                    data = raw
            except ValueError:
                data = None

            if r.status_code in (200, 202):
                if data is None:
                    raise BlumApiError(r.status_code, 'BAD_JSON', 'Некорректный JSON в ответе API')
                if str(data.get('status') or '').lower() == 'error':
                    code = str(data.get('code') or f'HTTP_{r.status_code}').upper()
                    msg = str(data.get('message') or '')
                    msg_ru = str(data.get('message_ru') or '')
                    raise BlumApiError(r.status_code, code, msg, data, msg_ru)
                data['_http_status'] = r.status_code
                return data

            code = str((data or {}).get('code') or f'HTTP_{r.status_code}').upper()
            msg = str((data or {}).get('message') or (r.text or '')[:240])
            msg_ru = str((data or {}).get('message_ru') or '')

            if r.status_code == 429 or code == 'RATE_LIMIT_EXCEEDED':
                try:
                    wait = min(int(r.headers.get('Retry-After', '2')), 20)
                except Exception:
                    wait = 2 * attempt
                time.sleep(wait)
                continue

            if code == 'DUPLICATE_REQUEST':
                time.sleep(min(3 * attempt, 10))
                continue

            if r.status_code >= 500 or code == 'PROVIDER_ERROR':
                if attempt < max_attempts:
                    time.sleep(min(2 * attempt, 10))
                    continue

            raise BlumApiError(r.status_code, code, msg, data or {}, msg_ru)

        if last_net is not None:
            raise BlumNetworkError(str(last_net))
        raise BlumNetworkError('Превышено число попыток запроса к BLUM Store API')

    def get_balance(self) -> dict:
        return self._request('GET', '/account/balance', timeout=25)

    def get_balance_rub(self) -> float:
        return float(self.get_balance().get('balance') or 0.0)

    def get_history(self, limit: int = 20) -> List[dict]:
        lim = max(1, min(50, int(limit or 20)))
        data = self._request('GET', '/account/history', params={'limit': lim}, timeout=25)
        for key in ('history', 'items', 'operations', 'records', 'data'):
            val = data.get(key)
            if isinstance(val, list):
                return val
        return []

    def get_catalog(self) -> List[dict]:
        data = self._request('GET', '/catalog/products', timeout=30)
        products = data.get('products')
        return products if isinstance(products, list) else []

    def get_product(self, product_id: int) -> Optional[dict]:
        data = self._request('GET', f'/catalog/product/{int(product_id)}', timeout=25)
        prod = data.get('product')
        return prod if isinstance(prod, dict) else None

    def create_order(
        self,
        product_id: int,
        qty: int,
        client_order_id: Optional[str] = None,
        customer_data: Optional[str] = None,
    ) -> dict:
        payload: Dict[str, Any] = {
            'product_id': int(product_id),
            'qty': int(qty),
            'customer_data': customer_data if customer_data else None,
        }
        if client_order_id:
            payload['client_order_id'] = str(client_order_id)[:64]
        return self._request('POST', '/order/create', body=payload, timeout=90, max_attempts=3)

    def get_order(self, order_id: str) -> dict:
        return self._request('GET', f'/order/{order_id}', timeout=30, max_attempts=3)

    def get_orders(self, limit: int = 20) -> List[dict]:
        lim = max(1, min(50, int(limit or 20)))
        data = self._request('GET', '/orders', params={'limit': lim}, timeout=25)
        for key in ('orders', 'items', 'data'):
            val = data.get(key)
            if isinstance(val, list):
                return val
        return []

    def create_deposit(self, amount_rub: float, method: str) -> dict:
        payload = {
            'amount_rub': round(float(amount_rub), 2),
            'method': str(method).strip().lower(),
        }
        return self._request('POST', '/account/deposit', body=payload, timeout=30, max_attempts=2)

    def get_deposit(self, deposit_id: str) -> dict:
        return self._request('GET', f'/account/deposit/{deposit_id}', timeout=25, max_attempts=2)

    def submit_deposit_txid(self, deposit_id: str, txid: str) -> dict:
        return self._request(
            'POST',
            f'/account/deposit/{deposit_id}/txid',
            body={'txid': str(txid).strip()},
            timeout=30,
            max_attempts=2,
        )

    def set_webhook(self, url: str) -> dict:
        return self._request('POST', '/account/webhook', body={'url': str(url or '').strip()}, timeout=25, max_attempts=2)


def _get_client() -> Optional[BlumClient]:
    global blum_client
    key = str(cfg_get('api_key') or '').strip()
    base = str(cfg_get('base_url') or BLUM_DEFAULT_BASE_URL).rstrip('/')
    proxy = str(cfg_get('blum_proxy') or '').strip()
    if not key:
        return None
    if blum_client is None or blum_client.api_key != key or blum_client.base_url != base or blum_client.proxy_url != proxy:
        blum_client = BlumClient(key, base, proxy)
    return blum_client


def _get_catalog_cached(max_age: float = 60.0) -> List[dict]:
    client = _get_client()
    if client is None:
        return []
    now = time.time()
    if now - _catalog_cache['ts'] < max_age and _catalog_cache['items']:
        return _catalog_cache['items']
    items = client.get_catalog()
    _catalog_cache['ts'] = now
    _catalog_cache['items'] = items
    return items


def _catalog_product_by_id(product_id: int, max_age: float = 60.0) -> Optional[dict]:
    for it in _get_catalog_cached(max_age=max_age):
        try:
            if int(it.get('id', -1)) == int(product_id):
                return it
        except Exception:
            continue
    return None


def _refresh_balance() -> Optional[float]:
    global _last_balance_rub, _last_balance_ts
    client = _get_client()
    if client is None:
        return None
    try:
        bal = client.get_balance_rub()
        _last_balance_rub = bal
        _last_balance_ts = time.time()
        _provider_mark_ok('blum')
        return bal
    except Exception as exc:
        _provider_mark_unreachable('blum', exc)
        raise



class R1xClient:

    def __init__(self, api_key: str, api_secret: str, base_url: str = R1X_DEFAULT_BASE_URL, proxy_url: str = ''):
        self.api_key = (api_key or '').strip()
        self.api_secret = (api_secret or '').strip()
        self.base_url = (base_url or R1X_DEFAULT_BASE_URL).rstrip('/')
        self.proxy_url = str(proxy_url or '').strip()
        self.proxies = _proxy_dict(self.proxy_url)
        self._rate_lock = threading.Lock()
        self._req_times: deque = deque()

    def _throttle(self) -> None:
        while True:
            wait = 0.0
            with self._rate_lock:
                now = time.monotonic()
                while self._req_times and now - self._req_times[0] >= 1.05:
                    self._req_times.popleft()
                if len(self._req_times) < 8:
                    self._req_times.append(now)
                    return
                wait = max(0.05, 1.05 - (now - self._req_times[0]))
            time.sleep(wait)

    def _request(
        self,
        method: str,
        path: str,
        payload: Optional[dict] = None,
        idempotency_key: Optional[str] = None,
        auth: bool = True,
        timeout: int = 35,
        max_attempts: int = 4,
    ) -> dict:
        method_up = method.upper()
        body_bytes = b'' if payload is None else json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        url = self.base_url + path

        last_net: Optional[Exception] = None
        for attempt in range(1, max_attempts + 1):
            self._throttle()
            headers: Dict[str, str] = {
                'Accept': 'application/json',
                'User-Agent': f'blum-r1x-cardinal/{VERSION}',
            }
            if auth:
                timestamp = str(int(time.time()))
                nonce = secrets.token_urlsafe(18)
                signed = b'.'.join([
                    timestamp.encode('utf-8'),
                    nonce.encode('utf-8'),
                    method_up.encode('utf-8'),
                    path.encode('utf-8'),
                    body_bytes,
                ])
                signature = hmac.new(self.api_secret.encode('utf-8'), signed, hashlib.sha256).hexdigest().lower()
                headers.update({
                    'X-Api-Key': self.api_key,
                    'X-Timestamp': timestamp,
                    'X-Nonce': nonce,
                    'X-Signature': signature,
                    'Content-Type': 'application/json',
                })
            if idempotency_key:
                headers['Idempotency-Key'] = str(idempotency_key)[:120]

            started = time.monotonic()
            try:
                r = requests.request(method_up, url, data=body_bytes if body_bytes else None, headers=headers, timeout=timeout, proxies=self.proxies)
                _log_event(
                    'r1x_api_request',
                    method=method_up,
                    path=path,
                    status=r.status_code,
                    attempt=attempt,
                    ms=int((time.monotonic() - started) * 1000),
                )
            except (requests.Timeout, requests.ConnectionError) as e:
                last_net = e
                _log_event('r1x_network_error', level=logging.WARNING, method=method_up, path=path, attempt=attempt, error=type(e).__name__)
                if attempt < max_attempts:
                    time.sleep(min(2 * attempt + random.uniform(0, 1), 12))
                continue
            except requests.RequestException as e:
                last_net = e
                if attempt < max_attempts:
                    time.sleep(2)
                continue

            data: Optional[dict] = None
            try:
                raw = r.json()
                if isinstance(raw, dict):
                    data = raw
            except ValueError:
                data = None

            if r.status_code in (200, 201):
                if data is None:
                    raise BlumApiError(r.status_code, 'BAD_JSON', 'Некорректный JSON в ответе R1X3ZYY API')
                if data.get('ok') is False:
                    code = str(data.get('error') or data.get('code') or f'HTTP_{r.status_code}').upper()
                    msg = str(data.get('message') or data.get('detail') or '')
                    raise BlumApiError(r.status_code, code, msg, data)
                data['_http_status'] = r.status_code
                return data

            err_obj = (data or {}).get('error')
            if isinstance(err_obj, dict):
                code = str(err_obj.get('code') or f'HTTP_{r.status_code}').upper()
                msg = str(err_obj.get('message') or '')
            else:
                code = str((data or {}).get('code') or err_obj or f'HTTP_{r.status_code}').upper()
                msg = str((data or {}).get('message') or (data or {}).get('detail') or (r.text or '')[:240])

            if r.status_code == 429 or code == 'RATE_LIMITED':
                try:
                    wait = min(int(r.headers.get('Retry-After', '2')), 20)
                except Exception:
                    wait = 2 * attempt
                time.sleep(wait)
                continue

            if r.status_code >= 500:
                if attempt < max_attempts:
                    time.sleep(min(2 * attempt, 10))
                    continue

            raise BlumApiError(r.status_code, code, msg, data or {})

        if last_net is not None:
            raise BlumNetworkError(str(last_net))
        raise BlumNetworkError('Превышено число попыток запроса к R1X3ZYY Partner API')

    def health(self) -> dict:
        return self._request('GET', '/api/v1/health', auth=False, timeout=15, max_attempts=2)

    def get_balance(self) -> dict:
        return self._request('GET', '/api/v1/balance', timeout=25)

    def get_products(self) -> List[dict]:
        data = self._request('GET', '/api/v1/products', timeout=30)
        products = data.get('products')
        return products if isinstance(products, list) else []

    def create_order(self, product_code: str, quantity: int, idempotency_key: str) -> dict:
        return self._request(
            'POST',
            '/api/v1/orders',
            payload={'product_code': str(product_code), 'quantity': int(quantity)},
            idempotency_key=idempotency_key,
            timeout=60,
            max_attempts=3,
        )

    def get_order(self, order_id: Any) -> dict:
        return self._request('GET', f'/api/v1/orders/{order_id}', timeout=30, max_attempts=3)


def _get_r1x_client() -> Optional[R1xClient]:
    global r1x_client
    key = str(cfg_get('r1x_api_key') or '').strip()
    secret = str(cfg_get('r1x_api_secret') or '').strip()
    base = str(cfg_get('r1x_base_url') or R1X_DEFAULT_BASE_URL).rstrip('/')
    proxy = str(cfg_get('r1x_proxy') or '').strip()
    if not key or not secret:
        return None
    if (
        r1x_client is None
        or r1x_client.api_key != key
        or r1x_client.api_secret != secret
        or r1x_client.base_url != base
        or r1x_client.proxy_url != proxy
    ):
        r1x_client = R1xClient(key, secret, base, proxy)
    return r1x_client


def _get_r1x_catalog_cached(max_age: float = 60.0) -> List[dict]:
    client = _get_r1x_client()
    if client is None:
        return []
    now = time.time()
    if now - _r1x_catalog_cache['ts'] < max_age and _r1x_catalog_cache['items']:
        return _r1x_catalog_cache['items']
    items = client.get_products()
    _r1x_catalog_cache['ts'] = now
    _r1x_catalog_cache['items'] = items
    return items


def _r1x_product_by_code(product_code: str, max_age: float = 60.0) -> Optional[dict]:
    code = str(product_code or '').strip()
    if not code:
        return None
    for it in _get_r1x_catalog_cached(max_age=max_age):
        if str(it.get('product_code') or '').strip() == code:
            return it
    return None


def _refresh_r1x_balance() -> Optional[float]:
    global _r1x_last_balance_rub, _r1x_last_balance_usd, _r1x_last_balance_ts
    client = _get_r1x_client()
    if client is None:
        return None
    try:
        data = client.get_balance()
        bal_rub = float(data.get('balance_rub') or 0.0)
        bal_usd = data.get('balance_usd')
        _r1x_last_balance_rub = bal_rub
        _r1x_last_balance_usd = float(bal_usd) if bal_usd is not None else None
        _r1x_last_balance_ts = time.time()
        _provider_mark_ok('r1x')
        return bal_rub
    except Exception as exc:
        _provider_mark_unreachable('r1x', exc)
        raise


def _r1x_stock_info(item: Optional[dict]) -> Tuple[bool, Optional[int]]:
    if not isinstance(item, dict):
        return (False, 0)
    available = bool(item.get('available', False))
    raw_stock = item.get('stock')
    if not available:
        return (False, 0)
    if raw_stock is None:
        return (True, None)
    try:
        val = max(0, int(raw_stock))
        return (val > 0, val)
    except Exception:
        return (available, None)


from decimal import Decimal, InvalidOperation

_banca_catalog_cache = {'ts': 0.0, 'items': []}
_banca_last_balance_rub = None
_banca_last_balance_ts = 0.0
_banca_low_balance_alerted = False
_banca_lock = threading.RLock()
_banca_rate = {'GET': deque(), 'POST': deque()}
_banca_running = set()


def _reset_banca_runtime():
    global _banca_last_balance_rub, _banca_last_balance_ts, _banca_low_balance_alerted
    _banca_catalog_cache.update(ts=0.0, items=[])
    _banca_last_balance_rub = None
    _banca_last_balance_ts = 0.0
    _banca_low_balance_alerted = False
    _provider_clear_cooldown('banca')


def _banca_money(value):
    try:
        d = Decimal(str(value))
        if not d.is_finite() or d < 0 or d != d.quantize(Decimal('0.01')):
            raise ValueError
        return d.quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError):
        raise BlumNetworkError('BancaStore: неизвестный формат суммы')


def _banca_rub(obj):
    if not isinstance(obj, dict):
        raise BlumNetworkError('BancaStore: ожидался объект с валютой, получен ' + type(obj).__name__)
    if str(obj.get('currency') or '').upper() != 'RUB':
        raise BlumNetworkError('BancaStore: ожидается валюта RUB; операция остановлена')


def _banca_data(payload):
    return payload.get('data', payload) if isinstance(payload, dict) else payload


def _banca_rows(data, *keys):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in keys:
            if isinstance(data.get(k), list):
                return data[k]
    raise BlumNetworkError('BancaStore: неизвестный формат списка API')


def _banca_supplier_order(data, supplier_id):
    sid = str(supplier_id)
    if isinstance(data, dict):
        if 'status' not in data and 'state' not in data:
            for key in ('order', 'supplier_order', 'supplier_orders', 'orders', 'items', 'results', 'data'):
                if key in data and isinstance(data[key], (dict, list)):
                    return _banca_supplier_order(data[key], supplier_id)
    if isinstance(data, list):
        if not data:
            return None
        if any(not isinstance(row, dict) for row in data):
            raise BlumNetworkError(f'BancaStore: заказ {sid}: неизвестный формат списка статусов')
        matching = [row for row in data if str(row.get('id') or row.get('order_id') or row.get('supplier_order_id') or '') == sid]
        if len(matching) == 1:
            data = matching[0]
        elif len(data) == 1 and not (data[0].get('id') or data[0].get('order_id') or data[0].get('supplier_order_id')):
            data = data[0]
        else:
            raise BlumNetworkError(f'BancaStore: заказ {sid}: невозможно однозначно определить статус')
    if not isinstance(data, dict):
        raise BlumNetworkError(f'BancaStore: заказ {sid}: ожидался объект статуса, получен {type(data).__name__}')
    returned_id = data.get('id') or data.get('order_id') or data.get('supplier_order_id')
    if returned_id is not None and str(returned_id) != sid:
        raise BlumNetworkError(f'BancaStore: ответ относится к другому заказу, ожидался {sid}')
    if not (data.get('status') or data.get('state')):
        raise BlumNetworkError(f'BancaStore: заказ {sid}: в ответе отсутствует статус')
    return data


class BancaClient:
    def __init__(self, key, proxy_url=''):
        self.key = key
        self.proxy_url = str(proxy_url or '').strip()
        self.proxies = _proxy_dict(self.proxy_url)

    def request(self, method, path, body=None, params=None, idem=None):
        bucket = 'GET' if method == 'GET' else 'POST'
        limit = 110 if bucket == 'GET' else 18
        while True:
            with _banca_lock:
                q = _banca_rate[bucket]
                now = time.monotonic()
                while q and now - q[0] >= 60:
                    q.popleft()
                if len(q) < limit:
                    q.append(now)
                    break
                wait = max(0.1, 60 - (now - q[0]))
            if _stop_event.wait(wait):
                raise BlumNetworkError('BancaStore: плагин остановлен')
        headers = {'Authorization': 'Bearer ' + self.key, 'Accept': 'application/json'}
        if idem:
            headers['Idempotency-Key'] = idem
        try:
            response = requests.request(method, BANCA_BASE_URL + path, headers=headers,
                                        json=body, params=params, timeout=(8, 30), allow_redirects=False, proxies=self.proxies)
        except requests.RequestException:
            raise BlumNetworkError('BancaStore: сетевая ошибка; результат операции не подтверждён')
        if response.status_code == 429:
            try:
                retry = max(1, min(600, int(response.headers.get('Retry-After', '60'))))
            except (TypeError, ValueError):
                retry = 60
            with _banca_lock:
                _banca_rate[bucket].clear()
                _banca_rate[bucket].extend([time.monotonic() + retry - 60] * limit)
            raise BlumNetworkError(f'BancaStore: лимит запросов, повтор через {retry} сек.')
        try:
            payload = response.json()
        except ValueError:
            raise BlumNetworkError('BancaStore: API вернул не JSON; результат не подтверждён')
        if response.status_code not in (200, 201, 202):
            err = payload.get('error', {}) if isinstance(payload, dict) else {}
            code = str(err.get('code', 'unknown')) if isinstance(err, dict) else 'unknown'
            request_id = str(err.get('request_id', '')) if isinstance(err, dict) else ''
            reason = f'BancaStore: HTTP {response.status_code}, {code}' + (f' (request_id={request_id})' if request_id else '')
            if response.status_code in (400, 401, 402, 403, 404, 409, 413, 415):
                raise BlumApiError(response.status_code, 'BANCA_' + code, reason, message_ru=reason)
            raise BlumNetworkError(reason + '; результат не подтверждён')
        return response.status_code, _banca_data(payload)

    def get(self, path, params=None):
        return self.request('GET', path, params=params)[1]

    def quote(self, pid, qty):
        result = self.request('POST', '/orders/quote', {'product_id': pid, 'quantity': qty})[1]
        if not isinstance(result, dict):
            raise BlumNetworkError('BancaStore: неверная котировка')
        _banca_rub(result)
        if int(result.get('product_id', 0)) != pid or int(result.get('quantity', 0)) != qty:
            raise BlumNetworkError('BancaStore: котировка другого товара или количества')
        return _banca_money(result.get('total'))


def _get_banca_client():
    key = str(cfg_get('banca_api_key') or '').strip()
    proxy = str(cfg_get('banca_proxy') or '').strip()
    return BancaClient(key, proxy) if key else None


def _refresh_banca_balance():
    global _banca_last_balance_rub, _banca_last_balance_ts
    client = _get_banca_client()
    if not client:
        return None
    try:
        data = client.get('/me')
        _banca_rub(data)
        _banca_last_balance_rub = float(_banca_money(data.get('balance')))
        _banca_last_balance_ts = time.time()
        _provider_mark_ok('banca')
        return _banca_last_balance_rub
    except Exception as exc:
        _provider_mark_unreachable('banca', exc)
        raise


def _banca_product(row):
    if not isinstance(row, dict) or not row.get('id'):
        raise BlumNetworkError('BancaStore: некорректная карточка товара')
    _banca_rub(row)
    if not isinstance(row.get('available'), bool) or 'available_quantity' not in row:
        raise BlumNetworkError('BancaStore: неизвестный формат остатка')
    stock = row['available_quantity']
    if stock is not None:
        stock = max(0, int(stock))
    return dict(row, id=int(row['id']), title=str(row.get('name') or row.get('title') or f"Товар {row['id']}"),
                price=float(_banca_money(row.get('price'))), in_stock=row['available'], stock=stock,
                min_quantity=max(1, int(row.get('min_quantity') or 1)),
                max_quantity=min(5000, int(row.get('max_quantity') or 99)))


def _get_banca_catalog_cached(max_age=60.0):
    client = _get_banca_client()
    if not client:
        raise BlumNetworkError('BancaStore: API-ключ не задан')
    with _banca_lock:
        if max_age > 0 and time.time() - _banca_catalog_cache['ts'] < max_age:
            return list(_banca_catalog_cache['items'])
    items, seen = [], set()
    for offset in range(0, 100000, 100):
        page = _banca_rows(client.get('/products', {'limit': 100, 'offset': offset}), 'items', 'products', 'results')
        for row in page:
            item = _banca_product(row)
            if item['id'] in seen:
                raise BlumNetworkError('BancaStore: повтор страницы каталога')
            seen.add(item['id'])
            items.append(item)
        if len(page) < 100:
            break
    else:
        raise BlumNetworkError('BancaStore: превышен предел страниц каталога')
    with _banca_lock:
        _banca_catalog_cache.update(ts=time.time(), items=items)
    return items


def _banca_product_by_id(pid, max_age=60.0):
    if pid <= 0:
        return None
    return next((i for i in _get_banca_catalog_cached(max_age) if i['id'] == pid), None)


def _banca_stock(item, qty=1):
    if item is None:
        return False, 0
    if not item['min_quantity'] <= qty <= item['max_quantity']:
        return False, 0
    return _product_stock_info(item)


def _banca_checkpoint(od, **changes):
    with _orders_lock:
        if _pending.get(str(od['order_id'])) is not od:
            raise BlumNetworkError('BancaStore: заказ больше не активен')
        od.update(changes)
        _atomic_write_json(Path(PENDING_FILE), _pending)
        _atomic_write_json(Path(PENDING_FILE + '.bak'), _pending)


def _banca_delivery_values(obj):
    if isinstance(obj, str):
        return [v for x in obj.splitlines() if (v := _clean_goods_value(x))]
    if isinstance(obj, list):
        result = []
        for entry in obj:
            vals = _banca_delivery_values(entry)
            if not vals:
                raise BlumNetworkError('BancaStore: неизвестная структура позиции выдачи')
            result.extend(vals)
        return result
    if isinstance(obj, dict):
        for key in ('delivery', 'delivery_text', 'delivered_items', 'content', 'value', 'goods', 'items', 'codes', 'payload'):
            if key in obj and obj[key] not in (None, '', []):
                return _banca_delivery_values(obj[key])
        for key in ('purchase', 'receipt'):
            if isinstance(obj.get(key), dict):
                return _banca_delivery_values(obj[key])
    return []


def _fulfill_banca_order(od):
    client = _get_banca_client()
    if not client:
        raise BlumNetworkError('BancaStore: API-ключ не задан')
    pid, qty = int(od['product_id']), int(od['qty'])
    account = client.get('/me')
    _banca_rub(account)
    account_id = str(account.get('telegram_id') or '')
    if not account_id:
        raise BlumNetworkError('BancaStore: не удалось определить аккаунт API')
    body = od.get('banca_body')
    if body and str(od.get('banca_account_id')) != account_id:
        raise BlumNetworkError('BancaStore: API-ключ относится к другому аккаунту; повтор заблокирован')
    if not body:
        if not 1 <= qty <= min(5000, int(cfg_get('max_order_qty') or 50)):
            raise BlumApiError(0, 'QTY_LIMIT', 'BancaStore: лимит количества')
        item = _banca_product_by_id(pid, max_age=0)
        if not item:
            raise BlumApiError(404, 'PRODUCT_NOT_FOUND', 'BancaStore: товар не найден', message_ru='BancaStore: товар не найден')
        ok, stock = _banca_stock(item, qty)
        if not ok or (stock is not None and stock < qty):
            raise BlumApiError(409, 'OUT_OF_STOCK', 'BancaStore: нет нужного количества', message_ru='BancaStore: нет нужного количества')
        total = client.quote(pid, qty)
        if cfg_get('loss_protection'):
            revenue = _banca_money(od.get('price_rub'))
            if str(od.get('currency') or '').lower() not in ('', 'rub', '₽') or revenue <= 0:
                raise BlumNetworkError('BancaStore: не удалось проверить рублёвую цену продажи')
            margin = Decimal(str(cfg_get('loss_min_margin_percent') or 0))
            if revenue < total * (1 + margin / 100):
                raise BlumApiError(0, 'LOSS_BLOCK', f'BancaStore: закупка {total} ₽, продажа {revenue} ₽')
        if _banca_money(account.get('balance')) < total:
            raise BlumApiError(402, 'INSUFFICIENT_BALANCE', 'BancaStore: недостаточно средств', message_ru='BancaStore: недостаточно средств')
        body = {'product_id': pid, 'quantity': qty, 'expected_total': str(total)}
        key_material = f'{account_id}:{od["order_id"]}:{int(od.get("banca_quote_generation") or 0)}'
        idem = 'fp-banca-' + hashlib.sha256(key_material.encode()).hexdigest()
        _banca_checkpoint(od, banca_body=body, banca_key=idem,
                          banca_account_id=account_id, cost_rub=float(total))
    result = od.get('banca_result')
    if result is None:
        try:
            status, result = client.request('POST', '/orders', body, idem=od['banca_key'])
        except BlumApiError as exc:
            if exc.http == 409 and exc.code == 'BANCA_PRICE_CHANGED':
                _banca_checkpoint(od, banca_body=None, banca_key=None, cost_rub=0.0, banca_quote_generation=int(od.get('banca_quote_generation') or 0)+1)
            raise BlumNetworkError(str(exc))
        if not isinstance(result, dict):
            raise BlumNetworkError('BancaStore: неизвестный формат ответа покупки')
        _banca_checkpoint(od, banca_result=result, banca_http=status)
        _banca_catalog_cache['ts'] = 0.0
        _reset_banca_balance_only()
    if not isinstance(result, dict):
        raise BlumNetworkError('BancaStore: неизвестный формат сохранённого ответа покупки; повторное списание заблокировано')
    suppliers = result.get('supplier_orders') or []
    items = result.get('items') or []
    values = []
    if suppliers:
        if not isinstance(suppliers, list):
            raise BlumNetworkError('BancaStore: неизвестный формат supplier_orders')
        purchase_ids = []
        waiting = False
        for entry in suppliers:
            if not isinstance(entry, dict):
                raise BlumNetworkError('BancaStore: неизвестный формат API-заказа')
            sid = int(entry.get('id') or entry.get('order_id') or 0)
            if sid <= 0:
                raise BlumNetworkError('BancaStore: отсутствует ID API-заказа')
            raw_order = client.get(f'/supplier-orders/{sid}')
            order = _banca_supplier_order(raw_order, sid)
            if order is None:
                _log_event('banca_supplier_poll', order_id=od.get('order_id'), supplier_id=sid, state='not_visible_yet')
                waiting = True
                continue
            state = str(order.get('status') or order.get('state') or '').strip().lower()
            _log_event('banca_supplier_poll', order_id=od.get('order_id'), supplier_id=sid, state=state)
            if state in ('queued', 'submitting', 'waiting', 'pending', 'processing', 'in_progress'):
                waiting = True
                continue
            if state != 'delivered':
                raise BlumNetworkError(f'BancaStore: заказ {sid}, статус {state or "неизвестен"}; нужна проверка')
            ids = order.get('purchase_ids')
            if ids is None or ids == []:
                waiting = True
                continue
            if not isinstance(ids, list):
                raise BlumNetworkError(f'BancaStore: заказ {sid}: неверный формат purchase_ids')
            try:
                parsed_ids = [int(x) for x in ids if not isinstance(x, bool)]
                if len(parsed_ids) != len(ids) or any(x <= 0 for x in parsed_ids):
                    raise ValueError
            except (TypeError, ValueError):
                raise BlumNetworkError(f'BancaStore: заказ {sid}: некорректные purchase_ids')
            purchase_ids.extend(parsed_ids)
        if waiting:
            return {'status': 'waiting'}
        for purchase_id in dict.fromkeys(purchase_ids):
            receipt = client.get(f'/me/purchases/{purchase_id}')
            if receipt is None or receipt == []:
                return {'status': 'waiting'}
            vals = _banca_delivery_values(receipt)
            if not vals:
                raise BlumNetworkError(f'BancaStore: чек {purchase_id} без распознанной выдачи')
            values.extend(vals)
    elif int(od.get('banca_http') or 0) == 202:
        raise BlumNetworkError('BancaStore: ответ 202 без ID заказов')
    if items:
        values.extend(_banca_delivery_values(items))
    if len(values) != qty or any(not v for v in values):
        raise BlumNetworkError(f'BancaStore: распознано {len(values)} позиций из {qty}; выдача остановлена')
    return {'status': 'ready', 'values': values, 'cost_rub': float(_banca_money(body['expected_total'])), 'instruction': ''}


def _reset_banca_balance_only():
    global _banca_last_balance_ts, _banca_last_balance_rub
    _banca_last_balance_ts = 0.0
    _banca_last_balance_rub = None


def _resume_banca_waiting():
    if not cfg_get('plugin_enabled'):
        return
    with _orders_lock:
        due = [oid for oid, od in _pending.items() if od.get('step') == 'banca_waiting'
               and not _order_error_hold(od)
               and time.time() >= float(od.get('banca_next_poll') or 0) and oid not in _banca_running]
    for oid in due[:10]:
        threading.Thread(target=process_order, args=(oid,), daemon=True).start()


_gord_catalog_cache: Dict[str, Any] = {'ts': 0.0, 'items': []}
_gord_last_balance_rub: Optional[float] = None
_gord_last_balance_ts: float = 0.0
_gord_lock = threading.RLock()


def _reset_gord_runtime():
    global _gord_last_balance_rub, _gord_last_balance_ts
    with _gord_lock:
        _gord_catalog_cache.update(ts=0.0, items=[])
        _gord_last_balance_rub = None
        _gord_last_balance_ts = 0.0
    _provider_clear_cooldown('gord')


class GordClient:
    def __init__(self, key: str, base_url: str = GORD_BASE_URL, proxy_url: str = ''):
        self.key = str(key or '').strip()
        self.base_url = str(base_url or GORD_BASE_URL).rstrip('/')
        self.proxy_url = str(proxy_url or '').strip()
        self.proxies = _proxy_dict(self.proxy_url)

    def request(self, method: str, path: str, body=None, params=None, idem: Optional[str] = None, timeout: Tuple[int, int] = (8, 30)):
        headers = {'X-API-Key': self.key, 'Accept': 'application/json'}
        if idem:
            headers['Idempotency-Key'] = str(idem)
        try:
            response = requests.request(
                method, self.base_url + path, headers=headers,
                json=body, params=params, timeout=timeout, allow_redirects=False, proxies=self.proxies,
            )
        except requests.RequestException as exc:
            raise BlumNetworkError(f'Gord Store: сетевая ошибка ({str(exc)[:120]})')
        try:
            payload = response.json()
        except ValueError:
            raise BlumNetworkError(f'Gord Store: HTTP {response.status_code}, не JSON')
        if response.status_code not in (200, 201, 202):
            msg = ''
            if isinstance(payload, dict):
                err = payload.get('error') or payload.get('detail') or payload.get('message') or ''
                msg = err.get('message') if isinstance(err, dict) else str(err)
            reason = f'Gord Store: HTTP {response.status_code}' + (f' ({msg[:140]})' if msg else '')
            if response.status_code in (400, 401, 402, 403, 404, 409, 422):
                raise BlumApiError(response.status_code, 'GORD_ERROR', reason, message_ru=reason)
            raise BlumNetworkError(reason)
        return payload

    def get(self, path: str, params=None):
        return self.request('GET', path, params=params)


def _get_gord_client() -> Optional[GordClient]:
    key = str(cfg_get('gord_api_key') or '').strip()
    proxy = str(cfg_get('gord_proxy') or '').strip()
    return GordClient(key, GORD_BASE_URL, proxy) if key else None


def _parse_balance_rub(data: Any) -> float:
    if isinstance(data, (int, float)):
        return float(data)
    if isinstance(data, dict):
        inner = data.get('data') if isinstance(data.get('data'), dict) else data
        for key in ('balance_rub', 'rub', 'balance', 'available', 'amount'):
            val = inner.get(key)
            if val is not None and not isinstance(val, (dict, list, bool)):
                try:
                    return float(str(val).replace(',', '.'))
                except Exception:
                    pass
        if isinstance(inner.get('balances'), dict):
            for key in ('RUB', 'rub'):
                val = inner['balances'].get(key)
                if val is not None:
                    return float(str(val).replace(',', '.'))
    raise BlumNetworkError('Не удалось распознать баланс')


def _refresh_gord_balance() -> Optional[float]:
    global _gord_last_balance_rub, _gord_last_balance_ts
    client = _get_gord_client()
    if not client:
        return None
    try:
        data = client.get('/balance')
        _gord_last_balance_rub = _parse_balance_rub(data)
        _gord_last_balance_ts = time.time()
        _provider_mark_ok('gord')
        return _gord_last_balance_rub
    except Exception as exc:
        _provider_mark_unreachable('gord', exc)
        raise


def _normalize_gord_items(raw: Any) -> List[Dict[str, Any]]:
    rows = []
    def _collect(obj, cat_name=''):
        if isinstance(obj, list):
            for entry in obj:
                _collect(entry, cat_name)
        elif isinstance(obj, dict):
            if 'categories' in obj and isinstance(obj['categories'], list):
                for cat in obj['categories']:
                    if isinstance(cat, dict):
                        cname = str(cat.get('name') or cat.get('title') or cat_name or 'Gord Store').strip()
                        _collect(cat.get('items') or cat.get('products') or [], cname)
                return
            for key in ('items', 'products', 'data', 'results'):
                if isinstance(obj.get(key), list):
                    _collect(obj[key], str(obj.get('name') or cat_name or ''))
                    return
            if obj.get('id') is not None or obj.get('item_id') is not None:
                pid = int(obj.get('id') if obj.get('id') is not None else obj.get('item_id'))
                price = obj.get('price_rub')
                if price is None:
                    price = obj.get('price')
                if price is None and obj.get('price_minor') is not None:
                    price = float(obj['price_minor']) / 100.0
                stock_raw = obj.get('available_quantity')
                if stock_raw is None:
                    stock_raw = obj.get('stock', obj.get('quantity'))
                stock = None if stock_raw is None else max(0, int(stock_raw))
                in_stock = bool(obj.get('available', True)) if stock is None else (stock > 0)
                rows.append({
                    'id': pid,
                    'title': str(obj.get('name') or obj.get('title') or f'Товар #{pid}').strip(),
                    'category': str(obj.get('category') or cat_name or 'Gord Store').strip(),
                    'price': float(price or 0.0),
                    'stock': stock,
                    'in_stock': in_stock,
                    'raw': obj,
                })
    _collect(raw)
    seen = set()
    uniq = []
    for r in rows:
        if r['id'] not in seen:
            seen.add(r['id'])
            uniq.append(r)
    return uniq


def _get_gord_catalog_cached(max_age: float = 60.0) -> List[Dict[str, Any]]:
    client = _get_gord_client()
    if not client:
        raise BlumNetworkError('Gord Store: API-ключ не задан')
    with _gord_lock:
        if max_age > 0 and time.time() - _gord_catalog_cache['ts'] < max_age:
            return list(_gord_catalog_cache['items'])
    try:
        raw = client.get('/catalog', {'currency': 'RUB'})
    except Exception:
        raw = client.get('/catalog/ids', {'currency': 'RUB'})
    items = _normalize_gord_items(raw)
    with _gord_lock:
        _gord_catalog_cache.update(ts=time.time(), items=items)
    return items


def _gord_product_by_id(pid: int, max_age: float = 60.0) -> Optional[Dict[str, Any]]:
    if int(pid or 0) <= 0:
        return None
    return next((i for i in _get_gord_catalog_cached(max_age) if int(i['id']) == int(pid)), None)


def _gord_stock(item: Optional[Dict[str, Any]], qty: int = 1) -> Tuple[bool, Optional[int]]:
    if item is None:
        return False, 0
    return _product_stock_info(item)


def _fulfill_gord_order(od: Dict[str, Any]) -> Dict[str, Any]:
    client = _get_gord_client()
    if not client:
        raise BlumApiError(0, 'NO_API_KEY', 'Gord Store: API-ключ не задан', message_ru='Gord Store: API-ключ не задан')
    pid = int(od['product_id'])
    qty = int(od.get('qty', 1) or 1)
    max_qty = max(1, int(cfg_get('max_order_qty') or 50))
    if qty > max_qty:
        raise BlumApiError(0, 'QTY_LIMIT', f'Gord Store: запрошено {qty} шт., лимит {max_qty} шт.')
    item = _gord_product_by_id(pid, max_age=0.0)
    if not item:
        raise BlumApiError(404, 'PRODUCT_NOT_FOUND', 'Gord Store: товар не найден', message_ru='Gord Store: товар не найден')
    ok, stock = _gord_stock(item, qty)
    if not ok or (stock is not None and stock < qty):
        raise BlumApiError(409, 'OUT_OF_STOCK', 'Gord Store: нет нужного количества', message_ru='Gord Store: нет нужного количества')
    est_cost = round(float(item.get('price') or 0.0) * qty, 2)
    if cfg_get('loss_protection') and est_cost > 0:
        rev = float(od.get('price_rub') or 0.0)
        margin = float(cfg_get('loss_min_margin_percent') or 0.0)
        if str(od.get('currency') or '').lower() in ('', 'rub', '₽') and rev > 0 and rev < est_cost * (1.0 + margin / 100.0):
            raise BlumApiError(0, 'LOSS_BLOCK', f'Gord Store: закупка {est_cost:.2f} ₽, продажа {rev:.2f} ₽')
    idem = od.get('gord_idem') or ('fp-gord-' + hashlib.sha256(f'{od["order_id"]}:{pid}:{qty}'.encode()).hexdigest()[:32])
    with _orders_lock:
        od['gord_idem'] = idem
        _save_orders_state()
    res = client.request('POST', '/purchases', {'item_id': pid, 'quantity': qty, 'currency': 'RUB'}, idem=idem, timeout=(10, 60))
    data = res.get('data') if isinstance(res, dict) and isinstance(res.get('data'), dict) else res
    values = _banca_delivery_values(data)
    if not values and isinstance(data, dict):
        purchase_id = data.get('purchase_id') or data.get('id')
        if purchase_id:
            detail = client.get(f'/purchases/{purchase_id}')
            values = _banca_delivery_values(detail)
    if not values:
        raise BlumNetworkError('Gord Store: покупка выполнена, но выдача не распознана; проверьте заказ вручную')
    cost_rub = est_cost
    if isinstance(data, dict):
        for k in ('total_rub', 'total_price', 'price_rub', 'amount', 'cost'):
            if data.get(k) is not None:
                try:
                    cost_rub = float(str(data[k]).replace(',', '.'))
                    break
                except Exception:
                    pass
    _gord_catalog_cache['ts'] = 0.0
    return {'status': 'ready', 'values': values, 'cost_rub': cost_rub, 'instruction': ''}


_snow_catalog_cache: Dict[str, Any] = {'ts': 0.0, 'items': []}
_snow_last_balance_rub: Optional[float] = None
_snow_last_balance_ts: float = 0.0
_snow_lock = threading.RLock()


def _reset_snow_runtime():
    global _snow_last_balance_rub, _snow_last_balance_ts
    with _snow_lock:
        _snow_catalog_cache.update(ts=0.0, items=[])
        _snow_last_balance_rub = None
        _snow_last_balance_ts = 0.0
    _provider_clear_cooldown('snow')


class SnowClient:
    def __init__(self, key: str, base_url: str = SNOW_BASE_URL, proxy_url: str = ''):
        self.key = str(key or '').strip()
        base = str(base_url or SNOW_BASE_URL).strip().rstrip('/')
        if not base.endswith('/api/v1'):
            base = base + '/api/v1'
        self.base_url = base
        self.proxy_url = str(proxy_url or '').strip()
        self.proxies = _proxy_dict(self.proxy_url)

    def request(self, method: str, path: str, body=None, params=None, idem: Optional[str] = None, timeout: Tuple[int, int] = (8, 45)):
        headers = {'X-API-Key': self.key, 'Accept': 'application/json'}
        if idem:
            headers['Idempotency-Key'] = str(idem)
        try:
            response = requests.request(
                method, self.base_url + path, headers=headers,
                json=body, params=params, timeout=timeout, allow_redirects=False, proxies=self.proxies,
            )
        except requests.RequestException as exc:
            raise BlumNetworkError(f'Snow Shop: нет связи с магазином ({str(exc)[:120]})')
        try:
            payload = response.json()
        except ValueError:
            raise BlumNetworkError(f'Snow Shop: HTTP {response.status_code}, не JSON')
        if response.status_code not in (200, 201, 202):
            msg = ''
            if isinstance(payload, dict):
                msg = str(payload.get('message') or payload.get('error') or payload.get('detail') or '')
            reason = f'Snow Shop: HTTP {response.status_code}' + (f' ({msg[:140]})' if msg else '')
            if response.status_code in (400, 401, 402, 403, 404, 409, 422):
                raise BlumApiError(response.status_code, 'SNOW_ERROR', reason, message_ru=reason)
            raise BlumNetworkError(reason)
        return response.status_code, payload

    def get(self, path: str, params=None):
        return self.request('GET', path, params=params)[1]


def _get_snow_client() -> Optional[SnowClient]:
    key = str(cfg_get('snow_api_key') or '').strip()
    base = str(cfg_get('snow_base_url') or SNOW_BASE_URL).strip()
    proxy = str(cfg_get('snow_proxy') or '').strip()
    return SnowClient(key, base, proxy) if key else None


def _refresh_snow_balance() -> Optional[float]:
    global _snow_last_balance_rub, _snow_last_balance_ts
    client = _get_snow_client()
    if not client:
        return None
    try:
        data = client.get('/me')
        _snow_last_balance_rub = _parse_balance_rub(data)
        _snow_last_balance_ts = time.time()
        _provider_mark_ok('snow')
        return _snow_last_balance_rub
    except Exception as exc:
        _provider_mark_unreachable('snow', exc)
        raise


def _normalize_snow_items(raw: Any) -> List[Dict[str, Any]]:
    rows = []
    def _collect(obj, cat_name=''):
        if isinstance(obj, list):
            for entry in obj:
                _collect(entry, cat_name)
        elif isinstance(obj, dict):
            if 'categories' in obj and isinstance(obj['categories'], list):
                for cat in obj['categories']:
                    if isinstance(cat, dict):
                        cname = str(cat.get('name') or cat.get('title') or cat_name or 'Snow Shop').strip()
                        _collect(cat.get('products') or cat.get('items') or [], cname)
                return
            for key in ('products', 'items', 'data', 'results'):
                if isinstance(obj.get(key), list):
                    _collect(obj[key], str(obj.get('name') or cat_name or ''))
                    return
            if obj.get('id') is not None or obj.get('product_id') is not None:
                pid = int(obj.get('id') if obj.get('id') is not None else obj.get('product_id'))
                price = obj.get('price') if obj.get('price') is not None else obj.get('price_rub', 0.0)
                stock_raw = obj.get('stock')
                if stock_raw is None:
                    stock_raw = obj.get('available_quantity', obj.get('in_stock'))
                stock = None if stock_raw is None or isinstance(stock_raw, bool) else max(0, int(stock_raw))
                in_stock = bool(stock_raw) if isinstance(stock_raw, bool) else (True if stock is None else stock > 0)
                rows.append({
                    'id': pid,
                    'title': str(obj.get('name') or obj.get('title') or f'Товар #{pid}').strip(),
                    'category': str(obj.get('category') or cat_name or 'Snow Shop').strip(),
                    'price': float(price or 0.0),
                    'stock': stock,
                    'in_stock': in_stock,
                    'raw': obj,
                })
    _collect(raw)
    seen = set()
    uniq = []
    for r in rows:
        if r['id'] not in seen:
            seen.add(r['id'])
            uniq.append(r)
    return uniq


def _get_snow_catalog_cached(max_age: float = 60.0) -> List[Dict[str, Any]]:
    client = _get_snow_client()
    if not client:
        raise BlumNetworkError('Snow Shop: API-ключ не задан')
    with _snow_lock:
        if max_age > 0 and time.time() - _snow_catalog_cache['ts'] < max_age:
            return list(_snow_catalog_cache['items'])
    raw = client.get('/catalog')
    items = _normalize_snow_items(raw)
    with _snow_lock:
        _snow_catalog_cache.update(ts=time.time(), items=items)
    return items


def _snow_product_by_id(pid: int, max_age: float = 60.0) -> Optional[Dict[str, Any]]:
    if int(pid or 0) <= 0:
        return None
    return next((i for i in _get_snow_catalog_cached(max_age) if int(i['id']) == int(pid)), None)


def _snow_stock(item: Optional[Dict[str, Any]], qty: int = 1) -> Tuple[bool, Optional[int]]:
    if item is None:
        return False, 0
    return _product_stock_info(item)


def _fulfill_snow_order(od: Dict[str, Any]) -> Dict[str, Any]:
    client = _get_snow_client()
    if not client:
        raise BlumApiError(0, 'NO_API_KEY', 'Snow Shop: API-ключ не задан', message_ru='Snow Shop: API-ключ не задан')
    pid = int(od['product_id'])
    qty = int(od.get('qty', 1) or 1)
    max_qty = max(1, int(cfg_get('max_order_qty') or 50))
    if qty > max_qty:
        raise BlumApiError(0, 'QTY_LIMIT', f'Snow Shop: запрошено {qty} шт., лимит {max_qty} шт.')
    item = _snow_product_by_id(pid, max_age=0.0)
    if not item:
        raise BlumApiError(404, 'PRODUCT_NOT_FOUND', 'Snow Shop: товар не найден', message_ru='Snow Shop: товар не найден')
    ok, stock = _snow_stock(item, qty)
    if not ok or (stock is not None and stock < qty):
        raise BlumApiError(409, 'OUT_OF_STOCK', 'Snow Shop: нет нужного количества', message_ru='Snow Shop: нет нужного количества')
    est_cost = round(float(item.get('price') or 0.0) * qty, 2)
    if cfg_get('loss_protection') and est_cost > 0:
        rev = float(od.get('price_rub') or 0.0)
        margin = float(cfg_get('loss_min_margin_percent') or 0.0)
        if str(od.get('currency') or '').lower() in ('', 'rub', '₽') and rev > 0 and rev < est_cost * (1.0 + margin / 100.0):
            raise BlumApiError(0, 'LOSS_BLOCK', f'Snow Shop: закупка {est_cost:.2f} ₽, продажа {rev:.2f} ₽')
    idem = od.get('snow_idem') or ('fp-snow-' + hashlib.sha256(f'{od["order_id"]}:{pid}:{qty}'.encode()).hexdigest()[:32])
    with _orders_lock:
        od['snow_idem'] = idem
        _save_orders_state()
    status_code, data = client.request('POST', '/orders', {'product_id': pid, 'quantity': qty}, idem=idem, timeout=(10, 90))
    if isinstance(data, dict) and isinstance(data.get('data'), dict):
        data = data['data']
    snow_oid = data.get('order_id') or data.get('id') if isinstance(data, dict) else None
    values = _banca_delivery_values(data)
    if not values and snow_oid:
        deadline = time.time() + ORDER_POLL_MAX_SEC
        while time.time() < deadline:
            if _stop_event.wait(3.0):
                raise BlumNetworkError('Snow Shop: плагин остановлен')
            order_data = client.get(f'/orders/{snow_oid}')
            if isinstance(order_data, dict) and isinstance(order_data.get('data'), dict):
                order_data = order_data['data']
            st = str((order_data or {}).get('status') or '').strip().lower()
            if st == 'refunded':
                raise BlumApiError(409, 'SNOW_REFUNDED', 'Snow Shop: магазин вернул деньги — товар не выдан')
            if st in ('failed', 'cancelled', 'canceled'):
                raise BlumApiError(409, 'SNOW_FAILED', f'Snow Shop: заказ отменён ({st})')
            values = _banca_delivery_values(order_data)
            if st == 'completed' or values:
                data = order_data
                break
    if not values:
        raise BlumNetworkError('Snow Shop: магазин не выдал товар за отведённое время')
    cost_rub = est_cost
    if isinstance(data, dict):
        for k in ('total_price', 'total_rub', 'price_rub', 'amount', 'cost'):
            if data.get(k) is not None:
                try:
                    cost_rub = float(str(data[k]).replace(',', '.'))
                    break
                except Exception:
                    pass
    _snow_catalog_cache['ts'] = 0.0
    instruction = str(data.get('instruction') or '') if isinstance(data, dict) else ''
    return {'status': 'ready', 'values': values, 'cost_rub': cost_rub, 'instruction': instruction}


_utcv_catalog_cache: Dict[str, Any] = {'ts': 0.0, 'items': []}
_utcv_last_balance_rub: Optional[float] = None
_utcv_last_balance_ts: float = 0.0
_utcv_lock = threading.RLock()


def _reset_utcv_runtime():
    global _utcv_last_balance_rub, _utcv_last_balance_ts
    with _utcv_lock:
        _utcv_catalog_cache.update(ts=0.0, items=[])
        _utcv_last_balance_rub = None
        _utcv_last_balance_ts = 0.0
    _provider_clear_cooldown('utcv')


class UtcvClient:
    def __init__(self, key: str, base_url: str = UTCV_BASE_URL, proxy_url: str = ''):
        self.key = str(key or '').strip()
        base = str(base_url or UTCV_BASE_URL).strip().rstrip('/')
        if not base.endswith('/api/v1'):
            base = base + '/api/v1'
        self.base_url = base
        self.proxy_url = str(proxy_url or '').strip()
        self.proxies = _proxy_dict(self.proxy_url)

    def request(self, method: str, path: str, body=None, params=None, timeout: Tuple[int, int] = (8, 60)):
        headers = {'Authorization': f'Bearer {self.key}', 'Accept': 'application/json'}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        try:
            response = requests.request(
                method, self.base_url + path, headers=headers,
                json=body, params=params, timeout=timeout, allow_redirects=False, proxies=self.proxies,
            )
        except requests.RequestException as exc:
            raise BlumNetworkError(f'utcv shop: нет связи с магазином ({str(exc)[:120]})')
        try:
            payload = response.json()
        except ValueError:
            raise BlumNetworkError(f'utcv shop: HTTP {response.status_code}, не JSON')
        if response.status_code not in (200, 201, 202):
            code = 'UTCV_ERROR'
            msg = ''
            if isinstance(payload, dict):
                err = payload.get('error')
                if isinstance(err, dict):
                    code = str(err.get('code') or code)
                    msg = str(err.get('message') or '')
                else:
                    msg = str(payload.get('message') or payload.get('detail') or err or '')
            reason = f'utcv shop: HTTP {response.status_code}' + (f' ({msg[:140]})' if msg else '')
            if response.status_code in (400, 401, 402, 403, 404, 409, 422):
                raise BlumApiError(response.status_code, code, reason, message_ru=reason)
            raise BlumNetworkError(reason)
        return response.status_code, payload

    def get(self, path: str, params=None):
        return self.request('GET', path, params=params)[1]


def _get_utcv_client() -> Optional[UtcvClient]:
    key = str(cfg_get('utcv_api_key') or '').strip()
    base = str(cfg_get('utcv_base_url') or UTCV_BASE_URL).strip()
    proxy = str(cfg_get('utcv_proxy') or '').strip()
    return UtcvClient(key, base, proxy) if key else None


def _parse_utcv_balance_rub(data: Any) -> float:
    if isinstance(data, dict) and data.get('amount') is not None:
        return round(float(data['amount']) / 100.0, 2)
    return _parse_balance_rub(data)


def _refresh_utcv_balance() -> Optional[float]:
    global _utcv_last_balance_rub, _utcv_last_balance_ts
    client = _get_utcv_client()
    if not client:
        return None
    try:
        data = client.get('/balance')
        _utcv_last_balance_rub = _parse_utcv_balance_rub(data)
        _utcv_last_balance_ts = time.time()
        _provider_mark_ok('utcv')
        return _utcv_last_balance_rub
    except Exception as exc:
        _provider_mark_unreachable('utcv', exc)
        raise


def _normalize_utcv_products(raw_products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    seen = set()
    for p in raw_products:
        if not isinstance(p, dict):
            continue
        pid = str(p.get('id') or '').strip()
        if not pid:
            continue
        ptitle = str(p.get('title') or f'Товар {pid}').strip()
        pcat = str(p.get('category') or 'utcv shop').strip() or 'utcv shop'
        auto_del = bool(p.get('automatic_delivery', True))
        variants = p.get('variants') if isinstance(p.get('variants'), list) else []
        for v in variants:
            if not isinstance(v, dict):
                continue
            vid = str(v.get('id') or '').strip()
            if not vid or vid in seen:
                continue
            seen.add(vid)
            vlabel = str(v.get('label') or '').strip()
            if vlabel and len(variants) > 1:
                full_title = f'{ptitle} — {vlabel}'
            elif vlabel and vlabel.lower() not in ptitle.lower():
                full_title = f'{ptitle} ({vlabel})'
            else:
                full_title = ptitle
            amt_kop = v.get('amount')
            price_rub = round(float(amt_kop) / 100.0, 2) if amt_kop is not None else 0.0
            stock_raw = v.get('stock')
            stock = None if stock_raw is None else max(0, int(stock_raw))
            in_stock = True if stock is None else stock > 0
            rows.append({
                'id': vid,
                'product_id': pid,
                'variant_id': vid,
                'title': full_title,
                'category': pcat,
                'price': price_rub,
                'amount_kop': int(amt_kop) if amt_kop is not None else None,
                'stock': stock,
                'in_stock': in_stock,
                'requirements': list(v.get('requirements') or []),
                'automatic_delivery': auto_del,
                'raw': p,
                'raw_variant': v,
            })
    return rows


def _get_utcv_catalog_cached(max_age: float = 60.0) -> List[Dict[str, Any]]:
    client = _get_utcv_client()
    if not client:
        raise BlumNetworkError('utcv shop: API-ключ не задан')
    with _utcv_lock:
        if max_age > 0 and time.time() - _utcv_catalog_cache['ts'] < max_age:
            return list(_utcv_catalog_cache['items'])
    all_products: List[Dict[str, Any]] = []
    cursor = None
    offset = 0
    for _ in range(25):
        params: Dict[str, Any] = {'limit': 100}
        if cursor:
            params['cursor'] = cursor
            params['offset'] = 0
        else:
            params['offset'] = offset
        page = client.get('/products', params=params)
        batch = page.get('items') if isinstance(page, dict) else []
        if not isinstance(batch, list) or not batch:
            break
        all_products.extend(batch)
        next_cursor = page.get('next_cursor') if isinstance(page, dict) else None
        next_offset = page.get('next_offset') if isinstance(page, dict) else None
        if next_cursor:
            cursor = str(next_cursor)
        elif next_offset is not None and int(next_offset) > offset:
            offset = int(next_offset)
        else:
            break
    items = _normalize_utcv_products(all_products)
    with _utcv_lock:
        _utcv_catalog_cache.update(ts=time.time(), items=items)
    return items


def _utcv_product_by_id(item_id: Any, max_age: float = 60.0) -> Optional[Dict[str, Any]]:
    key = str(item_id or '').strip()
    if not key:
        return None
    items = _get_utcv_catalog_cached(max_age)
    for it in items:
        if it['id'] == key or it['variant_id'] == key or it['product_id'] == key or f"{it['product_id']}::{it['variant_id']}" == key:
            return it
    return None


def _utcv_stock(item: Optional[Dict[str, Any]], qty: int = 1) -> Tuple[bool, Optional[int]]:
    if item is None:
        return False, 0
    return _product_stock_info(item)


def _utcv_delivery_values(delivery: Any, client: Optional[UtcvClient] = None, order_id: str = '') -> List[str]:
    values: List[str] = []
    if isinstance(delivery, dict):
        text = str(delivery.get('text') or '').strip()
        if text:
            values.append(text)
        details = delivery.get('details')
        if isinstance(details, dict):
            login = str(details.get('login') or '').strip()
            pwd = str(details.get('password') or '').strip()
            phone = str(details.get('phone') or '').strip()
            parts = []
            if login and pwd:
                parts.append(f'{login}:{pwd}')
            elif login:
                parts.append(f'Логин: {login}')
            if phone:
                parts.append(f'Телефон: {phone}')
            for k in ('authKey', 'userId', 'dcId'):
                if details.get(k) is not None and str(details.get(k)).strip():
                    parts.append(f'{k}: {details.get(k)}')
            if parts:
                values.append('\n'.join(parts))
        if not values and delivery.get('has_files') and client and order_id:
            try:
                fobj = client.get(f'/orders/{order_id}/files')
                if isinstance(fobj, dict) and fobj.get('content'):
                    raw_bytes = base64.b64decode(str(fobj['content']))
                    decoded = raw_bytes.decode('utf-8', errors='replace').strip()
                    if decoded:
                        values.append(decoded)
            except Exception:
                pass
    return values


def _fulfill_utcv_order(od: Dict[str, Any]) -> Dict[str, Any]:
    client = _get_utcv_client()
    if not client:
        raise BlumApiError(0, 'NO_API_KEY', 'utcv shop: API-ключ не задан', message_ru='utcv shop: API-ключ не задан')
    item_key = str(od.get('product_id') or '').strip()
    qty = int(od.get('qty', 1) or 1)
    max_qty = max(1, int(cfg_get('max_order_qty') or 50))
    if qty > max_qty:
        raise BlumApiError(0, 'QTY_LIMIT', f'utcv shop: запрошено {qty} шт., лимит {max_qty} шт.')
    item = _utcv_product_by_id(item_key, max_age=0.0)
    if not item:
        raise BlumApiError(404, 'PRODUCT_NOT_FOUND', 'utcv shop: товар не найден', message_ru='utcv shop: товар не найден')
    pid = item['product_id']
    vid = item['variant_id']
    quote = client.get(f'/products/{pid}/availability', params={'variant_id': vid, 'quantity': qty})
    if not isinstance(quote, dict) or not quote.get('available'):
        raise BlumApiError(409, 'OUT_OF_STOCK', 'utcv shop: товар недоступен', message_ru='utcv shop: нет в наличии')
    q_stock = quote.get('stock')
    if q_stock is not None and int(q_stock) < qty:
        raise BlumApiError(409, 'OUT_OF_STOCK', 'utcv shop: нет нужного количества', message_ru='utcv shop: нет нужного количества')
    expected_kop = quote.get('amount')
    if expected_kop is None:
        unit_kop = item.get('amount_kop') if item.get('amount_kop') is not None else int(round(float(item.get('price') or 0.0) * 100))
        expected_kop = int(unit_kop) * qty
    expected_kop = int(expected_kop)
    est_cost = round(expected_kop / 100.0, 2)
    if cfg_get('loss_protection') and est_cost > 0:
        rev = float(od.get('price_rub') or 0.0)
        margin = float(cfg_get('loss_min_margin_percent') or 0.0)
        if str(od.get('currency') or '').lower() in ('', 'rub', '₽') and rev > 0 and rev < est_cost * (1.0 + margin / 100.0):
            raise BlumApiError(0, 'LOSS_BLOCK', f'utcv shop: закупка {est_cost:.2f} ₽, продажа {rev:.2f} ₽')
    req_id = od.get('utcv_req_id') or ('fp-utcv-' + hashlib.sha256(f'{od["order_id"]}:{pid}:{vid}:{qty}'.encode()).hexdigest()[:32])
    with _orders_lock:
        od['utcv_req_id'] = req_id
        _save_orders_state()
    req_body: Dict[str, Any] = {
        'product_id': pid,
        'variant_id': vid,
        'quantity': qty,
        'request_id': req_id,
        'expected_amount': expected_kop,
    }
    cust_data = str(od.get('customer_data') or '').strip()
    reqs = item.get('requirements') or []
    if cust_data and reqs:
        params_obj: Dict[str, Any] = {}
        if 'invite' in reqs:
            params_obj['invite'] = cust_data
        elif 'target' in reqs:
            params_obj['target'] = cust_data
        if params_obj:
            req_body['parameters'] = params_obj
    try:
        _, order_data = client.request('POST', '/orders', body=req_body, timeout=(10, 90))
    except BlumNetworkError:
        try:
            order_data = client.get('/orders/by-request', params={'request_id': req_id})
        except Exception:
            raise
    utcv_oid = str((order_data or {}).get('id') or '').strip()
    st = str((order_data or {}).get('status') or '').strip().lower()
    if utcv_oid and st in ('pending', 'processing'):
        deadline = time.time() + ORDER_POLL_MAX_SEC
        while time.time() < deadline:
            if _stop_event.wait(3.0):
                raise BlumNetworkError('utcv shop: плагин остановлен')
            order_data = client.get(f'/orders/{utcv_oid}/status')
            st = str((order_data or {}).get('status') or '').strip().lower()
            if st in ('delivered', 'partial'):
                break
            if st == 'refunded':
                raise BlumApiError(409, 'UTCV_REFUNDED', 'utcv shop: магазин вернул деньги — товар не выдан')
            if st in ('rejected', 'expired', 'review'):
                raise BlumApiError(409, 'UTCV_FAILED', f'utcv shop: заказ не выполнен ({st})')
    if st == 'refunded':
        raise BlumApiError(409, 'UTCV_REFUNDED', 'utcv shop: магазин вернул деньги — товар не выдан')
    if st in ('rejected', 'expired', 'review'):
        raise BlumApiError(409, 'UTCV_FAILED', f'utcv shop: заказ не выполнен ({st})')
    if not utcv_oid or st not in ('delivered', 'partial'):
        raise BlumNetworkError('utcv shop: магазин не выдал товар за отведённое время')
    delivery = client.get(f'/orders/{utcv_oid}/delivery')
    values = _utcv_delivery_values(delivery, client=client, order_id=utcv_oid)
    if not values:
        raise BlumNetworkError('utcv shop: пустая выдача от магазина')
    cost_rub = round(int(order_data['amount']) / 100.0, 2) if isinstance(order_data, dict) and order_data.get('amount') is not None else est_cost
    _utcv_catalog_cache['ts'] = 0.0
    return {'status': 'ready', 'values': values, 'cost_rub': cost_rub, 'instruction': ''}



def _cat_name(it: dict) -> str:
    return str(it.get('category') or NO_CATEGORY).strip() or NO_CATEGORY


def _hidden_categories() -> set:
    raw = cfg_get('hidden_categories')
    if isinstance(raw, (list, tuple, set)):
        return {str(x) for x in raw if str(x)}
    return set()


def _visible_catalog(catalog: Optional[List[dict]] = None) -> List[dict]:
    if catalog is None:
        catalog = _get_catalog_cached()
    hidden = _hidden_categories()
    return [it for it in catalog if _cat_name(it) not in hidden]


def _ordered_categories(items: List[dict]) -> List[str]:
    seen: List[str] = []
    for it in items:
        c = _cat_name(it)
        if c not in seen:
            seen.append(c)
    return seen


def _product_stock_info(item: Optional[dict]) -> Tuple[bool, Optional[int]]:
    if not isinstance(item, dict):
        return (False, 0)
    in_stock = bool(item.get('in_stock', False))
    raw_stock = item.get('stock')
    if not in_stock:
        return (False, 0)
    if raw_stock is None:
        return (True, None)
    try:
        val = max(0, int(raw_stock))
        return (val > 0, val)
    except Exception:
        return (in_stock, None)


def _format_stock_badge(item: Optional[dict]) -> str:
    in_stock, stock = _product_stock_info(item)
    if not in_stock:
        return 'нет'
    if stock is None:
        return '∞'
    return f'{stock} шт.'


def _calc_blum_unit_price(item: Optional[dict], qty: int) -> float:
    if not isinstance(item, dict):
        return 0.0
    base = float(item.get('price') or 0.0)
    best = base
    tiers = item.get('wholesale')
    if isinstance(tiers, list):
        for tier in tiers:
            if not isinstance(tier, dict):
                continue
            try:
                from_qty = int(tier.get('from_qty') or 0)
                tier_price = float(tier.get('price') or 0.0)
            except Exception:
                continue
            if from_qty > 0 and int(qty) >= from_qty and tier_price > 0 and (best <= 0 or tier_price < best):
                best = tier_price
    return best


def _unlimited_stock_amount() -> int:
    try:
        return max(1, min(9999, int(cfg_get('unlimited_stock_amount') or 100)))
    except Exception:
        return 100



class LotRequestDeferred(RuntimeError):
    pass


def _load_lot_cooldown() -> None:
    global _lot_retry_at
    state = load_json(COOLDOWN_FILE, {})
    _lot_retry_at = max(_lot_retry_at, float(state.get('retry_at', 0) or 0))


def _is_429(value: Any) -> bool:
    seen = set()
    while value is not None and id(value) not in seen:
        seen.add(id(value))
        response = getattr(value, 'response', None)
        codes = [
            getattr(value, 'status_code', None),
            getattr(value, 'status', None),
            getattr(value, 'code', None),
            getattr(response, 'status_code', None),
        ]
        if any(str(code) == '429' for code in codes) or (
            isinstance(value, BaseException)
            and re.search(r'(?<!\d)429(?!\d)|too many requests', str(value), re.I)
        ):
            return True
        value = getattr(value, '__cause__', None) or getattr(value, '__context__', None)
    return False


def _lot_call(fn, *args, **kwargs):
    global _lot_retry_at, _lot_next_at
    with _lot_request_lock:
        if _stop_event.is_set() or time.time() < _lot_retry_at:
            raise LotRequestDeferred('Запросы к лотам отложены после 429')
        delay = max(0.0, _lot_next_at - time.monotonic())
        if _stop_event.wait(delay):
            raise LotRequestDeferred('Плагин остановлен')
        try:
            result = fn(*args, **kwargs)
            if _is_429(result):
                raise RuntimeError('FunPay HTTP 429')
            return result
        except Exception as exc:
            if _is_429(exc):
                _lot_retry_at = time.time() + 3600
                try:
                    save_json(COOLDOWN_FILE, {'retry_at': _lot_retry_at})
                except Exception:
                    logger.exception('%s Не удалось сохранить паузу 429', LP)
                logger.warning('%s FunPay 429: запросы плагина к лотам приостановлены на час', LP)
                raise LotRequestDeferred('FunPay 429: повторная проверка через час') from exc
            raise
        finally:
            _lot_next_at = time.monotonic() + 1.0


class _LotAccount:
    def __getattr__(self, name):
        value = getattr(cardinal.account, name)
        if callable(value):
            return lambda *args, **kwargs: _lot_call(value, *args, **kwargs)
        return value


def _lot_account() -> _LotAccount:
    return _LotAccount()


def _request_stock_check() -> None:
    global _last_balance_ts, _r1x_last_balance_ts
    _catalog_cache['ts'] = 0.0
    _r1x_catalog_cache['ts'] = 0.0
    _last_balance_ts = 0.0
    _r1x_last_balance_ts = 0.0
    with _stock_sync_lock:
        _stock_sync_state.clear()
    _stock_wake.set()


def _get_lot_fields_safe(lot_id: str):
    try:
        return _lot_account().get_lot_fields(int(lot_id))
    except Exception as primary_error:
        if isinstance(primary_error, LotRequestDeferred):
            raise
        if BeautifulSoup is None or fp_types is None:
            raise
        try:
            response = _lot_account().method('get', f'lots/offerEdit?offer={int(lot_id)}', {}, {}, raise_not_200=True)
            parser = BeautifulSoup(response.content.decode(), 'lxml')
            form = parser.find('form', class_='form-offer-editor')
            if form is None:
                raise RuntimeError('FunPay не вернул форму редактирования лота')
            fields: Dict[str, str] = {}
            for field in form.find_all('input'):
                name = field.get('name')
                if not name:
                    continue
                field_type = str(field.get('type') or '').lower()
                if field_type == 'checkbox':
                    if field.has_attr('checked'):
                        fields[str(name)] = 'on'
                    continue
                fields[str(name)] = str(field.get('value') or '')
            for field in form.find_all('textarea'):
                name = field.get('name')
                if name:
                    fields[str(name)] = str(field.text or '')
            for field in form.find_all('select'):
                name = field.get('name')
                if not name:
                    continue
                parent = field.find_parent(class_='form-group')
                classes = list(parent.get('class') or []) if parent is not None else []
                if 'hidden' in classes:
                    continue
                option = field.find('option', selected=True) or field.find('option')
                if option is not None:
                    fields[str(name)] = str(option.get('value') or '')
            fields.setdefault('offer_id', str(int(lot_id)))
            csrf = getattr(cardinal.account, 'csrf_token', None)
            if csrf and not fields.get('csrf_token'):
                fields['csrf_token'] = str(csrf)
            return fp_types.LotFields(int(lot_id), fields)
        except Exception as fallback_error:
            raise RuntimeError(f'{primary_error}; fallback: {fallback_error}') from fallback_error


def _save_lot_fields_safe(lot_fields: Any) -> None:
    csrf = getattr(getattr(cardinal, 'account', None), 'csrf_token', None)
    if csrf:
        try:
            lot_fields.csrf_token = csrf
        except Exception:
            pass
    renew = getattr(lot_fields, 'renew_fields', None)
    if callable(renew):
        renewed = renew()
        if renewed is not None:
            lot_fields = renewed
    try:
        _lot_account().save_lot(lot_fields, locale='ru')
    except TypeError:
        _lot_account().save_lot(lot_fields)


def _lot_field_title(fields: Any, lot_id: str) -> str:
    for key in ('title_ru', 'title_en', 'title', 'name', 'short_description'):
        value = getattr(fields, key, None)
        if value:
            return re.sub(r'\s+', ' ', str(value)).strip()[:120]
    return f'LOT {lot_id}'


def _parse_lot_ids(text: str) -> List[str]:
    ids: List[str] = []
    for tok in re.split(r'[\s,;]+', (text or '').strip()):
        if not tok:
            continue
        m = re.search(r'(?:id|offer)=(\d+)', tok)
        lot_id = m.group(1) if m else (tok if tok.isdigit() else None)
        if lot_id and lot_id not in ids:
            ids.append(lot_id)
    return ids


def _set_lot_active(lot_id: str, active: bool) -> bool:
    try:
        lf = _get_lot_fields_safe(str(lot_id))
        if bool(getattr(lf, 'active', None)) == active:
            return True
        lf.active = active
        _save_lot_fields_safe(lf)
        return True
    except LotRequestDeferred:
        return False
    except Exception as e:
        logger.warning(f'{LP} set_lot_active({lot_id}, {active}): {e}')
        return False


def _delete_lot_fp(lot_id: str) -> bool:
    try:
        _lot_account().delete_lot(int(lot_id))
        return True
    except LotRequestDeferred:
        return False
    except Exception as e:
        logger.warning(f'{LP} delete_lot({lot_id}): {e}')
        return False


def _sync_lot(lot_id: str, product_ref: Any) -> Tuple[Optional[str], bool, Optional[str]]:
    try:
        lf = _get_lot_fields_safe(str(lot_id))
    except Exception as e:
        return (None, False, f'не удалось прочитать лот: {e}')
    title = (getattr(lf, 'title_ru', '') or getattr(lf, 'title_en', '') or '').strip()
    ref = re.sub(r'[^A-Za-z0-9_-]', '', str(product_ref or '0'))[:48] or '0'
    tag = f'bs:{lot_id}:{ref}'
    changed = False
    try:
        desc_ru = getattr(lf, 'description_ru', '') or ''
        if tag not in desc_ru:
            base = TAG_RE.sub('', desc_ru).rstrip()
            lf.description_ru = base + ('\n\n' if base else '') + tag
            changed = True
        desc_en = getattr(lf, 'description_en', '') or ''
        if desc_en and tag not in desc_en:
            base = TAG_RE.sub('', desc_en).rstrip()
            lf.description_en = base + ('\n\n' if base else '') + tag
            changed = True
        if changed:
            _save_lot_fields_safe(lf)
    except Exception as e:
        return (title or None, False, f'тег не вписан: {e}')
    return (title or None, changed, None)


def _apply_lot_sync(lot_id: str, product_ref: Any) -> str:
    title, wrote, err = _sync_lot(lot_id, product_ref)
    if title:
        with _bindings_lock:
            if lot_id in _bindings:
                _bindings[lot_id]['lot_name'] = title
                _save_bindings()
    ref = re.sub(r'[^A-Za-z0-9_-]', '', str(product_ref or '0'))[:48] or '0'
    tag = f'bs:{lot_id}:{ref}'
    parts = [f'🏷 Название: «{_esc(title)}»' if title else '⚠️ Название не прочиталось']
    if wrote:
        parts.append(f'✍️ Тег <code>{tag}</code> вписан в описание лота')
    elif not err:
        parts.append(f'✔️ Тег <code>{tag}</code> уже в описании')
    if err:
        parts.append(f'⚠️ {_esc(err)}\nВпишите тег <code>{tag}</code> в описание вручную')
    return '\n'.join(parts)


def _binding_qty_per_unit(binding: Dict[str, Any]) -> int:
    fq = binding.get('fixed_quantity')
    try:
        if fq is not None and int(fq) > 0:
            return int(fq)
    except Exception:
        pass
    try:
        return max(1, int(binding.get('qty_per_unit', binding.get('qty', 1)) or 1))
    except Exception:
        return 1


def _binding_source_stock(binding: Dict[str, Any], max_age: float = 60.0) -> Tuple[bool, Optional[int]]:
    mode = str(binding.get('delivery_mode') or 'api')
    if mode == 'database':
        database_id = str(binding.get('database_id') or '')
        if not database_id:
            return (False, 0)
        cnt = _database_stock(database_id)
        return (cnt > 0, cnt)
    provider = _provider_code(binding.get('api_provider'))
    if provider == 'banca':
        return _banca_stock(_banca_product_by_id(int(binding.get('product_id') or 0), max_age), _binding_qty_per_unit(binding))
    if provider == 'gord':
        return _gord_stock(_gord_product_by_id(int(binding.get('product_id') or 0), max_age), _binding_qty_per_unit(binding))
    if provider == 'snow':
        return _snow_stock(_snow_product_by_id(int(binding.get('product_id') or 0), max_age), _binding_qty_per_unit(binding))
    if provider == 'utcv':
        return _utcv_stock(_utcv_product_by_id(binding.get('product_id'), max_age), _binding_qty_per_unit(binding))
    if provider == 'r1x':
        code = str(binding.get('product_code') or '').strip()
        if not code:
            return (False, 0)
        item = _r1x_product_by_code(code, max_age=max_age)
        return _r1x_stock_info(item)
    pid = int(binding.get('product_id') or 0)
    if pid <= 0:
        return (False, 0)
    item = _catalog_product_by_id(pid, max_age=max_age)
    if item is None:
        return (False, 0)
    return _product_stock_info(item)


def _binding_effective_stock(binding: Dict[str, Any], max_age: float = 60.0) -> int:
    in_stock, stock = _binding_source_stock(binding, max_age=max_age)
    if not in_stock:
        return 0
    if stock is None:
        return _unlimited_stock_amount()
    return max(0, stock // _binding_qty_per_unit(binding))


def _binding_effective_stock_cached(binding: Dict[str, Any]) -> Optional[int]:
    if str(binding.get('delivery_mode') or 'api') == 'database':
        return max(0, _database_stock(str(binding.get('database_id') or '')) // _binding_qty_per_unit(binding))
    provider = _provider_code(binding.get('api_provider'))
    if provider == 'banca':
        item = next((i for i in _banca_catalog_cache['items'] if i['id'] == int(binding.get('product_id') or 0)), None)
        if item is None:
            return None
        ok, stock = _banca_stock(item, _binding_qty_per_unit(binding))
        return 0 if not ok else (_unlimited_stock_amount() if stock is None else stock // _binding_qty_per_unit(binding))
    if provider == 'gord':
        item = next((i for i in _gord_catalog_cache['items'] if int(i['id']) == int(binding.get('product_id') or 0)), None)
        if item is None:
            return None
        ok, stock = _gord_stock(item, _binding_qty_per_unit(binding))
        return 0 if not ok else (_unlimited_stock_amount() if stock is None else stock // _binding_qty_per_unit(binding))
    if provider == 'snow':
        item = next((i for i in _snow_catalog_cache['items'] if int(i['id']) == int(binding.get('product_id') or 0)), None)
        if item is None:
            return None
        ok, stock = _snow_stock(item, _binding_qty_per_unit(binding))
        return 0 if not ok else (_unlimited_stock_amount() if stock is None else stock // _binding_qty_per_unit(binding))
    if provider == 'utcv':
        ukey = str(binding.get('product_id') or '').strip()
        item = next((i for i in _utcv_catalog_cache['items'] if i['id'] == ukey or i['variant_id'] == ukey or i['product_id'] == ukey), None)
        if item is None:
            return None
        ok, stock = _utcv_stock(item, _binding_qty_per_unit(binding))
        return 0 if not ok else (_unlimited_stock_amount() if stock is None else stock // _binding_qty_per_unit(binding))
    if provider == 'r1x':
        code = str(binding.get('product_code') or '').strip()
        if not code:
            return None
        for item in list(_r1x_catalog_cache.get('items') or []):
            if str(item.get('product_code') or '').strip() == code:
                in_stock, stock = _r1x_stock_info(item)
                if not in_stock:
                    return 0
                if stock is None:
                    return _unlimited_stock_amount()
                return max(0, stock // _binding_qty_per_unit(binding))
        return None
    pid = int(binding.get('product_id') or 0)
    if pid <= 0:
        return None
    for item in list(_catalog_cache.get('items') or []):
        try:
            if int(item.get('id', -1)) == pid:
                in_stock, stock = _product_stock_info(item)
                if not in_stock:
                    return 0
                if stock is None:
                    return _unlimited_stock_amount()
                return max(0, stock // _binding_qty_per_unit(binding))
        except Exception:
            continue
    return None


def _provider_balance_cache(provider):
    return {
        'banca': (_banca_last_balance_ts, _banca_last_balance_rub),
        'gord': (_gord_last_balance_ts, _gord_last_balance_rub),
        'snow': (_snow_last_balance_ts, _snow_last_balance_rub),
        'utcv': (_utcv_last_balance_ts, _utcv_last_balance_rub),
        'r1x': (_r1x_last_balance_ts, _r1x_last_balance_rub),
        'blum': (_last_balance_ts, _last_balance_rub),
    }[provider]


def _store_functions(provider):
    return {
        'banca': (_get_banca_client, _banca_product_by_id, _banca_stock, _refresh_banca_balance, _banca_catalog_cache),
        'gord': (_get_gord_client, _gord_product_by_id, _gord_stock, _refresh_gord_balance, _gord_catalog_cache),
        'snow': (_get_snow_client, _snow_product_by_id, _snow_stock, _refresh_snow_balance, _snow_catalog_cache),
        'utcv': (_get_utcv_client, _utcv_product_by_id, _utcv_stock, _refresh_utcv_balance, _utcv_catalog_cache),
    }[provider]


def _binding_balance_limit(
    binding: Dict[str, Any],
    balances: Optional[Dict[str, Optional[float]]] = None,
    max_age: float = 30.0,
) -> Tuple[Optional[int], Optional[float], Optional[float]]:
    if str(binding.get('delivery_mode') or 'api') != 'api':
        return (None, None, None)
    provider = _provider_code(binding.get('api_provider'))
    qty = _binding_qty_per_unit(binding)
    if provider in ('banca', 'gord', 'snow', 'utcv'):
        _, lookup, stock_info, _, _ = _store_functions(provider)
        pid_val = str(binding.get('product_id') or '').strip() if provider == 'utcv' else int(binding.get('product_id') or 0)
        item = lookup(pid_val, max_age)
        if not item or not stock_info(item, qty)[0]:
            return (None, None, None)
        unit_cost = item['price']
    elif provider == 'r1x':
        product_code = str(binding.get('product_code') or '').strip()
        item = _r1x_product_by_code(product_code, max_age=max_age) if product_code else None
        try:
            unit_cost = float((item or {}).get('price_rub') or 0.0)
        except (TypeError, ValueError):
            unit_cost = 0.0
    else:
        pid = int(binding.get('product_id') or 0)
        item = _catalog_product_by_id(pid, max_age=max_age) if pid > 0 else None
        try:
            unit_cost = _calc_blum_unit_price(item, qty) if item else 0.0
        except (TypeError, ValueError):
            unit_cost = 0.0

    cost = unit_cost * qty
    if cost <= 0:
        return (None, None, None)

    if balances is not None:
        balance = balances.get(provider)
    else:
        now = time.time()
        ts, cached = _provider_balance_cache(provider)
        balance = cached if ts > 0 and now - ts <= 90.0 else None
    if balance is None:
        return (None, cost, None)
    balance = max(0.0, float(balance))
    affordable = max(0, int((balance + 1e-7) // cost))
    return (affordable, cost, balance)


def _binding_tag_ref(binding: Dict[str, Any]) -> str:
    provider = _provider_code(binding.get('api_provider'))
    if binding.get('delivery_mode') == 'database':
        raw = 'db-' + str(binding.get('database_id') or '')
    elif provider in ('banca', 'gord', 'snow'):
        raw = provider + '-' + str(int(binding.get('product_id') or 0))
    elif provider == 'utcv':
        raw = 'utcv-' + str(binding.get('product_id') or '')
    elif provider == 'r1x':
        raw = str(binding.get('product_code') or '')
    else:
        pid = int(binding.get('product_id') or 0)
        raw = str(pid) if pid > 0 else ''
    return re.sub(r'[^A-Za-z0-9_-]', '', raw)[:48]


def _sync_binding_stock(
    lot_id: str,
    binding: Dict[str, Any],
    force: bool = False,
    write_tag: bool = False,
    manage_active: bool = False,
    effective_override: Optional[int] = None,
    desired_active: Optional[bool] = None,
) -> Tuple[bool, int, Dict[str, Any]]:
    max_age = 0.0 if force else 30.0
    effective = max(0, int(
        _binding_effective_stock(binding, max_age=max_age)
        if effective_override is None else effective_override
    ))
    now = time.time()
    info: Dict[str, Any] = {'title': None, 'tag_written': False, 'active_changed': None, 'error': ''}

    if not force and not write_tag and not manage_active and desired_active is None:
        with _stock_sync_lock:
            state = _stock_sync_state.get(lot_id)
            if state and int(state[0]) == effective and now - float(state[1]) < STOCK_SYNC_VERIFY_SEC:
                return (True, effective, info)

    try:
        lf = _get_lot_fields_safe(str(lot_id))
        title = (getattr(lf, 'title_ru', '') or getattr(lf, 'title_en', '') or '').strip()
        info['title'] = title or None
        if title:
            with _bindings_lock:
                if str(lot_id) in _bindings and _bindings[str(lot_id)].get('lot_name') != title:
                    _bindings[str(lot_id)]['lot_name'] = title
                    _save_bindings()

        changed = False
        if bool(getattr(lf, 'auto_delivery', False)):
            lf.auto_delivery = False
            changed = True
        if list(getattr(lf, 'secrets', None) or []):
            lf.secrets = []
            changed = True

        if write_tag:
            ref = _binding_tag_ref(binding)
            if ref:
                tag = f'bs:{lot_id}:{ref}'
                desc_ru = getattr(lf, 'description_ru', '') or ''
                if tag not in desc_ru:
                    base = TAG_RE.sub('', desc_ru).rstrip()
                    lf.description_ru = base + ('\n\n' if base else '') + tag
                    changed = True
                    info['tag_written'] = True
                desc_en = getattr(lf, 'description_en', '') or ''
                if desc_en and tag not in desc_en:
                    base = TAG_RE.sub('', desc_en).rstrip()
                    lf.description_en = base + ('\n\n' if base else '') + tag
                    changed = True
                    info['tag_written'] = True

        cur_active = bool(getattr(lf, 'active', True))
        if effective > 0:
            try:
                current_amount = getattr(lf, 'amount', None)
            except Exception:
                current_amount = None
            if current_amount != effective:
                lf.amount = effective
                changed = True
            if (desired_active is True or manage_active) and not cur_active and str(lot_id) in _auto_disabled:
                mode = str(binding.get('delivery_mode') or 'api')
                if mode == 'database' or bool(cfg_get('auto_reenable_api_lots')):
                    lf.active = True
                    changed = True
                    info['active_changed'] = True
        else:
            if (desired_active is False or (manage_active and bool(cfg_get('auto_lots_by_stock')))) and cur_active:
                lf.active = False
                changed = True
                info['active_changed'] = False

        if changed:
            _save_lot_fields_safe(lf)
            _log_event('funpay_stock_synced', lot_id=lot_id, amount=effective, active=bool(getattr(lf, 'active', cur_active)))

        _cache_funpay_lot({'lot_id': str(lot_id), 'title': title or f'LOT {lot_id}', 'active': bool(getattr(lf, 'active', cur_active))})
        with _stock_sync_lock:
            _stock_sync_state[lot_id] = (effective, time.time())
        return (True, effective, info)
    except LotRequestDeferred as e:
        info['error'] = str(e)
        return (False, effective, info)
    except Exception as e:
        info['error'] = str(e)
        logger.warning(f'{LP} sync_binding_stock({lot_id}): {e}')
        return (False, effective, info)


def _ignored_lot_ids() -> set:
    raw = cfg_get('ignored_lot_ids')
    if not isinstance(raw, (list, tuple, set)):
        return set()
    return {str(v) for v in raw if str(v).isdigit()}


def _is_lot_ignored(lot_id: str) -> bool:
    return str(lot_id) in _ignored_lot_ids()


def _set_lot_ignored(lot_id: str, ignored: bool) -> None:
    lot_id = str(lot_id)
    values = _ignored_lot_ids()
    if ignored:
        if lot_id.isdigit():
            values.add(lot_id)
    else:
        values.discard(lot_id)
    cfg_set('ignored_lot_ids', sorted(values, key=int))


def _cached_funpay_lots() -> List[Dict[str, Any]]:
    raw = cfg_get('lot_cache')
    ignored = _ignored_lot_ids()
    rows: Dict[str, Dict[str, Any]] = {}
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and str(item.get('lot_id', '')).isdigit() and str(item.get('lot_id')) not in ignored:
                rows[str(item['lot_id'])] = dict(item)
    with _bindings_lock:
        for lot_id, binding in _bindings.items():
            if str(lot_id) in ignored:
                continue
            if str(lot_id) not in rows:
                rows[str(lot_id)] = {
                    'lot_id': str(lot_id),
                    'title': binding.get('lot_name') or f'LOT {lot_id}',
                    'active': bool(binding.get('enabled', True)),
                }
    return sorted(rows.values(), key=lambda x: (str(x.get('title', '')).casefold(), int(x.get('lot_id', 0))))


def _save_funpay_lot_cache(rows: List[Dict[str, Any]]) -> None:
    clean = []
    seen = set()
    ignored = _ignored_lot_ids()
    for item in rows:
        lot_id = str(item.get('lot_id') or '')
        if not lot_id.isdigit() or lot_id in seen or lot_id in ignored:
            continue
        seen.add(lot_id)
        clean.append({
            'lot_id': lot_id,
            'title': str(item.get('title') or f'LOT {lot_id}')[:120],
            'active': bool(item.get('active', True)),
        })
    cfg_set('lot_cache', clean)


def _cache_funpay_lot(item: Dict[str, Any]) -> None:
    lot_id = str(item.get('lot_id') or '')
    if _is_lot_ignored(lot_id):
        return
    rows = {str(x.get('lot_id')): dict(x) for x in _cached_funpay_lots()}
    rows[lot_id] = dict(item)
    _save_funpay_lot_cache(list(rows.values()))


def _remove_lot_from_plugin(lot_id: str) -> None:
    lot_id = str(lot_id)
    with _bindings_lock:
        _bindings.pop(lot_id, None)
        _save_bindings()
    _auto_disabled.pop(lot_id, None)
    _save_auto_disabled()
    rows = [item for item in _cached_funpay_lots() if str(item.get('lot_id')) != lot_id]
    _save_funpay_lot_cache(rows)
    _set_lot_ignored(lot_id, True)


def _validate_funpay_lot(lot_id: str) -> Dict[str, Any]:
    if cardinal is None or not str(lot_id).isdigit():
        raise ValueError('Некорректный LOT ID')
    fields = _get_lot_fields_safe(str(lot_id))
    item = {
        'lot_id': str(lot_id),
        'title': _lot_field_title(fields, str(lot_id)),
        'active': bool(getattr(fields, 'active', True)),
    }
    _cache_funpay_lot(item)
    return item


def _discover_funpay_lots() -> Dict[str, Any]:
    global _last_lot_discovery_ts, _last_lot_discovery_report
    if cardinal is None:
        raise ValueError('Cardinal ещё не инициализирован')
    ids = set()
    objects: Dict[str, Any] = {}

    def collect(value):
        if isinstance(value, dict):
            for key, child in value.items():
                try:
                    key_id = int(getattr(key, 'id', key))
                    if key_id > 0:
                        ids.add(str(key_id))
                except Exception:
                    pass
                collect(child)
        elif isinstance(value, (list, tuple, set)):
            for child in value:
                collect(child)
        else:
            try:
                lot_id = int(getattr(value, 'id'))
                if lot_id > 0:
                    ids.add(str(lot_id))
                    objects[str(lot_id)] = value
            except Exception:
                pass

    account = _lot_account()
    try:
        updater = getattr(cardinal, 'update_lots_and_categories', None)
        if callable(updater):
            _lot_call(updater)
    except Exception:
        pass

    profile = getattr(cardinal, 'tg_profile', None) or getattr(cardinal, 'profile', None)
    if profile and callable(getattr(profile, 'get_sorted_lots', None)):
        for mode in (2, 1, 0, 3):
            try:
                collect(profile.get_sorted_lots(mode) or {})
            except Exception:
                pass
    try:
        for category in account.get_categories() or []:
            for subcategory in getattr(category, 'subcategories', None) or []:
                collect(getattr(subcategory, 'lots', None) or [])
            collect(getattr(category, 'lots', None) or [])
    except Exception:
        pass

    for item in _cached_funpay_lots():
        lot_id = str(item.get('lot_id') or '')
        if lot_id.isdigit():
            ids.add(lot_id)
            objects.setdefault(
                lot_id,
                SimpleNamespace(id=int(lot_id), title_ru=item.get('title') or f'LOT {lot_id}', active=item.get('active', True)),
            )
    with _bindings_lock:
        ids.update(str(x) for x in _bindings.keys() if str(x).isdigit())

    found = []
    errors = 0
    ignored = _ignored_lot_ids()
    for lot_id in sorted(ids, key=int):
        if lot_id in ignored:
            continue
        obj = objects.get(lot_id)
        if obj is not None and getattr(obj, 'title_ru', None) or getattr(obj, 'description', None):
            found.append({
                'lot_id': lot_id,
                'title': _lot_field_title(obj, lot_id),
                'active': bool(getattr(obj, 'active', True)),
            })
            continue
        try:
            fields = account.get_lot_fields(int(lot_id))
            found.append({
                'lot_id': lot_id,
                'title': _lot_field_title(fields, lot_id),
                'active': bool(getattr(fields, 'active', True)),
            })
        except Exception:
            if obj is not None:
                found.append({
                    'lot_id': lot_id,
                    'title': _lot_field_title(obj, lot_id),
                    'active': bool(getattr(obj, 'active', True)),
                })
            else:
                errors += 1

    _save_funpay_lot_cache(found)
    report = {'found': len(found), 'errors': errors}
    _last_lot_discovery_ts = time.time()
    _last_lot_discovery_report = report
    return report


def _bulk_lot_ids() -> List[str]:
    ids = {str(item.get('lot_id')) for item in _cached_funpay_lots() if str(item.get('lot_id') or '').isdigit()}
    with _bindings_lock:
        ids.update(str(lot_id) for lot_id in _bindings if str(lot_id).isdigit() and not _is_lot_ignored(str(lot_id)))
    return sorted(ids, key=int)


def _bulk_forget_lots(lot_ids: List[str]) -> int:
    targets = {str(lot_id) for lot_id in lot_ids if str(lot_id).isdigit()}
    if not targets:
        return 0
    with _bindings_lock:
        for lot_id in targets:
            _bindings.pop(lot_id, None)
        _save_bindings()
    for lot_id in targets:
        _auto_disabled.pop(lot_id, None)
    _save_auto_disabled()
    with _stock_sync_lock:
        for lot_id in targets:
            _stock_sync_state.pop(lot_id, None)
    rows = [item for item in _cached_funpay_lots() if str(item.get('lot_id')) not in targets]
    _save_funpay_lot_cache(rows)
    ignored = _ignored_lot_ids()
    ignored.update(targets)
    cfg_set('ignored_lot_ids', sorted(ignored, key=int))
    return len(targets)


def _configure_lot_api(lot_id: str, product_id: int) -> Dict[str, Any]:
    item = _catalog_product_by_id(int(product_id), max_age=60.0)
    if not item:
        item = _catalog_product_by_id(int(product_id), max_age=0.0)
    if not item:
        raise ValueError(f'Товар id {product_id} не найден в каталоге BLUM Store')
    fq_raw = item.get('fixed_quantity')
    fq = int(fq_raw) if fq_raw is not None and int(fq_raw) > 0 else None
    with _bindings_lock:
        old = _normalize_binding(_bindings.get(str(lot_id)) or {})
        lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), {})
        qty_per_unit = fq if fq is not None else old.get('qty_per_unit', 1)
        binding = {
            'api_provider': 'blum',
            'product_id': int(product_id),
            'product_code': '',
            'product_title': str(item.get('name') or item.get('name_en') or f'товар {product_id}'),
            'category': str(item.get('category') or ''),
            'subcategory': str(item.get('subcategory') or ''),
            'lot_name': str(lot.get('title') or old.get('lot_name') or f'LOT {lot_id}'),
            'enabled': old.get('enabled', True),
            'delivery_mode': 'api',
            'database_id': '',
            'qty_per_unit': qty_per_unit,
            'qty': qty_per_unit,
            'fixed_quantity': fq,
            'requires_customer_data': bool(item.get('requires_customer_data', False)),
            'static_customer_data': old.get('static_customer_data') if int(old.get('product_id') or 0) == int(product_id) else '',
            'product_description': str(item.get('description') or item.get('description_en') or '')[:800],
            'created_at': old.get('created_at') or _now_str(),
        }
        _bindings[str(lot_id)] = _normalize_binding(binding)
        _save_bindings()
    _sync_binding_stock(str(lot_id), _bindings[str(lot_id)], force=True, write_tag=True)
    _request_stock_check()
    return _bindings[str(lot_id)]


def _configure_lot_r1x(lot_id: str, product_code: str) -> Dict[str, Any]:
    code = str(product_code or '').strip()
    item = _r1x_product_by_code(code, max_age=60.0) or _r1x_product_by_code(code, max_age=0.0)
    if not item:
        raise ValueError(f'Товар "{code}" не найден в каталоге R1X3ZYY')
    with _bindings_lock:
        old = _normalize_binding(_bindings.get(str(lot_id)) or {})
        lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), {})
        qty_per_unit = old.get('qty_per_unit', 1)
        binding = {
            'api_provider': 'r1x',
            'product_id': 0,
            'product_code': code,
            'product_title': str(item.get('title') or code),
            'category': 'R1X3ZYY',
            'subcategory': '',
            'lot_name': str(lot.get('title') or old.get('lot_name') or f'LOT {lot_id}'),
            'enabled': old.get('enabled', True),
            'delivery_mode': 'api',
            'database_id': '',
            'qty_per_unit': qty_per_unit,
            'qty': qty_per_unit,
            'fixed_quantity': None,
            'requires_customer_data': False,
            'static_customer_data': '',
            'product_description': '',
            'created_at': old.get('created_at') or _now_str(),
        }
        _bindings[str(lot_id)] = _normalize_binding(binding)
        _save_bindings()
    _sync_binding_stock(str(lot_id), _bindings[str(lot_id)], force=True, write_tag=True)
    _request_stock_check()
    return _bindings[str(lot_id)]


def _configure_lot_database(lot_id: str, database_id: str) -> Dict[str, Any]:
    db = _database_by_id(database_id)
    if not db:
        raise ValueError('База не найдена')
    with _bindings_lock:
        old = _normalize_binding(_bindings.get(str(lot_id)) or {})
        lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), {})
        binding = {
            'product_id': int(db.get('product_id') or 0),
            'product_title': str(db.get('product_title') or db.get('name')),
            'category': old.get('category') or '',
            'subcategory': old.get('subcategory') or '',
            'lot_name': str(lot.get('title') or old.get('lot_name') or f'LOT {lot_id}'),
            'enabled': old.get('enabled', True),
            'delivery_mode': 'database',
            'database_id': str(database_id),
            'qty_per_unit': old.get('qty_per_unit', 1),
            'qty': old.get('qty_per_unit', 1),
            'fixed_quantity': None,
            'requires_customer_data': False,
            'static_customer_data': '',
            'product_description': '',
            'created_at': old.get('created_at') or _now_str(),
        }
        _bindings[str(lot_id)] = _normalize_binding(binding)
        _save_bindings()
    _request_stock_check()
    return _bindings[str(lot_id)]



def _configured_bindings() -> Dict[str, Dict[str, Any]]:
    with _bindings_lock:
        return {str(k): _normalize_binding(v) for k, v in _bindings.items() if isinstance(v, dict)}


def _enabled_bindings() -> Dict[str, Dict[str, Any]]:
    with _bindings_lock:
        return {str(k): _normalize_binding(v) for k, v in _bindings.items() if isinstance(v, dict) and v.get('enabled', True)}


def _object_value(value: Any, key: str) -> Any:
    if isinstance(value, dict):
        return value.get(key)
    return getattr(value, key, None)


def _lot_id_text(value: Any) -> Optional[str]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        text = str(value).strip()
    except Exception:
        return None
    return text if text.isdigit() and int(text) > 0 else None


def _direct_lot_id_candidates(value: Any, prefix: str) -> List[Tuple[str, str]]:
    result = []
    candidate = _lot_id_text(_object_value(value, 'lot_id'))
    if candidate:
        result.append((f'{prefix}.lot_id', candidate))
    lot = _object_value(value, 'lot')
    scalar = _lot_id_text(lot)
    if scalar:
        result.append((f'{prefix}.lot', scalar))
    else:
        nested = _lot_id_text(_object_value(lot, 'id'))
        if nested:
            result.append((f'{prefix}.lot.id', nested))
    return result


def _lot_id_candidates(value: Any, prefix: str, depth: int = 0, seen=None) -> List[Tuple[str, str]]:
    if value is None or depth > 3:
        return []
    if seen is None:
        seen = set()
    marker = id(value)
    if marker in seen:
        return []
    seen.add(marker)
    result = []
    for key in ('lot_id', 'offer_id'):
        candidate = _lot_id_text(_object_value(value, key))
        if candidate:
            result.append((f'{prefix}.{key}', candidate))
    for key in ('lot', 'offer', 'node', 'fields', 'data'):
        child = _object_value(value, key)
        if child is None:
            continue
        scalar = _lot_id_text(child)
        if scalar and key in ('lot', 'offer'):
            result.append((f'{prefix}.{key}', scalar))
            continue
        child_id = _lot_id_text(_object_value(child, 'id'))
        if child_id and key in ('lot', 'offer'):
            result.append((f'{prefix}.{key}.id', child_id))
        result.extend(_lot_id_candidates(child, f'{prefix}.{key}', depth + 1, seen))
    unique = []
    known = set()
    for pair in result:
        if pair not in known:
            known.add(pair)
            unique.append(pair)
    return unique


def _candidate_kind(source: str) -> str:
    path = str(source or '').lower()
    if path.endswith('.lot_id') or path.endswith('.lot') or path.endswith('.lot.id'):
        return 'lot'
    if path.endswith('.offer_id') or path.endswith('.offer') or path.endswith('.offer.id'):
        return 'offer'
    return ''


def _select_unambiguous_lot_candidate(candidates: List[Tuple[str, str]], oid: str, kind: str):
    unique = {}
    for source, lot_id in candidates:
        unique.setdefault(str(lot_id), source)
    if not unique:
        return None
    if len(unique) != 1:
        _log_event('binding_ambiguous', level=logging.ERROR, order_id=oid or '?', kind=kind)
        return None
    lot_id, source = next(iter(unique.items()))
    return (lot_id, source)


def _order_texts(value: Any) -> List[str]:
    result = []
    for attr in ('full_description', 'description', 'short_description', 'title'):
        raw = _object_value(value, attr)
        if raw:
            text = _clean_text(str(raw))
            if text and text not in result:
                result.append(text)
    return result


def _strip_qty_suffix(text: str) -> str:
    return re.sub(r'(?:[,·|]\s*)?(?:x|×)?\s*\d+\s*(?:шт\.?|штука|штуки|штук|pcs?\.?|items?)$', '', _clean_text(text), flags=re.IGNORECASE).strip()


def _binding_exact_titles(bindings: Dict[str, Dict[str, Any]]) -> Dict[str, set]:
    result = {str(key): set() for key in bindings}
    cache = {str(item.get('lot_id')): str(item.get('title') or '') for item in _cached_funpay_lots() if isinstance(item, dict)}
    for key, binding in bindings.items():
        for raw in (binding.get('lot_name'), cache.get(str(key))):
            text = _strip_qty_suffix(str(raw or '')).casefold()
            if text:
                result[str(key)].add(text)
    return result


def _find_binding(order, event) -> Tuple[Optional[str], Optional[Dict[str, Any]], Any]:
    bindings = _configured_bindings()
    if not bindings:
        return (None, None, None)

    oid = str(_object_value(order, 'id') or '')
    direct_candidates = _direct_lot_id_candidates(order, 'order') + _direct_lot_id_candidates(event, 'event')
    full_order = None
    selected = _select_unambiguous_lot_candidate(direct_candidates, oid, 'direct_lot_id')
    all_candidates = list(direct_candidates)

    if selected is None and not direct_candidates:
        recursive = _lot_id_candidates(order, 'order') + _lot_id_candidates(event, 'event')
        lot_cands = [(s, lid) for s, lid in recursive if _candidate_kind(s) == 'lot']
        offer_cands = [(s, lid) for s, lid in recursive if _candidate_kind(s) == 'offer']
        all_candidates.extend(recursive)
        if lot_cands:
            selected = _select_unambiguous_lot_candidate(lot_cands, oid, 'nested_lot_id')
        elif offer_cands:
            selected = _select_unambiguous_lot_candidate(offer_cands, oid, 'offer_id')

        if not recursive and cardinal is not None and getattr(cardinal, 'account', None) is not None and oid:
            try:
                full_order = cardinal.account.get_order(oid)
                full_direct = _direct_lot_id_candidates(full_order, 'get_order')
                if full_direct:
                    all_candidates.extend(full_direct)
                    selected = _select_unambiguous_lot_candidate(full_direct, oid, 'get_order_lot_id')
                else:
                    full_rec = _lot_id_candidates(full_order, 'get_order')
                    all_candidates.extend(full_rec)
                    fl = [(s, lid) for s, lid in full_rec if _candidate_kind(s) == 'lot']
                    fo = [(s, lid) for s, lid in full_rec if _candidate_kind(s) == 'offer']
                    if fl:
                        selected = _select_unambiguous_lot_candidate(fl, oid, 'get_order_nested_lot_id')
                    elif fo:
                        selected = _select_unambiguous_lot_candidate(fo, oid, 'get_order_offer_id')
            except Exception as e:
                logger.warning(f'{LP} get_order({oid}) для матчинга: {e}')

    if selected is not None:
        lot_id, source = selected
        if lot_id in bindings:
            binding = bindings[lot_id]
            _log_event('binding_match', order_id=oid or '?', lot_id=lot_id, source=source, mode=binding.get('delivery_mode'))
            return (lot_id, binding, full_order)
        _log_event('binding_id_unmatched', level=logging.WARNING, order_id=oid or '?', lot_id=lot_id, source=source)
        return (None, None, full_order)

    if all_candidates:
        return (None, None, full_order)

    texts = _order_texts(order)
    if full_order is not None:
        for t in _order_texts(full_order):
            if t not in texts:
                texts.append(t)

    narrowed_keys: Optional[set] = None
    for txt in texts:
        m = TAG_RE.search(txt or '')
        if not m:
            continue
        tag_lot_id, tag_ref = m.group(1), m.group(2)
        if tag_lot_id and tag_lot_id in bindings:
            _log_event('binding_match', order_id=oid or '?', lot_id=tag_lot_id, source='description_lot_tag')
            return (tag_lot_id, bindings[tag_lot_id], full_order)
        if re.fullmatch(r'(?:banca|snow|gord)-[0-9]+|utcv-[A-Za-z0-9_]+|db-[a-f0-9]{12}', tag_ref):
            matches = [(k, b) for k, b in bindings.items() if _binding_tag_ref(b) == tag_ref]
        elif tag_ref.isdigit():
            pid = int(tag_ref)
            matches = [(k, b) for k, b in bindings.items() if _provider_code(b.get('api_provider')) == 'blum' and int(b.get('product_id', -1)) == pid]
        else:
            matches = [(k, b) for k, b in bindings.items() if _provider_code(b.get('api_provider')) == 'r1x' and str(b.get('product_code') or '') == tag_ref]
        if len(matches) == 1:
            lot_id, binding = matches[0]
            _log_event('binding_match', order_id=oid or '?', lot_id=lot_id, source='description_tag')
            return (lot_id, binding, full_order)
        if len(matches) > 1:
            narrowed_keys = {k for k, _ in matches}

    pool = {k: bindings[k] for k in narrowed_keys} if narrowed_keys else bindings
    exact_titles = _binding_exact_titles(pool)
    for txt in texts:
        exact = _strip_qty_suffix(txt).casefold()
        if not exact:
            continue
        matches = [key for key, names in exact_titles.items() if exact in names]
        if len(matches) == 1:
            key = matches[0]
            _log_event('binding_match', order_id=oid or '?', lot_id=key, source='exact_title')
            return (key, pool[key], full_order)

    title = texts[0] if texts else ''
    if title and (cfg_get('match_by_title') or narrowed_keys):
        norm = _norm_title(title)
        matches = [k for k, b in pool.items() if b.get('lot_name') and _norm_title(b['lot_name']) == norm]
        if len(matches) == 1:
            key = matches[0]
            _log_event('binding_match', order_id=oid or '?', lot_id=key, source='normalized_title')
            return (key, pool[key], full_order)

    return (None, None, full_order)



ERROR_HUMAN: Dict[str, str] = {
    'API_KEY_MISSING': 'API-ключ BLUM Store не передан — проверьте настройки плагина',
    'INVALID_API_KEY': f'API-ключ BLUM Store неверен, перевыпущен или отключён — создайте новый в {BLUM_BOT_URL}',
    'RATE_LIMIT_EXCEEDED': 'Превышен лимит BLUM Store API (10 запросов/сек)',
    'INVALID_PARAMS': 'Неверные параметры запроса к BLUM Store API',
    'INVALID_JSON': 'Некорректный JSON в запросе к BLUM Store API',
    'PRODUCT_NOT_FOUND': 'Товар не найден в каталоге BLUM Store — проверьте привязку лота',
    'OUT_OF_STOCK': 'Товар закончился на складе BLUM Store или не хватает количества',
    'INSUFFICIENT_BALANCE': f'Недостаточно средств на балансе BLUM Store — пополните в меню плагина или в {BLUM_BOT_URL}',
    'CUSTOMER_DATA_REQUIRED': 'Для этого товара требуется customer_data (например, почта или почта | пароль)',
    'INVALID_QTY': 'Недопустимое количество для этого товара (проверьте fixed_quantity)',
    'DUPLICATE_REQUEST': 'Заказ с таким client_order_id ещё создаётся на стороне BLUM Store',
    'ORDER_NOT_FOUND': 'Заказ не найден в BLUM Store',
    'DEPOSIT_NOT_FOUND': 'Пополнение не найдено в BLUM Store',
    'PROVIDER_ERROR': 'Поставщик BLUM Store временно недоступен — повторите позже',
    'ORDER_REJECTED': 'BLUM Store отклонил заказ',
    'NO_API_KEY': 'API-ключ BLUM Store не задан в настройках плагина',
    'QTY_LIMIT': 'Слишком большое количество для одного заказа',
    'LOSS_BLOCK': 'Цена лота ниже закупки — продажа заблокирована (защита от убытка)',
    'DATABASE_STOCK': 'В локальной базе недостаточно товара',
    'DATABASE_MISSING': 'Локальная база не найдена или удалена',
    'BLUM_FAILED': 'Поставщик BLUM Store не смог выдать товар (деньги возвращены на баланс BLUM)',
    'AUTH_HEADERS_MISSING': 'R1X3ZYY: отсутствуют заголовки HMAC-подписи — проверьте X-Api-Key и Secret',
    'BAD_SIGNATURE': 'R1X3ZYY: неверная HMAC-подпись — проверьте Secret (r1x_ps_...)',
    'TIMESTAMP_EXPIRED': 'R1X3ZYY: время сервера расходится больше чем на 300 сек — проверьте системные часы',
    'NONCE_REUSED': 'R1X3ZYY: повторный nonce — повторите запрос',
    'IP_NOT_ALLOWED': 'R1X3ZYY: IP-адрес не разрешён для ключа — выполните /api_setip <ключ> clear в боте R1X3ZYY',
    'IDEMPOTENCY_KEY_CONFLICT': 'R1X3ZYY: конфликт Idempotency-Key (разные параметры с тем же ключом)',
    'RATE_LIMITED': 'R1X3ZYY: превышен лимит запросов — повторите позже',
}

BUSINESS_ERRORS = {
    'INSUFFICIENT_BALANCE', 'OUT_OF_STOCK', 'PRODUCT_NOT_FOUND', 'INVALID_PARAMS',
    'INVALID_QTY', 'CUSTOMER_DATA_REQUIRED', 'ORDER_REJECTED', 'BLUM_FAILED',
}
REFUNDABLE_ERRORS = {
    'INSUFFICIENT_BALANCE', 'OUT_OF_STOCK', 'PRODUCT_NOT_FOUND', 'QTY_LIMIT',
    'LOSS_BLOCK', 'DATABASE_STOCK', 'DATABASE_MISSING', 'BLUM_FAILED', 'ORDER_REJECTED',
}


def _error_human(err: BlumApiError) -> str:
    if err.message_ru:
        return err.message_ru
    if err.code in ERROR_HUMAN:
        base = ERROR_HUMAN[err.code]
        if err.code in ('ORDER_REJECTED', 'BLUM_FAILED', 'INVALID_QTY', 'LOSS_BLOCK') and err.message:
            return f'{base}: {err.message}'
        return base
    return err.message or err.code


def _poll_blum_order(client: BlumClient, blum_order_id: str, max_wait_sec: float = ORDER_POLL_MAX_SEC) -> dict:
    deadline = time.monotonic() + max_wait_sec
    step = 0
    last_resp: dict = {}
    while not _stop_event.is_set():
        step += 1
        delay = 3.0 if step <= 3 else (5.0 if step <= 10 else 8.0)
        if _stop_event.wait(delay):
            break
        resp = client.get_order(blum_order_id)
        last_resp = resp
        state = str(resp.get('state') or '').lower()
        _log_event('blum_order_poll', blum_order_id=blum_order_id, step=step, state=state)
        if state in ('completed', 'failed'):
            return resp
        if time.monotonic() >= deadline:
            break
    return last_resp


def _fulfill_r1x_order(od: Dict[str, Any]) -> Dict[str, Any]:
    client = _get_r1x_client()
    if client is None:
        raise BlumApiError(0, 'NO_API_KEY', 'Ключи R1X3ZYY API (X-Api-Key и Secret) не заданы в настройках плагина')

    code = str(od.get('product_code') or '').strip()
    if not code:
        raise BlumApiError(404, 'PRODUCT_NOT_FOUND', 'Не указан product_code товара R1X3ZYY')

    need = int(od.get('qty', 1) or 1)
    max_qty = max(1, int(cfg_get('max_order_qty') or 50))
    if need > max_qty:
        raise BlumApiError(0, 'QTY_LIMIT', f'Запрошено {need} шт., лимит в настройках — {max_qty} шт.')

    product = None
    try:
        product = _r1x_product_by_code(code, max_age=30.0) or _r1x_product_by_code(code, max_age=0.0)
    except Exception:
        product = None

    if product is not None:
        ok, raw_stock = _r1x_stock_info(product)
        if not ok or (raw_stock is not None and raw_stock < need):
            fresh = _r1x_product_by_code(code, max_age=0.0)
            ok, raw_stock = _r1x_stock_info(fresh)
            if not ok or (raw_stock is not None and raw_stock < need):
                raise BlumApiError(409, 'OUT_OF_STOCK', 'Товар закончился на складе R1X3ZYY', {'available': raw_stock or 0})

        if cfg_get('loss_protection'):
            price_rub = float(od.get('price_rub') or 0.0)
            cur = str(od.get('currency') or '').lower()
            unit_cost = float(product.get('price_rub') or 0.0)
            if cur in ('', 'rub', '₽') and price_rub > 0 and unit_cost > 0:
                cost_rub = unit_cost * need
                margin = float(cfg_get('loss_min_margin_percent') or 0.0)
                floor = cost_rub * (1.0 + margin / 100.0)
                if price_rub + 1e-6 < floor:
                    suffix = f' + маржа {margin:.0f}%' if margin else ''
                    raise BlumApiError(
                        0,
                        'LOSS_BLOCK',
                        f'Цена лота {price_rub:.2f} ₽ ниже закупки {cost_rub:.2f} ₽{suffix}. Поднимите цену лота.',
                    )

    idem_key = str(od.get('client_order_id') or f"fp-{od['order_id']}")[:64]
    existing_r1x_id = od.get('r1x_order_id')
    if existing_r1x_id:
        resp = client.get_order(existing_r1x_id)
    else:
        _log_event('r1x_purchase_start', order_id=od.get('order_id'), product_code=code, qty=need, idempotency_key=idem_key)
        resp = client.create_order(code, need, idempotency_key=idem_key)
        _r1x_catalog_cache['ts'] = 0.0

    order_obj = resp.get('order') if isinstance(resp.get('order'), dict) else resp
    r1x_oid = order_obj.get('id')
    cost_rub = float(order_obj.get('total_rub') or 0.0)

    values: List[str] = []
    delivery = order_obj.get('delivery')
    if isinstance(delivery, list):
        values = [v for x in delivery if (v := _clean_goods_value(x))]
    if not values:
        delivery_text = str(order_obj.get('delivery_text') or '').strip()
        if delivery_text:
            values = [v for line in delivery_text.splitlines() if (v := _clean_goods_value(line))]

    with _orders_lock:
        if r1x_oid is not None:
            od['r1x_order_id'] = r1x_oid
            od['blum_order_id'] = f'R1X-{r1x_oid}'
        od['cost_rub'] = round(cost_rub, 2)
        od['step'] = 'purchased'
        _save_orders_state()

    if not values:
        return {
            'status': 'manual',
            'reason': f'R1X3ZYY вернул заказ #{r1x_oid}, но список delivery пуст.',
            'values': [],
            'cost_rub': cost_rub,
        }

    return {
        'status': 'ready',
        'values': values,
        'instruction': '',
        'cost_rub': round(cost_rub, 2),
        'source': 'r1x',
    }


def _fulfill_api_order(od: Dict[str, Any]) -> Dict[str, Any]:
    prov = _provider_code(od.get('api_provider'))
    if prov == 'banca':
        return _fulfill_banca_order(od)
    if prov == 'gord':
        return _fulfill_gord_order(od)
    if prov == 'snow':
        return _fulfill_snow_order(od)
    if prov == 'utcv':
        return _fulfill_utcv_order(od)
    if prov == 'r1x':
        return _fulfill_r1x_order(od)
    client = _get_client()
    if client is None:
        raise BlumApiError(0, 'NO_API_KEY', ERROR_HUMAN['NO_API_KEY'])

    pid = int(od['product_id'])
    need = int(od.get('qty', 1) or 1)
    max_qty = max(1, int(cfg_get('max_order_qty') or 50))
    if need > max_qty:
        raise BlumApiError(0, 'QTY_LIMIT', f'Запрошено {need} шт., лимит в настройках — {max_qty} шт.')

    product = None
    try:
        product = _catalog_product_by_id(pid, max_age=30.0)
        if product is None:
            product = _catalog_product_by_id(pid, max_age=0.0)
    except Exception:
        product = None

    if product is not None:
        in_stock, raw_stock = _product_stock_info(product)
        if not in_stock or (raw_stock is not None and raw_stock < need):
            fresh = _catalog_product_by_id(pid, max_age=0.0)
            in_stock, raw_stock = _product_stock_info(fresh)
            if not in_stock or (raw_stock is not None and raw_stock < need):
                raise BlumApiError(409, 'OUT_OF_STOCK', 'Товар закончился на складе BLUM Store', {'available': raw_stock or 0})

        if cfg_get('loss_protection'):
            price_rub = float(od.get('price_rub') or 0.0)
            cur = str(od.get('currency') or '').lower()
            unit_cost = _calc_blum_unit_price(product, need)
            if cur in ('', 'rub', '₽') and price_rub > 0 and unit_cost > 0:
                cost_rub = unit_cost * need
                margin = float(cfg_get('loss_min_margin_percent') or 0.0)
                floor = cost_rub * (1.0 + margin / 100.0)
                if price_rub + 1e-6 < floor:
                    suffix = f' + маржа {margin:.0f}%' if margin else ''
                    raise BlumApiError(
                        0,
                        'LOSS_BLOCK',
                        f'Цена лота {price_rub:.2f} ₽ ниже закупки {cost_rub:.2f} ₽{suffix}. Поднимите цену лота.',
                    )

    fq = od.get('fixed_quantity')
    if fq is None and product is not None and product.get('fixed_quantity'):
        try:
            fq = int(product['fixed_quantity'])
        except Exception:
            fq = None

    batch_sizes: List[int] = []
    if fq and fq > 0:
        if need % fq != 0:
            raise BlumApiError(400, 'INVALID_QTY', f'Товар продаётся только кратно {fq} шт. (запрошено {need})')
        batch_sizes = [fq] * (need // fq)
    else:
        batch_sizes = [need]

    customer_data = str(od.get('customer_data') or '').strip() or None
    saved_batches = od.get('api_batches') if isinstance(od.get('api_batches'), list) else []
    base_client_oid = str(od.get('client_order_id') or f"fp-{od['order_id']}")[:54]

    all_values: List[str] = []
    instructions: List[str] = []
    total_cost_rub = 0.0
    completed_batches: List[Dict[str, Any]] = []
    last_balance: Optional[float] = None

    for idx, batch_qty in enumerate(batch_sizes):
        prev = saved_batches[idx] if idx < len(saved_batches) and isinstance(saved_batches[idx], dict) else {}
        blum_oid = str(prev.get('blum_order_id') or '').strip()
        coid = f'{base_client_oid}-b{idx + 1}' if len(batch_sizes) > 1 else base_client_oid

        try:
            if blum_oid:
                resp = client.get_order(blum_oid)
            else:
                _log_event('blum_purchase_start', order_id=od.get('order_id'), product_id=pid, qty=batch_qty, client_order_id=coid)
                resp = client.create_order(pid, batch_qty, client_order_id=coid, customer_data=customer_data)
                blum_oid = str(resp.get('order_id') or '')
                _catalog_cache['ts'] = 0.0

            state = str(resp.get('state') or '').lower()
            if resp.get('balance') is not None:
                try:
                    last_balance = float(resp['balance'])
                except Exception:
                    pass

            batch_rec = {
                'blum_order_id': blum_oid,
                'client_order_id': coid,
                'qty': batch_qty,
                'state': state,
                'price': float(resp.get('price') or 0.0),
            }
            with _orders_lock:
                cur_batches = list(completed_batches) + [batch_rec]
                if idx + 1 < len(saved_batches):
                    cur_batches.extend(saved_batches[idx + 1:])
                od['api_batches'] = cur_batches
                od['blum_order_id'] = blum_oid or od.get('blum_order_id')
                od['step'] = 'polling' if state == 'processing' else 'purchased'
                _save_orders_state()

            if state == 'processing' and blum_oid:
                resp = _poll_blum_order(client, blum_oid)
                state = str(resp.get('state') or '').lower()
                batch_rec['state'] = state
                batch_rec['price'] = float(resp.get('price') or batch_rec['price'])

            if state == 'failed':
                err_txt = str(resp.get('error') or 'Поставщик не выдал товар; средства возвращены на баланс BLUM')
                if completed_batches:
                    reason = (
                        f'Пакет {idx + 1}/{len(batch_sizes)} завершился ошибкой: {err_txt}. '
                        f'До этого уже получено {len(all_values)} поз.'
                    )
                    return {'status': 'manual', 'reason': reason, 'values': all_values, 'cost_rub': total_cost_rub}
                raise BlumApiError(0, 'BLUM_FAILED', err_txt, resp)

            if state != 'completed':
                reason = f'Заказ BLUM {blum_oid} всё ещё в статусе "{state or "processing"}" после ожидания. Нажмите «Повторить» позже — повторно не купит.'
                return {'status': 'manual', 'reason': reason, 'values': all_values, 'cost_rub': total_cost_rub}

            items_raw = resp.get('items') if isinstance(resp.get('items'), list) else []
            items_clean = [v for x in items_raw if (v := _clean_goods_value(x))]
            if not items_clean:
                reason = f'Заказ BLUM {blum_oid} имеет статус completed, но список items пуст.'
                return {'status': 'manual', 'reason': reason, 'values': all_values, 'cost_rub': total_cost_rub}

            all_values.extend(items_clean)
            instr = str(resp.get('instruction') or '').strip()
            if instr and instr not in instructions:
                instructions.append(instr)
            batch_price = float(resp.get('price') or 0.0)
            total_cost_rub += batch_price
            batch_rec['price'] = batch_price
            completed_batches.append(batch_rec)

            with _orders_lock:
                od['api_batches'] = list(completed_batches)
                od['cost_rub'] = round(total_cost_rub, 2)
                od['blum_order_ids'] = [b['blum_order_id'] for b in completed_batches if b.get('blum_order_id')]
                _save_orders_state()

        except (BlumApiError, BlumNetworkError) as e:
            if completed_batches or all_values:
                ids = ', '.join(b['blum_order_id'] for b in completed_batches if b.get('blum_order_id'))
                reason = f'Закупка остановилась на пакете {idx + 1}/{len(batch_sizes)}: {e}. Получено {len(all_values)} поз. BLUM IDs: {ids}'
                return {'status': 'manual', 'reason': reason, 'values': all_values, 'cost_rub': total_cost_rub}
            raise

    if last_balance is not None:
        global _last_balance_rub, _last_balance_ts
        _last_balance_rub = last_balance
        _last_balance_ts = time.time()

    return {
        'status': 'ready',
        'values': all_values,
        'instruction': '\n\n'.join(instructions),
        'cost_rub': round(total_cost_rub, 2),
        'source': 'api',
    }


def _fulfill_database_order(od: Dict[str, Any]) -> Dict[str, Any]:
    database_id = str(od.get('database_id') or '')
    db = _database_by_id(database_id)
    if not db:
        raise BlumApiError(409, 'DATABASE_MISSING', ERROR_HUMAN['DATABASE_MISSING'])
    values = _reserve_database_items(database_id, str(od['order_id']), int(od.get('qty', 1) or 1))
    with _orders_lock:
        od['step'] = 'delivering'
        od['database_reserved'] = len(values)
        _save_orders_state()
    _request_stock_check()
    return {'status': 'ready', 'values': values, 'instruction': '', 'cost_rub': 0.0, 'source': 'database', 'database_id': database_id}


def _finish_order(oid: str, status: str, cost_rub: float = 0.0) -> None:
    with _orders_lock:
        od = _pending.pop(oid, None)
        _processed[oid] = time.time()
        _save_orders_state()
    if od:
        _append_order_log({
            'order_id': oid,
            'product_id': od.get('product_id'),
            'product_title': od.get('product_title'),
            'qty': od.get('qty'),
            'price_rub': od.get('price_rub'),
            'cost_rub': round(float(cost_rub or od.get('cost_rub') or 0.0), 2),
            'blum_order_id': od.get('blum_order_id'),
            'api_provider': od.get('api_provider'),
            'banca_supplier_orders': [x.get('id') or x.get('order_id') for x in ((od['banca_result'].get('supplier_orders') or []) if isinstance(od.get('banca_result'), dict) else []) if isinstance(x, dict)],
            'buyer': od.get('buyer'),
            'status': status,
            'error': od.get('error', ''),
            'ts': time.time(),
            'ts_str': _now_str(),
        })
        if not str(status).startswith('COMPLETED'):
            _record_fail()
    _log_event('order_finished', order_id=oid, status=status, cost_rub=cost_rub)


def _database_manual_resolution_kb(oid: str):
    return _make_kb([
        [('✅ Считать выданным', f'bs_db_order_commit:{oid}')],
        [('♻️ Вернуть резерв в базу', f'bs_db_order_release:{oid}')],
    ])


def _fail_order(oid: str, err: BlumApiError) -> None:
    _request_stock_check()
    with _orders_lock:
        od = _pending.get(oid)
        if not od:
            return
    human = _error_human(err)
    extra = ''
    if err.code in ('OUT_OF_STOCK', 'DATABASE_STOCK') and err.extra.get('available') is not None:
        extra = f" (доступно: {err.extra.get('available')} шт.)"
    with _orders_lock:
        od = _pending.get(oid)
        if not od:
            return
        od['step'] = 'failed'
        od['error_hold'] = True
        od['error'] = f'{err.code}: {human}{extra}'
        od['attempt'] = int(od.get('attempt', 0)) + 1
        if err.code in BUSINESS_ERRORS:
            od['client_order_id'] = f"fp-{oid}-r{od['attempt']}"[:60]
            od['api_batches'] = []
            od['blum_order_id'] = None
            od['r1x_order_id'] = None
        _save_orders_state()

    _log_event('order_failed', level=logging.ERROR, order_id=oid, code=err.code, reason=human + extra, attempt=od['attempt'])
    auto_refund = bool(cfg_get('auto_refund_enabled')) and err.code in REFUNDABLE_ERRORS
    refunded = False
    if auto_refund:
        refunded = _try_refund(oid)
        if refunded:
            _finish_order(oid, 'FAILED_REFUNDED')

    kb = None
    if not refunded:
        kb = _make_kb([
            [('🔁 Повторить закупку', f'bs_retry:{oid}'), ('↩️ Вернуть деньги', f'bs_refund:{oid}')],
        ])
    _notify_admin(
        f"❌ <b>Заказ #{_esc(oid)}: закупка не удалась</b>\n"
        f"📦 {_esc(od['product_title'])} ×{od['qty']} | 👤 {_esc(od['buyer'])}\n"
        f"💵 Продажа: {od['price_rub']:.2f} {od['currency'] or '₽'}\n"
        f"🧾 Причина: {_esc(human + extra)}"
        + ('\n↩️ Авто-возврат выполнен.' if refunded else '\n\nПосле устранения причины нажмите «Повторить закупку».'),
        keyboard=kb,
        etype='failure',
    )


def _manual_check(oid: str, reason: str) -> None:
    with _orders_lock:
        od = _pending.get(oid)
        if not od:
            return
        if _order_error_hold(od) and od.get('step') in ('failed', 'manual_check'):
            return
        od['step'] = 'manual_check'
        od['error_hold'] = True
        od['error'] = reason
        _save_orders_state()
    logger.error(f'{LP} #{oid} требует проверки: {reason}')
    if str(od.get('delivery_mode') or 'api') == 'database' and od.get('database_reserved'):
        kb = _database_manual_resolution_kb(oid)
        help_text = '\n\nРезерв базы сохранён. Выберите действие после проверки чата покупателя.'
    else:
        kb = _make_kb([
            [('🔁 Повторить (безопасно)', f'bs_retry:{oid}'), ('↩️ Вернуть деньги', f'bs_refund:{oid}')],
        ])
        provider = _provider_code(od.get('api_provider'))
        if provider == 'banca':
            help_text = '\n\n«Повторить» проверит сохранённый заказ BancaStore или использует тот же Idempotency-Key при неопределённом результате покупки.'
        elif provider == 'r1x':
            help_text = '\n\n«Повторить» проверит сохранённый заказ R1X3ZYY или использует тот же ключ повторного запроса.'
        else:
            help_text = '\n\n«Повторить» использует тот же client_order_id / проверит существующий заказ BLUM без двойной покупки.'
    _notify_admin(
        f"⚠️ <b>Заказ #{_esc(oid)}: требуется проверка</b>\n"
        f"📦 {_esc(od['product_title'])} ×{od['qty']} | 👤 {_esc(od['buyer'])}\n"
        f"🧾 {_esc(reason)}{help_text}",
        keyboard=kb,
        etype='failure',
    )


def _process_order_work(oid: str) -> None:
    with _orders_lock:
        od = _pending.get(oid)
        if not od:
            return
        od['step'] = 'processing'
        _save_orders_state()

    delivery_mode = str(od.get('delivery_mode') or 'api')
    try:
        result = _fulfill_database_order(od) if delivery_mode == 'database' else _fulfill_api_order(od)
    except BlumNetworkError as e:
        _manual_check(oid, str(e))
        return
    except BlumApiError as e:
        _fail_order(oid, e)
        return
    except Exception as e:
        logger.exception(f'{LP} #{oid} неожиданная ошибка выдачи: {e}')
        _notify_admin(f'⚠️ <b>Ошибка плагина в заказе #{_esc(oid)}</b>\n{_esc(str(e)[:300])}', etype='error')
        _manual_check(oid, str(e))
        return

    if result.get('status') == 'waiting':
        with _orders_lock:
            first = not od.get('banca_wait_notified')
            od.update(step='banca_waiting', banca_next_poll=time.time()+30, banca_wait_notified=True)
            _save_orders_state()
        if first:
            _notify_admin(f'⏳ BancaStore: заказ #{_esc(oid)} принят, ожидаем выдачу.', etype='new_order')
        return

    if result.get('status') == 'manual':
        _manual_check(oid, str(result.get('reason') or 'Требуется ручная проверка'))
        return

    values = list(result.get('values') or [])
    instruction = str(result.get('instruction') or '')
    with _orders_lock:
        current = _pending.get(oid)
        if current:
            if _provider_code(current.get('api_provider')) == 'banca' and delivery_mode == 'api':
                try:
                    _banca_checkpoint(current, step='sending', sending_started_at=time.time())
                except Exception:
                    _manual_check(oid, 'BancaStore: не удалось записать состояние перед выдачей. Отправка остановлена.')
                    return
            else:
                current['step'] = 'sending'
                current['sending_started_at'] = time.time()
                _save_orders_state()

    delivery = _send_goods(
        oid,
        od['chat_id'],
        od['buyer'],
        values,
        od['product_title'],
        od['qty'],
        instruction=instruction,
    )
    cost_rub = float(result.get('cost_rub') or 0.0)

    if not delivery.get('goods_sent'):
        with _orders_lock:
            current = _pending.get(oid)
            if current:
                current['delivery_uncertain'] = True
                if delivery_mode == 'database':
                    current['database_uncertain'] = True
                current['error'] = 'FunPay не подтвердил полную отправку всех сообщений с товаром'
                _save_orders_state()
        _manual_check(oid, 'Результат отправки товара в FunPay неопределён. Повторная автовыдача заблокирована во избежание дубля.')
        return

    if not delivery.get('footer_sent'):
        _notify_admin(f'⚠️ <b>Заказ #{_esc(oid)}: товар выдан, но финальное сообщение не отправилось</b>', etype='error')

    if delivery_mode == 'database':
        try:
            _commit_database_reservation(str(od.get('database_id') or ''), oid)
        except Exception as e:
            with _orders_lock:
                current = _pending.get(oid)
                if current:
                    current['step'] = 'manual_check'
                    current['error_hold'] = True
                    current['database_uncertain'] = True
                    current['error'] = f'Товар отправлен, но резерв базы не списался: {e}'
                    _save_orders_state()
            _notify_admin(
                f'⚠️ <b>Заказ #{_esc(oid)}: товар отправлен, но база не обновилась</b>\n{_esc(str(e)[:250])}',
                keyboard=_database_manual_resolution_kb(oid),
                etype='failure',
            )
            return

    _finish_order(oid, 'COMPLETED', cost_rub)
    _record_sale(
        int(od.get('product_id') or 0),
        od['product_title'],
        int(od['qty']),
        od['price_rub'] if od['currency'] in ('', 'rub', '₽') else 0.0,
        cost_rub,
        provider=_provider_code(od.get('api_provider')),
    )
    _request_stock_check()

    bal_txt = ''
    provider = _provider_code(od.get('api_provider'))
    if delivery_mode == 'api':
        if provider == 'banca':
            try:
                bal = _refresh_banca_balance()
                if bal is not None:
                    bal_txt = f'\n💰 Баланс BancaStore: {_fmt_rub(bal)}'
            except Exception:
                pass
        elif provider == 'gord':
            try:
                bal = _refresh_gord_balance()
                if bal is not None:
                    bal_txt = f'\n💰 Баланс Gord Store: {_fmt_rub(bal)}'
            except Exception:
                pass
        elif provider == 'snow':
            try:
                bal = _refresh_snow_balance()
                if bal is not None:
                    bal_txt = f'\n💰 Баланс Snow Shop: {_fmt_rub(bal)}'
            except Exception:
                pass
        elif provider == 'utcv':
            try:
                bal = _refresh_utcv_balance()
                if bal is not None:
                    bal_txt = f'\n💰 Баланс utcv shop: {_fmt_rub(bal)}'
            except Exception:
                pass
        elif provider == 'r1x':
            try:
                bal = _refresh_r1x_balance()
                if bal is not None:
                    bal_txt = f'\n💰 Баланс R1X3ZYY: {_fmt_rub(bal)}'
            except Exception:
                if _r1x_last_balance_rub is not None:
                    bal_txt = f'\n💰 Баланс R1X3ZYY: {_fmt_rub(_r1x_last_balance_rub)}'
        else:
            try:
                bal = _refresh_balance()
                if bal is not None:
                    bal_txt = f'\n💰 Баланс BLUM: {_fmt_rub(bal)}'
            except Exception:
                if _last_balance_rub is not None:
                    bal_txt = f'\n💰 Баланс BLUM: {_fmt_rub(_last_balance_rub)}'

    source_txt = '🗃 Локальная база' if delivery_mode == 'database' else (_provider_label(provider) + ' API')
    warn = ''
    if delivery_mode == 'api' and od['currency'] in ('', 'rub', '₽') and od['price_rub'] and cost_rub and od['price_rub'] < cost_rub:
        warn = f"\n⚠️ <b>Продано дешевле закупки!</b> ({od['price_rub']:.2f} ₽ &lt; {cost_rub:.2f} ₽)"

    _notify_admin(
        f"✅ <b>Заказ #{_esc(oid)} выдан</b>\n"
        f"📦 {_esc(od['product_title'])} ×{od['qty']}\n"
        f"👤 {_esc(od['buyer'])}\n"
        f"🚚 {source_txt}\n"
        f"💵 Продажа: {od['price_rub']:.2f} {od['currency'] or '₽'} | Закупка: {_fmt_rub(cost_rub)}{bal_txt}{warn}",
        etype='success',
    )


def process_order(oid: str, manual: bool = False) -> None:
    with _orders_lock:
        od = _pending.get(oid)
        if (not od or oid in _banca_running or oid in _processed
                or od.get('delivery_uncertain') or od.get('database_uncertain')):
            return
        if _order_error_hold(od):
            if not manual:
                return
            od['error_hold'] = False
            od['error'] = ''
            od['step'] = 'processing'
            _save_orders_state()
        is_banca = _provider_code(od.get('api_provider')) == 'banca' and od.get('delivery_mode') == 'api'
        _banca_running.add(oid)
    try:
        if is_banca:
            paid, status = _funpay_order_paid_state(oid)
            if paid is not True:
                _manual_check(oid, f'BancaStore: статус FunPay не подтверждён: {status}')
                return
        _process_order_work(oid)
    except Exception as e:
        logger.exception(f'{LP} #{oid} ошибка обработки заказа: {e}')
        _manual_check(oid, str(e))
    finally:
        with _orders_lock:
            _banca_running.discard(oid)
        _request_stock_check()


def _message_chat_id(event: Any, msg: Any = None):
    for obj in (msg, event):
        if obj is None:
            continue
        for attr in ('chat_id', 'chatId'):
            cid = _normalize_chat_id(getattr(obj, attr, None))
            if cid is not None:
                return cid
        chat = getattr(obj, 'chat', None)
        cid = _normalize_chat_id(getattr(chat, 'id', None))
        if cid is not None:
            return cid
    return None


def _is_own_message(msg: Any) -> bool:
    if cardinal is None or msg is None:
        return False
    try:
        my_id = getattr(cardinal.account, 'id', None)
        author_id = getattr(msg, 'author_id', None)
        if my_id is not None and author_id is not None and int(my_id) == int(author_id):
            return True
        my_name = str(getattr(cardinal.account, 'username', '') or '').strip().lower()
        author = str(getattr(msg, 'author', '') or '').strip().lower()
        if my_name and author and my_name == author:
            return True
        if getattr(msg, 'by_bot', False):
            return True
    except Exception:
        pass
    return False


def _pending_awaiting_data_for_chat(chat_id: Optional[int]) -> Optional[str]:
    if chat_id is None:
        return None
    cid_str = str(chat_id)
    with _orders_lock:
        for oid, od in _pending.items():
            if (not _order_error_hold(od) and str(od.get('step') or '') == 'awaiting_customer_data'
                    and str(od.get('chat_id') or '') == cid_str):
                return str(oid)
    return None


def _handle_customer_data_reply(event: Any, msg: Any, text: str) -> bool:
    chat_id = _message_chat_id(event, msg)
    oid = _pending_awaiting_data_for_chat(chat_id)
    if not oid:
        return False
    if _is_own_message(msg):
        return False
    clean = str(text or '').strip()
    if not clean or ORDER_PAID_RE.search(clean):
        return False
    msg_type = str(getattr(msg, 'type', '') or '').upper()
    if 'NON_SYSTEM' not in msg_type and msg_type and msg_type != 'MESSAGE':
        if any(tok in msg_type for tok in ('ORDER', 'FEEDBACK', 'REFUND', 'SYSTEM')):
            return False

    with _orders_lock:
        od = _pending.get(oid)
        if not od or _order_error_hold(od) or str(od.get('step') or '') != 'awaiting_customer_data':
            return False
        od['customer_data'] = clean[:500]
        od['step'] = 'processing'
        _save_orders_state()

    _log_event('customer_data_captured', order_id=oid, chat_id=chat_id)
    _fp_send(od['chat_id'], f'✅ Данные по заказу #{oid} получены! Выполняю заказ, пожалуйста, подождите…', od['buyer'])
    threading.Thread(target=process_order, args=(oid,), daemon=True).start()
    return True


def _handle_new_order_work(cardinal_obj, event, *args) -> None:
    global cardinal
    if cardinal is None:
        cardinal = cardinal_obj
    if not cfg_get('plugin_enabled'):
        return
    order = getattr(event, 'order', None) or event
    oid = str(getattr(order, 'id', '') or '')
    if not oid:
        return
    raw_status = getattr(order, 'status', None)
    status_txt = str(getattr(raw_status, 'name', None) or getattr(raw_status, 'value', None) or raw_status or '')
    if status_txt and status_txt.upper().split('.')[-1] != 'PAID':
        return
    with _orders_lock:
        if oid in _processed or oid in _pending or oid in _seen:
            return
        _seen.add(oid)

    try:
        key, raw_binding, full_order = _find_binding(order, event)
        binding = _normalize_binding(raw_binding) if raw_binding else None
    except Exception as e:
        logger.error(f'{LP} #{oid} ошибка матчинга: {e}')
        key, binding, full_order = (None, None, None)

    if not binding:
        with _orders_lock:
            _seen.discard(oid)
            if getattr(event, 'lot_id', None) is not None:
                _rejected[oid] = time.time()
                if len(_rejected) > 1000:
                    for k in sorted(_rejected, key=_rejected.get)[:500]:
                        _rejected.pop(k, None)
        return

    amount = getattr(full_order, 'amount', None) if full_order is not None else None
    if amount is None:
        amount = getattr(order, 'amount', None)
    try:
        amount = max(int(amount), 1)
    except Exception:
        amount = 1
    per_sale = _binding_qty_per_unit(binding)
    qty = per_sale * amount

    mode = str(binding.get('delivery_mode') or 'api')
    provider = _provider_code(binding.get('api_provider'))
    database_id = str(binding.get('database_id') or '')
    product_id = int(binding.get('product_id') or 0)
    product_code = str(binding.get('product_code') or '').strip()
    product_title = str(binding.get('product_title') or product_code or f'товар {product_id}')

    if mode == 'database':
        db = _database_by_id(database_id)
        if not db:
            with _orders_lock:
                _seen.discard(oid)
                _rejected[oid] = time.time()
            _notify_admin(
                f'⚠️ <b>Заказ #{_esc(oid)}: неверная привязка базы</b>\nЛот: {key}\nБаза не найдена. Выдача остановлена.',
                etype='failure',
            )
            return
        product_id = int(db.get('product_id') or 0)
        product_title = str(db.get('product_title') or product_title)

    requires_cd = False
    desc_hint = str(binding.get('product_description') or '').strip()
    fq = binding.get('fixed_quantity')
    if mode == 'api' and provider == 'blum' and product_id > 0:
        item = _catalog_product_by_id(product_id, max_age=120.0)
        if item is not None:
            requires_cd = bool(item.get('requires_customer_data', False))
            if not desc_hint:
                desc_hint = str(item.get('description') or item.get('description_en') or '').strip()
            if item.get('fixed_quantity'):
                try:
                    fq = int(item['fixed_quantity'])
                except Exception:
                    pass
        else:
            requires_cd = bool(binding.get('requires_customer_data', False))

    static_cd = str(binding.get('static_customer_data') or '').strip()
    currency = ''
    try:
        cur = getattr(full_order, 'currency', None) if full_order is not None else None
        if cur is None:
            cur = getattr(order, 'currency', None)
        currency = str(getattr(cur, 'code', None) or cur or '').lower()
    except Exception:
        pass

    chat_id = _normalize_chat_id(getattr(full_order, 'chat_id', None) if full_order is not None else None)
    if chat_id is None:
        chat_id = _normalize_chat_id(getattr(order, 'chat_id', None))
    buyer = (
        (getattr(full_order, 'buyer_username', None) if full_order is not None else None)
        or getattr(order, 'buyer_username', None)
        or ''
    )
    if chat_id is None and buyer:
        try:
            chat = cardinal.account.get_chat_by_name(buyer, True)
            if chat:
                chat_id = _normalize_chat_id(getattr(chat, 'id', None))
        except Exception:
            pass

    raw_price = getattr(full_order, 'sum', None) if full_order is not None else None
    if raw_price is None:
        raw_price = getattr(order, 'price', None) if getattr(order, 'price', None) is not None else getattr(order, 'sum', None)

    od = {
        'order_id': oid,
        'lot_key': key,
        'delivery_mode': mode,
        'api_provider': provider,
        'database_id': database_id,
        'product_id': product_id,
        'product_code': product_code,
        'product_title': product_title,
        'qty_per_unit': per_sale,
        'fixed_quantity': fq,
        'qty': qty,
        'amount': amount,
        'price_rub': _parse_price(raw_price),
        'currency': currency,
        'buyer': buyer,
        'chat_id': chat_id,
        'requires_customer_data': requires_cd,
        'customer_data': static_cd if (requires_cd and static_cd) else '',
        'step': 'awaiting_customer_data' if (requires_cd and not static_cd) else 'processing',
        'attempt': 0,
        'client_order_id': f'fp-{oid}'[:60],
        'blum_order_id': None,
        'r1x_order_id': None,
        'blum_order_ids': [],
        'api_batches': [],
        'cost_rub': 0.0,
        'error': '',
        'created_at': time.time(),
        'created_at_str': _now_str(),
    }

    with _orders_lock:
        _pending[oid] = od
        _seen.discard(oid)
        _save_orders_state()

    source = '🗃 Локальная база' if mode == 'database' else (_provider_label(provider) + ' API')
    _log_event('order_received', order_id=oid, lot_id=key, mode=mode, product_id=product_id, qty=qty, buyer=buyer, awaiting_cd=(od['step'] == 'awaiting_customer_data'))
    _notify_admin(
        f"🛒 <b>Новый заказ #{_esc(oid)}</b>\n"
        f"📦 {_esc(product_title)} ×{qty}\n"
        f"👤 {_esc(buyer)}\n"
        f"🚚 Источник: {source}\n"
        f"💵 Продажа: {od['price_rub']:.2f} {od['currency'] or '₽'}"
        + ('\n📝 Ожидаем данные от покупателя (customer_data).' if od['step'] == 'awaiting_customer_data' else ''),
        etype='new_order',
    )

    if od['step'] == 'awaiting_customer_data':
        hint = f'Инструкция: {desc_hint[:400]}' if desc_hint else 'Укажите требуемые данные (например, email или почта | пароль).'
        _fp_send(
            od['chat_id'],
            _buyer_message(
                'ask_customer_data',
                order_id=oid,
                order_url=f'https://funpay.com/orders/{oid}/',
                product_title=product_title,
                qty=qty,
                hint=hint,
            ),
            buyer,
        )
        return

    _fp_send(
        od['chat_id'],
        _buyer_message('payment_received', order_id=oid, order_url=f'https://funpay.com/orders/{oid}/', product_title=product_title, qty=qty),
        buyer,
    )
    threading.Thread(target=process_order, args=(oid,), daemon=True).start()


def _stock_command_claim(event: Any, msg: Any, chat_id: Any, text: str) -> bool:
    now = time.time()
    message_id = None
    for obj in (msg, event):
        message_id = getattr(obj, 'id', None) or getattr(obj, 'message_id', None)
        if message_id is not None:
            break
    key = f'{chat_id}:{message_id or text.casefold()}'
    with _stock_command_lock:
        for old_key, ts in list(_stock_command_seen.items()):
            if now - ts > 60:
                _stock_command_seen.pop(old_key, None)
        if key in _stock_command_seen:
            return False
        _stock_command_seen[key] = now
    return True


def _is_buyer_stock_msg(msg: Any) -> bool:
    if msg is None:
        return False
    if getattr(msg, 'by_bot', False) or getattr(msg, 'by_vertex', False):
        return False
    author_id = getattr(msg, 'author_id', None)
    if str(author_id or '') == '0':
        return False
    my_id = getattr(getattr(cardinal, 'account', None), 'id', None) if cardinal is not None else None
    if my_id is not None and author_id is not None and str(author_id) == str(my_id):
        return False
    author = str(getattr(msg, 'author', None) or '').strip().lower()
    if author in ('funpay', 'system', 'система'):
        return False
    return True


def _handle_stock_command(event: Any, msg: Any, text: str) -> bool:
    clean = str(text or '').strip()
    match = STOCK_COMMAND_RE.fullmatch(clean)
    if not match and not STOCK_COMMAND_HELP_RE.fullmatch(clean):
        return False
    chat_id = _message_chat_id(event, msg)
    if chat_id is None or not _is_buyer_stock_msg(msg):
        return True
    if not _stock_command_claim(event, msg, chat_id, clean):
        return True
    if not cfg_get('buyer_stock_command_enabled'):
        _fp_send(chat_id, '📦 Проверка остатков сейчас отключена продавцом.')
        return True
    if not match or int(match.group(1)) <= 0:
        _fp_send(chat_id, '📦 Укажите ID лота FunPay. Например: !сток_12345678')
        return True
    lot_id = str(int(match.group(1)))
    try:
        with _bindings_lock:
            raw_binding = _bindings.get(lot_id)
            binding = _normalize_binding(raw_binding) if isinstance(raw_binding, dict) else None
        if binding is None or _is_lot_ignored(lot_id):
            _fp_send(chat_id, f'❌ Лот #{lot_id} не найден. Проверьте ID лота FunPay.')
            return True
        if not binding.get('enabled', True):
            _fp_send(chat_id, f'📦 Лот #{lot_id} сейчас недоступен.')
            return True
        stock = _binding_effective_stock(binding, max_age=5.0)
        title = _clean_text(str(binding.get('lot_name') or ''))
        if not title:
            lot = next((row for row in _cached_funpay_lots() if str(row.get('lot_id')) == lot_id), {})
            title = _clean_text(str(lot.get('title') or binding.get('product_title') or ''))
        lines = [f'📦 Остаток товара (LOT #{lot_id})']
        if title:
            lines.append(title[:180])
        lines.append(f'В наличии: {stock} шт.' if stock > 0 else 'В наличии: 0 шт. — товар закончился.')
        _fp_send(chat_id, '\n'.join(lines))
        _log_event('stock_command_ok', lot_id=lot_id, chat_id=chat_id, stock=stock)
    except Exception as e:
        _fp_send(chat_id, '⚠️ Не удалось проверить остаток. Попробуйте немного позже.')
        _log_event('stock_command_error', level=logging.WARNING, lot_id=lot_id, chat_id=chat_id, error=str(e)[:200])
    return True


def _handle_new_message_work(cardinal_obj, event, *args) -> None:
    global cardinal
    if cardinal is None:
        cardinal = cardinal_obj
    if not cfg_get('plugin_enabled'):
        return
    msg = getattr(event, 'message', None) or event
    text = _clean_text(str(getattr(msg, 'content', None) or getattr(msg, 'text', None) or ''))
    if _handle_stock_command(event, msg, text):
        return
    if _handle_customer_data_reply(event, msg, text):
        return
    m = ORDER_PAID_RE.search(text)
    if not m:
        return
    oid = m.group(1)
    with _orders_lock:
        if oid in _processed or oid in _pending or oid in _seen or oid in _rejected:
            return
    if not _configured_bindings():
        return
    try:
        full = cardinal.account.get_order(oid)
    except Exception as e:
        logger.warning(f'{LP} fallback get_order({oid}): {e}')
        return
    status = str(getattr(full, 'status', '') or '')
    if status and 'PAID' not in status.upper():
        return
    logger.info(f'{LP} #{oid} перехвачен из сообщения (fallback)')
    handle_new_order(cardinal, SimpleNamespace(order=full, lot_id=_object_value(full, 'lot_id'), offer_id=_object_value(full, 'offer_id')))


def _funpay_order_paid_state(order_id: str) -> Tuple[Optional[bool], str]:
    if cardinal is None or getattr(cardinal, 'account', None) is None:
        return (None, 'Cardinal недоступен')
    try:
        order = cardinal.account.get_order(str(order_id))
    except Exception as e:
        return (None, str(e)[:180])
    raw = getattr(order, 'status', None)
    status = str(getattr(raw, 'name', None) or getattr(raw, 'value', None) or raw or '')
    if not status:
        return (None, 'пустой статус')
    return (status.upper().split('.')[-1] == 'PAID', status)


def _recover_pending_orders_after_restart() -> None:
    with _orders_lock:
        snapshot = [(str(oid), dict(od)) for oid, od in _pending.items()]
    resumed = 0
    for oid, od in snapshot:
        if _order_error_hold(od):
            continue
        try:
            age = time.time() - float(od.get('created_at', 0) or 0)
        except Exception:
            age = 0
        if age > 172800:
            _manual_check(oid, 'Незавершённый заказ старше 48 часов.')
            continue
        step = str(od.get('step') or 'processing')
        if oid in _processed or step == 'delivered':
            if str(od.get('delivery_mode') or 'api') == 'database' and od.get('database_reserved'):
                _manual_check(oid, 'После рестарта остался резерв базы — проверьте вручную.')
            else:
                with _orders_lock:
                    _pending.pop(oid, None)
                    _save_orders_state()
            continue
        if step == 'awaiting_customer_data':
            continue
        if step in ('sending', 'delivering') and _provider_code(od.get('api_provider')) == 'banca':
            with _orders_lock:
                if oid in _pending:
                    _pending[oid]['delivery_uncertain'] = True
                    _save_orders_state()
        if step in ('sending', 'delivering', 'manual_check', 'failed'):
            _manual_check(oid, 'До рестарта выдача уже могла начаться. Повторная автоотправка заблокирована.')
            continue
        paid, status = _funpay_order_paid_state(oid)
        if paid is False:
            _finish_order(oid, 'NOT_PAID_AFTER_RESTART', float(od.get('cost_rub') or 0.0))
            continue
        if paid is not True:
            _manual_check(oid, f'Не удалось проверить статус FunPay после рестарта: {status}')
            continue
        resumed += 1
        threading.Thread(target=process_order, args=(oid,), daemon=True).start()
    if resumed:
        _notify_admin(f'🔄 После рестарта безопасно возобновлено заказов: {resumed}', etype=None)



def _balance_loop(stop_event: Optional[threading.Event] = None, generation: Optional[int] = None) -> None:
    global _low_balance_alerted, _r1x_low_balance_alerted
    global _banca_low_balance_alerted
    event = stop_event or _stop_event
    while not event.is_set() and (generation is None or generation == _runtime_generation):
        try:
            interval = max(float(cfg_get('balance_check_interval_min') or 10), 1.0) * 60.0
        except Exception:
            interval = 600.0
        if event.wait(interval) or (generation is not None and generation != _runtime_generation):
            break
        if not cfg_get('plugin_enabled'):
            continue
        threshold = float(cfg_get('low_balance_threshold_rub') or 0.0)
        if _get_client() is not None and not _provider_in_cooldown('blum'):
            was_alerted = bool((_provider_health.get('blum') or {}).get('alerted'))
            try:
                bal = _refresh_balance()
                if bal is not None and threshold > 0:
                    if bal < threshold and not _low_balance_alerted:
                        _low_balance_alerted = True
                        _notify_admin(
                            f'⚠️ <b>Низкий баланс BLUM Store: {_fmt_rub(bal)}</b> (порог {_fmt_rub(threshold)})\n'
                            f'Пополните в меню плагина или в {BLUM_BOT_URL}.',
                            etype='low_balance',
                        )
                    elif bal >= threshold and _low_balance_alerted:
                        _low_balance_alerted = False
                        _notify_admin(f'✅ Баланс BLUM Store восстановлен: {_fmt_rub(bal)}', etype='low_balance')
            except Exception as e:
                logger.warning(f'{LP} balance loop (blum): {e}')
                if not was_alerted:
                    _notify_admin(f'⚠️ <b>BLUM Store недоступен</b> (повтор через 1 ч.)\n{_esc(str(e)[:280])}', etype='error')
        if _get_r1x_client() is not None and not _provider_in_cooldown('r1x'):
            was_alerted = bool((_provider_health.get('r1x') or {}).get('alerted'))
            try:
                rbal = _refresh_r1x_balance()
                if rbal is not None and threshold > 0:
                    if rbal < threshold and not _r1x_low_balance_alerted:
                        _r1x_low_balance_alerted = True
                        _notify_admin(
                            f'⚠️ <b>Низкий баланс R1X3ZYY: {_fmt_rub(rbal)}</b> (порог {_fmt_rub(threshold)})\n'
                            'Пополните баланс в боте R1X3ZYY.',
                            etype='low_balance',
                        )
                    elif rbal >= threshold and _r1x_low_balance_alerted:
                        _r1x_low_balance_alerted = False
                        _notify_admin(f'✅ Баланс R1X3ZYY восстановлен: {_fmt_rub(rbal)}', etype='low_balance')
            except Exception as e:
                logger.warning(f'{LP} balance loop (r1x): {e}')
                if not was_alerted:
                    _notify_admin(f'⚠️ <b>R1X3ZYY недоступен</b> (повтор через 1 ч.)\n{_esc(str(e)[:280])}', etype='error')

        if _get_banca_client() is not None and not _provider_in_cooldown('banca'):
            try:
                bal = _refresh_banca_balance()
                low = bal is not None and threshold > 0 and bal < threshold
                if low != _banca_low_balance_alerted:
                    _banca_low_balance_alerted = low
                    _notify_admin(f'{"⚠️ Низкий баланс" if low else "✅ Баланс восстановлен"} BancaStore: {_fmt_rub(bal)}', etype='low_balance')
            except Exception as e:
                logger.warning('%s BancaStore balance: %s', LP, e)

        if _get_gord_client() is not None and not _provider_in_cooldown('gord'):
            try:
                _refresh_gord_balance()
            except Exception as e:
                logger.warning('%s Gord Store balance: %s', LP, e)

        if _get_snow_client() is not None and not _provider_in_cooldown('snow'):
            try:
                _refresh_snow_balance()
            except Exception as e:
                logger.warning('%s Snow Shop balance: %s', LP, e)

        if _get_utcv_client() is not None and not _provider_in_cooldown('utcv'):
            try:
                _refresh_utcv_balance()
            except Exception as e:
                logger.warning('%s utcv shop balance: %s', LP, e)


def _stock_check_once() -> None:
    if not cfg_get('plugin_enabled') or time.time() < _lot_retry_at:
        return
    bindings = _enabled_bindings()
    if not bindings:
        return
    auto_stock = bool(cfg_get('auto_lots_by_stock'))
    auto_balance = bool(cfg_get('auto_lots_by_balance'))
    reenable_api = bool(cfg_get('auto_reenable_api_lots'))
    disabled_stock: List[str] = []
    disabled_balance: List[str] = []
    enabled_now: List[str] = []
    changed = False

    balances: Dict[str, Optional[float]] = {}
    if auto_balance:
        providers = {
            _provider_code(b.get('api_provider'))
            for b in bindings.values() if str(b.get('delivery_mode') or 'api') == 'api'
        }
        for provider in providers:
            if _provider_in_cooldown(provider):
                balances[provider] = None
                continue
            try:
                now = time.time()
                if provider in ('banca', 'gord', 'snow', 'utcv'):
                    ts, cached = _provider_balance_cache(provider)
                    balances[provider] = cached if ts and now - ts <= 45 else _store_functions(provider)[3]()
                elif provider == 'r1x':
                    if _get_r1x_client() is None:
                        balances[provider] = None
                    elif _r1x_last_balance_ts > 0 and now - _r1x_last_balance_ts <= 45.0:
                        balances[provider] = _r1x_last_balance_rub
                    else:
                        balances[provider] = _refresh_r1x_balance()
                else:
                    if _get_client() is None:
                        balances[provider] = None
                    elif _last_balance_ts > 0 and now - _last_balance_ts <= 45.0:
                        balances[provider] = _last_balance_rub
                    else:
                        balances[provider] = _refresh_balance()
            except Exception as exc:
                balances[provider] = None
                _provider_mark_unreachable(provider, exc)
                logger.warning('%s Проверка баланса %s: %s (пауза 1 ч.)', LP, provider, exc)

    for lot_id, binding in bindings.items():
        if _stop_event.is_set() or time.time() < _lot_retry_at:
            break
        mode = str(binding.get('delivery_mode') or 'api')
        provider = _provider_code(binding.get('api_provider'))
        if mode == 'api' and _provider_in_cooldown(provider):
            continue
        try:
            source_effective = _binding_effective_stock(binding, max_age=30.0)
            in_stock, raw_stock = _binding_source_stock(binding, max_age=30.0)
            affordable, cost, balance = (None, None, None)
            if auto_balance and mode == 'api':
                affordable, cost, balance = _binding_balance_limit(binding, balances=balances, max_age=30.0)
            insufficient = affordable is not None and affordable < 1
            effective = min(source_effective, affordable) if affordable is not None else source_effective
            source_empty = source_effective <= 0

            if mode == 'database':
                source_id = str(binding.get('database_id') or '')
                source_key = f'db:{source_id}'
            elif provider == 'r1x':
                source_id = str(binding.get('product_code') or '')
                source_key = f'r1x:{source_id}'
            else:
                source_id = str(binding.get('product_id') or '')
                source_key = f'{provider}:{source_id}'

            prev_marker = _auto_disabled.get(lot_id)
            balance_verified = mode == 'database' or not auto_balance or affordable is not None
            can_reenable = (not source_empty and not insufficient and balance_verified
                            and (mode == 'database' or reenable_api))
            should_disable = (source_empty and auto_stock) or (insufficient and auto_balance)
            desired_active: Optional[bool] = None
            if should_disable:
                desired_active = False
            elif prev_marker is not None and can_reenable:
                desired_active = True

            sync_ok, _, sync_info = _sync_binding_stock(
                lot_id, binding, force=False, write_tag=False,
                effective_override=effective, desired_active=desired_active,
            )
        except Exception as exc:
            logger.warning('%s Остаток/баланс лота %s неизвестен: %s', LP, lot_id, exc)
            continue

        source_title = str(binding.get('product_title') or source_id or 'источник')
        if mode == 'database':
            db = _database_by_id(source_id)
            if db:
                source_title = f"база «{db.get('name')}»"

        alert_key = f'{source_key}:{lot_id}'
        if source_empty:
            if alert_key not in _oos_alerted:
                _oos_alerted.add(alert_key)
                suffix = ' Лот выключаю автоматически.' if auto_stock else ''
                _notify_admin(
                    f'📦 <b>Товар для лота {lot_id} закончился</b>\n{_esc(source_title)}: доступно 0.{suffix}',
                    etype='out_of_stock',
                )
        elif alert_key in _oos_alerted:
            _oos_alerted.discard(alert_key)
            stock_lbl = '∞' if raw_stock is None else f'{raw_stock} шт.'
            _notify_admin(
                f'✅ Товар для лота {lot_id} снова в наличии: {_esc(source_title)} ({stock_lbl})',
                etype='out_of_stock',
            )

        if not sync_ok:
            continue
        if sync_info.get('active_changed') is False:
            if insufficient:
                _auto_disabled[lot_id] = f'balance:{source_key}'
                disabled_balance.append(lot_id)
                _notify_admin(
                    f'💸 <b>Лот {lot_id} отключён — не хватает баланса {_provider_label(provider)}</b>\n'
                    f'{_esc(source_title)}: нужно {_fmt_rub(cost)}, на API {_fmt_rub(balance)}.',
                    etype='low_balance',
                )
            else:
                _auto_disabled[lot_id] = source_key
                disabled_stock.append(lot_id)
            changed = True
        elif sync_info.get('active_changed') is True and prev_marker is not None:
            _auto_disabled.pop(lot_id, None)
            enabled_now.append(lot_id)
            changed = True
            if str(prev_marker).startswith('balance:'):
                _notify_admin(
                    f'✅ <b>Лот {lot_id} снова включён</b>: баланс API достаточен для закупки {_esc(source_title)}.',
                    etype='low_balance',
                )
        elif prev_marker is not None and insufficient and not str(prev_marker).startswith('balance:'):
            _auto_disabled[lot_id] = f'balance:{source_key}'
            changed = True
        time.sleep(0.1)

    if changed:
        _save_auto_disabled()
    if disabled_stock:
        _notify_admin('🔴 Автовыключены лоты (нет товара): ' + ', '.join(disabled_stock), etype='out_of_stock')
    if disabled_balance:
        _log_event('balance_lots_disabled', lots=','.join(disabled_balance))
    if enabled_now:
        _notify_admin('🟢 Автовключены лоты: ' + ', '.join(enabled_now), etype='out_of_stock')


def _cleanup_runtime_memory() -> None:
    now = time.time()
    with _orders_lock:
        for key, ts in list(_rejected.items()):
            if now - float(ts or 0) > RUNTIME_EPHEMERAL_TTL_SEC:
                _rejected.pop(key, None)


def _stock_loop(stop_event: Optional[threading.Event] = None, generation: Optional[int] = None) -> None:
    event = stop_event or _stop_event
    while not event.is_set() and (generation is None or generation == _runtime_generation):
        try:
            interval = max(20.0, float(cfg_get('fp_auto_sync_sec') or 60))
        except Exception:
            interval = 60.0
        _stock_wake.wait(timeout=interval)
        _stock_wake.clear()
        if event.is_set() or (generation is not None and generation != _runtime_generation):
            break
        try:
            _stock_check_once()
            _cleanup_runtime_memory()
        except Exception as e:
            logger.warning(f'{LP} stock loop: {e}')


def _banca_poll_loop(event, generation):
    while not event.wait(30) and generation == _runtime_generation:
        try:
            _resume_banca_waiting()
        except Exception as e:
            logger.warning('%s BancaStore poll: %s', LP, e)


def start_background_loops(stop_event: Optional[threading.Event] = None, generation: Optional[int] = None) -> None:
    event = stop_event or _stop_event
    gen = _runtime_generation if generation is None else generation
    threading.Thread(target=_balance_loop, args=(event, gen), daemon=True, name=f'blum-balance-{gen}').start()
    threading.Thread(target=_stock_loop, args=(event, gen), daemon=True, name=f'blum-stock-{gen}').start()
    threading.Thread(target=_banca_poll_loop, args=(event, gen), daemon=True, name=f'banca-poll-{gen}').start()
    _stock_wake.set()



def _onoff(key: str) -> str:
    return 'ВКЛ' if cfg_get(key) else 'ВЫКЛ'


def _plugin_home(chat_id, message_id=None) -> None:
    text = (
        f'🧩 <b>Плагин:</b> {_esc(NAME)}\n'
        f'📦 <b>Версия:</b> {VERSION}\n'
        f'👥 <b>Авторы:</b> <a href="{CREATOR_URL}">{CREDITS}</a>\n\n'
        'Выберите раздел ниже.'
    )
    kb = _make_kb([
        [('⚙️ Настройки', 'bs_main'), ('ℹ️ Информация', 'bs_info')],
        [('⬆️ Обновить плагин', 'bs_update'), ('🗑 Удалить', 'bs_delete_ask')],
        [('🔙 К списку плагинов', CB_PLUGINS_LIST_OPEN)],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _plugin_info(chat_id, message_id=None) -> None:
    text = (
        f'ℹ️ <b>Информация</b>\n\n'
        'Полезные ссылки для плагина:'
    )
    if tg_types:
        kb = tg_types.InlineKeyboardMarkup()
        kb.row(tg_types.InlineKeyboardButton('📖 Инструкция', url=INSTRUCTION_URL))
        kb.row(
            tg_types.InlineKeyboardButton('👤 Автор', url=CREATOR_URL),
            tg_types.InlineKeyboardButton('📢 Канал', url=CHANNEL_URL),
        )
        kb.row(
            tg_types.InlineKeyboardButton('💬 Чат', url=GROUP_URL),
            tg_types.InlineKeyboardButton('💻 GitHub', url=REPOSITORY_URL),
        )
        kb.row(tg_types.InlineKeyboardButton('◀️ Назад', callback_data='bs_home'))
    else:
        kb = None
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _plugin_update_menu(chat_id, message_id=None) -> None:
    text = (
        f'⬆️ <b>Обновление {_esc(NAME)}</b>\n\n'
        f'Текущая версия: <code>{VERSION}</code>\n\n'
        'Выберите способ обновления:'
    )
    kb = _make_kb([
        [('📥 Локальное обновление (.py)', 'bs_update_local')],
        [('🌐 Обновить онлайн', 'bs_update_online')],
        [('◀️ Назад', 'bs_home')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _install_online_update() -> Dict[str, Any]:
    repo_slug = REPOSITORY_URL.rstrip('/').split('github.com/', 1)[-1]
    candidates = [
        f'https://raw.githubusercontent.com/{repo_slug}/main/Auto-AI-Seller.py',
        f'https://raw.githubusercontent.com/{repo_slug}/main/Auto-AI.py',
        f'https://raw.githubusercontent.com/{repo_slug}/master/Auto-AI-Seller.py',
        f'https://raw.githubusercontent.com/{repo_slug}/master/Auto-AI.py',
    ]
    try:
        api_resp = requests.get(
            f'https://api.github.com/repos/{repo_slug}/contents',
            headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'Auto-AI-Seller-Updater'},
            timeout=(8, 20),
        )
        if api_resp.status_code == 200:
            entries = api_resp.json()
            if isinstance(entries, list):
                for entry in entries:
                    if isinstance(entry, dict) and str(entry.get('name') or '').endswith('.py') and entry.get('download_url'):
                        dl = str(entry['download_url'])
                        if dl not in candidates:
                            candidates.insert(0, dl)
    except Exception:
        pass
    last_err = 'файл плагина не найден в репозитории'
    for url in candidates:
        try:
            resp = requests.get(url, headers={'User-Agent': 'Auto-AI-Seller-Updater'}, timeout=(8, 25))
            if resp.status_code != 200 or not resp.content:
                continue
            res = _install_local_update(resp.content)
            if res.get('ok'):
                return res
            last_err = str(res.get('error') or last_err)
            if 'не новее' in last_err:
                return res
        except Exception as e:
            last_err = str(e)[:200]
    return {'ok': False, 'error': last_err}


def _plugin_version_key(value: Any) -> Tuple[int, int, int, int]:
    nums = [int(x) for x in re.findall(r'\d+', str(value or ''))[:4]]
    nums.extend([0] * (4 - len(nums)))
    return tuple(nums[:4])


def _plugin_version_from_source(source: str) -> Optional[str]:
    m = re.search(r'(?m)^\s*VERSION\s*=\s*[\"\']([^\"\']+)[\"\']', source or '')
    return m.group(1).strip() if m else None


def _install_local_update(payload: bytes) -> Dict[str, Any]:
    if not payload or len(payload) < 1000:
        return {'ok': False, 'error': 'файл обновления слишком маленький'}
    if len(payload) > 5 * 1024 * 1024:
        return {'ok': False, 'error': 'файл обновления слишком большой'}
    try:
        source = payload.decode('utf-8-sig')
    except UnicodeDecodeError:
        return {'ok': False, 'error': 'файл обновления должен быть в UTF-8'}
    for marker in (UUID, 'BIND_TO_PRE_INIT', 'BIND_TO_NEW_ORDER', 'BIND_TO_NEW_MESSAGE'):
        if marker not in source:
            return {'ok': False, 'error': 'файл не похож на этот плагин или UUID не совпадает'}
    new_version = _plugin_version_from_source(source)
    if not new_version:
        return {'ok': False, 'error': 'в обновлении не найдена VERSION'}
    if _plugin_version_key(new_version) <= _plugin_version_key(VERSION):
        return {'ok': False, 'error': f'версия {new_version} не новее установленной {VERSION}'}
    plugin_file = Path(__file__).resolve()
    temporary = plugin_file.with_name(plugin_file.name + '.update.tmp')
    backup = plugin_file.with_name(plugin_file.name + '.pre-update.bak')
    try:
        compile(source, str(plugin_file), 'exec')
        with temporary.open('wb') as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        shutil.copy2(plugin_file, backup)
        os.replace(temporary, plugin_file)
        return {'ok': True, 'version': new_version, 'backup': backup.name}
    except Exception as e:
        try:
            if temporary.exists():
                temporary.unlink()
        except Exception:
            pass
        return {'ok': False, 'error': str(e)[:300]}


def _plugin_delete_confirm(chat_id, message_id=None) -> None:
    text = (
        f'⚠️ <b>Удаление {_esc(NAME)}</b>\n\n'
        f'Будут удалены файл плагина и его данные из <code>{STORAGE_DIR}</code>.\n\n'
        'Это действие необратимо. Продолжить?'
    )
    kb = _make_kb([[('✅ Да, удалить', 'bs_delete_yes'), ('❌ Нет', 'bs_home')]])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _delete_plugin_from_disk(chat_id, message_id=None) -> None:
    errors = []
    on_delete()
    plugin_file = Path(__file__).resolve()
    data_dir = Path(STORAGE_DIR).resolve()
    expected_dir = (Path(BASE_DIR) / 'storage' / 'plugins' / 'blum_store').resolve()
    try:
        if data_dir != expected_dir:
            raise RuntimeError('небезопасный путь данных')
        if data_dir.exists():
            shutil.rmtree(data_dir)
    except Exception as e:
        errors.append(f'данные: {e}')
    try:
        for path in (
            plugin_file.with_name(plugin_file.name + '.pre-update.bak'),
            plugin_file.with_name(plugin_file.name + '.update.tmp'),
            plugin_file,
        ):
            if path.exists() and path.parent == plugin_file.parent:
                path.unlink()
    except Exception as e:
        errors.append(f'файл: {e}')
    kb = _make_kb([[('🔙 К списку плагинов', CB_PLUGINS_LIST_OPEN)]])
    text = (
        '✅ <b>Плагин удалён.</b>\n\nВыполните <code>/restart</code>.'
        if not errors
        else '⚠️ <b>Удаление выполнено частично.</b>\n\n' + '\n'.join(errors)
    )
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_main(chat_id, message_id=None, live_balance: bool = False) -> None:
    blum_key = str(cfg_get('api_key') or '').strip()
    blum_status = _provider_status_badge('blum', bool(blum_key), _last_balance_rub is not None)
    blum_bal_txt = '—'
    if _last_balance_rub is not None:
        age_min = int((time.time() - _last_balance_ts) / 60)
        blum_bal_txt = _fmt_rub(_last_balance_rub) + (f' ({age_min} мин назад)' if age_min > 1 else '')

    r1x_ok = bool(str(cfg_get('r1x_api_key') or '').strip() and str(cfg_get('r1x_api_secret') or '').strip())
    r1x_status = _provider_status_badge('r1x', r1x_ok, _r1x_last_balance_rub is not None)
    r1x_bal_txt = '—'
    if _r1x_last_balance_rub is not None:
        r1x_bal_txt = _fmt_rub(_r1x_last_balance_rub)
        if _r1x_last_balance_usd is not None:
            r1x_bal_txt += f' (${_r1x_last_balance_usd:.2f})'

    banca_status = _provider_status_badge('banca', _get_banca_client() is not None, _banca_last_balance_rub is not None)
    banca_bal = _fmt_rub(_banca_last_balance_rub) if _banca_last_balance_rub is not None else '—'

    gord_status = _provider_status_badge('gord', _get_gord_client() is not None, _gord_last_balance_rub is not None)
    gord_bal = _fmt_rub(_gord_last_balance_rub) if _gord_last_balance_rub is not None else '—'

    snow_status = _provider_status_badge('snow', _get_snow_client() is not None, _snow_last_balance_rub is not None)
    snow_bal = _fmt_rub(_snow_last_balance_rub) if _snow_last_balance_rub is not None else '—'

    utcv_status = _provider_status_badge('utcv', _get_utcv_client() is not None, _utcv_last_balance_rub is not None)
    utcv_bal = _fmt_rub(_utcv_last_balance_rub) if _utcv_last_balance_rub is not None else '—'

    with _bindings_lock:
        total = len(_bindings)
        active = sum(1 for b in _bindings.values() if b.get('enabled', True))
    stats = _load_stats()
    text = (
        '⚙️ <b>Панель настроек</b>\n\n'
        f'• BLUM Store: <b>{blum_status}</b> · <code>{blum_bal_txt}</code>\n'
        f'• R1X3ZYY API: <b>{r1x_status}</b> · <code>{r1x_bal_txt}</code>\n'
        f'• BancaStore: <b>{banca_status}</b> · <code>{banca_bal}</code>\n'
        f'• Gord Store: <b>{gord_status}</b> · <code>{gord_bal}</code>\n'
        f'• Snow Shop: <b>{snow_status}</b> · <code>{snow_bal}</code>\n'
        f'• utcv shop: <b>{utcv_status}</b> · <code>{utcv_bal}</code>\n'
        f'• Лоты: <code>{active}/{total}</code> активных привязок\n'
        f'• Заказов выдано: <code>{stats["total_orders"]}</code>\n\n'
        'Выберите раздел:'
    )
    kb = _make_kb([
        [('🏪 Аккаунт API', 'bs_account')],
        [('⚙️ Настройки плагина', 'bs_plugin_set')],
        [('🔗 Настройки лотов', 'bs_lot_set')],
        [('📊 Статистика', 'bs_stats')],
        [('🔙 Меню плагина', 'bs_home')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_account(chat_id, message_id=None, refresh: bool = False) -> None:
    blum_key = str(cfg_get('api_key') or '').strip()
    r1x_key = str(cfg_get('r1x_api_key') or '').strip()
    r1x_sec = str(cfg_get('r1x_api_secret') or '').strip()
    gord_key = str(cfg_get('gord_api_key') or '').strip()
    snow_key = str(cfg_get('snow_api_key') or '').strip()
    utcv_key = str(cfg_get('utcv_api_key') or '').strip()
    if refresh:
        if blum_key:
            try:
                _refresh_balance()
            except Exception:
                pass
        if r1x_key and r1x_sec:
            try:
                _refresh_r1x_balance()
            except Exception:
                pass
        if _get_banca_client():
            try:
                _refresh_banca_balance()
            except Exception:
                pass
        if _get_gord_client():
            try:
                _refresh_gord_balance()
            except Exception:
                pass
        if _get_snow_client():
            try:
                _refresh_snow_balance()
            except Exception:
                pass
        if _get_utcv_client():
            try:
                _refresh_utcv_balance()
            except Exception:
                pass
    banca_bal = _fmt_rub(_banca_last_balance_rub) if _banca_last_balance_rub is not None else '—'
    blum_bal = _fmt_rub(_last_balance_rub) if _last_balance_rub is not None else '—'
    r1x_bal = _fmt_rub(_r1x_last_balance_rub) if _r1x_last_balance_rub is not None else '—'
    if _r1x_last_balance_rub is not None and _r1x_last_balance_usd is not None:
        r1x_bal += f' (${_r1x_last_balance_usd:.2f})'
    gord_bal = _fmt_rub(_gord_last_balance_rub) if _gord_last_balance_rub is not None else '—'
    snow_bal = _fmt_rub(_snow_last_balance_rub) if _snow_last_balance_rub is not None else '—'
    utcv_bal = _fmt_rub(_utcv_last_balance_rub) if _utcv_last_balance_rub is not None else '—'
    text = (
        '🏪 <b>API-магазины</b>\n\n'
        f'🌐 <b>BLUM Store</b> · {_mask_key(blum_key)} · {blum_bal}\n'
        f'⚡ <b>R1X3ZYY</b> · {_mask_key(r1x_key)} · {r1x_bal}\n'
        f'🏦 <b>BancaStore</b> · {_esc(_mask_key(cfg_get("banca_api_key")))} · {banca_bal}\n'
        f'🛒 <b>Gord Store</b> · {_esc(_mask_key(gord_key))} · {gord_bal}\n'
        f'❄️ <b>Snow Shop</b> · {_esc(_mask_key(snow_key))} · {snow_bal}\n'
        f'💠 <b>utcv shop</b> · {_esc(_mask_key(utcv_key))} · {utcv_bal}\n\n'
        'Выберите сервис для настройки:'
    )
    rows = [
        [('🌐 BLUM Store', 'bs_prov:blum'), ('⚡ R1X3ZYY', 'bs_prov:r1x')],
        [('🏦 BancaStore', 'bs_prov:banca'), ('🛒 Gord Store', 'bs_prov:gord')],
        [('❄️ Snow Shop', 'bs_prov:snow'), ('💠 utcv shop', 'bs_prov:utcv')],
        [('🔄 Обновить балансы', 'bs_account_refresh')],
        [('🔙 Назад', 'bs_main')],
    ]
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_blum_account(chat_id, message_id=None, refresh: bool = False) -> None:
    key = str(cfg_get('api_key') or '').strip()
    proxy = str(cfg_get('blum_proxy') or '').strip()
    info = ''
    if refresh:
        if not key:
            info = '\n❌ API-ключ не задан'
        else:
            try:
                _refresh_balance()
                info = '\n✅ API работает'
            except Exception as e:
                info = '\n❌ ' + _esc(str(e)[:220])
    bal_str = _fmt_rub(_last_balance_rub) if _last_balance_rub is not None else '—'
    text = (
        '🌐 <b>BLUM Store API</b>\n\n'
        f'🔑 API-ключ: <code>{_mask_key(key)}</code>\n'
        f'💰 Баланс: <b>{bal_str}</b>\n'
        f'🌐 Прокси: <code>{_esc(_mask_proxy_url(proxy))}</code>{info}'
    )
    rows = [
        [('✏️ Изменить ключ' if key else '🔑 Вписать ключ', 'bs_set_key')],
        [('🩺 Проверка API', 'bs_blum_refresh'), ('🌐 Поставить прокси', 'bs_proxy:blum')],
    ]
    if key:
        rows.append([('🗑 Удалить API-ключ', 'bs_key_delete_ask')])
    rows.append([('🔙 К API-магазинам', 'bs_account')])
    kb = _make_kb(rows)
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_banca_account(chat_id, message_id=None, refresh=False):
    key = str(cfg_get('banca_api_key') or '').strip()
    proxy = str(cfg_get('banca_proxy') or '').strip()
    info = ''
    if refresh:
        if not key:
            info = '\n❌ API-ключ не задан'
        else:
            try:
                _refresh_banca_balance()
                info = '\n✅ API работает'
            except Exception as e:
                info = '\n❌ ' + _esc(str(e)[:220])
    bal = _fmt_rub(_banca_last_balance_rub) if _banca_last_balance_rub is not None else '—'
    text = (
        '🏦 <b>BancaStore API</b>\n\n'
        f'🔑 API-ключ: <code>{_esc(_mask_key(key))}</code>\n'
        f'💰 Баланс: <b>{bal}</b>\n'
        f'🌐 Прокси: <code>{_esc(_mask_proxy_url(proxy))}</code>{info}'
    )
    rows = [
        [('✏️ Изменить ключ' if key else '🔑 Вписать ключ', 'bs_banca_key')],
        [('🩺 Проверка API', 'bs_banca_refresh'), ('🌐 Поставить прокси', 'bs_proxy:banca')],
    ]
    if key:
        rows.append([('🗑 Удалить API-ключ', 'bs_banca_del_ask')])
    rows.append([('🔙 К API-магазинам', 'bs_account')])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_gord_account(chat_id, message_id=None, refresh=False):
    key = str(cfg_get('gord_api_key') or '').strip()
    proxy = str(cfg_get('gord_proxy') or '').strip()
    info = ''
    if refresh:
        if not key:
            info = '\n❌ API-ключ не задан'
        else:
            try:
                _refresh_gord_balance()
                info = '\n✅ API работает'
            except Exception as e:
                info = '\n❌ ' + _esc(str(e)[:220])
    bal = _fmt_rub(_gord_last_balance_rub) if _gord_last_balance_rub is not None else '—'
    text = (
        '🛒 <b>Gord Store API</b>\n\n'
        f'🔑 API-ключ: <code>{_esc(_mask_key(key))}</code>\n'
        f'💰 Баланс: <b>{bal}</b>\n'
        f'🌐 Прокси: <code>{_esc(_mask_proxy_url(proxy))}</code>{info}'
    )
    rows = [
        [('✏️ Изменить ключ' if key else '🔑 Вписать ключ', 'bs_gord_key')],
        [('🩺 Проверка API', 'bs_gord_refresh'), ('🌐 Поставить прокси', 'bs_proxy:gord')],
    ]
    if key:
        rows.append([('🗑 Удалить API-ключ', 'bs_gord_del_ask')])
    rows.append([('🔙 К API-магазинам', 'bs_account')])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_snow_account(chat_id, message_id=None, refresh=False):
    key = str(cfg_get('snow_api_key') or '').strip()
    proxy = str(cfg_get('snow_proxy') or '').strip()
    info = ''
    if refresh:
        if not key:
            info = '\n❌ API-ключ не задан'
        else:
            try:
                _refresh_snow_balance()
                info = '\n✅ API работает'
            except Exception as e:
                info = '\n❌ ' + _esc(str(e)[:220])
    bal = _fmt_rub(_snow_last_balance_rub) if _snow_last_balance_rub is not None else '—'
    text = (
        '❄️ <b>Snow Shop API</b>\n\n'
        f'🔑 API-ключ: <code>{_esc(_mask_key(key))}</code>\n'
        f'💰 Баланс: <b>{bal}</b>\n'
        f'🌐 Прокси: <code>{_esc(_mask_proxy_url(proxy))}</code>{info}'
    )
    rows = [
        [('✏️ Изменить ключ' if key else '🔑 Вписать ключ', 'bs_snow_key')],
        [('🩺 Проверка API', 'bs_snow_refresh'), ('🌐 Поставить прокси', 'bs_proxy:snow')],
    ]
    if key:
        rows.append([('🗑 Удалить API-ключ', 'bs_snow_del_ask')])
    rows.append([('🔙 К API-магазинам', 'bs_account')])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_utcv_account(chat_id, message_id=None, refresh=False):
    key = str(cfg_get('utcv_api_key') or '').strip()
    proxy = str(cfg_get('utcv_proxy') or '').strip()
    info = ''
    if refresh:
        if not key:
            info = '\n❌ API-ключ не задан'
        else:
            try:
                _refresh_utcv_balance()
                info = '\n✅ API работает'
            except Exception as e:
                info = '\n❌ ' + _esc(str(e)[:220])
    bal = _fmt_rub(_utcv_last_balance_rub) if _utcv_last_balance_rub is not None else '—'
    text = (
        '💠 <b>utcv shop API</b>\n\n'
        f'🔑 API-ключ: <code>{_esc(_mask_key(key))}</code>\n'
        f'💰 Баланс: <b>{bal}</b>\n'
        f'🌐 Прокси: <code>{_esc(_mask_proxy_url(proxy))}</code>{info}'
    )
    rows = [
        [('✏️ Изменить ключ' if key else '🔑 Вписать ключ', 'bs_utcv_key')],
        [('🩺 Проверка API', 'bs_utcv_refresh'), ('🌐 Поставить прокси', 'bs_proxy:utcv')],
    ]
    if key:
        rows.append([('🗑 Удалить API-ключ', 'bs_utcv_del_ask')])
    rows.append([('🔙 К API-магазинам', 'bs_account')])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_gord_catalog(chat_id, message_id=None, page=0, lot_id=None, refresh=False):
    back = f'bs_lot_pick:{lot_id}' if lot_id else 'bs_prov:gord'
    prefix = f'bs_gord_pick:{lot_id}:' if lot_id else 'bs_gord_cat:'
    rows = []
    lines = ['🛒 <b>Каталог Gord Store</b>']
    try:
        items = _get_gord_catalog_cached(0 if refresh else 60)
        pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
        page = max(0, min(int(page), pages - 1))
        lines.append(f'Товаров: {len(items)} · страница {page+1}/{pages}\n')
        for item in items[page*PAGE_SIZE:(page+1)*PAGE_SIZE]:
            pid = item['id']
            title = item['title']
            lines.append(f'• <code>{pid}</code> {_esc(title[:120])} — {_fmt_rub(item["price"])} · {_format_stock_badge(item)}')
            if lot_id:
                rows.append([(f'{pid} · {title}'[:60], f'bs_gord_bind:{lot_id}:{pid}')])
        nav = []
        if page > 0:
            nav.append(('⬅️', prefix + str(page-1)))
        if page + 1 < pages:
            nav.append(('➡️', prefix + str(page+1)))
        if nav:
            rows.append(nav)
    except Exception as e:
        lines.append('❌ ' + _esc(str(e)[:250]))
    rows.extend([[('🔄 Обновить', f'bs_gord_pick_ref:{lot_id}' if lot_id else 'bs_gord_cat_ref')], [('🔙 Назад', back)]])
    _tg_edit(chat_id, message_id, '\n'.join(lines), _make_kb(rows)) if message_id else _tg_send(chat_id, '\n'.join(lines), _make_kb(rows))


def _configure_lot_gord(lot_id, pid):
    item = _gord_product_by_id(int(pid), 0)
    if not item:
        raise ValueError('Товар Gord Store не найден')
    with _bindings_lock:
        old = _normalize_binding(_bindings.get(str(lot_id)) or {})
        lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), {})
        qty = max(1, min(int(cfg_get('max_order_qty') or 50), _binding_qty_per_unit(old)))
        binding = _normalize_binding({
            'api_provider': 'gord', 'product_id': int(pid), 'product_title': item['title'],
            'category': item.get('category') or 'Gord Store',
            'lot_name': lot.get('title') or old.get('lot_name') or f'LOT {lot_id}',
            'enabled': old.get('enabled', True), 'delivery_mode': 'api', 'qty_per_unit': qty,
            'created_at': old.get('created_at') or _now_str(),
        })
        _bindings[str(lot_id)] = binding
        _save_bindings()
    _sync_binding_stock(str(lot_id), binding, force=True, write_tag=True)
    _request_stock_check()
    return binding


def _menu_snow_catalog(chat_id, message_id=None, page=0, lot_id=None, refresh=False):
    back = f'bs_lot_pick:{lot_id}' if lot_id else 'bs_prov:snow'
    prefix = f'bs_snow_pick:{lot_id}:' if lot_id else 'bs_snow_cat:'
    rows = []
    lines = ['❄️ <b>Каталог Snow Shop</b>']
    try:
        items = _get_snow_catalog_cached(0 if refresh else 60)
        pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
        page = max(0, min(int(page), pages - 1))
        lines.append(f'Товаров: {len(items)} · страница {page+1}/{pages}\n')
        for item in items[page*PAGE_SIZE:(page+1)*PAGE_SIZE]:
            pid = item['id']
            title = item['title']
            lines.append(f'• <code>{pid}</code> {_esc(title[:120])} — {_fmt_rub(item["price"])} · {_format_stock_badge(item)}')
            if lot_id:
                rows.append([(f'{pid} · {title}'[:60], f'bs_snow_bind:{lot_id}:{pid}')])
        nav = []
        if page > 0:
            nav.append(('⬅️', prefix + str(page-1)))
        if page + 1 < pages:
            nav.append(('➡️', prefix + str(page+1)))
        if nav:
            rows.append(nav)
    except Exception as e:
        lines.append('❌ ' + _esc(str(e)[:250]))
    rows.extend([[('🔄 Обновить', f'bs_snow_pick_ref:{lot_id}' if lot_id else 'bs_snow_cat_ref')], [('🔙 Назад', back)]])
    _tg_edit(chat_id, message_id, '\n'.join(lines), _make_kb(rows)) if message_id else _tg_send(chat_id, '\n'.join(lines), _make_kb(rows))


def _configure_lot_snow(lot_id, pid):
    item = _snow_product_by_id(int(pid), 0)
    if not item:
        raise ValueError('Товар Snow Shop не найден')
    with _bindings_lock:
        old = _normalize_binding(_bindings.get(str(lot_id)) or {})
        lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), {})
        qty = max(1, min(int(cfg_get('max_order_qty') or 50), _binding_qty_per_unit(old)))
        binding = _normalize_binding({
            'api_provider': 'snow', 'product_id': int(pid), 'product_title': item['title'],
            'category': item.get('category') or 'Snow Shop',
            'lot_name': lot.get('title') or old.get('lot_name') or f'LOT {lot_id}',
            'enabled': old.get('enabled', True), 'delivery_mode': 'api', 'qty_per_unit': qty,
            'created_at': old.get('created_at') or _now_str(),
        })
        _bindings[str(lot_id)] = binding
        _save_bindings()
    _sync_binding_stock(str(lot_id), binding, force=True, write_tag=True)
    _request_stock_check()
    return binding


def _menu_utcv_catalog(chat_id, message_id=None, page=0, lot_id=None, refresh=False):
    back = f'bs_lot_pick:{lot_id}' if lot_id else 'bs_prov:utcv'
    prefix = f'bs_utcv_pick:{lot_id}:' if lot_id else 'bs_utcv_cat:'
    rows = []
    lines = ['💠 <b>Каталог utcv shop</b>']
    try:
        items = _get_utcv_catalog_cached(0 if refresh else 60)
        pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
        page = max(0, min(int(page), pages - 1))
        lines.append(f'Товаров: {len(items)} · страница {page+1}/{pages}\n')
        for item in items[page*PAGE_SIZE:(page+1)*PAGE_SIZE]:
            vid = item['id']
            title = item['title']
            lines.append(f'• <code>{vid}</code> {_esc(title[:120])} — {_fmt_rub(item["price"])} · {_format_stock_badge(item)}')
            if lot_id:
                rows.append([(f'{title}'[:60], f'bs_utcv_bind:{lot_id}:{vid}')])
        nav = []
        if page > 0:
            nav.append(('⬅️', prefix + str(page-1)))
        if page + 1 < pages:
            nav.append(('➡️', prefix + str(page+1)))
        if nav:
            rows.append(nav)
    except Exception as e:
        lines.append('❌ ' + _esc(str(e)[:250]))
    rows.extend([[('🔄 Обновить', f'bs_utcv_pick_ref:{lot_id}' if lot_id else 'bs_utcv_cat_ref')], [('🔙 Назад', back)]])
    _tg_edit(chat_id, message_id, '\n'.join(lines), _make_kb(rows)) if message_id else _tg_send(chat_id, '\n'.join(lines), _make_kb(rows))


def _configure_lot_utcv(lot_id, vid):
    item = _utcv_product_by_id(str(vid), 0)
    if not item:
        raise ValueError('Товар utcv shop не найден')
    with _bindings_lock:
        old = _normalize_binding(_bindings.get(str(lot_id)) or {})
        lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), {})
        qty = max(1, min(int(cfg_get('max_order_qty') or 50), _binding_qty_per_unit(old)))
        binding = _normalize_binding({
            'api_provider': 'utcv', 'product_id': str(item['id']), 'product_title': item['title'],
            'category': item.get('category') or 'utcv shop',
            'lot_name': lot.get('title') or old.get('lot_name') or f'LOT {lot_id}',
            'enabled': old.get('enabled', True), 'delivery_mode': 'api', 'qty_per_unit': qty,
            'created_at': old.get('created_at') or _now_str(),
        })
        _bindings[str(lot_id)] = binding
        _save_bindings()
    _sync_binding_stock(str(lot_id), binding, force=True, write_tag=True)
    _request_stock_check()
    return binding


def _menu_banca_catalog(chat_id, message_id=None, page=0, lot_id=None, refresh=False):
    back = f'bs_lot_pick:{lot_id}' if lot_id else 'bs_prov:banca'
    prefix = f'bs_banca_pick:{lot_id}:' if lot_id else 'bs_banca_cat:'
    rows = []
    lines = ['🏦 <b>Каталог BancaStore</b>']
    try:
        items = _get_banca_catalog_cached(0 if refresh else 60)
        pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
        page = max(0, min(int(page), pages - 1))
        lines.append(f'Товаров: {len(items)} · страница {page+1}/{pages}\n')
        for item in items[page*PAGE_SIZE:(page+1)*PAGE_SIZE]:
            pid = item['id']
            title = item['title']
            lines.append(f'• <code>{pid}</code> {_esc(title[:120])} — {_fmt_rub(item["price"])} · {_format_stock_badge(item)} · ×{item["min_quantity"]}–{item["max_quantity"]}')
            if lot_id:
                rows.append([(f'{pid} · {title}'[:60], f'bs_banca_bind:{lot_id}:{pid}')])
        nav = []
        if page > 0:
            nav.append(('⬅️', prefix + str(page-1)))
        if page + 1 < pages:
            nav.append(('➡️', prefix + str(page+1)))
        if nav:
            rows.append(nav)
    except Exception as e:
        lines.append('❌ ' + _esc(str(e)[:250]))
    rows.extend([[('🔄 Обновить', f'bs_banca_pick_ref:{lot_id}' if lot_id else 'bs_banca_cat_ref')], [('🔙 Назад', back)]])
    _tg_edit(chat_id, message_id, '\n'.join(lines), _make_kb(rows)) if message_id else _tg_send(chat_id, '\n'.join(lines), _make_kb(rows))


def _configure_lot_banca(lot_id, pid):
    item = _banca_product_by_id(int(pid), 0)
    if not item:
        raise ValueError('Товар BancaStore не найден')
    with _bindings_lock:
        old = _normalize_binding(_bindings.get(str(lot_id)) or {})
        lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), {})
        limit = min(item['max_quantity'], int(cfg_get('max_order_qty') or 50))
        if item['min_quantity'] > limit:
            raise ValueError('Минимальное количество BancaStore превышает лимит заказа плагина')
        qty = max(item['min_quantity'], min(limit, _binding_qty_per_unit(old)))
        binding = _normalize_binding({'api_provider': 'banca', 'product_id': int(pid), 'product_title': item['title'],
            'category': 'BancaStore', 'lot_name': lot.get('title') or old.get('lot_name') or f'LOT {lot_id}',
            'enabled': old.get('enabled', True), 'delivery_mode': 'api', 'qty_per_unit': qty,
            'created_at': old.get('created_at') or _now_str()})
        _bindings[str(lot_id)] = binding
        _save_bindings()
    _sync_binding_stock(str(lot_id), binding, force=True, write_tag=True)
    _request_stock_check()
    return binding


def _menu_banca_orders(chat_id, message_id=None):
    lines = ['📜 <b>API-заказы BancaStore</b>\n']
    try:
        client = _get_banca_client()
        if not client:
            raise ValueError('API-ключ не задан')
        orders = _banca_rows(client.get('/supplier-orders'), 'items', 'orders', 'supplier_orders')
        for item in orders[:20]:
            if not isinstance(item, dict):
                continue
            lines.append(f'• #{_esc(item.get("id") or item.get("order_id"))}: {_esc(item.get("status") or item.get("state"))}')
        if not orders:
            lines.append('Нет API-заказов.')
    except Exception as e:
        lines.append('❌ ' + _esc(str(e)[:220]))
    kb = _make_kb([[('🔄 Обновить', 'bs_banca_orders')], [('🔙 Назад', 'bs_prov:banca')]])
    _tg_edit(chat_id, message_id, '\n'.join(lines), kb) if message_id else _tg_send(chat_id, '\n'.join(lines), kb)



def _menu_r1x_account(chat_id, message_id=None, refresh: bool = False) -> None:
    key = str(cfg_get('r1x_api_key') or '').strip()
    sec = str(cfg_get('r1x_api_secret') or '').strip()
    proxy = str(cfg_get('r1x_proxy') or '').strip()
    has_keys = bool(key and sec)
    info = ''
    if refresh:
        if not has_keys:
            info = '\n❌ Ключи не заданы'
        else:
            try:
                _refresh_r1x_balance()
                info = '\n✅ API работает'
            except Exception as e:
                info = '\n❌ ' + _esc(str(e)[:220])
    bal_str = _fmt_rub(_r1x_last_balance_rub) if _r1x_last_balance_rub is not None else '—'
    if _r1x_last_balance_rub is not None and _r1x_last_balance_usd is not None:
        bal_str += f' (${_r1x_last_balance_usd:.2f})'
    text = (
        '⚡ <b>R1X3ZYY Partner API</b>\n\n'
        f'🔑 X-Api-Key: <code>{_mask_key(key)}</code>\n'
        f'🔐 Secret: <code>{_mask_key(sec)}</code>\n'
        f'💰 Баланс: <b>{bal_str}</b>\n'
        f'🌐 Прокси: <code>{_esc(_mask_proxy_url(proxy))}</code>{info}'
    )
    rows = [
        [('✏️ Изменить ключи' if has_keys else '🔑 Вписать ключи', 'bs_r1x_set_keys')],
        [('🩺 Проверка API', 'bs_r1x_refresh'), ('🌐 Поставить прокси', 'bs_proxy:r1x')],
    ]
    if has_keys:
        rows.append([('🗑 Удалить API-ключ', 'bs_r1x_del_ask')])
    rows.append([('🔙 К API-магазинам', 'bs_account')])
    kb = _make_kb(rows)
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_r1x_delete_confirm(chat_id, message_id=None) -> None:
    text = (
        '⚠️ <b>Удалить ключи R1X3ZYY Partner API?</b>\n\n'
        'Покупка через R1X3ZYY перестанет работать до добавления новых ключей. Привязки и статистика сохранятся.'
    )
    kb = _make_kb([[('✅ Удалить', 'bs_r1x_del_yes'), ('❌ Отмена', 'bs_prov:r1x')]])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_r1x_health(chat_id, message_id=None) -> None:
    lines = ['🩺 <b>Проверка R1X3ZYY Partner API</b>\n']
    client = _get_r1x_client()
    if client is None:
        lines.append('❌ X-Api-Key и/или Secret не заданы.')
    else:
        t0 = time.time()
        try:
            client.health()
            lines.append(f'✅ Health: ok ({(time.time() - t0) * 1000:.0f} мс)')
        except Exception as e:
            lines.append(f'❌ Health: {_esc(str(e)[:120])}')
        try:
            bal = _refresh_r1x_balance()
            usd_s = f' (${_r1x_last_balance_usd:.2f})' if _r1x_last_balance_usd is not None else ''
            lines.append(f'✅ Баланс (HMAC ок): <b>{_fmt_rub(bal)}</b>{usd_s}')
        except Exception as e:
            lines.append(f'❌ Баланс: {_esc(str(e)[:140])}')
        try:
            products = _get_r1x_catalog_cached(max_age=0.0)
            avail_cnt = sum(1 for it in products if _r1x_stock_info(it)[0])
            lines.append(f'✅ Каталог: <b>{len(products)}</b> товаров (в наличии: <b>{avail_cnt}</b>)')
            by_code = {str(it.get('product_code') or ''): it for it in products}
            for lot_id, b in _enabled_bindings().items():
                if str(b.get('delivery_mode') or 'api') != 'api' or _provider_code(b.get('api_provider')) != 'r1x':
                    continue
                code = str(b.get('product_code') or '')
                it = by_code.get(code)
                if it is None:
                    lines.append(f'⚠️ Лот {lot_id}: товар <code>{_esc(code)}</code> не найден в R1X3ZYY!')
                else:
                    ok, st = _r1x_stock_info(it)
                    if not ok:
                        lines.append(f"⚠️ Лот {lot_id}: «{_esc(it.get('title'))}» — нет в наличии")
                    elif st is not None and st < _binding_qty_per_unit(b):
                        lines.append(f"⚠️ Лот {lot_id}: «{_esc(it.get('title'))}» — остаток {st} меньше ×{_binding_qty_per_unit(b)}")
        except Exception as e:
            lines.append(f'❌ Каталог: {_esc(str(e)[:140])}')
    kb = _make_kb([[('🔙 R1X3ZYY API', 'bs_prov:r1x'), ('🏠 Настройки', 'bs_main')]])
    _tg_edit(chat_id, message_id, '\n'.join(lines)[:4000], kb) if message_id else _tg_send(chat_id, '\n'.join(lines)[:4000], kb)


def _menu_api_delete_confirm(chat_id, message_id=None) -> None:
    text = (
        '⚠️ <b>Удалить API-ключ BLUM Store?</b>\n\n'
        'Покупка через BLUM Store API перестанет работать до добавления нового ключа. Привязки и статистика сохранятся.'
    )
    kb = _make_kb([[('✅ Удалить', 'bs_key_delete_yes'), ('❌ Отмена', 'bs_prov:blum')]])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_deposit(chat_id, message_id=None) -> None:
    text = (
        '💳 <b>Пополнение баланса BLUM Store</b>\n\n'
        'Сумма от <b>50</b> до <b>1 000 000 ₽</b>.\n\n'
        '• <b>CryptoBot</b> — ссылка на оплату, комиссия 3%\n'
        '• <b>xRocket</b> — ссылка на оплату, комиссия 3%\n'
        '• <b>USDT BEP20</b> — прямой перевод на кошелёк, <b>без комиссии (0%)</b>\n\n'
        'Выберите способ пополнения:'
    )
    rows = [
        [('🤖 CryptoBot (3%)', 'bs_dep_m:cryptobot'), ('🚀 xRocket (3%)', 'bs_dep_m:xrocket')],
        [('💎 USDT BEP20 (0%)', 'bs_dep_m:bep20')],
        [('🔙 Назад', 'bs_prov:blum')],
    ]
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_deposit_detail(chat_id, message_id, dep: Dict[str, Any]) -> None:
    dep_id = str(dep.get('deposit_id') or '')
    method = str(dep.get('method') or '').lower()
    status = str(dep.get('deposit_status') or 'pending').lower()
    st_label = {'pending': '⏳ Ожидает оплаты', 'paid': '✅ Оплачено и зачислено', 'expired': '❌ Истёк'}.get(status, status)
    lines = [
        '💳 <b>Пополнение баланса BLUM Store</b>',
        '',
        f'ID: <code>{_esc(dep_id)}</code>',
        f'Способ: <b>{_esc(method.upper())}</b>',
        f'Статус: <b>{st_label}</b>',
        f"К зачислению: <b>{_fmt_rub(dep.get('amount_rub'))}</b>",
    ]
    if dep.get('to_pay_rub') is not None:
        lines.append(f"К оплате: <b>{_fmt_rub(dep.get('to_pay_rub'))}</b>")
    if dep.get('pay_url'):
        lines.append(f"\n🔗 Ссылка на оплату: {dep['pay_url']}")
    if dep.get('wallet'):
        lines.append(f"\n🌐 Сеть: <code>{_esc(dep.get('network') or 'BEP20')}</code>")
        lines.append(f"👛 Кошелёк: <code>{_esc(dep.get('wallet'))}</code>")
        if dep.get('amount_usdt') is not None:
            lines.append(f"💵 Переведите ровно: <code>{dep.get('amount_usdt')}</code> USDT")
        lines.append('\nПосле перевода нажмите «Отправить TXID» и пришлите хеш транзакции (0x…).')

    rows = [[('🔄 Проверить статус', f'bs_dep_chk:{dep_id}')]]
    if method == 'bep20' and status == 'pending':
        rows.append([('🧾 Отправить TXID (0x…)', f'bs_dep_tx:{dep_id}')])
    rows.append([('🔙 К аккаунту', 'bs_account')])
    kb = _make_kb(rows)
    if tg_types and dep.get('pay_url'):
        kb = tg_types.InlineKeyboardMarkup()
        kb.row(tg_types.InlineKeyboardButton('💳 Перейти к оплате', url=str(dep['pay_url'])))
        for row in rows:
            kb.row(*[tg_types.InlineKeyboardButton(t, callback_data=d) for t, d in row])
    text = '\n'.join(lines)
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_api_history(chat_id, message_id=None) -> None:
    client = _get_client()
    if client is None:
        _tg_edit(chat_id, message_id, '❌ API-ключ не задан.', _make_kb([[('🔙 Назад', 'bs_account')]]))
        return
    try:
        items = client.get_history(limit=20)
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Ошибка истории: {_esc(str(e)[:250])}', _make_kb([[('🔙 Назад', 'bs_account')]]))
        return
    lines = ['📜 <b>История операций BLUM Store</b> (последние 20)\n']
    if not items:
        lines.append('Операций пока нет.')
    else:
        for row in items[:20]:
            if not isinstance(row, dict):
                continue
            op_type = str(row.get('type') or row.get('event') or row.get('kind') or 'op')
            src = str(row.get('source') or '')
            amt = row.get('amount') if row.get('amount') is not None else row.get('price')
            amt_txt = _fmt_rub(amt) if amt is not None else ''
            title = str(row.get('product_name') or row.get('description') or row.get('order_id') or row.get('deposit_id') or '')[:45]
            dt = str(row.get('created_at') or '')[:16].replace('T', ' ')
            icon = '💳' if 'dep' in op_type.lower() else '🛒'
            src_txt = f' [{src}]' if src else ''
            lines.append(f'{icon} <b>{_esc(op_type)}</b>{src_txt} · {amt_txt} · {_esc(title)} · <i>{dt}</i>')
    kb = _make_kb([[('🔄 Обновить', 'bs_api_history')], [('🔙 Назад', 'bs_prov:blum')]])
    _tg_edit(chat_id, message_id, '\n'.join(lines)[:4000], kb) if message_id else _tg_send(chat_id, '\n'.join(lines)[:4000], kb)


def _menu_api_orders(chat_id, message_id=None) -> None:
    client = _get_client()
    if client is None:
        _tg_edit(chat_id, message_id, '❌ API-ключ не задан.', _make_kb([[('🔙 Назад', 'bs_account')]]))
        return
    try:
        orders = client.get_orders(limit=20)
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Ошибка списка заказов: {_esc(str(e)[:250])}', _make_kb([[('🔙 Назад', 'bs_account')]]))
        return
    lines = ['🧾 <b>Последние API-заказы BLUM Store</b>\n']
    if not orders:
        lines.append('API-заказов пока нет.')
    else:
        icons = {'completed': '✅', 'processing': '⏳', 'failed': '❌'}
        for o in orders[:20]:
            if not isinstance(o, dict):
                continue
            st = str(o.get('state') or '').lower()
            ic = icons.get(st, '•')
            oid = str(o.get('order_id') or '?')
            pname = str(o.get('product_name') or f"id {o.get('product_id')}")[:32]
            qty = o.get('qty', 1)
            price = _fmt_rub(o.get('price', 0))
            dt = str(o.get('created_at') or '')[5:16].replace('T', ' ')
            lines.append(f'{ic} <code>{_esc(oid)}</code> · {_esc(pname)} ×{qty} · {price} · {dt}')
    kb = _make_kb([[('🔄 Обновить', 'bs_api_orders')], [('🔙 Назад', 'bs_prov:blum')]])
    _tg_edit(chat_id, message_id, '\n'.join(lines)[:4000], kb) if message_id else _tg_send(chat_id, '\n'.join(lines)[:4000], kb)


def _menu_webhook(chat_id, message_id=None) -> None:
    url = str(cfg_get('webhook_url') or '').strip()
    text = (
        '🌐 <b>Вебхук BLUM Store</b>\n\n'
        f'Текущий URL: <code>{_esc(url or "отключён")}</code>\n\n'
        'События: <code>order.completed</code>, <code>order.failed</code>, <code>deposit.paid</code>.\n'
        'Допускается HTTPS на порту 443 с публичным DNS. При установке API вернёт одноразовый <code>webhook_secret</code>.'
    )
    rows = [[('✏️ Указать HTTPS URL', 'bs_webhook_set')]]
    if url:
        rows.append([('🔕 Отключить вебхук', 'bs_webhook_clear')])
    rows.append([('🔙 Назад', 'bs_account')])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_health(chat_id, message_id=None) -> None:
    lines = ['🩺 <b>Проверка BLUM Store API</b>\n']
    client = _get_client()
    if client is None:
        lines.append('❌ API-ключ не задан.')
    else:
        t0 = time.time()
        try:
            bal = _refresh_balance()
            lines.append(f'✅ Баланс: <b>{_fmt_rub(bal)}</b> ({(time.time() - t0) * 1000:.0f} мс)')
        except Exception as e:
            lines.append(f'❌ Баланс: {_esc(str(e)[:120])}')
        try:
            catalog = _get_catalog_cached(max_age=0.0)
            in_stock_cnt = sum(1 for it in catalog if _product_stock_info(it)[0])
            lines.append(f'✅ Каталог: <b>{len(catalog)}</b> товаров (в наличии: <b>{in_stock_cnt}</b>)')
            by_id = {int(it['id']): it for it in catalog if str(it.get('id', '')).isdigit()}
            bindings = _enabled_bindings()
            for lot_id, b in bindings.items():
                if str(b.get('delivery_mode') or 'api') != 'api':
                    continue
                pid = int(b.get('product_id') or 0)
                it = by_id.get(pid)
                if it is None:
                    lines.append(f'⚠️ Лот {lot_id}: товар id {pid} не найден в каталоге!')
                else:
                    ok, st = _product_stock_info(it)
                    if not ok:
                        lines.append(f"⚠️ Лот {lot_id}: «{_esc(it.get('name'))}» — нет в наличии")
                    elif st is not None and st < _binding_qty_per_unit(b):
                        lines.append(f"⚠️ Лот {lot_id}: «{_esc(it.get('name'))}» — остаток {st} меньше qty {_binding_qty_per_unit(b)}")
        except Exception as e:
            lines.append(f'❌ Каталог: {_esc(str(e)[:120])}')
    kb = _make_kb([[('🔙 BLUM Store', 'bs_prov:blum'), ('🏠 Настройки', 'bs_main')]])
    _tg_edit(chat_id, message_id, '\n'.join(lines)[:4000], kb) if message_id else _tg_send(chat_id, '\n'.join(lines)[:4000], kb)


def _menu_plugin_settings(chat_id, message_id=None) -> None:
    try:
        database_count = len(_load_databases_meta()['databases'])
    except Exception:
        database_count = 0
    text = (
        '⚙️ <b>Настройки плагина</b>\n\n'
        f'• Состояние: <b>{"🟢 включён" if cfg_get("plugin_enabled") else "🔴 выключен"}</b>\n'
        f'• Автовозврат: <b>{_onoff("auto_refund_enabled")}</b>\n'
        f'• Автодеактивация при 0 остатке: <b>{_onoff("auto_lots_by_stock")}</b>\n'
        f'• Автовключение после пополнения: <b>{_onoff("auto_reenable_api_lots")}</b>\n'
        f'• Отправлять инструкцию из API: <b>{_onoff("send_api_instruction")}</b>\n'
        f'• Защита от убытка: <b>{_onoff("loss_protection")}</b>\n'
        f'• Уведомления: <b>{_onoff("notifications_enabled")}</b>\n'
        f'• Локальных баз: <b>{database_count}</b>\n\n'
        'Выберите категорию:'
    )
    kb = _make_kb([
        [(f'🧩 Состояние плагина: {"🟢 ВКЛ" if cfg_get("plugin_enabled") else "🔴 ВЫКЛ"}', 'bs_ptgl:plugin_enabled')],
        [('📦 Заказы и выдача', 'bs_order_set')],
        [('🔔 Уведомления', 'bs_notifications')],
        [('🛡 Безопасность', 'bs_safety')],
        [('🗃 Базы товаров', 'bs_databases')],
        [('🧰 Обслуживание', 'bs_maintenance')],
        [('🔙 Назад', 'bs_main')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_plugin_state(chat_id, message_id=None) -> None:
    enabled = bool(cfg_get('plugin_enabled'))
    text = (
        '🧩 <b>Состояние плагина</b>\n\n'
        f'Сейчас: <b>{"🟢 Включён" if enabled else "🔴 Выключен"}</b>\n\n'
        'При выключении новые заказы не обрабатываются и автоуправление остатками останавливается. '
        'Уже запущенная выдача не прерывается.'
    )
    kb = _make_kb([
        [(f'🧩 Плагин: {"ВКЛ" if enabled else "ВЫКЛ"}', 'bs_ptgl:plugin_enabled')],
        [('🔙 Назад', 'bs_plugin_set')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_order_settings(chat_id, message_id=None) -> None:
    text = (
        '📦 <b>Настройки заказов и выдачи</b>\n\n'
        f'↩️ Автовозврат: <b>{_onoff("auto_refund_enabled")}</b>\n'
        f'🔌 Автодеактивация при отсутствии товара: <b>{_onoff("auto_lots_by_stock")}</b>\n'
        f'💰 Автодеактивация при нехватке баланса API: <b>{_onoff("auto_lots_by_balance")}</b>\n'
        f'🔄 Автовключение API-лотов после появления стока: <b>{_onoff("auto_reenable_api_lots")}</b>\n'
        f'📖 Отправлять <code>instruction</code> из API: <b>{_onoff("send_api_instruction")}</b>\n'
        f'📦 Команда <code>!сток_IDЛОТА</code> в чате: <b>{_onoff("buyer_stock_command_enabled")}</b>\n'
        f'♾ Кол-во на FunPay для безлимитных товаров (stock=null): <b>{_unlimited_stock_amount()} шт.</b>\n'
        f'🔢 Макс. кол-во единиц в одном заказе: <b>{int(cfg_get("max_order_qty") or 50)} шт.</b>'
    )
    kb = _make_kb([
        [(f'↩️ Авто-возврат: {_onoff("auto_refund_enabled")}', 'bs_otgl:auto_refund_enabled')],
        [(f'🔌 Отключать без товара: {_onoff("auto_lots_by_stock")}', 'bs_otgl:auto_lots_by_stock')],
        [(f'💰 Отключать без баланса: {_onoff("auto_lots_by_balance")}', 'bs_otgl:auto_lots_by_balance')],
        [(f'🔄 Включать после пополнения: {_onoff("auto_reenable_api_lots")}', 'bs_otgl:auto_reenable_api_lots')],
        [(f'📖 Инструкция из API: {_onoff("send_api_instruction")}', 'bs_otgl:send_api_instruction')],
        [(f'📦 Команда !сток_IDЛОТА: {_onoff("buyer_stock_command_enabled")}', 'bs_otgl:buyer_stock_command_enabled')],
        [('♾ Кол-во для безлимита', 'bs_set_unlim'), ('🔢 Макс. qty заказа', 'bs_set_maxqty')],
        [('💬 Сообщения покупателю', 'bs_messages')],
        [('📜 Заказы (активные и история)', 'bs_orders')],
        [('🔙 Назад', 'bs_plugin_set')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_notifications(chat_id, message_id=None) -> None:
    text = (
        '🔔 <b>Уведомления</b>\n\n'
        f'Все уведомления: <b>{_onoff("notifications_enabled")}</b>\n'
        f'Порог низкого баланса: <b>{_fmt_rub(cfg_get("low_balance_threshold_rub"))}</b>\n'
        f'Проверка баланса: <b>раз в {int(cfg_get("balance_check_interval_min") or 10)} мин.</b>\n\n'
        'Каждый тип можно включить или выключить отдельно.'
    )
    rows = [
        [(f'🔔 Все уведомления: {_onoff("notifications_enabled")}', 'bs_ntgl:notifications_enabled')],
        [(f'🛒 Пришёл заказ: {_onoff("notify_new_order")}', 'bs_ntgl:notify_new_order')],
        [(f'✅ Заказ выдан: {_onoff("notify_success")}', 'bs_ntgl:notify_success')],
        [(f'❌ Заказ не выдан: {_onoff("notify_failure")}', 'bs_ntgl:notify_failure')],
        [(f'⚠️ Ошибки: {_onoff("notify_errors")}', 'bs_ntgl:notify_errors')],
        [(f'💰 Низкий баланс: {_onoff("notify_low_balance")}', 'bs_ntgl:notify_low_balance')],
        [(f'📦 Нет товара / сток: {_onoff("notify_out_of_stock")}', 'bs_ntgl:notify_out_of_stock')],
        [('💰 Порог низкого баланса', 'bs_set_lowbal'), ('⏱ Интервал проверки', 'bs_set_balint')],
        [('🔙 Назад', 'bs_plugin_set')],
    ]
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_safety(chat_id, message_id=None) -> None:
    text = (
        '🛡 <b>Безопасность</b>\n\n'
        f'Защита от убытка: <b>{_onoff("loss_protection")}</b>\n'
        f'Минимальная маржа: <b>{float(cfg_get("loss_min_margin_percent") or 0):.0f}%</b>\n'
        f'Матчинг по названию лота (fallback): <b>{_onoff("match_by_title")}</b>'
    )
    kb = _make_kb([
        [(f'🛡 Защита от убытка: {_onoff("loss_protection")}', 'bs_stgl:loss_protection')],
        [('📉 Минимальная маржа (%)', 'bs_set_margin')],
        [(f'🏷 Матчинг по названию: {_onoff("match_by_title")}', 'bs_stgl:match_by_title')],
        [('🔙 Назад', 'bs_plugin_set')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_buyer_messages(chat_id, message_id=None) -> None:
    text = (
        '💬 <b>Сообщения покупателю</b>\n\n'
        'Выберите шаблон для редактирования.\n'
        'Переменные: <code>{order_id}</code>, <code>{order_url}</code>, <code>{product_title}</code>, '
        '<code>{qty}</code>, <code>{reason}</code>, <code>{hint}</code>.'
    )
    rows = [[(f'✏️ {label}', f'bs_msg_edit:{key}')] for key, label in BUYER_MESSAGE_LABELS.items()]
    rows.extend([[('♻️ Сбросить все сообщения', 'bs_messages_reset')], [('🔙 Назад', 'bs_order_set')]])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_maintenance(chat_id, message_id=None) -> None:
    log_size = Path(LOG_FILE).stat().st_size if Path(LOG_FILE).exists() else 0
    backups = len(list(Path(BACKUPS_DIR).glob('*.zip')))
    text = (
        '🧰 <b>Обслуживание</b>\n\n'
        f'📄 Лог: <code>{log_size} байт</code>\n'
        f'💾 Резервных копий: <code>{backups}</code>\n'
        f'📂 Данные: <code>{STORAGE_DIR}</code>'
    )
    kb = _make_kb([
        [('📄 Логи', 'bs_logs')],
        [('💾 Конфиг и резервные копии', 'bs_config')],
        [('🔙 Назад', 'bs_plugin_set')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_logs(chat_id, message_id=None) -> None:
    path = Path(LOG_FILE)
    tail = 'Лог пока пуст.'
    if path.exists() and path.is_file():
        try:
            lines = path.read_text(encoding='utf-8', errors='replace').splitlines()[-20:]
            tail = '\n'.join(lines)[-2800:] or 'Лог пока пуст.'
        except Exception as e:
            tail = f'Не удалось прочитать лог: {e}'
    text = f'📄 <b>Логи</b>\n\nПоследние записи:\n<code>{_esc(tail)}</code>'
    kb = _make_kb([
        [('📥 Скачать лог', 'bs_logs_download')],
        [('🗑 Очистить лог', 'bs_logs_clear_ask')],
        [('🔙 Назад', 'bs_maintenance')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_config(chat_id, message_id=None) -> None:
    backups = sorted(Path(BACKUPS_DIR).glob('*.zip'), reverse=True)
    latest = backups[0].name if backups else 'нет'
    text = (
        '💾 <b>Конфиг и резервные копии</b>\n\n'
        f'Последняя копия: <code>{_esc(latest)}</code>\n\n'
        'Экспорт включает настройки, привязки, состояния заказов, статистику и локальные базы.\n'
        '⚠️ Архив содержит API-ключ и данные баз. Не передавайте его посторонним.'
    )
    kb = _make_kb([
        [('📦 Создать резервную копию', 'bs_backup_create')],
        [('📤 Экспортировать конфиг', 'bs_backup_export')],
        [('📥 Импортировать конфиг', 'bs_backup_import')],
        [('🩺 Проверить / восстановить', 'bs_storage_check')],
        [('🔙 Назад', 'bs_maintenance')],
    ])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)



def _menu_databases(chat_id, message_id=None) -> None:
    meta = _load_databases_meta()
    rows = []
    lines = [
        '🗃 <b>Базы товаров</b>',
        '',
        'Добавьте товар текстом или файлом .txt. Каждая строка будет выдаваться как отдельная позиция.',
        '',
    ]
    for db in meta['databases']:
        available = _database_stock(db['id'])
        reserved = _database_reserved_count(db['id'])
        lines.append(f"• <b>{_esc(db['name'])}</b> — {_esc(db['product_title'])}: {available} доступно, {reserved} в резерве")
        rows.append([(f"🗃 {db['name'][:26]} · {available} шт.", f"bs_db:{db['id']}")])
    if not meta['databases']:
        lines.append('Баз пока нет.')
    rows.append([('➕ Создать базу', 'bs_db_create')])
    rows.append([('🔙 Назад', 'bs_plugin_set')])
    _tg_edit(chat_id, message_id, '\n'.join(lines), _make_kb(rows)) if message_id else _tg_send(chat_id, '\n'.join(lines), _make_kb(rows))


def _menu_database_detail(chat_id, message_id, database_id: str) -> None:
    db = _database_by_id(database_id)
    if not db:
        _menu_databases(chat_id, message_id)
        return
    available = _database_stock(database_id)
    reserved = _database_reserved_count(database_id)
    refs = _database_references(database_id)
    text = (
        f"🗃 <b>{_esc(db['name'])}</b>\n\n"
        f"📦 Товар: <b>{_esc(db['product_title'])}</b>"
        + f"\n✅ Доступно: <b>{available}</b>\n"
        f"⏳ В резерве: <b>{reserved}</b>\n"
        f"➕ Всего добавлено: <b>{db['total_added']}</b>\n"
        f"🛒 Продано из базы: <b>{db['total_sold']}</b>\n"
        f"🔗 Используют лоты: <b>{len(refs)}</b>"
    )
    rows = [[('👁 Просмотреть позиции', f'bs_db_view:{database_id}:available')]]
    rows.extend([
        [('📝 Добавить текстом', f'bs_db_imp_txt:{database_id}'), ('📎 Загрузить .txt', f'bs_db_imp_file:{database_id}')],
        [('✏️ Переименовать', f'bs_db_rename:{database_id}')],
        [('🧹 Очистить базу', f'bs_db_clear_ask:{database_id}'), ('🗑 Удалить базу', f'bs_db_del_ask:{database_id}')],
        [('🔙 К базам', 'bs_databases')],
    ])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_database_items(chat_id, message_id, database_id: str, section: str = 'available') -> None:
    db = _database_by_id(database_id)
    if not db:
        _menu_databases(chat_id, message_id)
        return
    inv = _load_database_inventory(database_id)
    rows_data = []
    if section == 'reserved':
        for order_id, values in inv.get('reserved', {}).items():
            for v in values:
                rows_data.append((_clean_goods_value(v), str(order_id)))
    else:
        section = 'available'
        rows_data = [(_clean_goods_value(v), '') for v in inv.get('available', [])]
    shown = rows_data[:10]
    label = 'Доступные' if section == 'available' else 'В резерве'
    lines = [
        f"👁 <b>{_esc(db['name'])}</b>",
        f'{label}: <b>{len(rows_data)}</b> (показаны первые {len(shown)})',
        '',
    ]
    if shown:
        for idx, (val, oid) in enumerate(shown, 1):
            suffix = f' · заказ <code>{_esc(oid)}</code>' if oid else ''
            lines.append(f'<b>{idx}.</b> <code>{_esc(val[:120])}</code>{suffix}')
    else:
        lines.append('Записей нет.')
    rows = [[('✅ Доступные', f'bs_db_view:{database_id}:available'), ('⏳ Резерв', f'bs_db_view:{database_id}:reserved')]]
    if section == 'available' and rows_data:
        rows.append([('📥 Скачать доступные .txt', f'bs_db_export:{database_id}')])
    rows.append([('🔙 К базе', f'bs_db:{database_id}')])
    _tg_edit(chat_id, message_id, '\n'.join(lines)[:4000], _make_kb(rows))


def _menu_lot_settings(chat_id, message_id=None, page: int = 0, section: str = 'all') -> None:
    lots = _cached_funpay_lots()
    with _bindings_lock:
        mappings = {str(k): _normalize_binding(v) for k, v in _bindings.items()}
    section = str(section or 'all').lower()
    if section not in ('all', 'bound', 'unbound'):
        section = 'all'

    bound_cnt = sum(1 for l in lots if str(l.get('lot_id')) in mappings)
    active_cnt = sum(1 for l in lots if l.get('active', True))
    unbound_cnt = len(lots) - bound_cnt

    if section == 'bound':
        visible = [l for l in lots if str(l.get('lot_id')) in mappings]
        sec_label = '✅ Привязанные'
    elif section == 'unbound':
        visible = [l for l in lots if str(l.get('lot_id')) not in mappings]
        sec_label = '➕ Без привязки'
    else:
        visible = list(lots)
        sec_label = '📋 Все лоты'

    pages = max(1, (len(visible) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(int(page), pages - 1))

    text = (
        '🔗 <b>Настройки лотов FunPay</b>\n'
        '━━━━━━━━━━━━━━━━━━━━\n'
        f'📦 Всего лотов: <b>{len(lots)}</b> · 🟢 Активных: <b>{active_cnt}</b>\n'
        f'🔗 Привязано к выдаче: <b>{bound_cnt}</b> · ➕ Новых: <b>{unbound_cnt}</b>\n'
        f'📂 Раздел: <b>{sec_label}</b> (стр. {page + 1}/{pages})\n\n'
        'Нажмите на лот ниже, чтобы настроить товар и выдачу:'
    )
    rows = [
        [('🔄 Найти лоты', 'bs_lot_discover'), ('➕ Добавить LOT ID', 'bs_lot_manual')],
        [('⚙️ Общее', 'bs_lot_general')],
        [
            (f'{"✅ " if section == "all" else ""}Все ({len(lots)})', 'bs_lot_sec:all:0'),
            (f'{"✅ " if section == "bound" else ""}Привязаны ({bound_cnt})', 'bs_lot_sec:bound:0'),
            (f'{"✅ " if section == "unbound" else ""}Новые ({unbound_cnt})', 'bs_lot_sec:unbound:0'),
        ],
    ]
    for lot in visible[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]:
        lot_id = str(lot.get('lot_id'))
        state = '🟢' if lot.get('active', True) else '🔴'
        b = mappings.get(lot_id)
        if b:
            prov_ic = '🗃' if b.get('delivery_mode') == 'database' else ({'r1x': '⚡', 'banca': '🏦', 'gord': '🛒', 'snow': '❄️', 'utcv': '💠', 'blum': '🌐'}[_provider_code(b.get('api_provider'))])
            qty_s = f'×{_binding_qty_per_unit(b)}'
            title = str(lot.get('title') or f'LOT {lot_id}')[:23]
            btn_txt = f'{state} {prov_ic} {title} · {qty_s}'
        else:
            title = str(lot.get('title') or f'LOT {lot_id}')[:26]
            btn_txt = f'{state} ➕ {title} · {lot_id}'
        rows.append([(btn_txt, f'bs_lot_pick:{lot_id}')])
    if not visible:
        rows.append([('— В этом разделе лотов нет —', 'bs_noop')])
    if pages > 1:
        nav = []
        if page > 0:
            nav.append(('⬅️', f'bs_lot_sec:{section}:{page - 1}'))
        nav.append((f'{page + 1}/{pages}', 'bs_noop'))
        if page < pages - 1:
            nav.append(('➡️', f'bs_lot_sec:{section}:{page + 1}'))
        rows.append(nav)
    rows.append([('🌐 Каталог BLUM', 'bs_cat:0'), ('⚡ Каталог R1X', 'bs_r1x_cat:0')])
    rows.append([('🏦 Каталог BancaStore', 'bs_banca_cat:0'), ('🛒 Каталог Gord', 'bs_gord_cat:0')])
    rows.append([('❄️ Каталог Snow', 'bs_snow_cat:0'), ('💠 Каталог utcv', 'bs_utcv_cat:0')])
    rows.append([('🙈 Категории BLUM', 'bs_hidecats')])
    rows.append([('🔙 Назад', 'bs_main')])
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_lot_detail(chat_id, message_id, lot_id: str) -> None:
    if _is_lot_ignored(str(lot_id)):
        text = f'ℹ️ Лот <code>{lot_id}</code> удалён из плагина. Чтобы вернуть его, нажмите «Добавить LOT ID».'
        _tg_edit(chat_id, message_id, text, _make_kb([[('🔙 К лотам', 'bs_lot_set')]]))
        return
    lot = next((x for x in _cached_funpay_lots() if str(x.get('lot_id')) == str(lot_id)), None)
    if not lot:
        try:
            lot = _validate_funpay_lot(lot_id)
        except Exception as e:
            _tg_edit(chat_id, message_id, f'❌ Лот {lot_id} не найден: {_esc(e)}', _make_kb([[('🔙 К лотам', 'bs_lot_set')]]))
            return

    with _bindings_lock:
        raw = _bindings.get(str(lot_id))
    binding = _normalize_binding(raw) if raw else None

    lot_active = bool(lot.get('active', True))
    lot_url = f'https://funpay.com/lots/offer?id={lot_id}'
    lines = [
        f"🏷 <b>{_esc(lot.get('title'))}</b>",
        '━━━━━━━━━━━━━━━━━━━━',
        f'🆔 LOT ID: <code>{lot_id}</code> · <a href="{lot_url}">Открыть на FunPay</a>',
        f"📡 Статус FunPay: <b>{'🟢 Активен (в продаже)' if lot_active else '🔴 Выключен'}</b>",
        '',
    ]
    mode = str(binding.get('delivery_mode') or 'api') if binding else ''
    provider = _provider_code(binding.get('api_provider')) if binding else 'blum'
    db = None
    item = None
    if binding:
        lines.append('<b>📦 Привязка товара</b>')
        if mode == 'database':
            db = _database_by_id(str(binding.get('database_id') or ''))
            source = f"🗃 <b>{_esc(db['name'])}</b> — {_esc(db['product_title'])}" if db else '🗃 <i>база не найдена</i>'
            lines.append('• Режим: <b>🗃 Локальная база</b>')
            lines.append(f'• Источник: {source}')
        elif provider in ('banca', 'gord', 'snow', 'utcv'):
            pid = str(binding.get('product_id') or '').strip() if provider == 'utcv' else int(binding.get('product_id') or 0)
            icon = {'banca':'🏦', 'gord':'🛒', 'snow':'❄️', 'utcv':'💠'}[provider]
            lines.append(f'• Режим: <b>{icon} Автозакупка {_provider_label(provider)} API</b>')
            lines.append(f"• Товар: <b>{_esc(binding.get('product_title'))}</b> (ID <code>{_esc(pid)}</code>)")
            if provider == 'utcv':
                item = next((i for i in _utcv_catalog_cache['items'] if i['id'] == pid or i['variant_id'] == pid or i['product_id'] == pid), None)
            else:
                item = next((i for i in _store_functions(provider)[4]['items'] if int(i['id']) == pid), None)
            if item:
                limits = f' · ×{item["min_quantity"]}–{item["max_quantity"]}' if provider == 'banca' else ''
                lines.append(f'• Закупка: {_fmt_rub(item["price"])} · Сток: {_format_stock_badge(item)}{limits}')
        elif provider == 'r1x':
            code = str(binding.get('product_code') or '')
            lines.append('• Режим: <b>⚡ Автозакупка R1X3ZYY API</b>')
            lines.append(f"• Товар: <b>{_esc(binding.get('product_title'))}</b>")
            lines.append(f'• Код: <code>{_esc(code)}</code>')
            item = next((x for x in (_r1x_catalog_cache.get('items') or []) if str(x.get('product_code') or '') == code), None)
            if item:
                p_rub = _fmt_rub(item.get('price_rub'))
                p_usd = f" (${float(item['price_usd']):.2f})" if item.get('price_usd') is not None else ''
                ok, st = _r1x_stock_info(item)
                st_txt = 'нет' if not ok else ('∞' if st is None else f'{st} шт.')
                lines.append(f'• Закупка R1X3ZYY: <b>{p_rub}</b>{p_usd} · Сток: <b>{st_txt}</b>')
        else:
            pid = int(binding.get('product_id') or 0)
            lines.append('• Режим: <b>🌐 Автозакупка BLUM API</b>')
            lines.append(f"• Товар: <b>{_esc(binding.get('product_title'))}</b> (ID <code>{pid}</code>)")
            cat = str(binding.get('category') or '').strip()
            sub = str(binding.get('subcategory') or '').strip()
            if cat:
                lines.append(f"• Раздел: <i>{_esc(cat + (' → ' + sub if sub else ''))}</i>")
            item = next((x for x in (_catalog_cache.get('items') or []) if int(x.get('id', -1)) == pid), None)
            if item:
                price_line = _fmt_rub(item.get('price'))
                if item.get('old_price'):
                    price_line += f" <s>{_fmt_rub(item.get('old_price'))}</s>"
                lines.append(f'• Закупка BLUM: <b>{price_line}</b> · Сток: <b>{_format_stock_badge(item)}</b>')
                ws = item.get('wholesale')
                if isinstance(ws, list) and ws:
                    ws_txt = ', '.join(
                        f"от {t.get('from_qty')} шт: {_fmt_rub(t.get('price'))}"
                        for t in ws[:3] if isinstance(t, dict)
                    )
                    if ws_txt:
                        lines.append(f'• Опт BLUM: <i>{ws_txt}</i>')

        stock_cached = _binding_effective_stock_cached(binding)
        balance_line = ''
        if mode == 'api' and cfg_get('auto_lots_by_balance') and item:
            try:
                qty_for_price = _binding_qty_per_unit(binding)
                unit_cost = (float(item.get('price_rub') or 0.0) if provider == 'r1x'
                             else (item['price'] if provider in ('banca', 'gord', 'snow', 'utcv') else _calc_blum_unit_price(item, qty_for_price)))
                one_sale_cost = unit_cost * qty_for_price
                last_ts, last_bal = _provider_balance_cache(provider)
                if one_sale_cost > 0 and last_bal is not None and last_ts > 0 and time.time() - last_ts <= 90:
                    affordable = max(0, int((float(last_bal) + 1e-7) // one_sale_cost))
                    if stock_cached is not None:
                        stock_cached = min(stock_cached, affordable)
                    balance_line = (f'• Баланс API: <b>{_fmt_rub(last_bal)}</b> / '
                                    f'закупка одной продажи: <b>{_fmt_rub(one_sale_cost)}</b>')
            except (TypeError, ValueError):
                pass
        stock_txt = f'{stock_cached} шт.' if stock_cached is not None else '—'
        fq = binding.get('fixed_quantity')
        qty_per = _binding_qty_per_unit(binding)
        qty_txt = f'×{qty_per}' + (f' (фикс. API)' if fq else '')
        loss_st = f"🟢 ВКЛ (маржа {float(cfg_get('loss_min_margin_percent') or 0):.0f}%)" if cfg_get('loss_protection') else '⚪️ ВЫКЛ'

        lines.extend([
            '',
            '<b>⚙️ Параметры выдачи</b>',
            f'• За 1 шт. заказа выдаётся: <b>{qty_txt}</b>',
            f'• Доступно продаж на FunPay: <b>{stock_txt}</b>',
            f'• Защита от убытка: <b>{loss_st}</b>',
        ])
        if balance_line:
            lines.append(balance_line)
        if mode == 'api' and provider == 'blum' and binding.get('requires_customer_data'):
            cd_mode = 'статичное значение' if binding.get('static_customer_data') else 'автозапрос у покупателя в чате'
            lines.append(f'• Данные (<code>customer_data</code>): <b>{cd_mode}</b>')
    else:
        lines.append('⚠️ <b>Лот ещё не привязан.</b>\nВыберите поставщика (BLUM Store, R1X3ZYY, BancaStore, Gord Store, Snow Shop, utcv shop) или локальную базу, чтобы включить автовыдачу.')

    state_label = '🟢 Включён' if lot_active else '🔴 Выключен'
    rows = []
    if binding:
        rows.append([(state_label, f'bs_lot_toggle:{lot_id}'), ('🔄 Синхронизировать', f'bs_lot_sync:{lot_id}')])
        if mode == 'database':
            rows.append([('🗃 Сменить базу', f'bs_lot_db:{lot_id}'), ('🚚 Режим: База', f'bs_lot_mode:{lot_id}')])
        elif provider == 'banca':
            rows.append([('🏦 Сменить товар Banca', f'bs_banca_pick:{lot_id}:0'), ('🚚 Режим: Banca', f'bs_lot_mode:{lot_id}')])
        elif provider in ('gord', 'snow', 'utcv'):
            icon = {'gord': '🛒', 'snow': '❄️', 'utcv': '💠'}[provider]
            rows.append([(f'{icon} Сменить товар {_provider_label(provider)}', f'bs_{provider}_pick:{lot_id}:0'), (f'🚚 Режим: {_provider_label(provider)}', f'bs_lot_mode:{lot_id}')])
        elif provider == 'r1x':
            rows.append([('⚡ Сменить товар R1X', f'bs_lot_r1xp:{lot_id}:0'), ('🚚 Режим: R1X', f'bs_lot_mode:{lot_id}')])
        else:
            rows.append([('🌐 Сменить товар BLUM', f'bs_lot_apicat:{lot_id}'), ('🚚 Режим: BLUM', f'bs_lot_mode:{lot_id}')])
        opt_row = []
        if not binding.get('fixed_quantity'):
            opt_row.append((f'🔢 Кол-во: ×{_binding_qty_per_unit(binding)}', f'bs_lot_qty:{lot_id}'))
        if mode == 'api' and provider == 'blum' and binding.get('requires_customer_data'):
            opt_row.append(('📝 customer_data', f'bs_lot_cd:{lot_id}'))
        if opt_row:
            rows.append(opt_row)
        rows.append([('🧪 Проверить готовность выдачи', f'bs_lot_check:{lot_id}')])
    else:
        rows.append([(state_label, f'bs_lot_toggle:{lot_id}')])
        rows.append([('🌐 Товар BLUM API', f'bs_lot_apicat:{lot_id}'), ('⚡ Товар R1X3ZYY', f'bs_lot_r1xp:{lot_id}:0')])
        rows.append([('🏦 Товар BancaStore', f'bs_banca_pick:{lot_id}:0'), ('💠 Товар utcv shop', f'bs_utcv_pick:{lot_id}:0')])
        rows.append([('🛒 Товар Gord Store', f'bs_gord_pick:{lot_id}:0'), ('❄️ Товар Snow Shop', f'bs_snow_pick:{lot_id}:0')])
        rows.append([('🗃 Привязать локальную базу', f'bs_lot_db:{lot_id}')])
    rows.append([('🗑 Удалить лот', f'bs_lot_del_menu:{lot_id}'), ('🔙 К лотам', 'bs_lot_set')])
    _tg_edit(chat_id, message_id, '\n'.join(lines), _make_kb(rows)) if message_id else _tg_send(chat_id, '\n'.join(lines), _make_kb(rows))


def _run_lot_readiness_check(chat_id, message_id, lot_id: str) -> None:
    with _bindings_lock:
        raw = _bindings.get(str(lot_id))
    if not raw:
        _tg_edit(chat_id, message_id, '❌ Лот не привязан к товару.', _make_kb([[('🔙 К лоту', f'bs_lot_pick:{lot_id}')]]))
        return
    b = _normalize_binding(raw)
    lines = [f'🧪 <b>Проверка готовности лота {lot_id}</b>\n']
    ok_all = True

    if cfg_get('plugin_enabled'):
        lines.append('✅ Плагин включён')
    else:
        lines.append('❌ Плагин ВЫКЛЮЧЕН в настройках!')
        ok_all = False

    lot_price_rub = 0.0
    try:
        lf = _get_lot_fields_safe(str(lot_id))
        lot_price_rub = _parse_price(getattr(lf, 'price', None))
        active = bool(getattr(lf, 'active', True))
        ad = bool(getattr(lf, 'auto_delivery', False))
        desc = f"{getattr(lf, 'description_ru', '') or ''}\n{getattr(lf, 'description_en', '') or ''}"
        has_tag = bool(TAG_RE.search(desc))
        lines.append(f"{'✅' if active else '⚠️'} Лот на FunPay: {'активен' if active else 'выключен'} · цена {lot_price_rub:.2f} ₽")
        if ad:
            lines.append('⚠️ Встроенная автовыдача FunPay ВКЛ — нажмите «Синхронизировать», чтобы отключить её')
            ok_all = False
        else:
            lines.append('✅ Встроенная автовыдача FunPay выключена')
        if has_tag:
            lines.append('✅ Тег привязки найден в описании лота')
        else:
            lines.append('⚠️ Тег в описании не найден — нажмите «Синхронизировать» для 100% матчинга')
    except Exception as e:
        lines.append(f'⚠️ Не удалось прочитать лот на FunPay: {_esc(str(e)[:120])}')

    mode = str(b.get('delivery_mode') or 'api')
    provider = _provider_code(b.get('api_provider'))
    qty = _binding_qty_per_unit(b)
    if mode == 'database':
        db = _database_by_id(str(b.get('database_id') or ''))
        if not db:
            lines.append('❌ Локальная база не найдена')
            ok_all = False
        else:
            st = _database_stock(db['id'])
            lines.append(f"{'✅' if st >= qty else '❌'} База «{_esc(db['name'])}»: доступно {st} шт. (нужно {qty} шт.)")
            if st < qty:
                ok_all = False
    elif provider in ('banca', 'gord', 'snow', 'utcv'):
        try:
            get_client, lookup, stock_info, refresh, _ = _store_functions(provider)
            client = get_client()
            if not client:
                raise ValueError('API-ключ не задан')
            pid = str(b.get('product_id') or '').strip() if provider == 'utcv' else int(b['product_id'])
            item = lookup(pid, 0)
            ok, stock = stock_info(item, qty)
            if not ok or (stock is not None and stock < qty):
                raise ValueError('Товар недоступен или недопустимое количество')
            if provider == 'banca':
                total = float(client.quote(pid, qty))
            elif provider == 'utcv':
                q = client.get(f"/products/{item['product_id']}/availability", params={'variant_id': item['variant_id'], 'quantity': qty})
                if not isinstance(q, dict) or not q.get('available'):
                    raise ValueError('Товар недоступен в utcv shop')
                total = round(float(q['amount']) / 100.0, 2) if q.get('amount') is not None else float(item['price']) * qty
            else:
                total = float(item['price']) * qty
            bal = refresh()
            if bal is None or total <= 0:
                raise ValueError('Не удалось проверить баланс или цену')
            lines.append(f'✅ Товар {_provider_label(provider)}: ×{qty}, закупка {_fmt_rub(total)}')
            lines.append(f'{"✅" if bal >= total else "❌"} Баланс: {_fmt_rub(bal)}')
            ok_all = ok_all and bal >= total
            if cfg_get('loss_protection'):
                floor = total * (1 + float(cfg_get('loss_min_margin_percent') or 0) / 100)
                if lot_price_rub < floor or lot_price_rub <= 0:
                    lines.append(f'❌ Цена продажи ниже необходимой: {_fmt_rub(floor)}')
                    ok_all = False
        except Exception as e:
            lines.append(f'❌ {_provider_label(provider)}: ' + _esc(str(e)[:200]))
            ok_all = False
    elif provider == 'r1x':
        rclient = _get_r1x_client()
        if rclient is None:
            lines.append('❌ Ключи R1X3ZYY API (X-Api-Key и Secret) не заданы')
            ok_all = False
        else:
            code = str(b.get('product_code') or '')
            try:
                bal = _refresh_r1x_balance()
                item = _r1x_product_by_code(code, max_age=0.0)
                if not item:
                    lines.append(f'❌ Товар <code>{_esc(code)}</code> не найден в каталоге R1X3ZYY')
                    ok_all = False
                else:
                    in_stock, stock = _r1x_stock_info(item)
                    unit_cost = float(item.get('price_rub') or 0.0)
                    total_cost = unit_cost * qty
                    st_lbl = 'нет' if not in_stock else ('∞' if stock is None else f'{stock} шт.')
                    if in_stock and (stock is None or stock >= qty):
                        lines.append(f'✅ Товар R1X3ZYY в наличии: {st_lbl} · закупка {_fmt_rub(total_cost)} за ×{qty}')
                    else:
                        lines.append(f'❌ Товар R1X3ZYY недоступен или остаток меньше ×{qty} (сток: {st_lbl})')
                        ok_all = False
                    if bal is not None:
                        if bal >= total_cost:
                            lines.append(f'✅ Баланс R1X3ZYY: {_fmt_rub(bal)} (хватает на покупку)')
                        else:
                            lines.append(f'❌ Баланс R1X3ZYY: {_fmt_rub(bal)} — НЕ ХВАТАЕТ (нужно {_fmt_rub(total_cost)})')
                            ok_all = False
                    if cfg_get('loss_protection') and lot_price_rub > 0 and total_cost > 0:
                        margin = float(cfg_get('loss_min_margin_percent') or 0.0)
                        floor = total_cost * (1.0 + margin / 100.0)
                        if lot_price_rub + 1e-6 < floor:
                            lines.append(
                                f'❌ Защита от убытка ЗАБЛОКИРУЕТ выдачу! Цена лота {lot_price_rub:.2f} ₽ < закупки {floor:.2f} ₽.'
                            )
                            ok_all = False
                        else:
                            lines.append(f'✅ Защита от убытка пройдена ({lot_price_rub:.2f} ₽ ≥ {floor:.2f} ₽)')
            except Exception as e:
                lines.append(f'❌ Ошибка проверки R1X3ZYY API: {_esc(str(e)[:150])}')
                ok_all = False
    else:
        client = _get_client()
        if client is None:
            lines.append('❌ API-ключ BLUM Store не задан')
            ok_all = False
        else:
            pid = int(b.get('product_id') or 0)
            try:
                bal = _refresh_balance()
                item = _catalog_product_by_id(pid, max_age=0.0)
                if not item:
                    lines.append(f'❌ Товар ID {pid} не найден в каталоге BLUM Store')
                    ok_all = False
                else:
                    in_stock, stock = _product_stock_info(item)
                    unit_cost = _calc_blum_unit_price(item, qty)
                    total_cost = unit_cost * qty
                    if in_stock and (stock is None or stock >= qty):
                        lines.append(f'✅ Товар BLUM в наличии: {_format_stock_badge(item)} · закупка {_fmt_rub(total_cost)} за ×{qty}')
                    else:
                        lines.append(f'❌ Товар BLUM недоступен или остаток меньше ×{qty} (сток: {_format_stock_badge(item)})')
                        ok_all = False
                    if bal is not None:
                        if bal >= total_cost:
                            lines.append(f'✅ Баланс BLUM: {_fmt_rub(bal)} (хватает на покупку)')
                        else:
                            lines.append(f'❌ Баланс BLUM: {_fmt_rub(bal)} — НЕ ХВАТАЕТ (нужно {_fmt_rub(total_cost)})')
                            ok_all = False
                    if cfg_get('loss_protection') and lot_price_rub > 0 and total_cost > 0:
                        margin = float(cfg_get('loss_min_margin_percent') or 0.0)
                        floor = total_cost * (1.0 + margin / 100.0)
                        if lot_price_rub + 1e-6 < floor:
                            lines.append(
                                f'❌ Защита от убытка ЗАБЛОКИРУЕТ выдачу! Цена лота {lot_price_rub:.2f} ₽ < закупки {floor:.2f} ₽. '
                                'Поднимите цену лота или отключите защиту от убытка в «🛡 Безопасность».'
                            )
                            ok_all = False
                        else:
                            lines.append(f'✅ Защита от убытка пройдена ({lot_price_rub:.2f} ₽ ≥ {floor:.2f} ₽)')
                    if item.get('requires_customer_data'):
                        cd_txt = 'статичное значение' if b.get('static_customer_data') else 'запрос в чате FunPay'
                        lines.append(f'ℹ️ Товар требует customer_data: режим — {cd_txt}')
            except Exception as e:
                lines.append(f'❌ Ошибка проверки BLUM API: {_esc(str(e)[:150])}')
                ok_all = False

    lines.append('')
    lines.append('🟢 <b>Лот полностью готов к автоматической выдаче!</b>' if ok_all else '🔴 <b>Есть проблемы — устраните пункты выше перед продажей.</b>')
    kb = _make_kb([
        [('🔄 Синхронизировать лот', f'bs_lot_sync:{lot_id}')],
        [('🔙 К лоту', f'bs_lot_pick:{lot_id}')],
    ])
    _tg_edit(chat_id, message_id, '\n'.join(lines), kb) if message_id else _tg_send(chat_id, '\n'.join(lines), kb)


def _menu_lot_mode_pick(chat_id, message_id, lot_id: str) -> None:
    with _bindings_lock:
        raw = _bindings.get(str(lot_id))
    current = str(raw.get('delivery_mode') or '') if isinstance(raw, dict) else ''
    cur_prov = _provider_code(raw.get('api_provider')) if isinstance(raw, dict) else ''
    rows = [
        [(('✅ ' if current == 'api' and cur_prov == 'blum' else '') + '🌐 Покупать через BLUM Store API', f'bs_lot_apicat:{lot_id}')],
        [(('✅ ' if current == 'api' and cur_prov == 'r1x' else '') + '⚡ Покупать через R1X3ZYY API', f'bs_lot_r1xp:{lot_id}:0')],
        [(('✅ ' if current == 'api' and cur_prov == 'banca' else '') + '🏦 Покупать через BancaStore API', f'bs_banca_pick:{lot_id}:0')],
        [(('✅ ' if current == 'api' and cur_prov == 'gord' else '') + '🛒 Покупать через Gord Store API', f'bs_gord_pick:{lot_id}:0')],
        [(('✅ ' if current == 'api' and cur_prov == 'snow' else '') + '❄️ Покупать через Snow Shop API', f'bs_snow_pick:{lot_id}:0')],
        [(('✅ ' if current == 'api' and cur_prov == 'utcv' else '') + '💠 Покупать через utcv shop API', f'bs_utcv_pick:{lot_id}:0')],
        [(('✅ ' if current == 'database' else '') + '🗃 Выдавать из локальной базы', f'bs_lot_db:{lot_id}')],
        [('🔙 Назад', f'bs_lot_pick:{lot_id}')],
    ]
    text = '🚚 <b>Режим выдачи</b>\n\nВыберите, откуда плагин будет брать товар после оплаты заказа FunPay.'
    _tg_edit(chat_id, message_id, text, _make_kb(rows))


def _menu_lot_r1x_products(chat_id, message_id, lot_id: str, page: int = 0) -> None:
    global _r1x_prod_idx
    try:
        items = _get_r1x_catalog_cached()
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Каталог R1X3ZYY недоступен: {_esc(e)}', _make_kb([[('🔙 Назад', f'bs_lot_pick:{lot_id}')]]))
        return
    if not items:
        _tg_edit(chat_id, message_id, '❌ Каталог R1X3ZYY пуст или ключи не заданы (Аккаунт API → R1X3ZYY).', _make_kb([[('🔙 Назад', f'bs_lot_pick:{lot_id}')]]))
        return
    _r1x_prod_idx = [str(it.get('product_code') or '') for it in items]
    pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(int(page), pages - 1))
    rows = []
    start = page * PAGE_SIZE
    for offset, it in enumerate(items[start:start + PAGE_SIZE]):
        idx = start + offset
        title = str(it.get('title') or it.get('product_code') or '?')[:26]
        ok, st = _r1x_stock_info(it)
        badge = 'нет' if not ok else ('∞' if st is None else f'{st} шт.')
        label = f"{title} · {_fmt_rub(it.get('price_rub'))} · {badge}"
        rows.append([(label[:60], f'bs_lot_r1xset:{lot_id}:{idx}')])
    if pages > 1:
        nav = []
        if page > 0:
            nav.append(('⬅️', f'bs_lot_r1xp:{lot_id}:{page - 1}'))
        nav.append((f'{page + 1}/{pages}', 'bs_noop'))
        if page < pages - 1:
            nav.append(('➡️', f'bs_lot_r1xp:{lot_id}:{page + 1}'))
        rows.append(nav)
    rows.append([('❌ Отмена', f'bs_lot_pick:{lot_id}')])
    text = f'⚡ <b>Каталог R1X3ZYY</b> · выбор товара для лота <code>{lot_id}</code>'
    _tg_edit(chat_id, message_id, text, _make_kb(rows))


def _menu_r1x_catalog(chat_id, message_id=None, page: int = 0, force_refresh: bool = False) -> None:
    try:
        items = _get_r1x_catalog_cached(max_age=0.0 if force_refresh else 60.0)
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Ошибка каталога R1X3ZYY: {_esc(e)}', _make_kb([[('🔙 Настройки лотов', 'bs_lot_set')]]))
        return
    if not items:
        txt = 'Каталог R1X3ZYY пуст или ключи не заданы (🏪 Аккаунт API → ⚡ R1X3ZYY API).'
        kb = _make_kb([[('🔄 Обновить', 'bs_r1x_cat_ref')], [('🔙 Настройки лотов', 'bs_lot_set')]])
        _tg_edit(chat_id, message_id, txt, kb) if message_id else _tg_send(chat_id, txt, kb)
        return
    per_page = 12
    pages = max(1, (len(items) + per_page - 1) // per_page)
    page = max(0, min(int(page), pages - 1))
    with _bindings_lock:
        bound_codes = {str(b.get('product_code') or '') for b in _bindings.values() if _provider_code(b.get('api_provider')) == 'r1x'}
    lines = [f'⚡ <b>Каталог R1X3ZYY</b> (стр. {page + 1}/{pages}, всего {len(items)})\n']
    for it in items[page * per_page:(page + 1) * per_page]:
        code = str(it.get('product_code') or '')
        mark = '🔗' if code in bound_codes else '▫️'
        title = str(it.get('title') or code)
        p_rub = _fmt_rub(it.get('price_rub'))
        p_usd = f" (${float(it['price_usd']):.2f})" if it.get('price_usd') is not None else ''
        ok, st = _r1x_stock_info(it)
        st_txt = 'нет' if not ok else ('∞' if st is None else f'{st} шт.')
        lines.append(f'{mark} <b>{_esc(title)}</b>\n   <code>{_esc(code)}</code> · {p_rub}{p_usd} · {st_txt}')
    nav = []
    if page > 0:
        nav.append(('⬅️', f'bs_r1x_cat:{page - 1}'))
    nav.append((f'{page + 1}/{pages}', 'bs_noop'))
    if page < pages - 1:
        nav.append(('➡️', f'bs_r1x_cat:{page + 1}'))
    kb = _make_kb([nav, [('🔄 Обновить каталог', 'bs_r1x_cat_ref')], [('🔙 Настройки лотов', 'bs_lot_set')]])
    _tg_edit(chat_id, message_id, '\n'.join(lines)[:4000], kb) if message_id else _tg_send(chat_id, '\n'.join(lines)[:4000], kb)


def _menu_lot_api_categories(chat_id, message_id, lot_id: str) -> None:
    global _lot_cat_idx
    try:
        visible = _visible_catalog()
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Каталог BLUM недоступен: {_esc(e)}', _make_kb([[('🔙 Назад', f'bs_lot_pick:{lot_id}')]]))
        return
    if not visible:
        _tg_edit(chat_id, message_id, '❌ Каталог пуст (или не задан API-ключ BLUM Store).', _make_kb([[('🔙 Назад', f'bs_lot_pick:{lot_id}')]]))
        return
    _lot_cat_idx = _ordered_categories(visible)
    if len(_lot_cat_idx) == 1:
        _menu_lot_api_products(chat_id, message_id, lot_id, 0, 0)
        return
    rows = []
    for ci, cat in enumerate(_lot_cat_idx):
        cnt = sum(1 for it in visible if _cat_name(it) == cat)
        avail = sum(1 for it in visible if _cat_name(it) == cat and _product_stock_info(it)[0])
        rows.append([(f'📁 {cat[:28]} ({avail}/{cnt})', f'bs_lot_apip:{lot_id}:{ci}:0')])
    rows.append([('❌ Отмена', f'bs_lot_pick:{lot_id}')])
    text = f'🌐 <b>Привязка лота {lot_id}</b>\n\nВыберите категорию товаров BLUM Store:'
    _tg_edit(chat_id, message_id, text, _make_kb(rows))


def _menu_lot_api_products(chat_id, message_id, lot_id: str, ci: int, page: int = 0) -> None:
    try:
        visible = _visible_catalog()
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Каталог: {_esc(e)}', _make_kb([[('🔙 Назад', f'bs_lot_pick:{lot_id}')]]))
        return
    if not 0 <= ci < len(_lot_cat_idx):
        _menu_lot_api_categories(chat_id, message_id, lot_id)
        return
    cat = _lot_cat_idx[ci]
    items = [it for it in visible if _cat_name(it) == cat]
    pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(page, pages - 1))
    rows = []
    for it in items[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]:
        name = str(it.get('name') or it.get('name_en') or '?')[:25]
        badge = _format_stock_badge(it)
        cd_ic = '📝' if it.get('requires_customer_data') else ''
        fq_ic = f"🔒×{it['fixed_quantity']}" if it.get('fixed_quantity') else ''
        label = f"{cd_ic}{fq_ic}{name} · {_fmt_rub(it.get('price'))} · {badge}"
        rows.append([(label[:60], f"bs_lot_apiset:{lot_id}:{it.get('id')}")])
    if pages > 1:
        nav = []
        if page > 0:
            nav.append(('⬅️', f'bs_lot_apip:{lot_id}:{ci}:{page - 1}'))
        nav.append((f'{page + 1}/{pages}', 'bs_noop'))
        if page < pages - 1:
            nav.append(('➡️', f'bs_lot_apip:{lot_id}:{ci}:{page + 1}'))
        rows.append(nav)
    rows.append([('🔙 Категории', f'bs_lot_apicat:{lot_id}'), ('❌ Отмена', f'bs_lot_pick:{lot_id}')])
    text = (
        f'🌐 <b>{_esc(cat)}</b> · выбор товара для лота <code>{lot_id}</code>\n\n'
        '📝 — требует customer_data от покупателя · 🔒×N — фиксированное кол-во.'
    )
    _tg_edit(chat_id, message_id, text, _make_kb(rows))


def _menu_lot_database_pick(chat_id, message_id, lot_id: str) -> None:
    meta = _load_databases_meta()
    rows = []
    for db in meta['databases']:
        rows.append([(f"🗃 {db['name'][:24]} · {_database_stock(db['id'])} шт.", f"bs_lot_dbset:{lot_id}:{db['id']}")])
    if not rows:
        rows.append([('➕ Сначала создать базу', 'bs_databases')])
    rows.append([('❌ Отмена', f'bs_lot_pick:{lot_id}')])
    _tg_edit(chat_id, message_id, '🗃 <b>Выдавать из локальной базы</b>\n\nВыберите базу товаров:', _make_kb(rows))


def _menu_lot_customer_data(chat_id, message_id, lot_id: str) -> None:
    with _bindings_lock:
        b = _normalize_binding(_bindings.get(str(lot_id)) or {})
    static_cd = str(b.get('static_customer_data') or '').strip()
    desc = str(b.get('product_description') or '').strip()
    text = (
        f'📝 <b>Настройка customer_data · лот {lot_id}</b>\n\n'
        f'Товар: <b>{_esc(b.get("product_title"))}</b>\n'
        + (f'Описание из BLUM:\n<i>{_esc(desc[:350])}</i>\n\n' if desc else '\n')
        + f'Текущий режим: <b>{"статичное значение" if static_cd else "автозапрос у покупателя в чате FunPay"}</b>'
    )
    rows = [
        [('✏️ Задать статичное customer_data', f'bs_lot_cd_set:{lot_id}')],
    ]
    if static_cd:
        rows.append([('💬 Переключить на автозапрос у покупателя', f'bs_lot_cd_auto:{lot_id}')])
    rows.append([('🔙 К лоту', f'bs_lot_pick:{lot_id}')])
    _tg_edit(chat_id, message_id, text, _make_kb(rows))


def _menu_lot_general(chat_id, message_id=None) -> None:
    lots = _cached_funpay_lots()
    total = len(lots)
    active = sum(1 for lot in lots if bool(lot.get('active', True)))
    if not total:
        toggle_label, toggle_data = ('🟢 Включить все лоты', 'bs_noop')
    elif active == total:
        toggle_label, toggle_data = ('🔴 Выключить все лоты', 'bs_lot_bulk_tgl:0')
    else:
        toggle_label, toggle_data = ('🟢 Включить все лоты', 'bs_lot_bulk_tgl:1')
    text = (
        '⚙️ <b>Общее управление лотами</b>\n\n'
        f'Всего лотов: <b>{total}</b>\n'
        f'🟢 Включено: <b>{active}</b>\n'
        f'🔴 Выключено: <b>{max(0, total - active)}</b>'
    )
    rows = [
        [(toggle_label, toggle_data)],
        [('🔄 Синхронизировать остатки сейчас', 'bs_lot_sync_all')],
        [('🗑 Удалить все лоты', 'bs_lot_bulk_del')],
        [('🔙 К лотам', 'bs_lot_set')],
    ]
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))



def _menu_catalog(chat_id, message_id=None, page: int = 0, force_refresh: bool = False) -> None:
    try:
        catalog = _get_catalog_cached(max_age=0.0 if force_refresh else 60.0)
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Ошибка каталога: {_esc(e)}', _make_kb([[('🔙 Настройки лотов', 'bs_lot_set')]]))
        return
    hidden = _hidden_categories()
    shown = [it for it in catalog if _cat_name(it) not in hidden]
    if not shown:
        txt = 'Каталог пуст (проверьте API-ключ BLUM Store или скрытые категории).'
        kb = _make_kb([[('🔄 Обновить', 'bs_cat_refresh')], [('🔙 Настройки лотов', 'bs_lot_set')]])
        _tg_edit(chat_id, message_id, txt, kb) if message_id else _tg_send(chat_id, txt, kb)
        return
    cats = _ordered_categories(shown)
    pages = len(cats)
    page = max(0, min(int(page), pages - 1))
    cat = cats[page]
    with _bindings_lock:
        bound = {int(b.get('product_id') or -1) for b in _bindings.values()}
    lines = [f'🛒 <b>{_esc(cat)}</b> (категория {page + 1}/{pages})\n']
    for it in shown:
        if _cat_name(it) != cat:
            continue
        pid = int(it.get('id', -1))
        mark = '🔗' if pid in bound else '▫️'
        sub = f"[{it['subcategory']}] " if it.get('subcategory') else ''
        name = str(it.get('name') or it.get('name_en') or '?')
        price = _fmt_rub(it.get('price'))
        stock_txt = _format_stock_badge(it)
        flags = []
        if it.get('requires_customer_data'):
            flags.append('📝данные')
        if it.get('fixed_quantity'):
            flags.append(f"🔒×{it['fixed_quantity']}")
        ws = it.get('wholesale')
        if isinstance(ws, list) and ws:
            first = ws[0]
            if isinstance(first, dict) and first.get('from_qty'):
                flags.append(f"опт от {first['from_qty']}: {_fmt_rub(first.get('price'))}")
        flag_str = f" · {' | '.join(flags)}" if flags else ''
        lines.append(f"{mark} id <code>{pid}</code> · {_esc(sub + name)} — <b>{price}</b> · {stock_txt}{flag_str}")

    nav = []
    if page > 0:
        nav.append(('⬅️', f'bs_cat:{page - 1}'))
    nav.append((f'{page + 1}/{pages}', 'bs_noop'))
    if page < pages - 1:
        nav.append(('➡️', f'bs_cat:{page + 1}'))
    kb = _make_kb([nav, [('🔄 Обновить каталог', 'bs_cat_refresh')], [('🔙 Настройки лотов', 'bs_lot_set')]])
    text = '\n'.join(lines)[:4000]
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _menu_hidecats(chat_id, message_id=None) -> None:
    global _allcat_idx
    try:
        catalog = _get_catalog_cached()
    except Exception as e:
        _tg_edit(chat_id, message_id, f'❌ Каталог: {_esc(e)}', _make_kb([[('🔙 Настройки лотов', 'bs_lot_set')]]))
        return
    hidden = _hidden_categories()
    _allcat_idx = _ordered_categories(catalog)
    rows = []
    for ci, cat in enumerate(_allcat_idx):
        mark = '🙈' if cat in hidden else '✅'
        rows.append([(f'{mark} {cat}', f'bs_cattgl:{ci}')])
    rows.append([('🔙 Настройки лотов', 'bs_lot_set')])
    text = '🙈 <b>Категории каталога BLUM Store</b>\n\n✅ — видна при выборе товара и в каталоге, 🙈 — скрыта.'
    _tg_edit(chat_id, message_id, text, _make_kb(rows)) if message_id else _tg_send(chat_id, text, _make_kb(rows))


def _menu_orders(chat_id, message_id=None) -> None:
    log = load_json(ORDER_LOG_FILE, [])
    with _orders_lock:
        pending = dict(_pending)
    lines = ['📜 <b>Заказы</b>\n']
    rows = []
    if pending:
        lines.append('⏳ <b>Активные / требуют внимания:</b>')
        step_map = {
            'awaiting_customer_data': '📝 ждём данные покупателя',
            'processing': '⏳ закупка',
            'polling': '⏳ ожидание выдачи BLUM',
            'banca_waiting': '⏳ ожидание выдачи BancaStore',
            'purchased': '⏳ отправка',
            'delivering': '⏳ выдача',
            'sending': '⏳ отправка в чат',
            'failed': '❌ ошибка',
            'manual_check': '⚠️ проверка',
        }
        for oid, od in list(pending.items())[:10]:
            st_txt = step_map.get(str(od.get('step')), str(od.get('step')))
            lines.append(f"• <code>#{_esc(oid)}</code> {_esc(od.get('product_title'))} ×{od.get('qty')} — {st_txt}")
            if od.get('error'):
                lines.append(f"   <i>{_esc(str(od['error'])[:90])}</i>")
            rows.append([
                (f'🔁 Повторить #{oid}', f'bs_retry:{oid}'),
                (f'↩️ Возврат #{oid}', f'bs_refund:{oid}'),
            ])
        lines.append('')
    if isinstance(log, list) and log:
        lines.append('🗂 <b>Последние 10:</b>')
        icons = {'COMPLETED': '✅', 'FAILED_REFUNDED': '↩️', 'MANUAL_REFUNDED': '↩️'}
        for e in list(reversed(log))[:10]:
            ic = icons.get(e.get('status'), '❌')
            lines.append(f"{ic} #{_esc(e.get('order_id'))} {_esc(e.get('product_title'))} ×{e.get('qty')} · {str(e.get('ts_str', ''))[5:16]}")
    else:
        lines.append('Завершённых заказов пока не было.')
    rows.append([('🔄 Обновить', 'bs_orders'), ('🔙 Назад', 'bs_order_set')])
    _tg_edit(chat_id, message_id, '\n'.join(lines)[:4000], _make_kb(rows)) if message_id else _tg_send(chat_id, '\n'.join(lines)[:4000], _make_kb(rows))


def _menu_stats(chat_id, message_id=None) -> None:
    stats = _load_stats()
    profit = float(stats['total_revenue_rub']) - float(stats['total_cost_rub'])
    lines = [
        '📊 <b>Статистика</b>\n',
        f"✅ Заказов выдано: <b>{stats['total_orders']}</b>",
        f"❌ Ошибок: <b>{stats['total_failed']}</b>",
        f"📦 Единиц товара: <b>{stats['total_qty']}</b>",
        f"💵 Выручка (₽-заказы): <b>{stats['total_revenue_rub']:.2f} ₽</b>",
        f"💸 Закупка: <b>{stats['total_cost_rub']:.2f} ₽</b>",
        f'📈 Прибыль: <b>{profit:.2f} ₽</b>',
    ]
    if stats.get('items'):
        lines.append('\n<b>Топ товаров:</b>')
        top = sorted(stats['items'].values(), key=lambda x: -int(x.get('qty', 0)))[:10]
        for it in top:
            lines.append(f"• {_esc(it.get('title'))}: {it.get('orders')} зак. / {it.get('qty')} шт.")
    if stats.get('last_order_at'):
        lines.append(f"\n🕐 Последний заказ: {stats['last_order_at']}")
    kb = _make_kb([[('🔙 Меню', 'bs_main')]])
    _tg_edit(chat_id, message_id, '\n'.join(lines), kb) if message_id else _tg_send(chat_id, '\n'.join(lines), kb)



def _show_target(chat_id, message_id, target: str) -> None:
    if target == 'bs_home':
        _plugin_home(chat_id, message_id)
    elif target == 'bs_update':
        _plugin_update_menu(chat_id, message_id)
    elif target == 'bs_account':
        _menu_account(chat_id, message_id)
    elif target == 'bs_prov:blum':
        _menu_blum_account(chat_id, message_id)
    elif target == 'bs_prov:banca':
        _menu_banca_account(chat_id, message_id)
    elif target == 'bs_prov:gord':
        _menu_gord_account(chat_id, message_id)
    elif target == 'bs_prov:snow':
        _menu_snow_account(chat_id, message_id)
    elif target == 'bs_prov:utcv':
        _menu_utcv_account(chat_id, message_id)
    elif target == 'bs_lot_general':
        _menu_lot_general(chat_id, message_id)
    elif target == 'bs_prov:r1x':
        _menu_r1x_account(chat_id, message_id)
    elif target == 'bs_webhook_menu':
        _menu_webhook(chat_id, message_id)
    elif target == 'bs_deposit_menu':
        _menu_deposit(chat_id, message_id)
    elif target == 'bs_plugin_set':
        _menu_plugin_settings(chat_id, message_id)
    elif target == 'bs_order_set':
        _menu_order_settings(chat_id, message_id)
    elif target == 'bs_orders':
        _menu_orders(chat_id, message_id)
    elif target == 'bs_notifications':
        _menu_notifications(chat_id, message_id)
    elif target == 'bs_safety':
        _menu_safety(chat_id, message_id)
    elif target == 'bs_messages':
        _menu_buyer_messages(chat_id, message_id)
    elif target == 'bs_maintenance':
        _menu_maintenance(chat_id, message_id)
    elif target == 'bs_config':
        _menu_config(chat_id, message_id)
    elif target == 'bs_databases':
        _menu_databases(chat_id, message_id)
    elif target.startswith('bs_db:'):
        _menu_database_detail(chat_id, message_id, target.split(':', 1)[1])
    elif target == 'bs_lot_set':
        _menu_lot_settings(chat_id, message_id)
    elif target.startswith('bs_lot_pick:'):
        _menu_lot_detail(chat_id, message_id, target.split(':', 1)[1])
    elif target.startswith('bs_lot_cd:'):
        _menu_lot_customer_data(chat_id, message_id, target.split(':', 1)[1])
    else:
        _menu_main(chat_id, message_id, live_balance=False)


def _set_wait(chat_id, message_id, action: str, back_target: str, text: str, **extra: Any) -> None:
    st = {'action': action, 'back': back_target, 'prompt_id': message_id}
    st.update(extra)
    _waiting[chat_id] = st
    kb = _make_kb([[('❌ Отмена', f'bs_wait_cancel:{back_target}')]])
    _tg_edit(chat_id, message_id, text, kb) if message_id else _tg_send(chat_id, text, kb)


def _bulk_toggle_lots_worker(chat_id, message_id, active: bool) -> None:
    lot_ids = _bulk_lot_ids()
    if not lot_ids:
        _tg_send(chat_id, 'ℹ️ Лотов для изменения нет.')
        _menu_lot_general(chat_id, message_id)
        return
    success, failed = [], []
    cached = {str(item.get('lot_id')): dict(item) for item in _cached_funpay_lots()}
    for lot_id in lot_ids:
        if _set_lot_active(lot_id, active):
            success.append(lot_id)
            if lot_id in cached:
                cached[lot_id]['active'] = bool(active)
        else:
            failed.append(lot_id)
    if success:
        _save_funpay_lot_cache(list(cached.values()))
        with _bindings_lock:
            for lot_id in success:
                if lot_id in _bindings:
                    _bindings[lot_id]['enabled'] = bool(active)
            _save_bindings()
        for lot_id in success:
            _auto_disabled.pop(lot_id, None)
        _save_auto_disabled()
    word = 'включено' if active else 'выключено'
    msg = f'✅ Массовое действие завершено: {word} <b>{len(success)}</b> из <b>{len(lot_ids)}</b> лотов.'
    if failed:
        msg += '\n⚠️ Не удалось изменить: <code>' + ', '.join(failed[:30]) + '</code>'
    _tg_send(chat_id, msg)
    _menu_lot_general(chat_id, message_id)


def _bulk_delete_lots_worker(chat_id, message_id, delete_funpay: bool) -> None:
    lot_ids = _bulk_lot_ids()
    if not lot_ids:
        _tg_send(chat_id, 'ℹ️ Лотов для удаления нет.')
        _menu_lot_settings(chat_id, message_id)
        return
    if not delete_funpay:
        removed = _bulk_forget_lots(lot_ids)
        _tg_send(chat_id, f'✅ Из плагина удалено лотов: <b>{removed}</b>. На FunPay они остались.')
        _menu_lot_settings(chat_id, message_id)
        return
    deleted, failed = [], []
    for lot_id in lot_ids:
        if _delete_lot_fp(lot_id):
            deleted.append(lot_id)
        else:
            failed.append(lot_id)
    if deleted:
        _bulk_forget_lots(deleted)
    msg = f'✅ С FunPay и из плагина удалено: <b>{len(deleted)}</b> из <b>{len(lot_ids)}</b> лотов.'
    if failed:
        msg += '\n⚠️ Не удалились: <code>' + ', '.join(failed[:30]) + '</code>'
    _tg_send(chat_id, msg)
    _menu_lot_settings(chat_id, message_id)


def _cb_router(call) -> None:
    global admin_chat_id
    data = str(getattr(call, 'data', '') or '')
    msg = getattr(call, 'message', None)
    chat_id = getattr(getattr(msg, 'chat', None), 'id', None)
    message_id = getattr(msg, 'message_id', None)
    user_id = getattr(getattr(call, 'from_user', None), 'id', None)

    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass
    if not chat_id or not _is_authorized(user_id):
        return
    if admin_chat_id is None:
        admin_chat_id = chat_id

    if data == 'bs_noop':
        return
    if data.startswith('bs_wait_cancel:'):
        target = data.split(':', 1)[1]
        _waiting.pop(chat_id, None)
        _show_target(chat_id, message_id, target)
        return

    if data == 'bs_home':
        _plugin_home(chat_id, message_id)
        return
    if data == 'bs_info':
        _plugin_info(chat_id, message_id)
        return
    if data == 'bs_update':
        _plugin_update_menu(chat_id, message_id)
        return
    if data == 'bs_update_local':
        _set_wait(
            chat_id, message_id, 'plugin_local_update', 'bs_update',
            f'📥 <b>Локальное обновление {_esc(NAME)}</b>\n\nПришлите новый файл плагина с расширением <code>.py</code>.',
        )
        return
    if data == 'bs_update_online':
        _tg_edit(chat_id, message_id, f'🌐 Проверяю обновления {_esc(NAME)} на GitHub…', _make_kb([[('◀️ Назад', 'bs_update')]]))
        res = _install_online_update()
        if res.get('ok'):
            _tg_edit(
                chat_id, message_id,
                f'✅ <b>Обновление до v{_esc(res.get("version"))} установлено!</b>\n'
                f'Резервная копия: <code>{_esc(res.get("backup"))}</code>\n\n'
                'Выполните <code>/restart</code> для применения.',
                _make_kb([[('◀️ В меню', 'bs_home')]]),
            )
        else:
            _tg_edit(
                chat_id, message_id,
                f'⚠️ <b>Онлайн-обновление:</b> {_esc(res.get("error") or "неизвестная ошибка")}',
                _make_kb([[('🔄 Повторить', 'bs_update_online')], [('◀️ Назад', 'bs_update')]]),
            )
        return
    if data == 'bs_delete_ask':
        _plugin_delete_confirm(chat_id, message_id)
        return
    if data == 'bs_delete_yes':
        _delete_plugin_from_disk(chat_id, message_id)
        return
    if data == 'bs_main':
        _menu_main(chat_id, message_id, live_balance=False)
        return

    if data == 'bs_account':
        _menu_account(chat_id, message_id, refresh=False)
        return
    if data == 'bs_account_refresh':
        _tg_edit(chat_id, message_id, '🔄 Обновляю балансы API-магазинов…', _make_kb([[('🔙 Назад', 'bs_account')]]))
        def _bg_acc_ref():
            for p in ('blum', 'r1x', 'banca', 'gord', 'snow', 'utcv'):
                _provider_clear_cooldown(p)
            _menu_account(chat_id, message_id, refresh=True)
        threading.Thread(target=_bg_acc_ref, daemon=True).start()
        return
    if data == 'bs_prov:blum':
        _menu_blum_account(chat_id, message_id, refresh=False)
        return
    if data == 'bs_blum_refresh':
        _tg_edit(chat_id, message_id, '🩺 Проверяю BLUM Store API…', _make_kb([[('🔙 Назад', 'bs_prov:blum')]]))
        def _bg_blum_ref():
            _provider_clear_cooldown('blum')
            _menu_blum_account(chat_id, message_id, refresh=True)
        threading.Thread(target=_bg_blum_ref, daemon=True).start()
        return
    if data == 'bs_prov:banca':
        _menu_banca_account(chat_id, message_id, refresh=False)
        return
    if data == 'bs_banca_refresh':
        _tg_edit(chat_id, message_id, '🩺 Проверяю BancaStore API…', _make_kb([[('🔙 Назад', 'bs_prov:banca')]]))
        def _bg_banca_ref():
            _provider_clear_cooldown('banca')
            _menu_banca_account(chat_id, message_id, refresh=True)
        threading.Thread(target=_bg_banca_ref, daemon=True).start()
        return
    if data == 'bs_banca_key':
        _set_wait(chat_id, message_id, 'set_banca_key', 'bs_prov:banca', '🔑 Пришлите API-ключ BancaStore из профиля бота. Только сам ключ.')
        return
    if data == 'bs_banca_del_ask':
        _tg_edit(chat_id, message_id, 'Удалить API-ключ BancaStore из плагина?', _make_kb([[('✅ Удалить', 'bs_banca_del_yes'), ('❌ Отмена', 'bs_prov:banca')]]))
        return
    if data == 'bs_banca_del_yes':
        cfg_set('banca_api_key', '')
        _reset_banca_runtime()
        _menu_banca_account(chat_id, message_id)
        return
    if data == 'bs_banca_orders':
        _menu_banca_orders(chat_id, message_id)
        return
    if data.startswith('bs_banca_cat:') or data == 'bs_banca_cat_ref':
        _menu_banca_catalog(chat_id, message_id, int(data.split(':')[1]) if ':' in data else 0, refresh=data.endswith('_ref'))
        return
    if data.startswith('bs_banca_pick:') or data.startswith('bs_banca_pick_ref:'):
        parts = data.split(':')
        _menu_banca_catalog(chat_id, message_id, int(parts[2]) if len(parts) > 2 else 0, lot_id=parts[1], refresh=parts[0].endswith('_ref'))
        return
    if data.startswith('bs_banca_bind:'):
        _, lot_id, pid = data.split(':')
        try:
            _configure_lot_banca(lot_id, int(pid))
            _tg_send(chat_id, '✅ Товар BancaStore привязан к лоту.')
        except Exception as e:
            _tg_send(chat_id, '❌ ' + _esc(str(e)[:220]))
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data == 'bs_prov:gord':
        _menu_gord_account(chat_id, message_id, refresh=False)
        return
    if data == 'bs_gord_refresh':
        _tg_edit(chat_id, message_id, '🩺 Проверяю Gord Store API…', _make_kb([[('🔙 Назад', 'bs_prov:gord')]]))
        def _bg_gord_ref():
            _provider_clear_cooldown('gord')
            _menu_gord_account(chat_id, message_id, refresh=True)
        threading.Thread(target=_bg_gord_ref, daemon=True).start()
        return
    if data == 'bs_gord_key':
        _set_wait(chat_id, message_id, 'set_gord_key', 'bs_prov:gord', '🔑 Пришлите API-ключ <b>Gord Store</b> (из профиля бота):')
        return
    if data == 'bs_gord_del_ask':
        _tg_edit(chat_id, message_id, 'Удалить API-ключ Gord Store из плагина?', _make_kb([[('✅ Удалить', 'bs_gord_del_yes'), ('❌ Отмена', 'bs_prov:gord')]]))
        return
    if data == 'bs_gord_del_yes':
        cfg_set('gord_api_key', '')
        _reset_gord_runtime()
        _menu_gord_account(chat_id, message_id)
        return
    if data.startswith('bs_gord_cat:') or data == 'bs_gord_cat_ref':
        _menu_gord_catalog(chat_id, message_id, int(data.split(':')[1]) if ':' in data else 0, refresh=data.endswith('_ref'))
        return
    if data.startswith('bs_gord_pick:') or data.startswith('bs_gord_pick_ref:'):
        parts = data.split(':')
        _menu_gord_catalog(chat_id, message_id, int(parts[2]) if len(parts) > 2 else 0, lot_id=parts[1], refresh=parts[0].endswith('_ref'))
        return
    if data.startswith('bs_gord_bind:'):
        _, lot_id, pid = data.split(':')
        try:
            _configure_lot_gord(lot_id, int(pid))
            _tg_send(chat_id, '✅ Товар Gord Store привязан к лоту.')
        except Exception as e:
            _tg_send(chat_id, '❌ ' + _esc(str(e)[:220]))
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data == 'bs_prov:snow':
        _menu_snow_account(chat_id, message_id, refresh=False)
        return
    if data == 'bs_snow_refresh':
        _tg_edit(chat_id, message_id, '🩺 Проверяю Snow Shop API…', _make_kb([[('🔙 Назад', 'bs_prov:snow')]]))
        def _bg_snow_ref():
            _provider_clear_cooldown('snow')
            _menu_snow_account(chat_id, message_id, refresh=True)
        threading.Thread(target=_bg_snow_ref, daemon=True).start()
        return
    if data == 'bs_snow_key':
        _set_wait(chat_id, message_id, 'set_snow_key', 'bs_prov:snow', '🔑 Пришлите API-ключ <b>Snow Shop</b>:')
        return
    if data == 'bs_snow_del_ask':
        _tg_edit(chat_id, message_id, 'Удалить API-ключ Snow Shop из плагина?', _make_kb([[('✅ Удалить', 'bs_snow_del_yes'), ('❌ Отмена', 'bs_prov:snow')]]))
        return
    if data == 'bs_snow_del_yes':
        cfg_set('snow_api_key', '')
        _reset_snow_runtime()
        _menu_snow_account(chat_id, message_id)
        return
    if data.startswith('bs_snow_cat:') or data == 'bs_snow_cat_ref':
        _menu_snow_catalog(chat_id, message_id, int(data.split(':')[1]) if ':' in data else 0, refresh=data.endswith('_ref'))
        return
    if data.startswith('bs_snow_pick:') or data.startswith('bs_snow_pick_ref:'):
        parts = data.split(':')
        _menu_snow_catalog(chat_id, message_id, int(parts[2]) if len(parts) > 2 else 0, lot_id=parts[1], refresh=parts[0].endswith('_ref'))
        return
    if data.startswith('bs_snow_bind:'):
        _, lot_id, pid = data.split(':')
        try:
            _configure_lot_snow(lot_id, int(pid))
            _tg_send(chat_id, '✅ Товар Snow Shop привязан к лоту.')
        except Exception as e:
            _tg_send(chat_id, '❌ ' + _esc(str(e)[:220]))
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data == 'bs_prov:utcv':
        _menu_utcv_account(chat_id, message_id, refresh=False)
        return
    if data == 'bs_utcv_refresh':
        _tg_edit(chat_id, message_id, '🩺 Проверяю utcv shop API…', _make_kb([[('🔙 Назад', 'bs_prov:utcv')]]))
        def _bg_utcv_ref():
            _provider_clear_cooldown('utcv')
            _menu_utcv_account(chat_id, message_id, refresh=True)
        threading.Thread(target=_bg_utcv_ref, daemon=True).start()
        return
    if data == 'bs_utcv_key':
        _set_wait(chat_id, message_id, 'set_utcv_key', 'bs_prov:utcv', '🔑 Пришлите API-ключ <b>utcv shop</b> (из профиля в разделе API):')
        return
    if data == 'bs_utcv_del_ask':
        _tg_edit(chat_id, message_id, 'Удалить API-ключ utcv shop из плагина?', _make_kb([[('✅ Удалить', 'bs_utcv_del_yes'), ('❌ Отмена', 'bs_prov:utcv')]]))
        return
    if data == 'bs_utcv_del_yes':
        cfg_set('utcv_api_key', '')
        _reset_utcv_runtime()
        _menu_utcv_account(chat_id, message_id)
        return
    if data.startswith('bs_utcv_cat:') or data == 'bs_utcv_cat_ref':
        _menu_utcv_catalog(chat_id, message_id, int(data.split(':')[1]) if ':' in data else 0, refresh=data.endswith('_ref'))
        return
    if data.startswith('bs_utcv_pick:') or data.startswith('bs_utcv_pick_ref:'):
        parts = data.split(':')
        _menu_utcv_catalog(chat_id, message_id, int(parts[2]) if len(parts) > 2 else 0, lot_id=parts[1], refresh=parts[0].endswith('_ref'))
        return
    if data.startswith('bs_utcv_bind:'):
        _, lot_id, vid = data.split(':', 2)
        try:
            _configure_lot_utcv(lot_id, vid)
            _tg_send(chat_id, '✅ Товар utcv shop привязан к лоту.')
        except Exception as e:
            _tg_send(chat_id, '❌ ' + _esc(str(e)[:220]))
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data.startswith('bs_proxy:'):
        prov = _provider_code(data.split(':', 1)[1])
        cur = str(cfg_get(f'{prov}_proxy') or '').strip()
        _set_wait(
            chat_id, message_id, 'set_proxy', f'bs_prov:{prov}',
            f'🌐 <b>Прокси для {_esc(_provider_label(prov))}</b>\n\n'
            f'Текущий: <code>{_esc(_mask_proxy_url(cur))}</code>\n\n'
            'Пришлите прокси в формате:\n'
            '<code>http://user:pass@host:port</code>\n'
            '<code>socks5h://user:pass@host:port</code>\n'
            '<code>host:port:user:pass</code>\n\n'
            'Чтобы удалить прокси, отправьте <code>-</code>.',
            provider=prov,
        )
        return
    if data == 'bs_prov:r1x':
        _menu_r1x_account(chat_id, message_id, refresh=False)
        return
    if data == 'bs_r1x_refresh':
        _tg_edit(chat_id, message_id, '🩺 Проверяю R1X3ZYY API…', _make_kb([[('🔙 Назад', 'bs_prov:r1x')]]))
        def _bg_r1x_ref():
            _provider_clear_cooldown('r1x')
            _menu_r1x_account(chat_id, message_id, refresh=True)
        threading.Thread(target=_bg_r1x_ref, daemon=True).start()
        return
    if data == 'bs_r1x_set_keys':
        _set_wait(
            chat_id, message_id, 'set_r1x_keys', 'bs_prov:r1x',
            '⚡ <b>Настройка ключей R1X3ZYY Partner API</b>\n\n'
            'У R1X3ZYY два ключа (создаются командой <code>/api_create</code> в боте):\n'
            '• <b>X-Api-Key</b> (<code>r1x_pk_...</code>) — ваш идентификатор\n'
            '• <b>Secret</b> (<code>r1x_ps_...</code>) — секрет для HMAC-SHA256 подписи\n\n'
            'Пришлите <b>оба ключа сразу</b> (в одном сообщении с новой строки или через пробел), '
            'либо сначала только <code>r1x_pk_...</code>:',
        )
        return
    if data == 'bs_r1x_del_ask':
        _menu_r1x_delete_confirm(chat_id, message_id)
        return
    if data == 'bs_r1x_del_yes':
        _clear_r1x_keys()
        _menu_r1x_account(chat_id, message_id)
        return
    if data == 'bs_r1x_health':
        _menu_r1x_health(chat_id, message_id)
        return
    if data == 'bs_set_key':
        _set_wait(
            chat_id, message_id, 'set_key', 'bs_prov:blum',
            f'🔑 <b>Настройка API-ключа BLUM Store</b>\n\n'
            f'Получите ключ в <a href="{BLUM_BOT_URL}">@BlumStoreBot</a> → Профиль → 🔑 API → «Создать ключ».\n'
            f'Отправьте ключ (начинается с <code>blum_</code>) следующим сообщением:',
        )
        return
    if data == 'bs_key_delete_ask':
        _menu_api_delete_confirm(chat_id, message_id)
        return
    if data == 'bs_key_delete_yes':
        _clear_api_key()
        _menu_blum_account(chat_id, message_id)
        return
    if data == 'bs_deposit_menu':
        _menu_deposit(chat_id, message_id)
        return
    if data.startswith('bs_dep_m:'):
        method = data.split(':', 1)[1].strip().lower()
        if method not in ('cryptobot', 'xrocket', 'bep20'):
            return
        _set_wait(
            chat_id, message_id, 'deposit_amount', 'bs_deposit_menu',
            f'💳 <b>Пополнение через {method.upper()}</b>\n\n'
            'Введите сумму пополнения в рублях (от <code>50</code> до <code>1000000</code>):',
            method=method,
        )
        return
    if data.startswith('bs_dep_chk:'):
        dep_id = data.split(':', 1)[1].strip()
        client = _get_client()
        if not client:
            _tg_send(chat_id, '❌ API-ключ не задан.')
            return
        try:
            resp = client.get_deposit(dep_id)
            merged = dict(_active_deposits.get(dep_id) or {})
            merged.update(resp)
            merged['deposit_id'] = dep_id
            _active_deposits[dep_id] = merged
            if str(merged.get('deposit_status') or '').lower() == 'paid':
                try:
                    _refresh_balance()
                except Exception:
                    pass
            _menu_deposit_detail(chat_id, message_id, merged)
        except Exception as e:
            _tg_send(chat_id, f'❌ Не удалось проверить пополнение: {_esc(e)}')
        return
    if data.startswith('bs_dep_tx:'):
        dep_id = data.split(':', 1)[1].strip()
        _set_wait(
            chat_id, message_id, 'deposit_txid', 'bs_account',
            f'🧾 <b>Подтверждение BEP20 перевода</b>\n\n'
            f'Депозит: <code>{_esc(dep_id)}</code>\n'
            'Пришлите хеш транзакции (TXID, начинается с <code>0x</code>):',
            deposit_id=dep_id,
        )
        return
    if data == 'bs_api_history':
        _menu_api_history(chat_id, message_id)
        return
    if data == 'bs_api_orders':
        _menu_api_orders(chat_id, message_id)
        return
    if data == 'bs_webhook_menu':
        _menu_webhook(chat_id, message_id)
        return
    if data == 'bs_webhook_set':
        _set_wait(
            chat_id, message_id, 'set_webhook', 'bs_webhook_menu',
            '🌐 <b>Установка вебхука BLUM Store</b>\n\n'
            'Пришлите публичный HTTPS URL (порт 443), например:\n<code>https://your-site.com/blum-webhook</code>',
        )
        return
    if data == 'bs_webhook_clear':
        client = _get_client()
        if client:
            try:
                client.set_webhook('')
                cfg_set('webhook_url', '')
                _tg_send(chat_id, '✅ Вебхук отключён.')
            except Exception as e:
                _tg_send(chat_id, f'❌ Ошибка отключения вебхука: {_esc(e)}')
        _menu_webhook(chat_id, message_id)
        return
    if data == 'bs_health':
        _menu_health(chat_id, message_id)
        return

    if data == 'bs_plugin_set':
        _menu_plugin_settings(chat_id, message_id)
        return
    if data == 'bs_plugin_state':
        _menu_plugin_state(chat_id, message_id)
        return
    if data.startswith('bs_ptgl:'):
        key = data.split(':', 1)[1]
        if key in ('plugin_enabled',):
            cfg_set(key, not bool(cfg_get(key)))
        _menu_plugin_settings(chat_id, message_id)
        return
    if data == 'bs_order_set':
        _menu_order_settings(chat_id, message_id)
        return
    if data.startswith('bs_otgl:'):
        key = data.split(':', 1)[1]
        if key in ('auto_refund_enabled', 'auto_lots_by_stock', 'auto_lots_by_balance',
                   'auto_reenable_api_lots', 'send_api_instruction', 'buyer_stock_command_enabled'):
            cfg_set(key, not bool(cfg_get(key)))
            if key in ('auto_lots_by_stock', 'auto_lots_by_balance', 'auto_reenable_api_lots'):
                _request_stock_check()
        _menu_order_settings(chat_id, message_id)
        return
    if data == 'bs_set_unlim':
        _set_wait(
            chat_id, message_id, 'set_unlim', 'bs_order_set',
            f'♾ <b>Количество на FunPay для безлимитных товаров</b>\n\n'
            f'Сейчас: <code>{_unlimited_stock_amount()}</code> шт.\n'
            'Введите число от 1 до 9999 (будет выставляться на FunPay, когда в BLUM <code>stock: null</code> и <code>in_stock: true</code>):',
        )
        return
    if data == 'bs_set_maxqty':
        _set_wait(
            chat_id, message_id, 'set_maxqty', 'bs_order_set',
            f'🔢 <b>Максимум единиц в одном заказе</b>\n\n'
            f'Сейчас: <code>{int(cfg_get("max_order_qty") or 50)}</code> шт.\nВведите число от 1 до 1000:',
        )
        return
    if data == 'bs_messages':
        _menu_buyer_messages(chat_id, message_id)
        return
    if data.startswith('bs_msg_edit:'):
        key = data.split(':', 1)[1]
        if key not in DEFAULT_BUYER_MESSAGES:
            return
        cur = _buyer_messages().get(key, '')
        _set_wait(
            chat_id, message_id, 'edit_buyer_message', 'bs_messages',
            f'✏️ <b>Редактирование: {_esc(BUYER_MESSAGE_LABELS.get(key, key))}</b>\n\n'
            f'Текущий текст:\n<code>{_esc(cur)}</code>\n\n'
            'Отправьте новый текст сообщения:',
            msg_key=key,
        )
        return
    if data == 'bs_messages_reset':
        cfg_set('buyer_messages', dict(DEFAULT_BUYER_MESSAGES))
        _menu_buyer_messages(chat_id, message_id)
        return

    if data == 'bs_notifications':
        _menu_notifications(chat_id, message_id)
        return
    if data.startswith('bs_ntgl:'):
        key = data.split(':', 1)[1]
        if key in ('notifications_enabled',) or key in NOTIFY_KEYS.values():
            cfg_set(key, not bool(cfg_get(key)))
        _menu_notifications(chat_id, message_id)
        return
    if data == 'bs_set_lowbal':
        _set_wait(
            chat_id, message_id, 'set_lowbal', 'bs_notifications',
            f'💰 <b>Порог низкого баланса BLUM Store</b>\n\n'
            f'Сейчас: <code>{_fmt_rub(cfg_get("low_balance_threshold_rub"))}</code>\n'
            'Введите сумму в рублях (0 — отключить оповещение):',
        )
        return
    if data == 'bs_set_balint':
        _set_wait(
            chat_id, message_id, 'set_balint', 'bs_notifications',
            f'⏱ <b>Интервал проверки баланса</b>\n\n'
            f'Сейчас: <code>{int(cfg_get("balance_check_interval_min") or 10)}</code> мин.\n'
            'Введите интервал в минутах (от 1 до 1440):',
        )
        return

    if data == 'bs_safety':
        _menu_safety(chat_id, message_id)
        return
    if data.startswith('bs_stgl:'):
        key = data.split(':', 1)[1]
        if key in ('loss_protection', 'match_by_title'):
            cfg_set(key, not bool(cfg_get(key)))
        _menu_safety(chat_id, message_id)
        return
    if data == 'bs_set_margin':
        _set_wait(
            chat_id, message_id, 'set_margin', 'bs_safety',
            f'📉 <b>Минимальная маржа защиты от убытка</b>\n\n'
            f'Сейчас: <code>{float(cfg_get("loss_min_margin_percent") or 0):.0f}%</code>\n'
            'Введите минимальный процент наценки (например, <code>10</code> или <code>0</code>):',
        )
        return

    if data == 'bs_maintenance':
        _menu_maintenance(chat_id, message_id)
        return
    if data == 'bs_logs':
        _menu_logs(chat_id, message_id)
        return
    if data == 'bs_logs_download':
        if Path(LOG_FILE).exists():
            _send_document(chat_id, LOG_FILE, '📄 Лог плагина BLUM Store')
        else:
            _tg_send(chat_id, 'Лог пока пуст.')
        return
    if data == 'bs_logs_clear_ask':
        _tg_edit(
            chat_id, message_id,
            '⚠️ <b>Очистить лог плагина?</b>\n\nНастройки, привязки и базы не затрагиваются.',
            _make_kb([[('✅ Очистить', 'bs_logs_clear_yes'), ('❌ Отмена', 'bs_logs')]]),
        )
        return
    if data == 'bs_logs_clear_yes':
        try:
            _close_file_logging()
            Path(LOG_FILE).write_text('', encoding='utf-8')
            _configure_file_logging()
        except Exception as e:
            _tg_send(chat_id, f'❌ Не удалось очистить лог: {_esc(e)}')
        _menu_logs(chat_id, message_id)
        return
    if data == 'bs_config':
        _menu_config(chat_id, message_id)
        return
    if data == 'bs_backup_create':
        try:
            path = _create_config_backup()
            _tg_send(chat_id, f'✅ Резервная копия создана: <code>{_esc(path.name)}</code>')
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка бэкапа: {_esc(e)}')
        _menu_config(chat_id, message_id)
        return
    if data == 'bs_backup_export':
        try:
            path = _create_config_backup('export')
            _send_document(chat_id, str(path), '📤 Экспорт конфигурации BLUM Store')
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка экспорта: {_esc(e)}')
        return
    if data == 'bs_backup_import':
        _set_wait(
            chat_id, message_id, 'config_import', 'bs_config',
            '📥 <b>Импорт конфигурации</b>\n\nПришлите <code>.zip</code> архив, созданный этим плагином.',
        )
        return
    if data == 'bs_storage_check':
        rep = _check_restore_storage()
        _tg_send(chat_id, '🩺 <b>Проверка хранилища</b>\n\n' + '\n'.join(rep))
        _menu_config(chat_id, message_id)
        return

    if data == 'bs_databases':
        _menu_databases(chat_id, message_id)
        return
    if data in ('bs_db_create', 'bs_db_create_free'):
        _set_wait(
            chat_id, message_id, 'db_create_name', 'bs_databases',
            '🗃 <b>Создание локальной базы</b>\n\nВведите название новой базы (2–80 символов):',
        )
        return
    if data.startswith('bs_db:'):
        _menu_database_detail(chat_id, message_id, data.split(':', 1)[1])
        return
    if data.startswith('bs_db_view:'):
        _, db_id, sec = data.split(':', 2)
        _menu_database_items(chat_id, message_id, db_id, sec)
        return
    if data.startswith('bs_db_export:'):
        db_id = data.split(':', 1)[1]
        db = _database_by_id(db_id)
        if db:
            vals = _load_database_inventory(db_id).get('available', [])
            if vals:
                Path(BACKUPS_DIR).mkdir(parents=True, exist_ok=True)
                p = Path(BACKUPS_DIR) / f'db-{db_id}-{int(time.time())}.txt'
                try:
                    p.write_text('\n'.join(_clean_goods_value(v) for v in vals) + '\n', encoding='utf-8')
                    _send_document(chat_id, str(p), f"🗃 {_esc(db['name'])} · {len(vals)} шт.")
                finally:
                    p.unlink(missing_ok=True)
            else:
                _tg_send(chat_id, 'База пуста.')
        return
    if data.startswith('bs_db_imp_txt:'):
        db_id = data.split(':', 1)[1]
        _set_wait(
            chat_id, message_id, 'db_import_text', f'bs_db:{db_id}',
            '📝 <b>Добавление позиций текстом</b>\n\nОтправьте список (каждая позиция с новой строки):',
            database_id=db_id,
        )
        return
    if data.startswith('bs_db_imp_file:'):
        db_id = data.split(':', 1)[1]
        _set_wait(
            chat_id, message_id, 'db_import_file', f'bs_db:{db_id}',
            '📎 <b>Загрузка файла .txt</b>\n\nПришлите текстовый файл UTF-8 (по одной позиции на строку):',
            database_id=db_id,
        )
        return
    if data.startswith('bs_db_rename:'):
        db_id = data.split(':', 1)[1]
        _set_wait(
            chat_id, message_id, 'db_rename', f'bs_db:{db_id}',
            '✏️ <b>Переименование базы</b>\n\nВведите новое название (2–80 символов):',
            database_id=db_id,
        )
        return
    if data.startswith('bs_db_clear_ask:'):
        db_id = data.split(':', 1)[1]
        _tg_edit(
            chat_id, message_id,
            '⚠️ <b>Очистить все доступные позиции в базе?</b>\n\nЭто действие необратимо.',
            _make_kb([[('✅ Очистить', f'bs_db_clear_yes:{db_id}'), ('❌ Отмена', f'bs_db:{db_id}')]]),
        )
        return
    if data.startswith('bs_db_clear_yes:'):
        db_id = data.split(':', 1)[1]
        try:
            _clear_database_data(db_id)
            _tg_send(chat_id, '✅ База очищена.')
        except Exception as e:
            _tg_send(chat_id, f'❌ {_esc(e)}')
        _menu_database_detail(chat_id, message_id, db_id)
        return
    if data.startswith('bs_db_del_ask:'):
        db_id = data.split(':', 1)[1]
        db = _database_by_id(db_id)
        if not db:
            _menu_databases(chat_id, message_id)
            return
        refs = _database_references(db_id)
        if refs:
            _tg_edit(
                chat_id, message_id,
                f"❌ Базу <b>{_esc(db['name'])}</b> используют лоты: <code>{', '.join(refs[:10])}</code>.",
                _make_kb([[('🔙 Назад', f'bs_db:{db_id}')]]),
            )
        else:
            _tg_edit(
                chat_id, message_id,
                f"⚠️ <b>Удалить базу «{_esc(db['name'])}»?</b>\n\nБудут удалены все {_database_stock(db_id)} доступных позиций.",
                _make_kb([[('✅ Удалить', f'bs_db_del_yes:{db_id}'), ('❌ Отмена', f'bs_db:{db_id}')]]),
            )
        return
    if data.startswith('bs_db_del_yes:'):
        db_id = data.split(':', 1)[1]
        try:
            _delete_database(db_id)
            _tg_send(chat_id, '✅ База удалена.')
        except Exception as e:
            _tg_send(chat_id, f'❌ {_esc(e)}')
        _menu_databases(chat_id, message_id)
        return
    if data.startswith('bs_db_order_commit:'):
        oid = data.split(':', 1)[1]
        with _orders_lock:
            od = dict(_pending.get(oid) or {})
        if od and od.get('database_id'):
            _commit_database_reservation(str(od['database_id']), oid)
            _finish_order(oid, 'COMPLETED', 0.0)
            _tg_send(chat_id, f'✅ Заказ #{_esc(oid)} помечен выданным, резерв списан.')
        return
    if data.startswith('bs_db_order_release:'):
        oid = data.split(':', 1)[1]
        with _orders_lock:
            od = dict(_pending.get(oid) or {})
        if od and od.get('database_id'):
            cnt = _release_database_reservation(str(od['database_id']), oid)
            _finish_order(oid, 'MANUAL_RELEASED', 0.0)
            _request_stock_check()
            _tg_send(chat_id, f'♻️ Резерв ({cnt} шт.) по заказу #{_esc(oid)} возвращён в базу.')
        return

    if data == 'bs_lot_set':
        _menu_lot_settings(chat_id, message_id, 0, 'all')
        return
    if data.startswith('bs_lot_sec:'):
        _, sec, pg = data.split(':', 2)
        _menu_lot_settings(chat_id, message_id, int(pg), sec)
        return
    if data == 'bs_lot_discover':
        _tg_edit(chat_id, message_id, '⏳ Ищу ваши лоты на FunPay…', None)
        def _disc():
            try:
                rep = _discover_funpay_lots()
                _tg_send(chat_id, f"✅ Найдено лотов FunPay: <b>{rep['found']}</b>" + (f" (ошибок чтения: {rep['errors']})" if rep['errors'] else ''))
            except Exception as e:
                _tg_send(chat_id, f'❌ Ошибка поиска лотов: {_esc(e)}')
            _menu_lot_settings(chat_id, None, 0, 'all')
        threading.Thread(target=_disc, daemon=True).start()
        return
    if data == 'bs_lot_manual':
        _set_wait(
            chat_id, message_id, 'lot_manual_id', 'bs_lot_set',
            '➕ <b>Добавление лота FunPay</b>\n\n'
            'Пришлите <b>LOT ID</b> или ссылку на лот (можно несколько через пробел/запятую):\n'
            '<code>https://funpay.com/lots/offer?id=12345678</code> или <code>12345678</code>',
        )
        return
    if data == 'bs_lot_general':
        _menu_lot_general(chat_id, message_id)
        return
    if data == 'bs_set_sync_sec':
        cur = max(20, int(cfg_get('fp_auto_sync_sec') or 60))
        _set_wait(
            chat_id, message_id, 'set_sync_sec', 'bs_lot_general',
            f'⏱ <b>Интервал проверки кол-ва товара</b>\n\n'
            f'Сейчас: <code>{cur}</code> сек.\n'
            'Введите новый интервал в секундах (от <code>20</code> до <code>3600</code>):',
        )
        return
    if data.startswith('bs_lot_bulk_tgl:'):
        active = data.split(':', 1)[1] == '1'
        _tg_edit(chat_id, message_id, '⏳ Применяю статус ко всем лотам…', None)
        threading.Thread(target=_bulk_toggle_lots_worker, args=(chat_id, None, active), daemon=True).start()
        return
    if data == 'bs_lot_sync_all':
        _request_stock_check()
        _tg_send(chat_id, '🔄 Внеочередная синхронизация остатков запущена.')
        _menu_lot_general(chat_id, message_id)
        return
    if data == 'bs_lot_bulk_del':
        total = len(_bulk_lot_ids())
        _tg_edit(
            chat_id, message_id,
            f'🗑 <b>Удалить все лоты ({total} шт.)?</b>\n\nВыберите вариант:',
            _make_kb([
                [('🧩 Только из плагина', 'bs_lot_bulk_unbind_ask')],
                [('🔥 Из плагина и с FunPay', 'bs_lot_bulk_del_ask')],
                [('❌ Отмена', 'bs_lot_general')],
            ]),
        )
        return
    if data == 'bs_lot_bulk_unbind_ask':
        _tg_edit(
            chat_id, message_id,
            '⚠️ <b>Удалить все лоты только из плагина?</b>\n\nНа FunPay лоты останутся.',
            _make_kb([[('✅ Да, убрать из плагина', 'bs_lot_bulk_unbind_yes'), ('❌ Отмена', 'bs_lot_bulk_del')]]),
        )
        return
    if data == 'bs_lot_bulk_unbind_yes':
        threading.Thread(target=_bulk_delete_lots_worker, args=(chat_id, message_id, False), daemon=True).start()
        return
    if data == 'bs_lot_bulk_del_ask':
        _tg_edit(
            chat_id, message_id,
            '🔥 <b>Удалить все лоты С FUNPAY и из плагина?</b>\n\nЭто действие необратимо!',
            _make_kb([[('🔥 Да, удалить всё', 'bs_lot_bulk_del_yes'), ('❌ Отмена', 'bs_lot_bulk_del')]]),
        )
        return
    if data == 'bs_lot_bulk_del_yes':
        threading.Thread(target=_bulk_delete_lots_worker, args=(chat_id, message_id, True), daemon=True).start()
        return

    if data.startswith('bs_lot_pick:'):
        _menu_lot_detail(chat_id, message_id, data.split(':', 1)[1])
        return
    if data.startswith('bs_lot_toggle:'):
        lot_id = data.split(':', 1)[1]
        lots = _cached_funpay_lots()
        cur = next((bool(x.get('active', True)) for x in lots if str(x.get('lot_id')) == lot_id), True)
        target_active = not cur
        if _set_lot_active(lot_id, target_active):
            for x in lots:
                if str(x.get('lot_id')) == lot_id:
                    x['active'] = target_active
            _save_funpay_lot_cache(lots)
            with _bindings_lock:
                if lot_id in _bindings:
                    _bindings[lot_id]['enabled'] = target_active
                    _save_bindings()
            _auto_disabled.pop(lot_id, None)
            _save_auto_disabled()
        else:
            _tg_send(chat_id, f'⚠️ Не удалось переключить лот {lot_id} на FunPay.')
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data.startswith('bs_lot_mode:'):
        _menu_lot_mode_pick(chat_id, message_id, data.split(':', 1)[1])
        return
    if data.startswith('bs_lot_apicat:'):
        _menu_lot_api_categories(chat_id, message_id, data.split(':', 1)[1])
        return
    if data.startswith('bs_lot_apip:'):
        _, lot_id, ci, pg = data.split(':', 3)
        _menu_lot_api_products(chat_id, message_id, lot_id, int(ci), int(pg))
        return
    if data.startswith('bs_lot_apiset:'):
        _, lot_id, pid = data.split(':', 2)
        try:
            _configure_lot_api(lot_id, int(pid))
            _tg_send(chat_id, f'✅ Лот <code>{lot_id}</code> привязан к товару BLUM id <code>{pid}</code>.')
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка привязки: {_esc(e)}')
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data.startswith('bs_lot_db:'):
        _menu_lot_database_pick(chat_id, message_id, data.split(':', 1)[1])
        return
    if data.startswith('bs_lot_dbset:'):
        _, lot_id, db_id = data.split(':', 2)
        try:
            _configure_lot_database(lot_id, db_id)
            _tg_send(chat_id, f'✅ Лот <code>{lot_id}</code> переключён на локальную базу.')
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка привязки базы: {_esc(e)}')
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data.startswith('bs_lot_qty:'):
        lot_id = data.split(':', 1)[1]
        _set_wait(
            chat_id, message_id, 'lot_set_qty', f'bs_lot_pick:{lot_id}',
            f'🔢 <b>Количество за 1 покупку · лот {lot_id}</b>\n\n'
            'Сколько единиц товара выдавать за 1 единицу заказа FunPay? Введите количество:',
            lot_id=lot_id,
        )
        return
    if data.startswith('bs_lot_cd:'):
        _menu_lot_customer_data(chat_id, message_id, data.split(':', 1)[1])
        return
    if data.startswith('bs_lot_cd_set:'):
        lot_id = data.split(':', 1)[1]
        _set_wait(
            chat_id, message_id, 'lot_set_cd', f'bs_lot_cd:{lot_id}',
            f'📝 <b>Статичное customer_data · лот {lot_id}</b>\n\n'
            'Введите строку, которая всегда будет передаваться в <code>customer_data</code> при покупке этого лота:',
            lot_id=lot_id,
        )
        return
    if data.startswith('bs_lot_cd_auto:'):
        lot_id = data.split(':', 1)[1]
        with _bindings_lock:
            if lot_id in _bindings:
                _bindings[lot_id]['static_customer_data'] = ''
                _save_bindings()
        _menu_lot_customer_data(chat_id, message_id, lot_id)
        return
    if data.startswith('bs_lot_check:'):
        lot_id = data.split(':', 1)[1]
        _tg_edit(chat_id, message_id, f'⏳ Проверяю готовность лота <code>{lot_id}</code>…', None)
        threading.Thread(target=_run_lot_readiness_check, args=(chat_id, message_id, lot_id), daemon=True).start()
        return
    if data.startswith('bs_lot_r1xp:'):
        _, lot_id, pg = data.split(':', 2)
        _menu_lot_r1x_products(chat_id, message_id, lot_id, int(pg))
        return
    if data.startswith('bs_lot_r1xset:'):
        _, lot_id, idx_s = data.split(':', 2)
        idx = int(idx_s)
        if 0 <= idx < len(_r1x_prod_idx):
            code = _r1x_prod_idx[idx]
            try:
                _configure_lot_r1x(lot_id, code)
                _tg_send(chat_id, f'✅ Лот <code>{lot_id}</code> привязан к товару R1X3ZYY <code>{_esc(code)}</code>.')
            except Exception as e:
                _tg_send(chat_id, f'❌ Ошибка привязки R1X3ZYY: {_esc(e)}')
        _menu_lot_detail(chat_id, message_id, lot_id)
        return
    if data.startswith('bs_lot_sync:'):
        lot_id = data.split(':', 1)[1]
        with _bindings_lock:
            b = _normalize_binding(_bindings.get(lot_id) or {})
        _tg_edit(chat_id, message_id, f'⏳ Синхронизирую лот <code>{lot_id}</code> с FunPay…', None)
        def _do_sync():
            ok, eff, info = _sync_binding_stock(lot_id, b, force=True, write_tag=True, manage_active=False)
            _request_stock_check()
            ref = _binding_tag_ref(b)
            lines = [f'🔄 <b>Синхронизация лота {lot_id}</b>']
            if info.get('title'):
                lines.append(f"🏷 Название: «{_esc(info['title'])}»")
            if ref:
                lines.append(f"✍️ Тег: <code>bs:{lot_id}:{ref}</code>" + (' (вписан)' if info.get('tag_written') else ' (в порядке)'))
            if ok:
                if eff > 0:
                    lines.append(f'📦 Сток на FunPay: <b>✅ {eff} шт.</b>')
                else:
                    lines.append('📦 Сток: <b>0</b>' + (' (лот выключен на FunPay)' if info.get('active_changed') is False else ''))
            else:
                lines.append(f"⚠️ Не удалось обновить на FunPay: {_esc(info.get('error') or 'ошибка')}")
            _tg_send(chat_id, '\n'.join(lines))
            _menu_lot_detail(chat_id, message_id, lot_id)
        threading.Thread(target=_do_sync, daemon=True).start()
        return
    if data.startswith('bs_lot_del_menu:'):
        lot_id = data.split(':', 1)[1]
        _tg_edit(
            chat_id, message_id,
            f'🗑 <b>Удаление лота {lot_id}</b>\n\nВыберите действие:',
            _make_kb([
                [('🧩 Только из плагина', f'bs_lot_unbind_ask:{lot_id}')],
                [('🔥 С FunPay и из плагина', f'bs_lot_del_ask:{lot_id}')],
                [('❌ Отмена', f'bs_lot_pick:{lot_id}')],
            ]),
        )
        return
    if data.startswith('bs_lot_unbind_ask:'):
        lot_id = data.split(':', 1)[1]
        _tg_edit(
            chat_id, message_id,
            f'⚠️ <b>Удалить лот {lot_id} только из плагина?</b>\n\nСам лот на FunPay останется.',
            _make_kb([[('✅ Удалить из плагина', f'bs_lot_unbind_yes:{lot_id}'), ('❌ Отмена', f'bs_lot_pick:{lot_id}')]]),
        )
        return
    if data.startswith('bs_lot_unbind_yes:'):
        lot_id = data.split(':', 1)[1]
        _remove_lot_from_plugin(lot_id)
        _menu_lot_settings(chat_id, message_id)
        return
    if data.startswith('bs_lot_del_ask:'):
        lot_id = data.split(':', 1)[1]
        _tg_edit(
            chat_id, message_id,
            f'🔥 <b>Удалить лот {lot_id} С FUNPAY?</b>\n\nЭто действие необратимо!',
            _make_kb([[('🔥 Да, удалить лот', f'bs_lot_del_yes:{lot_id}'), ('❌ Отмена', f'bs_lot_pick:{lot_id}')]]),
        )
        return
    if data.startswith('bs_lot_del_yes:'):
        lot_id = data.split(':', 1)[1]
        if _delete_lot_fp(lot_id):
            _remove_lot_from_plugin(lot_id)
            _tg_send(chat_id, f'✅ Лот {lot_id} удалён с FunPay и из плагина.')
        else:
            _tg_send(chat_id, f'❌ Не удалось удалить лот {lot_id} с FunPay.')
        _menu_lot_settings(chat_id, message_id)
        return

    if data.startswith('bs_cat:'):
        _menu_catalog(chat_id, message_id, int(data.split(':', 1)[1]))
        return
    if data == 'bs_cat_refresh':
        _menu_catalog(chat_id, message_id, 0, force_refresh=True)
        return
    if data.startswith('bs_r1x_cat:'):
        _menu_r1x_catalog(chat_id, message_id, int(data.split(':', 1)[1]))
        return
    if data == 'bs_r1x_cat_ref':
        _menu_r1x_catalog(chat_id, message_id, 0, force_refresh=True)
        return
    if data == 'bs_hidecats':
        _menu_hidecats(chat_id, message_id)
        return
    if data.startswith('bs_cattgl:'):
        ci = int(data.split(':', 1)[1])
        if 0 <= ci < len(_allcat_idx):
            cat = _allcat_idx[ci]
            hidden = _hidden_categories()
            if cat in hidden:
                hidden.discard(cat)
            else:
                hidden.add(cat)
            cfg_set('hidden_categories', sorted(hidden))
        _menu_hidecats(chat_id, message_id)
        return
    if data == 'bs_orders':
        _menu_orders(chat_id, message_id)
        return
    if data == 'bs_stats':
        _menu_stats(chat_id, message_id)
        return

    if data.startswith('bs_retry:'):
        oid = data.split(':', 1)[1]
        with _orders_lock:
            od = _pending.get(oid)
        if not od:
            _tg_send(chat_id, f'ℹ️ Заказ #{_esc(oid)} уже завершён или не найден.')
            return
        if od.get('delivery_uncertain') or od.get('database_uncertain') or oid in _processed:
            _tg_send(chat_id, f'⚠️ Заказ #{_esc(oid)} мог быть уже отправлен в чат FunPay. Автоповтор заблокирован — проверьте чат вручную.')
            return
        if str(od.get('step') or '') == 'awaiting_customer_data' and not od.get('customer_data'):
            _set_wait(
                chat_id, message_id, 'order_manual_cd', 'bs_orders',
                f'📝 <b>Заказ #{_esc(oid)} ждёт customer_data</b>\n\n'
                'Введите данные покупателя вручную, чтобы сразу запустить покупку в BLUM Store:',
                order_id=oid,
            )
            return
        _tg_send(chat_id, f'🔁 Повторяю обработку заказа #{_esc(oid)}…')
        threading.Thread(target=process_order, args=(oid, True), daemon=True).start()
        return

    if data.startswith('bs_refund:'):
        oid = data.split(':', 1)[1]
        with _orders_lock:
            od = dict(_pending.get(oid) or {})
        if not od:
            _tg_send(chat_id, f'ℹ️ Заказ #{_esc(oid)} не найден в активных.')
            return
        if _provider_code(od.get('api_provider')) == 'banca' and (oid in _banca_running or od.get('banca_body') or od.get('step') in ('processing', 'banca_waiting', 'sending')):
            _tg_send(chat_id, '⚠️ BancaStore: закупка начата. Сначала проверьте статус поставщика и чат, затем при необходимости верните деньги вручную на FunPay.')
            return
        if _try_refund(oid):
            if str(od.get('delivery_mode') or '') == 'database' and od.get('database_id') and od.get('database_reserved'):
                _release_database_reservation(str(od['database_id']), oid)
            if not _order_error_hold(od):
                _fp_send(
                    od.get('chat_id'),
                    _buyer_message('refund', order_id=oid, order_url=f'https://funpay.com/orders/{oid}/', product_title=od.get('product_title', ''), qty=od.get('qty', 1)),
                    od.get('buyer'),
                )
            _finish_order(oid, 'MANUAL_REFUNDED', float(od.get('cost_rub') or 0.0))
            _tg_send(chat_id, f'↩️ Деньги по заказу #{_esc(oid)} возвращены покупателю.')
        else:
            _tg_send(chat_id, f'❌ Не удалось выполнить возврат по заказу #{_esc(oid)}. Верните вручную на FunPay.')
        return


def _text_handler(message) -> None:
    chat_id = getattr(getattr(message, 'chat', None), 'id', None)
    if not chat_id or not _is_authorized(getattr(getattr(message, 'from_user', None), 'id', None)):
        return
    st = _waiting.get(chat_id)
    if not st:
        return
    action = str(st.get('action') or '')
    text = str(getattr(message, 'text', '') or '').strip()
    prompt_id = st.get('prompt_id')
    back = str(st.get('back') or 'bs_main')

    if text.lower() in ('/cancel', 'отмена'):
        _waiting.pop(chat_id, None)
        _show_target(chat_id, prompt_id, back)
        return

    if action == 'set_key':
        _delete_user_message(message)
        key = text.strip()
        if len(key) < 10:
            _tg_send(chat_id, '❌ Слишком короткий API-ключ. Попробуйте ещё раз.')
            return
        _waiting.pop(chat_id, None)
        cfg_set('api_key', key)
        _reset_api_runtime()
        try:
            bal = _refresh_balance()
            _get_catalog_cached(max_age=0.0)
            _tg_send(chat_id, f'✅ API-ключ BLUM Store сохранён!\n💰 Баланс: <b>{_fmt_rub(bal)}</b>')
        except Exception as e:
            _tg_send(chat_id, f'⚠️ Ключ сохранён, но проверка API вернула ошибку:\n<code>{_esc(str(e)[:240])}</code>')
        _menu_blum_account(chat_id, None)
        return

    if action == 'set_banca_key':
        _delete_user_message(message)
        key = text.strip()
        if key.lower().startswith('bearer '):
            key = key[7:].strip()
        if len(key) < 10 or any(c.isspace() for c in key):
            _tg_send(chat_id, '❌ Некорректный формат ключа.')
            return
        try:
            account = BancaClient(key).get('/me')
            _banca_rub(account)
            _banca_money(account.get('balance'))
            if not account.get('telegram_id'):
                raise ValueError('Не найден Telegram ID аккаунта')
        except Exception as e:
            _tg_send(chat_id, '❌ Ключ не сохранён: ' + _esc(str(e)[:220]))
            return
        _waiting.pop(chat_id, None)
        cfg_set('banca_api_key', key)
        _reset_banca_runtime()
        _request_stock_check()
        _menu_banca_account(chat_id, None, refresh=True)
        return
    if action == 'set_gord_key':
        _delete_user_message(message)
        key = text.strip()
        if len(key) < 8 or any(c.isspace() for c in key):
            _tg_send(chat_id, '❌ Некорректный формат ключа Gord Store.')
            return
        try:
            bal = _parse_balance_rub(GordClient(key, GORD_BASE_URL, str(cfg_get('gord_proxy') or '')).get('/balance'))
        except Exception as e:
            _tg_send(chat_id, '❌ Ключ Gord Store не сохранён: ' + _esc(str(e)[:220]))
            return
        _waiting.pop(chat_id, None)
        cfg_set('gord_api_key', key)
        _reset_gord_runtime()
        _request_stock_check()
        _tg_send(chat_id, f'✅ Ключ Gord Store сохранён!\n💰 Баланс: <b>{_fmt_rub(bal)}</b>')
        _menu_gord_account(chat_id, None, refresh=True)
        return
    if action == 'set_snow_key':
        _delete_user_message(message)
        key = text.strip()
        if len(key) < 8 or any(c.isspace() for c in key):
            _tg_send(chat_id, '❌ Некорректный формат ключа Snow Shop.')
            return
        try:
            bal = _parse_balance_rub(SnowClient(key, str(cfg_get('snow_base_url') or SNOW_BASE_URL), str(cfg_get('snow_proxy') or '')).get('/me'))
        except Exception as e:
            _tg_send(chat_id, '❌ Ключ Snow Shop не сохранён: ' + _esc(str(e)[:220]))
            return
        _waiting.pop(chat_id, None)
        cfg_set('snow_api_key', key)
        _reset_snow_runtime()
        _request_stock_check()
        _tg_send(chat_id, f'✅ Ключ Snow Shop сохранён!\n💰 Баланс: <b>{_fmt_rub(bal)}</b>')
        _menu_snow_account(chat_id, None, refresh=True)
        return
    if action == 'set_utcv_key':
        _delete_user_message(message)
        key = text.strip()
        if len(key) < 8 or any(c.isspace() for c in key):
            _tg_send(chat_id, '❌ Некорректный формат ключа utcv shop.')
            return
        try:
            bal = _parse_utcv_balance_rub(UtcvClient(key, str(cfg_get('utcv_base_url') or UTCV_BASE_URL), str(cfg_get('utcv_proxy') or '')).get('/balance'))
        except Exception as e:
            _tg_send(chat_id, '❌ Ключ utcv shop не сохранён: ' + _esc(str(e)[:220]))
            return
        _waiting.pop(chat_id, None)
        cfg_set('utcv_api_key', key)
        _reset_utcv_runtime()
        _request_stock_check()
        _tg_send(chat_id, f'✅ Ключ utcv shop сохранён!\n💰 Баланс: <b>{_fmt_rub(bal)}</b>')
        _menu_utcv_account(chat_id, None, refresh=True)
        return
    if action == 'set_proxy':
        _delete_user_message(message)
        prov = _provider_code(st.get('provider'))
        raw = text.strip()
        if raw.lower() in ('-', 'удалить', 'del', 'delete', 'off', 'нет', 'clear'):
            proxy_val = ''
        else:
            try:
                proxy_val = _normalize_proxy_url(raw)
            except Exception as e:
                _tg_send(chat_id, '❌ ' + _esc(str(e)[:220]))
                return
        _waiting.pop(chat_id, None)
        cfg_set(f'{prov}_proxy', proxy_val)
        if prov == 'blum':
            _reset_api_runtime()
        elif prov == 'r1x':
            _reset_r1x_runtime()
        elif prov == 'banca':
            _reset_banca_runtime()
        elif prov == 'gord':
            _reset_gord_runtime()
        elif prov == 'snow':
            _reset_snow_runtime()
        elif prov == 'utcv':
            _reset_utcv_runtime()
        _tg_send(chat_id, f'✅ Прокси для {_esc(_provider_label(prov))}: <code>{_esc(_mask_proxy_url(proxy_val))}</code>')
        _show_target(chat_id, None, f'bs_prov:{prov}')
        return
    if action == 'set_r1x_keys':
        _delete_user_message(message)
        pk_m = re.search(r'r1x_pk_[A-Za-z0-9_-]+', text)
        ps_m = re.search(r'r1x_ps_[A-Za-z0-9_-]+', text)
        if pk_m and ps_m:
            _waiting.pop(chat_id, None)
            cfg_set('r1x_api_key', pk_m.group(0))
            cfg_set('r1x_api_secret', ps_m.group(0))
            _reset_r1x_runtime()
            try:
                bal = _refresh_r1x_balance()
                prods = _get_r1x_catalog_cached(max_age=0.0)
                usd_s = f' (${_r1x_last_balance_usd:.2f})' if _r1x_last_balance_usd is not None else ''
                _tg_send(chat_id, f'✅ Ключи R1X3ZYY сохранены!\n💰 Баланс: <b>{_fmt_rub(bal)}</b>{usd_s}\n📦 Товаров в каталоге: <b>{len(prods)}</b>')
            except Exception as e:
                _tg_send(chat_id, f'⚠️ Ключи сохранены, но проверка R1X3ZYY API вернула ошибку:\n<code>{_esc(str(e)[:240])}</code>')
            _menu_r1x_account(chat_id, None)
            return
        tokens = [t.strip() for t in re.split(r'[\s]+', text) if len(t.strip()) >= 10]
        if pk_m or len(tokens) == 1:
            pk = pk_m.group(0) if pk_m else tokens[0]
            _set_wait(
                chat_id, None, 'set_r1x_secret', 'bs_prov:r1x',
                f'✅ X-Api-Key принят (<code>{_mask_key(pk)}</code>).\n\nТеперь отправьте <b>Secret</b> (начинается с <code>r1x_ps_</code>):',
                r1x_pk=pk,
            )
            return
        _tg_send(chat_id, '❌ Не удалось распознать ключи. Пришлите <code>r1x_pk_...</code> и <code>r1x_ps_...</code>.')
        return

    if action == 'set_r1x_secret':
        _delete_user_message(message)
        pk = str(st.get('r1x_pk') or '').strip()
        ps_m = re.search(r'r1x_ps_[A-Za-z0-9_-]+', text)
        ps = ps_m.group(0) if ps_m else text.strip()
        if len(ps) < 10:
            _tg_send(chat_id, '❌ Слишком короткий Secret. Попробуйте ещё раз.')
            return
        _waiting.pop(chat_id, None)
        cfg_set('r1x_api_key', pk)
        cfg_set('r1x_api_secret', ps)
        _reset_r1x_runtime()
        try:
            bal = _refresh_r1x_balance()
            prods = _get_r1x_catalog_cached(max_age=0.0)
            usd_s = f' (${_r1x_last_balance_usd:.2f})' if _r1x_last_balance_usd is not None else ''
            _tg_send(chat_id, f'✅ Ключи R1X3ZYY сохранены!\n💰 Баланс: <b>{_fmt_rub(bal)}</b>{usd_s}\n📦 Товаров в каталоге: <b>{len(prods)}</b>')
        except Exception as e:
            _tg_send(chat_id, f'⚠️ Ключи сохранены, но проверка R1X3ZYY API вернула ошибку:\n<code>{_esc(str(e)[:240])}</code>')
        _menu_r1x_account(chat_id, None)
        return

    if action == 'deposit_amount':
        try:
            amt = float(text.replace(',', '.'))
            if amt < 50 or amt > 1000000:
                raise ValueError('range')
        except Exception:
            _tg_send(chat_id, '❌ Введите число от 50 до 1 000 000 ₽.')
            return
        method = str(st.get('method') or 'cryptobot')
        _waiting.pop(chat_id, None)
        client = _get_client()
        if not client:
            _tg_send(chat_id, '❌ API-ключ не задан.')
            return
        try:
            resp = client.create_deposit(amt, method)
            dep_id = str(resp.get('deposit_id') or '')
            resp['deposit_status'] = resp.get('deposit_status') or 'pending'
            if dep_id:
                _active_deposits[dep_id] = resp
            _menu_deposit_detail(chat_id, None, resp)
        except Exception as e:
            _tg_send(chat_id, f'❌ Не удалось создать пополнение: {_esc(e)}')
            _menu_deposit(chat_id, None)
        return

    if action == 'deposit_txid':
        dep_id = str(st.get('deposit_id') or '')
        if len(text) < 10:
            _tg_send(chat_id, '❌ Введите корректный хеш транзакции (TXID).')
            return
        _waiting.pop(chat_id, None)
        client = _get_client()
        if not client:
            return
        try:
            resp = client.submit_deposit_txid(dep_id, text)
            _tg_send(chat_id, f'✅ TXID отправлен на проверку!\nОтвет API: <code>{_esc(json.dumps(resp, ensure_ascii=False)[:400])}</code>')
            try:
                _refresh_balance()
            except Exception:
                pass
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка отправки TXID: {_esc(e)}')
        _menu_account(chat_id, None)
        return

    if action == 'set_webhook':
        if not text.lower().startswith('https://'):
            _tg_send(chat_id, '❌ URL вебхука должен начинаться с <code>https://</code>.')
            return
        _waiting.pop(chat_id, None)
        client = _get_client()
        if not client:
            return
        try:
            resp = client.set_webhook(text)
            cfg_set('webhook_url', text)
            secret = str(resp.get('webhook_secret') or '')
            secret_line = f'\n🔐 <b>webhook_secret</b> (показывается один раз!):\n<code>{_esc(secret)}</code>' if secret else ''
            _tg_send(chat_id, f'✅ Вебхук установлен: <code>{_esc(text)}</code>{secret_line}')
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка установки вебхука: {_esc(e)}')
        _menu_webhook(chat_id, None)
        return

    if action == 'set_sync_sec':
        try:
            val = int(text.strip())
            if not (20 <= val <= 3600):
                raise ValueError
        except ValueError:
            _tg_send(chat_id, '❌ Введите целое число от 20 до 3600 (секунд).')
            return
        _waiting.pop(chat_id, None)
        cfg_set('fp_auto_sync_sec', val)
        _request_stock_check()
        _tg_send(chat_id, f'✅ Интервал проверки кол-ва товара: <b>{val} сек.</b>')
        _menu_lot_general(chat_id, None)
        return
    if action == 'set_unlim':
        try:
            val = int(text)
            if not 1 <= val <= 9999:
                raise ValueError()
        except Exception:
            _tg_send(chat_id, '❌ Введите целое число от 1 до 9999.')
            return
        _waiting.pop(chat_id, None)
        cfg_set('unlimited_stock_amount', val)
        _request_stock_check()
        _menu_order_settings(chat_id, None)
        return

    if action == 'set_maxqty':
        try:
            val = int(text)
            if not 1 <= val <= 1000:
                raise ValueError()
        except Exception:
            _tg_send(chat_id, '❌ Введите целое число от 1 до 1000.')
            return
        _waiting.pop(chat_id, None)
        cfg_set('max_order_qty', val)
        _menu_order_settings(chat_id, None)
        return

    if action == 'edit_buyer_message':
        key = str(st.get('msg_key') or '')
        if key in DEFAULT_BUYER_MESSAGES and text:
            msgs = _buyer_messages()
            msgs[key] = text
            cfg_set('buyer_messages', msgs)
            _tg_send(chat_id, f'✅ Шаблон «{_esc(BUYER_MESSAGE_LABELS.get(key, key))}» обновлён.')
        _waiting.pop(chat_id, None)
        _menu_buyer_messages(chat_id, None)
        return

    if action == 'set_lowbal':
        try:
            val = max(0.0, float(text.replace(',', '.')))
        except Exception:
            _tg_send(chat_id, '❌ Введите число в рублях (например, 200).')
            return
        _waiting.pop(chat_id, None)
        cfg_set('low_balance_threshold_rub', round(val, 2))
        _menu_notifications(chat_id, None)
        return

    if action == 'set_balint':
        try:
            val = int(text)
            if not 1 <= val <= 1440:
                raise ValueError()
        except Exception:
            _tg_send(chat_id, '❌ Введите целое число от 1 до 1440 минут.')
            return
        _waiting.pop(chat_id, None)
        cfg_set('balance_check_interval_min', val)
        _menu_notifications(chat_id, None)
        return

    if action == 'set_margin':
        try:
            val = float(text.replace(',', '.').replace('%', ''))
            if not 0 <= val <= 500:
                raise ValueError()
        except Exception:
            _tg_send(chat_id, '❌ Введите число от 0 до 500.')
            return
        _waiting.pop(chat_id, None)
        cfg_set('loss_min_margin_percent', round(val, 2))
        _menu_safety(chat_id, None)
        return

    if action == 'lot_manual_id':
        ids = _parse_lot_ids(text)
        if not ids:
            _tg_send(chat_id, '❌ Не удалось распознать LOT ID. Пришлите число или ссылку на лот FunPay.')
            return
        _waiting.pop(chat_id, None)
        ok_ids, err_lines = [], []
        for lid in ids:
            _set_lot_ignored(lid, False)
            try:
                _validate_funpay_lot(lid)
                ok_ids.append(lid)
            except Exception as e:
                err_lines.append(f'{lid}: {e}')
        if len(ok_ids) == 1 and not err_lines:
            _menu_lot_detail(chat_id, None, ok_ids[0])
            return
        msg_txt = f'✅ Добавлено лотов: <b>{len(ok_ids)}</b>'
        if err_lines:
            msg_txt += '\n⚠️ Ошибки:\n' + '\n'.join(_esc(x) for x in err_lines[:10])
        _tg_send(chat_id, msg_txt)
        _menu_lot_settings(chat_id, None)
        return

    if action == 'lot_set_qty':
        lot_id = str(st.get('lot_id') or '')
        lo, hi = 1, 100
        binding = _bindings.get(lot_id) or {}
        if _provider_code(binding.get('api_provider')) == 'banca' and binding.get('delivery_mode') == 'api':
            try:
                product = _banca_product_by_id(int(binding.get('product_id') or 0))
                if not product:
                    raise ValueError('Товар не найден')
                lo, hi = product['min_quantity'], min(product['max_quantity'], int(cfg_get('max_order_qty') or 50))
            except Exception as e:
                _tg_send(chat_id, '❌ BancaStore: ' + _esc(str(e)[:180]))
                return
        try:
            val = int(text)
            if not lo <= val <= hi:
                raise ValueError()
        except Exception:
            _tg_send(chat_id, f'❌ Введите целое число от {lo} до {hi}.')
            return
        _waiting.pop(chat_id, None)
        with _bindings_lock:
            if lot_id in _bindings:
                _bindings[lot_id]['qty_per_unit'] = val
                _bindings[lot_id]['qty'] = val
                _save_bindings()
        _request_stock_check()
        _menu_lot_detail(chat_id, None, lot_id)
        return

    if action == 'lot_set_cd':
        lot_id = str(st.get('lot_id') or '')
        _waiting.pop(chat_id, None)
        with _bindings_lock:
            if lot_id in _bindings:
                _bindings[lot_id]['static_customer_data'] = text[:500]
                _save_bindings()
        _tg_send(chat_id, '✅ Статичное customer_data сохранено.')
        _menu_lot_customer_data(chat_id, None, lot_id)
        return

    if action == 'order_manual_cd':
        oid = str(st.get('order_id') or '')
        _waiting.pop(chat_id, None)
        with _orders_lock:
            od = _pending.get(oid)
            if od:
                od['customer_data'] = text[:500]
                od['step'] = 'processing'
                _save_orders_state()
        if od:
            _tg_send(chat_id, f'✅ customer_data для #{_esc(oid)} задано. Запускаю покупку в BLUM Store…')
            threading.Thread(target=process_order, args=(oid, True), daemon=True).start()
        return

    if action == 'db_create_name':
        try:
            db = _create_database(text)
            _waiting.pop(chat_id, None)
            _tg_send(chat_id, f"✅ База «{_esc(db['name'])}» создана.")
            _menu_database_detail(chat_id, None, db['id'])
        except Exception as e:
            _tg_send(chat_id, f'❌ {_esc(e)}')
        return

    if action == 'db_rename':
        db_id = str(st.get('database_id') or '')
        try:
            db = _rename_database(db_id, text)
            _waiting.pop(chat_id, None)
            _tg_send(chat_id, f"✅ База переименована в «{_esc(db['name'])}».")
            _menu_database_detail(chat_id, None, db_id)
        except Exception as e:
            _tg_send(chat_id, f'❌ {_esc(e)}')
        return

    if action == 'db_import_text':
        db_id = str(st.get('database_id') or '')
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        _waiting.pop(chat_id, None)
        try:
            res = _import_database_items(db_id, lines, source='manual_text')
            _request_stock_check()
            _tg_send(chat_id, f"✅ Импорт завершён: добавлено <b>{res['added']}</b>, пропущено дублей: <b>{res['skipped']}</b>. Всего в базе: <b>{res['available']}</b>.")
        except Exception as e:
            _tg_send(chat_id, f'❌ {_esc(e)}')
        _menu_database_detail(chat_id, None, db_id)
        return



def _document_handler(message) -> None:
    chat_id = getattr(getattr(message, 'chat', None), 'id', None)
    if not chat_id or not _is_authorized(getattr(getattr(message, 'from_user', None), 'id', None)):
        return
    st = _waiting.get(chat_id)
    if not st:
        return
    action = str(st.get('action') or '')
    doc = getattr(message, 'document', None)
    if doc is None:
        return
    filename = str(getattr(doc, 'file_name', '') or '')

    if action == 'plugin_local_update':
        if not filename.lower().endswith('.py'):
            _tg_send(chat_id, '❌ Нужен файл с расширением <code>.py</code>.')
            return
        try:
            fi = bot.get_file(doc.file_id)
            payload = bytes(bot.download_file(fi.file_path))
        except Exception as e:
            _tg_send(chat_id, f'❌ Не удалось скачать файл: {_esc(e)}')
            return
        res = _install_local_update(payload)
        _waiting.pop(chat_id, None)
        if res.get('ok'):
            _tg_send(chat_id, f"✅ <b>Плагин обновлён до v{res['version']}.</b>\nБэкап: <code>{_esc(res['backup'])}</code>\nВыполните <code>/restart</code>.")
        else:
            _tg_send(chat_id, f"❌ Обновление не установлено: {_esc(res.get('error'))}")
        _plugin_update_menu(chat_id, None)
        return

    if action == 'config_import':
        if not filename.lower().endswith('.zip'):
            _tg_send(chat_id, '❌ Нужен архив <code>.zip</code>.')
            return
        Path(BACKUPS_DIR).mkdir(parents=True, exist_ok=True)
        temp = Path(BACKUPS_DIR) / f'import-{int(time.time())}.zip'
        try:
            fi = bot.get_file(doc.file_id)
            temp.write_bytes(bytes(bot.download_file(fi.file_path)))
            res = _restore_backup_archive(temp)
            _waiting.pop(chat_id, None)
            _tg_send(chat_id, f"✅ Импорт завершён (файлов: {res['restored']}).\nРезервная копия до импорта: <code>{_esc(res['pre_backup'])}</code>")
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка импорта: {_esc(e)}')
        finally:
            temp.unlink(missing_ok=True)
        _menu_config(chat_id, None)
        return

    if action == 'db_import_file':
        db_id = str(st.get('database_id') or '')
        try:
            fi = bot.get_file(doc.file_id)
            raw = bytes(bot.download_file(fi.file_path)).decode('utf-8-sig', errors='replace')
            lines = [line.strip() for line in raw.splitlines() if line.strip()]
            res = _import_database_items(db_id, lines, source='file')
            _waiting.pop(chat_id, None)
            _request_stock_check()
            _tg_send(chat_id, f"✅ Загружено из файла: добавлено <b>{res['added']}</b>, пропущено: <b>{res['skipped']}</b>. Всего: <b>{res['available']}</b>.")
        except Exception as e:
            _tg_send(chat_id, f'❌ Ошибка импорта файла: {_esc(e)}')
        _menu_database_detail(chat_id, None, db_id)
        return


def _waiting_message_handler(message) -> None:
    if getattr(message, 'document', None) is not None:
        _document_handler(message)
        return
    _text_handler(message)


def _register_telegram_handlers(c) -> None:
    global admin_chat_id, _telegram_handlers_target
    target = (id(bot), id(getattr(c, 'telegram', None)))
    if _telegram_handlers_target == target:
        return

    predicate = lambda m: getattr(getattr(m, 'chat', None), 'id', None) in _waiting
    try:
        tg_register = getattr(getattr(c, 'telegram', None), 'msg_handler', None)
        if callable(tg_register):
            tg_register(_waiting_message_handler, func=predicate, content_types=['text', 'document'])
        else:
            bot.register_message_handler(_waiting_message_handler, func=predicate, content_types=['text', 'document'])
    except Exception as e:
        logger.warning(f'{LP} cannot register waiting handler: {e}')

    def _cmd_handler(message):
        global admin_chat_id
        chat_id = getattr(getattr(message, 'chat', None), 'id', None)
        if not chat_id or not _is_authorized(getattr(getattr(message, 'from_user', None), 'id', None)):
            return
        if admin_chat_id is None:
            admin_chat_id = chat_id
        _plugin_home(chat_id)

    try:
        bot.register_message_handler(_cmd_handler, commands=['auto_ai_seller'])
    except Exception as e:
        logger.warning(f'{LP} cannot register /auto_ai_seller: {e}')

    def _cb_safe(call):
        data = str(getattr(call, 'data', None) or '')
        chat_id = getattr(getattr(getattr(call, 'message', None), 'chat', None), 'id', None)
        try:
            _cb_router(call)
        except Exception as e:
            logger.exception(f'{LP} callback error ({data}): {e}')
            if chat_id:
                _tg_send(chat_id, f'❌ Ошибка: {_esc(str(e)[:160])}')

    try:
        bot.register_callback_query_handler(_cb_safe, func=lambda call: isinstance(getattr(call, 'data', None), str) and call.data.startswith('bs_'))
    except Exception as e:
        logger.warning(f'{LP} cannot register callbacks: {e}')

    if _CBT:
        def _open_plugin_home(call):
            try:
                bot.answer_callback_query(call.id)
            except Exception:
                pass
            chat_id = getattr(getattr(getattr(call, 'message', None), 'chat', None), 'id', None)
            message_id = getattr(getattr(call, 'message', None), 'message_id', None)
            if chat_id:
                global admin_chat_id
                if admin_chat_id is None:
                    admin_chat_id = chat_id
                _plugin_home(chat_id, message_id)

        def _plugin_entry(data):
            data = str(data or '')
            if data in (CBT_SETTINGS, f'{UUID}:0'):
                return True
            edit = getattr(_CBT, 'EDIT_PLUGIN', None)
            settings = getattr(_CBT, 'PLUGIN_SETTINGS', None)
            return bool(
                (edit is not None and data.startswith(f'{edit}:{UUID}'))
                or (settings is not None and data.startswith(f'{settings}:{UUID}'))
            )

        try:
            c.telegram.cbq_handler(_open_plugin_home, func=lambda call: _plugin_entry(getattr(call, 'data', None)))
        except Exception as e:
            logger.warning(f'{LP} cannot register plugin menu button: {e}')

    _telegram_handlers_target = target
    logger.info(f'{LP} Telegram handlers registered')



def _event_worker(kind: str, work_queue: queue.Queue, stop: threading.Event, generation: int) -> None:
    while not stop.is_set() and generation == _runtime_generation:
        try:
            key, obj, event, args = work_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        try:
            if kind == 'order':
                _handle_new_order_work(obj, event, *args)
            else:
                _handle_new_message_work(obj, event, *args)
        except Exception:
            logger.exception('%s Ошибка фоновой обработки %s', LP, kind)
        finally:
            with _event_lock:
                _event_keys.discard(key)
            work_queue.task_done()


def _start_event_workers(stop: threading.Event, generation: int) -> None:
    with _event_lock:
        _event_keys.clear()
        for kind in ('order', 'message'):
            wq: queue.Queue = queue.Queue()
            _event_queues[kind] = wq
            threading.Thread(target=_event_worker, args=(kind, wq, stop, generation), daemon=True, name=f'blum-{kind}-{generation}').start()


def _enqueue_event(kind: str, obj, event, args) -> None:
    if _stop_event.is_set() or not cfg_get('plugin_enabled'):
        return
    item = getattr(event, 'order' if kind == 'order' else 'message', None) or event
    if kind == 'message':
        text = _clean_text(str(getattr(item, 'content', None) or getattr(item, 'text', None) or ''))
        chat_id = _message_chat_id(event, item)
        clean_t = text.strip()
        is_stock_cmd = bool(STOCK_COMMAND_RE.fullmatch(clean_t) or STOCK_COMMAND_HELP_RE.fullmatch(clean_t))
        if not is_stock_cmd and not ORDER_PAID_RE.search(text) and not _pending_awaiting_data_for_chat(chat_id):
            return
    key = (kind, str(getattr(item, 'id', None) or id(item)), str(getattr(item, 'chat_id', '')))
    with _event_lock:
        if key in _event_keys or kind not in _event_queues:
            return
        _event_keys.add(key)
        _event_queues[kind].put_nowait((key, obj, event, args))


def handle_new_order(cardinal_obj, event, *args) -> None:
    _enqueue_event('order', cardinal_obj, event, args)


def handle_new_message(cardinal_obj, event, *args) -> None:
    _enqueue_event('message', cardinal_obj, event, args)


def blum_pre_init(c, *args) -> None:
    global cardinal, bot, admin_chat_id, _config, _bindings, _pending, _processed, _stop_event, _runtime_generation
    _ensure_storage_layout()
    _configure_file_logging()

    with _runtime_lock:
        try:
            _stop_event.set()
        except Exception:
            pass
        _runtime_generation += 1
        generation = _runtime_generation
        _stop_event = threading.Event()
        runtime_stop = _stop_event

    cardinal = c
    logger.info(f'{LP} initializing v{VERSION}...')
    try:
        bot_obj = getattr(c.telegram, 'bot', None)
    except Exception:
        bot_obj = None
    globals()['bot'] = bot_obj

    with _config_lock:
        cfg = load_json(CONFIG_FILE, {})
        _config = dict(DEFAULT_CONFIG)
        _config['buyer_messages'] = dict(DEFAULT_BUYER_MESSAGES)
        if isinstance(cfg, dict):
            _config.update({k: v for k, v in cfg.items() if k in DEFAULT_CONFIG})
            msgs = dict(DEFAULT_BUYER_MESSAGES)
            if isinstance(cfg.get('buyer_messages'), dict):
                msgs.update({str(k): str(v) for k, v in cfg['buyer_messages'].items() if k in msgs})
            _config['buyer_messages'] = msgs
        if not isinstance(_config.get('lot_cache'), list):
            _config['lot_cache'] = []
        save_json(CONFIG_FILE, _config)

    with _bindings_lock:
        _bindings = _normalize_bindings(load_json(BINDINGS_FILE, {}))
        save_json(BINDINGS_FILE, _bindings)

    with _orders_lock:
        p = load_json(PENDING_FILE, {})
        _pending = p if isinstance(p, dict) else {}
        pr = load_json(PROCESSED_FILE, {})
        _processed = pr if isinstance(pr, dict) else {}
        _prune_processed_locked()
        _save_orders_state()

    ad = load_json(AUTO_DISABLED_FILE, {})
    _auto_disabled.clear()
    if isinstance(ad, dict):
        _auto_disabled.update(ad)
    save_json(AUTO_DISABLED_FILE, _auto_disabled)

    if not Path(ORDER_LOG_FILE).exists() or _raw_json(Path(ORDER_LOG_FILE), list) is None:
        save_json(ORDER_LOG_FILE, [])
    if not Path(STATS_FILE).exists() or _raw_json(Path(STATS_FILE), dict) is None:
        save_json(STATS_FILE, dict(DEFAULT_STATS))
    _load_databases_meta()

    try:
        auth = getattr(getattr(c, 'telegram', None), 'authorized_users', None)
        if isinstance(auth, dict) and auth:
            admin_chat_id = int(list(auth.keys())[0])
    except Exception:
        admin_chat_id = None

    try:
        c.add_telegram_commands(UUID, [('auto_ai_seller', 'Auto AI Seller: меню плагина', True)])
    except Exception as e:
        logger.warning(f'{LP} add_telegram_commands: {e}')

    if bot:
        _register_telegram_handlers(c)

    _reset_banca_runtime()
    _load_lot_cooldown()
    threading.Thread(target=_recover_pending_orders_after_restart, daemon=True, name='blum-recovery').start()
    _start_event_workers(runtime_stop, generation)
    start_background_loops(runtime_stop, generation)
    logger.info(f'{LP} initialized generation={generation} bindings={len(_bindings)} pending={len(_pending)}')


def on_delete(*args) -> None:
    _stop_event.set()
    try:
        _save_orders_state()
        _save_bindings()
        _save_auto_disabled()
    except Exception:
        pass
    logger.info(f'{LP} plugin delete: state saved')
    _close_file_logging()


BIND_TO_PRE_INIT = [blum_pre_init]
BIND_TO_NEW_ORDER = [handle_new_order]
BIND_TO_NEW_MESSAGE = [handle_new_message]
BIND_TO_LAST_CHAT_MESSAGE_CHANGED = [handle_new_message]
BIND_TO_INIT_MESSAGE = [handle_new_message]
BIND_TO_DELETE = [on_delete]
