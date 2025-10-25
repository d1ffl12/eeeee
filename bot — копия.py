import os
import json
import time
import random
import asyncio
import psutil
import platform
import datetime
from datetime import timedelta
from collections import defaultdict
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, ContextTypes, ChatMemberHandler
)
from telegram.constants import ChatMemberStatus
import nest_asyncio
from telegram.ext import MessageHandler, filters
from telegram.ext import ApplicationHandlerStop, AIORateLimiter
from telegram.ext import CallbackContext
from telegram.ext import Application
from random import random
from typing import Optional
import datetime as dt
import time
from html import escape as h

# === Настройки ===
OWNER_ID = 8150614219  # ← замени на свой id
TOKEN = "7968613646:AAEGPFQXoinSbe3VcANGecvrxoi0mHBHJ3Y"
COOLDOWN = 3*60*60
FLOOD_DELAY = 5
USER_DATA_FILE = "users.json"
CLAN_FILE = "clans.json"
PROMO_FILE = "promos.json"
STATS_FILE = "casino_stats.json"
flood = {}
BASE_WIN_EXP = 5
BASE_LOSS_EXP = -3
RANK_SCALING_FACTOR = 0.5
BOSS_DATA_FILE = "boss.json"
BOSS_HP = 5500000
BOSS_ATTACK_COOLDOWN = 3*60*60  # 3 часа в секундах
BOSS_RESPAWN_TIME = 24 * 60 * 60  # 2 дня
BOSS_ALIVE_TIME = 1 * 24 * 60 * 60  # 1 день в секундах
BOSS_SLEEP_TIME = 24*60*60 # 2 дня в секундах
BOSS_CHATS_FILE = "boss_chats.json"  # файл для хранения чатов, где будет рассылка
BATTLEPASS_FILE = "battlepass.json"
AUCTION_FILE = "auction.json"
AUCTION_CHATS_FILE = "auction_chats.json"
AUCTION_DURATION = 1200 # 10 минут
AUCTION_INTERVAL = 12*60*60
MARKET_PRICE_MIN = 10
MARKET_PRICE_MAX = 10000000
# === Duel cooldown ===
DUEL_COOLDOWN = 90 * 30  # 1 час 30 минут

def format_hms(seconds: int) -> str:
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"
# ID чатов, куда бот может дублировать посты


BROADCAST_CHATS = [-1001234567890]  # Замените на реальные chat_id


RANDOM_EVENTS = [
    {"type": "bonus_points", "chance": 5},
    {"type": "lose_points", "chance": 4},
    {"type": "mystery_box", "chance": 2},
    {"type": "nothing", "chance": 4}
]


RANKS = [
    {"name": "Бронза 4", "max_exp": 10},
    {"name": "Бронза 3", "max_exp": 12},
    {"name": "Бронза 2", "max_exp": 14},
    {"name": "Бронза 1", "max_exp": 16},
    {"name": "Серебро 4", "max_exp": 18},
    {"name": "Серебро 3", "max_exp": 20},
    {"name": "Серебро 2", "max_exp": 24},
    {"name": "Серебро 1", "max_exp": 28},
    {"name": "Золото", "max_exp": 32},
    {"name": "Платина", "max_exp": 36},
    {"name": "Мифическая лига", "max_exp": 0},  # Последняя лига
]

# === Редкость ===
RARITY_EMOJIS = {
    "common": "⚪ Обычный",
    "rare": "🟢 Редкий",
    "super_rare": "🔵 Суперредкий",
    "epic": "🟣 Эпический",
    "mythical": "🟠 Мифический",
    "legendary": "🟡 Легендарный",
    "Super_Legendary": "🔴 Супер Легендарный",
    "forgotten":"🟤 Забытые",
    "halloween":"🎃 Хеллоуин"
}

# Новая редкость: Забытые (между Super_Legendary и exclusive)          # не выпадает в /tank (как exclusive)

RARITY_POINTS = {
    "common": 100,
    "rare": 200,
    "super_rare": 300,
    "epic": 400,
    "mythical": 600,
    "legendary": 800,
    "Super_Legendary":1000,
    "forgotten":1100,
    "halloween":2000
}
RARITY_WEIGHTS = {
    "common": 50,
    "rare": 25,
    "super_rare": 15,
    "epic": 8,
    "mythical": 3,
    "legendary": 2,
    "Super_Legendary":1,
    "forgotten":1,
    "halloween":0.1
}

RARITY_ORDER = {
    "common": 1,
    "rare": 2,
    "super_rare": 3,
    "epic": 4,
    "mythical": 5,
    "legendary": 6,
    "super_legendary": 7,
    "forgotten":8,
    "halloween":9
}

PREFIX_WEIGHTS = {
    "common": 50,
    "rare": 25,
    "epic": 15,
    "legendary": 8,
    "mythical": 2
}



# === Танки ===
tanks = [
    {"name": "Т-34", "description": "Массовый советский танк Второй мировой войны.", "rarity": "common","image":  "AgACAgIAAyEFAASjOpqfAAMHaG0dkZkgdx7OKEp-6znIDc_pDY0AAqvyMRvi8mhL-oVd0h-xlZgBAAMCAAN4AAM2BA"},
    {"name": "ИС-2", "description": "Советский тяжёлый танк с 122мм пушкой.", "rarity": "rare","image":  "AgACAgIAAyEFAASjOpqfAAMJaG0eHx6AxjoyNeY7o0EeyXlcDgQAAvz2MRvdVMlLwTPQraIa7lIBAAMCAAN3AAM2BA"},
    {"name": "КВ-1", "description": "Советский тяжёлый танк, с толстой броней.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAAMLaG0gTN-cQA3C84OOf32ZEIDJy7YAAq64MRvbqqxSpTp7MTQTcWUBAAMCAAN5AAM2BA"},
    {"name": "КВ-2", "description": "Советский танк с огромной гаубицей.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAMNaG0gZ6riK0uDlSYKVm6uXVy3HCYAAjW5MRtC7qxStBNbOg1a9MABAAMCAAN5AAM2BA"},
    {"name": "ИС-3", "description": "Первый танк с обтекаемой лобовой частью.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAMPaG0geH7Rb6H6_3gx4g7qjWsV4L8AAsG4MRtEPK1SniLRTzpyR04BAAMCAAN5AAM2BA"},
    {"name": "ИС-7", "description": "Сверхтяжелый танк с непробиваемым лбом.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAAMRaG0gjQQdW5zWhhrBTvGSxGs8UN4AAoy4MRsNHaxShgHpLCAYZ_8BAAMCAAN5AAM2BA"},
    {"name": "Т-62", "description": "Советский ОБТ с гладкоствольной пушкой.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAMTaG0gn_PEGGE8gGIkuad8d2Jo4AMAAt24MRti5qVSUXzzmK6CsKQBAAMCAAN5AAM2BA"},
    {"name": "Объект 279", "description": "Четырёхгусеничный сверхтяжёлый танк.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAAMVaG0gt_DeMehDmZ880-Y6uwn_tnMAAtq4MRu-aq1SHKnKMbjMiooBAAMCAAN5AAM2BA"},
    {"name": "Т-55", "description": "Массовый ОБТ второй половины 20 века.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAAMXaG0hC5lqnSSToClvzOrJPj2c8ToAAii5MRtMua1SfKzmbAETdfIBAAMCAAN5AAM2BA"},
    {"name": "Т-72Б3", "description": "Модернизированный российский ОБТ.", "rarity": "super_rare","image":  "AgACAgQAAyEFAASjOpqfAAMZaG0hhw2ORUX5n-7BYJZvc7RO_uMAAua4MRvzCqRScBVE2mGoWzMBAAMCAAN5AAM2BA"},
    {"name": "Т-90М", "description": "Современный основной танк армии РФ.", "rarity": "super_rare","image":  "AgACAgQAAyEFAASjOpqfAAMbaG0h_DZrr9b8ATbv8URCMW_ejBQAAsW4MRsuS61S0g6D7s-Hlm4BAAMCAAN5AAM2BA"},
    {"name": "Т-14 Армата", "description": "Российский танк нового поколения.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAAMdaG0iD1ytNoeEj0wBq5eKg5JFoPkAAmK4MRt70bRSeuAe3lx99K4BAAMCAAN5AAM2BA"},
    {"name": "Panzer IV", "description": "Основной танк Третьего рейха.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAAMfaG0iIY9Ji7lHS92J0tmf7f1qGHYAAsW4MRtjOaRSp0O_fFITyCYBAAMCAAN5AAM2BA"},
    {"name": "Tiger I", "description": "Легендарный тяжёлый танк Вермахта.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAMhaG0iMYQ14ChBOGz7v6teDb3jYz0AAvy4MRvtL61SMfalO120Y3YBAAMCAAN5AAM2BA"},
    {"name": "Tiger II", "description": "Королевский тигр — страшная мощь.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAAMjaG0iSi7spR0Yt0M4qwa9eJvzRroAApS4MRsC2a1S0y0Ek2M54HEBAAMCAAN5AAM2BA"},
    {"name": "VK 30.02 (M)", "description": "Средний танк Германии — быстрый и манёвренный.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAAMlaG0iWkqFIKyd_yc0YS9JZmCVU4cAAmy4MRtn8K1SOjkjyWND_GsBAAMCAAN5AAM2BA"},
    {"name": "Panther", "description": "Средний танк Германии — быстрый и манёвренный.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAAMlaG0iWkqFIKyd_yc0YS9JZmCVU4cAAmy4MRtn8K1SOjkjyWND_GsBAAMCAAN5AAM2BA"},
    {"name": "E 100", "description": "Проект сверхтяжёлого танка.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAAMraG0jnypPcAtz7eS64TN-aYAkqagAAly4MRspoqxSLUcP_mTCev0BAAMCAAN5AAM2BA"},
    {"name": "Maus", "description": "Самый тяжёлый танк в истории.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAAMtaG0j2Jpo8ZfJXWMgGN2EMa6TMOAAAhC4MRsnha1S4oVTjnLKreYBAAMCAAN5AAM2BA"},
    {"name": "M4 Sherman", "description": "Массовый американский танк WWII.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAAMvaG0j7-7PVKrRuLGFJ5mWUsJeX_sAAkW5MRuh9q1SeOwCbT7N3RoBAAMCAAN5AAM2BA"},
    {"name": "M26 Pershing", "description": "Переходный тяжёлый танк США.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAMxaG0kHZr0QNQqjGC03n9PIZYwSMcAAoi4MRvwA6xSffMQEcW3Tg8BAAMCAAN5AAM2BA"},
    {"name": "T29", "description": "Опытный тяжёлый танк с огромной башней.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAMzaG0kSv-9DukX-2gtZ7gNx31_pSoAAqa4MRu5ga1SivCpU7FbCrkBAAMCAAN5AAM2BA"},
    {"name": "M60", "description": "ОБТ холодной войны, модернизация Patton.", "rarity": "rare","image":  "AgACAgIAAyEFAASjOpqfAAIBCGhxVbOZeTX-_wJkXMkDMOZW95tuAALf8zEbMO2IS-I6PhjtAAELcAEAAwIAA20AAzYE"},
    {"name": "T110E5", "description": "Современный игровой топ США.", "rarity": "epic","image":  "AgACAgIAAyEFAASjOpqfAAIBGmhxXYA5ipq5eovVNiGzLGmXQPp5AAI14TEbeKcQSsumSjM7VTTXAQADAgADeAADNgQ"},
    {"name": "M1 Abrams", "description": "Мощный американский ОБТ с композитной броней.", "rarity": "epic","image":  "AgACAgIAAyEFAASjOpqfAAIBBGhxU8pEzDDCPWp8RgsRmFjD446CAAJEATIbS7yRS3Ta_ae-ShLiAQADAgADeAADNgQ"},
    {"name": "Matilda II", "description": "Бронированный пехотный танк WWII.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAAM5aG0kpoftms_fWw2ZJAXh-6Q8aFQAAra4MRue-61S7sxAVAABgDY9AQADAgADeQADNgQ"},
    {"name": "Churchill VII", "description": "Тяжёлый британец с выдающейся защитой.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAM7aG0kvk9MqhtEWJydX5jaah4oZoMAAuW4MRsU-61SWlPiRyw9rUQBAAMCAAN5AAM2BA"},
    {"name": "Centurion", "description": "После-военный танк Британии.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAAM9aG0k0dDGtUcJ9pV25vE5oZ6ZSbwAAjO4MRvnra1SscvuflmQtEcBAAMCAAN5AAM2BA"},
    {"name": "Challenger 2", "description": "Современный ОБТ с лучшей бронёй НАТО.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAAM_aG0k6fTiWUab3mcmUcWZCwjNVTQAAkm4MRtG-q1SYWsRaRPeScABAAMCAAN5AAM2BA"},
    {"name": "B1 Bis", "description": "Мощный пехотный танк начала ВМВ.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAANBaG0k_76k2QdErdtXnNWuYrAMIhkAAgK5MRttBKxSxOvDc-eifoMBAAMCAAN5AAM2BA"},
    {"name": "AMX 13 90", "description": "Лёгкий танк с барабаном урона.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAANDaG0lHGHHamir6Xqx7Kfvwk1hY1sAAoq4MRtGfq1SDPQd1W4SJuEBAAMCAAN5AAM2BA"},
    {"name": "AMX 50 100", "description": "Средний француз с барабаном.", "rarity": "epic","image":  "AgACAgIAAyEFAASjOpqfAANFaG0lg78gEo9hJUwM128iv7bpcWEAAvjxMRuIdGlLJQ6T-xxM8qYBAAMCAAN5AAM2BA"},
    {"name": "AMX 50 B", "description": "Тяжёлый танк с отличной манёвренностью.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAANHaG0lnlcAAeOMnMznJPj1wzBesza7AAIGuTEbpQGsUuCfdNkh6qBvAQADAgADeQADNgQ"},
    {"name": "Foch 155", "description": "ПТ с бешеной альфой. Играется на высоких уровнях.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAANJaG0lwdJO52gYFNh663Ir5vGicVkAAty4MRs2HqxSR1VSacYmg_8BAAMCAAN5AAM2BA"},
    {"name": "Type 59", "description": "Премиум клон советского Т-54.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAANLaG0l1v6M28vVuIRvxVODLz7KZVIAAqO4MRtSsKxSiN4ol18wFmoBAAMCAAN5AAM2BA"},
    {"name": "WZ-120", "description": "Средний танк с отличной динамикой.", "rarity": "rare","image":  "AgACAgIAAyEFAASjOpqfAAIBAmhxUHitFaLeNtybV_N4WO-lsmGIAALN6zEbjmNISX_vWi31C5__AQADAgADeAADNgQ"},
    {"name": "WZ-113-2", "description": "Игровой тяж китайской ветки.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAANPaG0mAAFQyiqrRe79wK-4XqN1lmvkAAKIuDEbs7qsUqj04Qs2JT8rAQADAgADeQADNgQ"},
    {"name": "Chi-Ha", "description": "Основной японский лёгкий танк.", "rarity": "common","image":  "AgACAgQAAyEFAASjOpqfAANRaG0mFAh3CJpKDIlDCAWNMgfv1awAAmm4MRuS-q1SH4B9GuVO8UoBAAMCAAN5AAM2BA"},
    {"name": "O-I", "description": "Японский тяжелый гигант.", "rarity": "rare","image":  "AgACAgQAAyEFAASjOpqfAANTaG0mJ7jFe-TQxd5YIw7OBSEcPOIAApa4MRsf36xSesI-xk4tp4kBAAMCAAN5AAM2BA"},
    {"name": "Type 5 Heavy", "description": "Сверхтяжёлый танк с огромной пушкой.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAANVaG0mRb8JZdv38exoFbWh7RxKxMsAAsu4MRuqPrVSBAJ3nJogSqgBAAMCAAN5AAM2BA"},
    {"name": "Strv 103B", "description": "Безбашенный танк с уникальным прицелом.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAANXaG0mXO1Qwf7ZIEW4JCaXqZ3NUIcAAka4MRvl061S4wxFsDzZZkQBAAMCAAN5AAM2BA"},
    {"name": "Kranvagn", "description": "Шведский тяж с барабаном.", "rarity": "epic","image":  "AgACAgIAAyEFAASjOpqfAANZaG0mniyjzFvWlZMD6jj7GxB2jMkAAvzxMRuIdGlL9SPf1SN3TSUBAAMCAAN5AAM2BA"},
    {"name": "K2 Black Panther", "description": "Самый дорогой ОБТ в мире. Использует ИИ и автомат.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAANbaG0mwRCUUIMYFwEUUi50cAvz1y4AAsa4MRvaTqxSq8Fd11JinCIBAAMCAAN5AAM2BA"},
    {"name": "Dracula", "description": "Событийный прем, быстрый и с вампирским дизайном.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAANfaG0nO-SN4pY6SL_l9GlKkgkyW_sAAjG5MRsHMD1T4ImTdnm5qYQBAAMCAAN5AAM2BA"},
    {"name": "Helsing", "description": "ПТ с двойными орудиями. Событие.", "rarity": "legendary","image":  "AgACAgIAAyEFAASjOpqfAANlaG0nlKkAAa0rDu_ZOBtxNJcgCePgAAL-8TEbiHRpS7f6I1o2xldkAQADAgADeQADNgQ"},
    {"name": "Smasher", "description": "Имбовая альфа 640 единиц шокирует врага.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAANnaG0n5pwuJJEL1B2ZcDNKfONPznMAAnK4MRu3eTRTDUr8jQABAT03AQADAgADeQADNgQ"},
    {"name": "Tankenstein", "description": "Фан-сборка Frankenstein из разных частей.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAANpaG0oAVPY13RiVm7LaSJoKhJ12xMAAj64MRtPHa1SmrUpg0gPNXYBAAMCAAN5AAM2BA"},
    {"name": "Annihilator", "description": "Танк 7 уровня с 3 стволами и бронёй.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAANraG0oKebO0pMQde8WDKz0G5WHV_UAAti4MRudjT1TjtTxfRHcApsBAAMCAAN5AAM2BA"},
    {"name": "Gravedigger", "description": "Гибрид среднего и ПТ. Уникальный геймплей.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAANtaG0ovo_Ciex7usJPK0VdWRohW-AAAvO4MRs-RbRShe5o8qHL9gEBAAMCAAN5AAM2BA"},
    {"name": "Titan-150", "description": "Эксклюзив турниров. Почти неуязвим.", "rarity": "legendary","image":  "AgACAgQAAyEFAASjOpqfAANvaG0o0HwK-X5AMUP5eqYfmQ4SjcYAAl-5MRv7vK1S3ui4FrlcjTsBAAMCAAN5AAM2BA"}, 
    {"name": "SU-152", "description": "Советская ПТ-САУ с разрывной пушкой 152мм.", "rarity": "rare","image":  "AgACAgIAAyEFAASjOpqfAAIBHGhxXbPlrXlqyykIKHdCNdDZasmEAALs7TEbG11pSQlSoTVzkRlqAQADAgADeAADNgQ"},
    {"name": "ISU-152", "description": "«БЛ-10» делает тяжёлую броню бумажной.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAANzaG0pgnYJZD9oFNOsmP7N0oNGSjUAAka4MRvmcqxSqAiajXdelQ4BAAMCAAN5AAM2BA"},
    {"name": "Object 268", "description": "Советская топ-ПТ с пронзающей пушкой.", "rarity": "epic","image":  "AgACAgQAAyEFAASjOpqfAAN1aG0pp0X6b7fsbcqybVSDczprs8gAAha4MRvT2axSBorweIJWqWcBAAMCAAN5AAM2BA"},
    {"name": "БАБАХА ЕПТА", "description": "Данила ты крейзи! Ты получил имбу танк с 1 % шанс.", "rarity": "Super_Legendary","image":  "AgACAgIAAyEFAASjOpqfAAPHaHEGGOCBswW1yzpfAZAcp9zHDVYAAnP4MRufT4hLsugMg-NOUYcBAAMCAAN5AAM2BA"},
    {"name": "T-15 Армата","description": "Современный прототип ОБТ с уникальной системой наведения.","rarity": "mythical","image": "AgACAgQAAyEFAASjOpqfAAN9aG0qVDwiUiGoxrHghB9zWhq0AmoAAta4MRvrVzRT1cA_y2zZUeYBAAMCAAN5AAM2BA"},
    {"name": "Leopard 2A7+","description": "Современный немецкий ОБТ с модульной броней и лучшей обзорностью.","rarity": "legendary","image": "AgACAgIAAyEFAASjOpqfAAIBM2iEScsMQdG3m3Ax6B2eXH3DgIcaAAKV9TEbOkspSGJ3J3DXD8ZtAQADAgADeAADNgQ"},
    {"name": "M1A2 Abrams SEPv3", "description": "Топовая модификация Абрамса с цифровой электроникой нового поколения.", "rarity": "super_rare","image": "AgACAgQAAyEFAASjOpqfAAODaG0qd7Taj_13uf6LXpb3rohqDOIAAnW5MRsiqDVTPlfTP4NkzBsBAAMCAAN5AAM2BA"},
    {"name": "Type 10", "description": "Легкий и скоростной японский танк с автоматической трансмиссией.", "rarity": "legendary","image": "AgACAgQAAyEFAASjOpqfAAOFaG0qh7mhPXyrDZ4QkKpmSm5K5M4AAr-5MRt94TVT8WSphTpP2-YBAAMCAAN5AAM2BA"},
    {"name": "Altay", "description": "Турецкий танк — брат Леопарда 2, адаптированный к Ближнему Востоку.", "rarity": "legendary","image": "AgACAgQAAyEFAASjOpqfAAOHaG0qmcAbTeP91ilbIby6ewzkXOcAAki5MRtlyjRTPYmE5u1GurMBAAMCAAN5AAM2BA"},
    {"name": "LEOPARD 2A6", "description": "Новая эпоха британских танков, концепт 2023 года.", "rarity": "mythical", "image": "AgACAgQAAyEFAASjOpqfAAONaG0rPCy1NbWBwIKmVuwjGYpUk4YAAum5MRuV2DxTpQsdDaLVi_oBAAMCAAN5AAM2BA"},
    {"name": "T-90M Proryv", "description": "Модификация Т-90 с повышенной защитой и цифровыми прицелами.", "rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAOLaG0rLe9WzVIs0PBSc4plSWVn-NEAAhfyMRuIdGlL_RVc5dgr9AMBAAMCAAN5AAM2BA"},
    {"name": "AMX-56 Leclerc", "description": "Французский ОБТ с автоматом перезарядки и муфтой сцепления.", "rarity": "epic", "image": "AgACAgQAAyEFAASjOpqfAAOPaG0rU6qjqECdsJvH2mKcDSTl4f8AAm25MRuEZTVThdUBNKl9BxQBAAMCAAN5AAM2BA"},
    {"name": "VT-4", "description": "Китайский экспортный ОБТ с простой модульной броней.", "rarity": "mythical", "image": "AgACAgQAAyEFAASjOpqfAAORaG0raOUaXdn3IVKF5-M5ewicCBIAAl66MRuPgTVTCmZHgqhvpsMBAAMCAAN5AAM2BA"},
    {"name": "Type 99A", "description": "Флагман китайской армии: автозаряжание и композитная броня.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAOTaG0rpNiCSwVLWh-jHKm9WSxhE6IAAhryMRuIdGlL5GfKUalL-pwBAAMCAAN5AAM2BA"},
    {"name": "Ariete C2", "description": "Итальянский ОБТ ориентированный на мобильность.", "rarity": "legendary", "image": "AgACAgQAAyEFAASjOpqfAAOVaG0rwsqpYwKCXKkPVB4cKNHgvOkAAnK5MRu5ETRTmV3wC27waI4BAAMCAAN5AAM2BA"},
    {"name": "ZTZ-96B", "description": "Бюджетный китайский основной боевой танк с хорошими характеристиками.", "rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAOXaG0sJPHCyZaFsleTX96QmOrcTRoAAiHyMRuIdGlLDQZETUF0iI0BAAMCAAN5AAM2BA"},
    {"name": "МС-1","description": "Первый серийный советский легкий танк. Скромный, но легендарный старт.","rarity": "Super_Legendary","image": "AgACAgQAAyEFAASjOpqfAAObaG0sOtEckdzWypNiERUauSJtRAkAAt-5MRuy7jVTwWjmPC4TyEgBAAMCAAN4AAM2BA"},
    {"name": "Dora","description": "Огромное железнодорожное орудие калибра 800 мм. Уничтожает города, а не танки.","rarity": "Super_Legendary","image": "AgACAgQAAyEFAASjOpqfAAIBHmhx5pVXKGs9aVwF7YDKv2EQfyt6AAIdujEbehgcU83a87OG2GunAQADAgADeAADNgQ"},
    {"name": "Ratte","description": "Немецкий гипертанк, проект весом 1000 тонн. Больше некоторых зданий.","rarity": "Super_Legendary","image": "AgACAgQAAyEFAASjOpqfAAOfaG0smRf_Z2BV35Tv3GHYXSdjapQAA7oxG3KdTFNinRNthbtk1AEAAwIAA3gAAzYE"},
    {"name": "Waffentrager auf E 100","description": "Немецкая ПТ-САУ с барабаном на 560 урона. Устрашает противников своим альфой и ДПМ.","rarity": "mythical","image": "AgACAgQAAyEFAASjOpqfAAOjaG0ss1H8BGCAtdre6Vu0OOkLOicAAve4MRu4fj1TzzKLlAABoN4PAQADAgADeAADNgQ"},
    {"name": "КВ-222","description": "Улучшенная версия КВ-1 с дополнительной бронёй, запрещённая в турнирах.","rarity": "legendary","image": "AgACAgIAAyEFAASjOpqfAAOpaG0twErx-LVS-T4PX0Ax6ilCkLUAAqH2MRsos2hLSBxudHkAASmKAQADAgADeQADNgQ"},
    {"name": "Царь-Танк","description": "Русский прототип с гигантскими колёсами. Идея была — эффект поразительный.","rarity": "rare","image": "AgACAgIAAyEFAASjOpqfAAOlaG0s4Ls-_dVTqBhMlAP53JGeqSgAAivyMRuIdGlLAAEpSslzkCvTAQADAgADeQADNgQ"},
    {"name": "Кv-44","description": "Фантастический супертанк с тяжёлой бронёй и безумной пушкой. Выдуманная имба.","rarity": "Super_Legendary","image": "AgACAgQAAyEFAASjOpqfAAOnaG0tf9vt3jboH8wMv0RVeiUYlYUAAlO5MRusE0VTIY2VpaoQ6fwBAAMCAAN4AAM2BA"},
    {"name": "T92 HMC","description": "Лёгкий американец с бешеной скоростью и точностью. Идеален для флангов.","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAOraG0t-mJFhQOgFIULEc3XHeq6RdEAAjPyMRuIdGlLWqfA6fbwTLMBAAMCAAN5AAM2BA"},
    {"name": "Kampfpanzer 70", "description": "Германо-американский проект с автозарядкой. Также присутствует  пневма и ракетное орудие", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAPLaHEPYxC61IpxZlY5JEsCluHUscYAAkzxMRsw7YhLXyEKzqp4yBMBAAMCAANtAAM2BA"},
    {"name": "Object 292", "description": "Экспериментальный советский танк с 152-мм пушкой.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAPNaHEPjj2CIw2TAnHSJCNSmArmD5YAAk3xMRsw7YhL0IRXlOTmFbcBAAMCAANtAAM2BA"},
    {"name": "T-100 LT", "description": "Лёгкий разведтанк нового поколения СССР.", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAPPaHEPrbIvJOKGpu_60Hr8FNU4dDMAAk7xMRsw7YhLTXGpdFVw9ugBAAMCAANtAAM2BA"},
    {"name": "AMX 30 B2", "description": "Французский ОБТ конца 70-х.", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAPRaHEP1oBQl5Xvub-E-K2NazJNdccAAk_xMRsw7YhLdaEX8DkdImkBAAMCAANtAAM2BA"},
    {"name": "STRV K", "description": "Шведская премиум-модернизация Centurion.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIBDGhxVlLQ5v4Iy1zDPw0ViA0i-Zn6AALj8zEbMO2ISxAHU53WC4etAQADAgADeAADNgQ"},
    {"name": "M6A2E1", "description": "Прототип американского штурмового тяжёлого танка.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAPVaHEP_zo_fjOGlPoAAXQV7FOpkq1ZAAJR8TEbMO2ISxYyMrbNjDcLAQADAgADbQADNgQ"},
    {"name": "BT-7A", "description": "Лёгкий советский танк с высокой скоростью.", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAP_aHFOaN8pZ7CfmTkJiGhWVKvuEugAAj7vMRssjrlIKFhuoTG2EbEBAAMCAAN4AAM2BA"},
    {"name": "TOG II*", "description": "Британский мем-танк огромных размеров.", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAPZaHEQcIkbBTVglfpAv060o-BrRgIAAlfxMRsw7YhLomAuxtWX_RQBAAMCAANtAAM2BA"},
    {"name": "Centurion Action X", "description": "Британский средний танк с новой башней.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAPbaHEQjOflHXK1PQHQRZLmUh4wfFQAAljxMRsw7YhLgVHIvNzeyjoBAAMCAAN4AAM2BA"},
    {"name": "T95", "description": "Американская сверхбронированная ПТ.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAPdaHEQrbBSpoUNf8FyiFvH-lb5eO0AAlrxMRsw7YhLGywAAe0J-9AvAQADAgADbQADNgQ"},
    {"name": "E-75 TS", "description": "Немецкий тяжёлый концепт с улучшенной формой брони.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAPfaHEQw6SxKGJju3OkNPt3FiUFYBQAAsH0MRvW3YhL24XzzYPM824BAAMCAANtAAM2BA"},
    {"name": "Obj. 777 II", "description": "Советский тяжёлый прототип с низким силуэтом.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAPhaHEQ3935eep6FlIph7ARKGRkN1sAAlvxMRsw7YhLlIpb7svbDbgBAAMCAANtAAM2BA"},
    {"name": "Object 279 Early", "description": "Четырёхгусеничный танк СССР со сверхзащитой.", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAIBCmhxVjKd11dqiCOnL7IFXY7Gpu6VAAIY6TEbC0zAS0mhgb_h5GAXAQADAgADeAADNgQ"},
    {"name": "T26E4 Super Pershing", "description": "Американская ТТ для прорыва бронетехники противника.", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAPlaHEREJ1lpTFHFYSShbUivfCp77MAAl_xMRsw7YhL2Ghp4XpHrZUBAAMCAANtAAM2BA"},
    {"name": "IS-6", "description": "Тяжёлая премиум-машина СССР с крепкой бронёй.", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBFGhxWN5nP1gMbVt886-H3z3F9712AAIq9DEbMO2ISwvdXQxwLauPAQADAgADbQADNgQ"},
    {"name": "STB-1", "description": "Японский ОБТ с отличным стабилизатором и УВН.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIBGGhxXWndpTzCSinTC7BJJ0weV48qAAJE7jEbdHmxSfhXCg4AARI3-AEAAwIAA3gAAzYE"},
    {"name": "T110E3", "description": "Американская ПТ-САУ с непробиваемым лбом.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAIBFmhxWywCK3PmPFxKe7YU8vOxC1UAAzHhMRt4pxBKkvvEAh0zP5gBAAMCAAN4AAM2BA"},
    {"name": "Type 90", "description": "Современный японский ОБТ с электроникой Rheinmetall.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAPtaHERe196WI-_oA8cJxS6T3u14aMAAmbxMRsw7YhL-ka8v5fHq0YBAAMCAANtAAM2BA"},
    {"name": "T-72AV TURMS-T", "description": "Российский модернизированный Т-72 с импортной системой наведения.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAPvaHERjshZ1p7DVfbx6SMMGIJgk0sAAr3wMRtLvIlLbaTEOpMQ_OUBAAMCAANtAAM2BA"},
    {"name": "TAM 2IP", "description": "Аргентинский лёгкий ОБТ с усиленной бронёй и СУО", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAPxaHERqO-SuSCtnTYNn7IMfz8SoeUAAmvxMRsw7YhLdBS15louxIoBAAMCAANtAAM2BA"},
    {"name": "Black Eagle", "description": "Концептуальный российский ОБТ с динамической защитой и автоматом.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAPzaHERxM_1KoPmOQ11-mtYMZ08CzAAAmzxMRsw7YhL81LCI5iOfRIBAAMCAANtAAM2BA"},
    {"name": "Obj. 430U", "description": "Средний танк СССР с отличной бронёй и уроном.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAP1aHER2wfyQ4bvQerxoZ0YPOT5LoUAAm7xMRsw7YhLhLfypOQ-aCQBAAMCAANtAAM2BA"},
    {"name": "Leopard 1A1A1","description": "Улучшенный немецкий ОБТ с усиленной оптикой и стабилизатором.","rarity": "rare","image": "AgACAgIAAyEFAASjOpqfAAP3aHER4wp3qoS2fAaXNvfKhZgv2nEAAm_xMRsw7YhL6-mPNgnKb9UBAAMCAAN4AAM2BA"},
    {"name": "M4A3E2 Sherman Jumbo","description": "Американский штурмовой вариант Sherman с усиленной лобовой бронёй.","rarity": "common","image": "AgACAgIAAyEFAASjOpqfAAP5aHESCT2frrnRVa70vONXuLp5_H4AAnLxMRsw7YhLaw9qNGO5rzUBAAMCAANtAAM2BA"},
    {"name": "Type 16 MCV","description": "Современная японская колёсная ББМ с пушкой 105 мм.","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAP7aHESH_qtpuBTe-tGVHRrKeuBwIcAAnTxMRsw7YhL0Z6xTCEXt0ABAAMCAANtAAM2BA"},
    {"name": "Object 906","description": "Лёгкий советский плавающий танк с автоматом заряжания.","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAIBEGhxV1lxL_QZiDJ3_aFJm-jRwwWMAAIe9DEbMO2IS2LwDyCLE0GkAQADAgADbQADNgQ"},
    {"name": "ТГ-5","description": "Прототипный cоветский тяжёлый многобашенный танк межвоенного периода.","rarity": "Super_Legendary","image": "AgACAgIAAyEFAASjOpqfAAOvaG0ubntzZJHFwbcxSjl6_N6laagAAjfyMRuIdGlLAzLGrrarmK0BAAMCAAN5AAM2BA"},
    {"name": "Sturmtiger","description": "Немецкая штурмовая САУ с 380-мм ракетомётом. Один из самых необычных танков Второй мировой.","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAIBIGh_PpRNuRaZiYMzodlQx_9OiPFZAAIU-jEbVr74SxnpuiYiMtc7AQADAgADeQADNgQ"},
    {"name": "ИС-4","description": "Советский тяжёлый танк с мощной бронёй и 122-мм пушкой. Разрабатывался как альтернатива ИС-3.","rarity": "legendary","image": "AgACAgIAAyEFAASjOpqfAAIBJGh_PsXzc9fmSWoAAc0qSPjW_tB3jgACF_oxG1a--Es2zuzHDOPIwAEAAwIAA3gAAzYE"},
    {"name": "Белый Тигр","description": "Легендарный немецкий танк из одноимённого фильма. Считается “призраком” на поле боя.","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAIBImh_PrDs_kZpWml7mWl8bapq5-OIAAIV-jEbVr74S8FnFz_wsT84AQADAgADeQADNgQ"},
    {"name": "T1 Heavy","description": "Американский тяжёлый танк с хорошей бронёй и достойной подвижностью. Прототип для будущих тяжёлых танков США.","rarity": "rare","image": "AgACAgIAAyEFAASjOpqfAAIBJ2h_PtqG-N0KHnY6iWylSRiYQI_dAAIY-jEbVr74S1I2sWMLzRDjAQADAgADeAADNgQ"},
    {"name": "AT 2","description": "Британская ПТ-САУ с феноменальной лобовой бронёй. Практически неуязвима спереди.","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAIBKmh_PxSrlLk_IcJh4oPgJHIXQcokAAIZ-jEbVr74S67n0IS6vDdBAQADAgADeQADNgQ"},
    {"name": "AT 7","description": "Британская ПТ-САУ с необычным расположением орудия и отличной защитой.","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAIBK2h_PxSlHtkFgBFXZqL4y6HCYI6yAALp7TEbwm8BSCMCfCILpNgtAQADAgADeQADNgQ"},
    {"name": "AT 8","description": "Британская ПТ-САУ с ещё более мощной бронёй и улучшенным вооружением.","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAIBLGh_PxSTnDXOcwY-2JcXa1MRyksLAAIa-jEbVr74S01Qds_U0Zd8AQADAgADeAADNgQ"},
    {"name": "LT vz.38", "description": "Немецко-Чехословацкий лёгкий танк 1938 года, простой непримечательный танк", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBPGigwKOTS841aoMcEHkwfszcH1LWAAJr-jEb5XQISc-uf-EOK33rAQADAgADbQADNgQ"},
    {"name": "Neubaufahrzeug", "description": "Среднии танк третьего рейха С тримя башнями", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBQWigwUfN8ciKl0bk_amZ3eos8nISAALh9zEb5XQAAUmHaZzD7W8sygEAAwIAA3gAAzYE"},
    {"name": "БМП-23", "description": "Болгарская БМП на базе 2С1", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBSGigweZdM1Qh3xZbNgFpF_aZiUq3AAIM9TEb5XQAAUmw3d5xA_vg8QEAAwIAA3kAAzYE"},
    {"name": "WZ-350", "description": "Китайская копия ЗСУ-57-2", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBXmigwzUc5LoQxpvXxock29IKMuJSAAJAAzIb6o4BSZYEXN99twpaAQADAgADeAADNgQ"},
    {"name": "К-90", "description": "Советский лёгкий танк-амфибия, выпускался в не очень большом тираже", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBYGigw3ucp9Id_rSbgp8gAQoKqRPtAALd_jEb6o4BScZubZu_nxm4AQADAgADbQADNgQ"},
    {"name": "Т-26 двухбашенный", "description": "Первая серийная модификация Т-26", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBYmigw6pf-9UH-hngkXfFNR9Pf0McAAIS_zEb6o75SHos1G1IoFvDAQADAgADeAADNgQ"},
    {"name": "Т-55АМ Мерида", "description": "Польская модификация танка Т-55АМ", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBZGigw963YAqojG7jTUhDmuf0-ICOAAIH_zEb6o75SOUo6_CJ6NwyAQADAgADeAADNgQ"},
    {"name": "M-47G", "description": "Немецкая модификация М-47", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBZmigxBOFw8SJaHd3HxgNWfsL3pBkAAL7_jEb6o75SAPeFhQVSvDSAQADAgADeQADNgQ"},
    {"name": "Мк-4", "description": "Один из британских ромбовидных танков первой мировой войны", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBaGigxS_dINeajNn6s8uxW9R8Bv0gAALT_jEb6o75SEo9d5YCNVLzAQADAgADeAADNgQ"},
    {"name": "Т-28 финский", "description": "Захваченный во время Зимней войны Т-28", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBamigxZsbyFy5coJIZNbU0UcHb5eKAALQ_jEb6o75SIcrCHKJ3PYRAQADAgADeQADNgQ"},
    {"name": "Т-34/85 с М2 Браунинг", "description": "Т-34/85 с установленным пулемëтом М2 Браунинг во время войны в Югославии", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBfWigyH8dwmof2e2dwv9YIh8ymsmsAAKx_jEb6o75SJ2iOUoD8FV4AQADAgADeAADNgQ"},
    {"name": "Verdeja 1", "description": "Прототип испанского легкого танка", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBf2igyLKo4qvIAn_CeReLLyW3QLJsAAKK_jEb6o75SK-eoMjeMWKaAQADAgADeAADNgQ"},
    {"name": "СУ-76", "description": "самая массовая советская самоходка времён Великой Отечественной войны.", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBgWigyOsHeB-IE-djgw9QiBJSjKhFAAKE9TEbGq1gSEXDEJI7GivgAQADAgADeAADNgQ"},
    {"name": "Marder III «Куница III", "description": "лёгкая по массе немецкая противотанковая самоходная артиллерийская установка (ПТ-САУ) времён Второй мировой войны. Выпускалась на шасси лёгкого танка Pz.Kpfw.38(t).", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBg2igySBbRd3OI-XrI_2wIlHKzmZeAAKB9TEbGq1gSDBXC-2DG2-8AQADAgADeAADNgQ"},
    {"name": "StuG III", "description": "немецкая самоходно-артиллерийская установка класса штурмовых орудий времён Второй мировой", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBhWigyU4EXjuLnLSC_nyyXB6IphPiAAJb-zEbLl5RSEJ771C2Ffg_AQADAgADeAADNgQ"},
    {"name": "M22 Locust", "description": "американский лёгкий аэротранспортабельный танк периода Второй мировой войны.", "rarity": "common", "image": "AgACAgIAAyEFAASjOpqfAAIBiWigyYQkJGV-zsZBnvQBXXUxs6q0AAJ1AzIb8NVRSDg-cvMMSKMYAQADAgADeAADNgQ"},
    {"name": "A-25 Harry Hopkins 1", "description": "Британский разведовательный лёгкий танк с пулемётным вооружением, хорошо показывал себя против пехоты", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBi2igyiQF05dnIIHxS-PpK7Nb6YfgAAJS-jEb5XQISWK5Y-oRau0cAQADAgADbQADNgQ"},
    {"name": "Объект 704", "description": "Разработана в 1945 году под руководством Ж. Я. Котина на базе узлов ИС-3 и ИС-2. Отличалась рациональными углами наклона брони. Прошла испытания. На вооружении не состояла.", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBjWigyl4L4SYiYaBtLivb-nXmJIMJAAKY-DEb5XQISYtokJY5bFkcAQADAgADeQADNgQ"},
    {"name": "DN-V Bufalo", "description": "Был создан в 1984 году компаниями SEDENA и DINA S.A. в Мексике. Было выпущено всего несколько таких машин, которые используются в мексиканской армии.", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBj2igypixDQgjzaZPU3sOTHKKZMEFAALg9zEb5XQAAUmlCT6q5tN3dgEAAwIAA3kAAzYE"},
    {"name": "Ахзарит", "description": "Иорданский БТР на базе Т-54/Т-55", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBkWigysOII9f-vaGoFZbBPJRUY8mtAAIY7TEbMp9QSpikRNrJNLCNAQADAgADeAADNgQ"},
    {"name": "Mobarez", "description": "Иранская модификация танка Cheiftan", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBk2igyvZVfFnlIZIbQGQyDKbwIO-yAAI9AzIb6o4BSZZ24sdehEDGAQADAgADeAADNgQ"},
    {"name": "Т-43", "description": "Советский средний танк, модификация легендарного Т-34", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBlWigzLukwn26lIWZ_ChH7VuIcjZDAAK__jEb6o4BSQtqn1NcmHjwAQADAgADbQADNgQ"},
    {"name": "ХТ-26", "description": "Советский огнемëтный танк на шасси Т-26", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBl2igzN9F3GdSlGiLrc6-3IRf_551AAIi_zEb6o75SNO2Q3LUnsp1AQADAgADeQADNgQ"},
    {"name": "ТО-55", "description": "Советский огнемëтный танк на шасси Т-55", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBmWigzRP4-NyG0VB9T1AhbwH29KLcAAL__jEb6o75SCs2AgG8GkDhAQADAgADeAADNgQ"},
    {"name": "Т-34-100", "description": "Реальный советский Т-34-100 с орудием ЛБ-1", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBm2igzUQTtuwRWhc_tg-dccgV5NkTAALe_jEb6o75SAS0xdyhXoNmAQADAgADeAADNgQ"},
    {"name": "ИС-5", "description": "Советский тяжёлый танк, положивший начало последнему серийному тяжёлому танку Союза Т-10", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBnWigzW_ROVTGB4onsOKH7n2sLdymAALf_jEb6o75SPMlEufLen9CAQADAgADeAADNgQ"},
    {"name": "Т-45", "description": "Прототип советского лёгкого танка с новой башней, на шасси Т-60", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBn2igzaSkU8KI6G5JdVyn9tAwqafWAALV_jEb6o75SG5Ny3svRZgUAQADAgADeAADNgQ"},
    {"name": "TTD", "description": "Прототип ОБТ ЮАР на шасси центуриона", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBoWigzdK71mOImSQRU05-tEsuL6rKAAIz-TEbjF3pS_XB3brS5a-iAQADAgADeAADNgQ"},
    {"name": "Т-34/85 Берлинский", "description": "Т-34/85 с установленными перед битвой в Берлине сетками от кумулятивных гранат Панцерфауста", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBo2igzi3JCX7B9gWIDb80d-D7C2mYAAId8DEbPfshSuJzqFPsvlkYAQADAgADbQADNgQ"},
    {"name": "Т-64", "description": "Первый сериный танк с комбинированной бронёй", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBpWigzloJNq3Kk9tr1kK8wpwfUleUAAKdAzIb8NVRSKplVZB8PDqUAQADAgADeAADNgQ"},
    {"name": "Pz.Kpfw.III (FL)", "description": "Первый огнеметный танк германии (flammpanzer II) не зарекомендовал себя хорошим, из-за чего начался новый проект огнеметных танков, одним из них был Pz.Kpfw.III (FL), его дальность огнеметной стрельбы была целых 40 метров !", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBp2igzqs0Ty4FbQ_CtVtMNSPeOh9YAAL--jEbLl5RSFB_hNzS-EriAQADAgADeQADNgQ"},
    {"name": "T-34 747 (r)", "description": "немецкое обозначение трофейного советского среднего танка Т-34, с выделяющиеся ком. башней.", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBqWigzt07KxnBtkeY41pyo-4kUxOvAALl-jEbLl5RSEYxWyxBg-nKAQADAgADeAADNgQ"},
    {"name": "БТ-4", "description": "Двухбашенный танк из семейства БТ", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBq2igz782LIR6yJJHkCJ63Z8OAyMEAAIU9TEb5XQAAUmAbpD6fKXzfwEAAwIAA3gAAzYE"},
    {"name": "М-55S", "description": "Словенская модернизация Т-55", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBrWigz-gxwu_iJb_UQMViyKr3SJeeAAIN9TEb5XQAAUlowvYDotmq0wEAAwIAA3gAAzYE"},
    {"name": "Т-72SIM-1", "description": "Грузинская модификация Т-72Б", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBr2ig0BpSnROswMeW1Fi6ITEu8B8hAAJMAzIb6o4BSTDqS61bCGYDAQADAgADeAADNgQ"},
    {"name": "БТ-2-203", "description": "Прототип САУ на базе БТ-2 с 203-мм орудием Курчевского", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBsWig0EA8fniC6IKVwwAB8ynJnf_z5QACNwMyG-qOAUk10bSFxOifXQEAAwIAA3gAAzYE"},
    {"name": "Jagdtiger", "description": "Мелкосерийная САУ на базе Tiger II с установкой 128 мм пушки.", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBs2ig0Ign-YGzOxb4Aer_ldWNgdS-AAP_MRvqjvlItV6wpR1HscoBAAMCAAN5AAM2BA"},
    {"name": "М56", "description": "Американская лёгкая ПТ-САУ", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBtWig0LXdxMp502eotwWOGgKxIWfNAAL9_jEb6o75SIFf0-5asW56AQADAgADeAADNgQ"},
    {"name": "PZ-35(r)", "description": "Гибрид корпуса R35 и башни Т-26. Создан в одном экземпляре", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBt2ig0OU3Cu6sd0QxA4sjCSPIwpaOAAJT-zEblUjRSParuPxD1IPPAQADAgADeQADNgQ"},
    {"name": "PzH 2000", "description": "немецкая 155-миллиметровая самоходная артиллерийская установка (САУ). Разработчик — компания Krauss-Maffei Wegmann.", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBuWig0UGV2UOoCoJsYpiBpoZ7w2gxAAIm9jEbGq1YSJICfu3xDqISAQADAgADeAADNgQ"},
    {"name": "120S, M60-2000", "description": "объединение башни танка M1A1 Abrams с доработанным корпусом M60A1", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBu2ig0YEvA7a8SYmUNcqr4x8FLuf2AAIb9jEbGq1YSPSGJ-aaRQKiAQADAgADeAADNgQ"},
    {"name": "M4A3 T34 Sherman Calliope", "description": "американский средний танк M4 Sherman, оборудованный реактивной системой залпового огня (РСЗО) Т34 Calliope.", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBvWig0cVWBuwdVcR37ngPKhxf_asuAAIt-zEbLl5RSNzVivQVWKXtAQADAgADeAADNgQ"},
    {"name": "Танк Боба Семпла", "description": "Самый уродливый танк в мире, новозеландский импровизированный средний танк, создан чтобы угрожать ", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBv2ig0fxlijjGN_LqKL3m-tMIBMdDAAIQ-zEbLl5RSJpSVGg8lkGpAQADAgADeQADNgQ"},
    {"name": "2С38 «Деривация-ПВО", "description": "российская плавающая боевая машина (БМ) и самоходный зенитно-артиллерийский комплекс.", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBwWig0jjy7Lm7WNq7l95V9r4Thba3AAIH-zEbLl5RSG3coy9Qj_SUAQADAgADeQADNgQ"},
    {"name": "Leox", "description": "Испанский танк, созданный на базе Leopard 1 (с улучшением корпуса до уровня OF-40) и башней от танка AMX-30", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBw2ig0mTGuf7MAAEuIetudHbyjr0CkwACSvIxG5cr6UrVzbR0hl0N9QEAAwIAA3kAAzYE"},
    {"name": "НИ-1", "description": "Самодельный танк красной армии переделаный с Обычного трактора", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBx2ig1RlovoBjlSyzalm0ZyY6wG7aAAKM9zEb5XQAAUkHHskUhoubSgEAAwIAA3gAAzYE"},
    {"name": "MBT-70", "description": "Оснащен 152мм орудием с ПТУРом. Цель проекта — создание замены танку M60. Американский вариант", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIByWig1UiHhpFFTvvdsFy4Wmzq49FdAALy9TEb5XQAAUmMzjS-5YXPdAEAAwIAA3gAAzYE"},
    {"name": "Т-34-122", "description": "Египетская САУ на шасси Т-34/85, с установленным орудием Д-30 в новой башне", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBy2ig1faSawFtYASBvAEX4Gessc3NAAKZ-DEblUjZSMJ4vYQv_FWyAQADAgADeAADNgQ"},
    {"name": "Т-55 Enigma", "description": "Иракская модификация Т-55 с новой динамической защитой на башне", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIBzWig1h1ElC_qxK10Dtqvaez-5UNoAAKR-zEblUjRSCDoEVoKBRxqAQADAgADeAADNgQ"},
    {"name": "M109", "description": " американская самоходная артиллерийская установка (САУ), созданная в 1953–1960 годах для замены малоудачной модели M44.", "rarity": "rare", "image": "AgACAgIAAyEFAASjOpqfAAIBz2ig1nZ3cwF2Yc_dBQYgqSGCsRWEAAIl9jEbGq1YSAG3VrvHPFCBAQADAgADeQADNgQ"},
    {"name": "М48а2 RAUMPANZER", "description": "ФРГ Паттон с ковшом, использовался в пункте пересечения Берлинской стены между Восточным и Западным Берлином во время холодной войны", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIB0Wig1qxjybe99hk_lP76sljj5431AALG9TEbGq1gSDEGQl5CaBZjAQADAgADeQADNgQ"},
    {"name": "ИС-5", "description": "Прототип будущего последнего серийного тяжёлого танка СССР, в именно Т-10", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIB02ig1tuj-haq_XXgbrQ76LXdL_FtAAKS-zEblUjRSLDVJJzg-d_mAQADAgADeAADNgQ"},
    {"name": "TR-580", "description": "Румынская модификация Т-55 конца 1980, тоже непримечательный танк", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAIB1Wig102zazq_OZvHYieMuvcrSugKAAJx-jEb5XQISeDpZxvuCb7VAQADAgADbQADNgQ"},
    {"name": "Type 61 Kai", "description": "Модернизация танка Type 61 с улучшением огневой мощи и оптики", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB12iiBmv8nM33NY4dJmGoUzOujgOEAAJ99zEbLrwZS5DGXZNR-n-uAQADAgADeAADNgQ"},
    {"name": "М-84", "description": "основной боевой танк Югославии 1980-х годов, разработанный в 80-е годы на основе советского Т-72М", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB2WiiBpdBYHo1MyDmFdMKsfo0FVFHAAJD-TEb5XQISY6JBvYupNX2AQADAgADeQADNgQ"},
    {"name": "XM551 Sheridan", "description": "американский легкий плавающий танк времен холодной войны", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB22iiBswu4gZIBgqDAr3oQ08mUphpAAKw9TEb5XQAAUmgRVpyE9IUFQEAAwIAA3kAAzYE"},
    {"name": "Т-90С", "description": "экспортный вариант танка Т-90 для армии Индии 2000 года. На танке отсутствуют прожекторы ОТШУ", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB3WiiCLCagob6K_Zjx5ZrFYWktNodAAKZAzIb8NVRSKINlTjHh1CgAQADAgADeAADNgQ"},
    {"name": "Т-90К", "description": "командирский вариант Т-90. Оснащён дополнительным оборудованием, в том числе навигационной аппаратурой, КВ-радиостанцией и автономным агрегатом питания", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB32iiCO-iPOxnWxg_OqI4ZkTK4MZ1AAJP-zEbLl5RSM4IZRApE-yQAQADAgADeQADNgQ"},
    {"name": "Fv 101 Scorpion", "description": "Британский лёгкий разведовательный танк с 20-и мм автоматической пушкой и большой манёвренностью", "rarity": "epic", "image": "AgACAgIAAyEFAASn39SQAAKc_Wig5WRN48rdxDAdspJM3EdM3b_GAAJc-jEb5XQISSatQ2Ft9ItAAQADAgADbQADNgQ"},
    {"name": "Type 102-2", "description": "Японский проект ПТ-САУ на базе Британского Центурион. В итоге его признали не перспективным и он так и остался на бумаге.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB5GiiCXPEKO3CJRq7m6SoUXxoNoEsAAKU-DEb5XQISXnvV8-cmhkPAQADAgADeQADNgQ"},
    {"name": "AMX M4 mle. 54", "description": "Большой, толстолобый, универсальный французский тяж. В нем планировалось усилить лобовую броню путём установки 280-мм накладной плиты.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB5miiCbAhkg2P6a0YrAlBOG4pih1fAAIy9zEb5XQAAUksEivRwmDWpQEAAwIAA3kAAzYE"},
    {"name": "МВТ-80", "description": "Прототип танка для замены танка Cheiftan, в серию не пошëл", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB6GiiCft1XlVFYKpKKWmd8fMRVjmCAAJLAzIb6o4BSVN1XO0V8gs0AQADAgADeQADNgQ"},
    {"name": "WZ-111 5A", "description": "Проект по модернизации WZ-111 (Он же китайский Ис-3).", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB6miiCiepTuXP2xim-UKPkZVhpjeVAAJf-jEblUjZSOE70gWs154RAQADAgADeQADNgQ"},
    {"name": "Т-80БВ с катками", "description": "Кустарная модификация Т-80БВ с установкой огромного количества катков и ДЗ ", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB7GiiCltF8_34pZoMXv5_pgW3AhTNAAKF-TEblUjZSEjl0dlqsB43AQADAgADeAADNgQ"},
    {"name": "АМХ-10RC с КОЭП", "description": "Французский колëсный танк с российским КОЭП", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB7miiCoPCw9qNMaboIn7r4HObpo05AAKU-DEblUjZSOOu-7RYTrd1AQADAgADeAADNgQ"},
    {"name": "Olifant MK.2a", "description": "южноафриканский основной боевой танк, модификация британского танка", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB8GiiCrLtZw1G26tFqqWiT4HPdjZ4AAKQ9TEbGq1gSMWDjDuPkRgAAQEAAwIAA3gAAzYE"},
    {"name": "Leopard 2A4PL", "description": "модификация немецкого основного боевого танка Leopard 2A4, предназначенная для поставки в Вооружённые силы Польши.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB8miiCubuj_aRfF4WptYP-QNKtIs0AAJp9TEbGq1gSKqOXZgxjfl1AQADAgADeQADNgQ"},
    {"name": "FV4002", "description": "британский опытный средний танк, разработанный в 1955—1956 годах британской компанией Leyland Motors.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB9GiiDBjRNnrnMWqmF1h2cb_RDiTMAAL28zEb5XQQSZ7GrcG0RuO8AQADAgADbQADNgQ"},
    {"name": "Pz.Kpfw. Vll Löwe", "description": "Проект немецкого сверхтяжёлого танка, разработанный в 1941—1942 году фирмой Krupp.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB9miiDErWBMJ7iDk9e0dAwyfZy5MCAALT_jEb5XQISdWVCjP50t8BAQADAgADbQADNgQ"},
    {"name": "Type-X RCV", "description": "Роботизированная боевая платформа из Сингапура, информации о ней мало", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB-GiiDGugnUnIJO5XDZUpDKiNEJaRAAKr_jEb5XQISdr5Gxl9JviGAQADAgADeAADNgQ"},
    {"name": "Т-80У раннего образца", "description": "Один из первых серийных Т-80У, но без лопухов на башне", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB-miiDJHxvxz5IqwLVulG0zCf5JpKAAJx_jEb5XQISaQK1juQWAcBAQADAgADeQADNgQ"},
    {"name": "Char 2c", "description": "один из первых танков в мире с 2 или более башнями", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAIB_GiiDLQG3iAj0Levt2vs_BFDgdYyAAK08jEb5XQQSQABjo_uyoDOeAEAAwIAA3kAAzYE"},
    {"name": "СУ-152П", "description": "Опытная советская САУ, созданная в 1949-1952 годах", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAIB_miiFXcZE8D2M4Lvp1dYbdPk4ggCAAJ0_DEb5XQISVO4_46zJ_P5AQADAgADbQADNgQ"},
    {"name": "Tatra T-34", "description": "В октябре 1955 года разведка ЦРУ получила информацию о шести прототипах тяжелого танка, разрабатываемые на территориях Восточного блока", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICAAFoohW8AzmaXaFsmbDbncj_Khrf_AAClfwxG-V0CEkPiwrhXdc0twEAAwIAA3kAAzYE"},
    {"name": "PL-01", "description": "Самый скрытный танк в мире. Обладает адаптивным камуфляжем и возможностью смены температуры корпуса для защиты от тепловизора", "rarity": "mythical", "image": "AgACAgIAAyEFAASn39SQAALAF2ih1iI8n0J6uDquRmndDVx_wbrPAAK18jEb5XQQSZMeEtPfjHsuAQADAgADeQADNgQ"},
    {"name": "К1А2", "description": "Северо Корейский ОБТ обладающий глушителями ПТРК оптики, а также встроенным радаром для отслеживания дронов", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICBGiiFiZyhxAJqa8hw7Eh90LBZfURAAKt8jEb5XQQSTORG8JyxviWAQADAgADeQADNgQ"},
    {"name": "Arjun Mk-1A", "description": "Основной боевой танк Индии с самой современной системой поражотушения (0.003с), обладающий комбинированой броней", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICBmiiFlx74POtlP8kfl7zRXr3n9T5AAKH8zEb0UIRSfmNbjVm7cI9AQADAgADeAADNgQ"},
    {"name": "Pz.kpfw. Wanderer", "description": "Несуществующий проект немецкого шагохода второй мировой.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICCGiiFpeqINSQB86C45BqlEqHrkx5AAI09zEbzRzxSD2yho833XrDAQADAgADeQADNgQ"},
    {"name": "Объект 704", "description": "Опытная советская тяжёлая ПТ-САУ периода Великой Отечественной войны.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICCmiiFr2C7JRTH46CQJIvj-577c9PAALY_jEb5XQISY2YRRCSX0mZAQADAgADeQADNgQ"},
    {"name": "Char Futur 4", "description": "инновационный французский проект середины XX века. Он отличался оригинальной компоновкой.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICDGiiF0kzl_lNlS2ibh1GNimkF_SCAAKl_jEb5XQISQ6XC5KWNOBwAQADAgADeQADNgQ"},
    {"name": "Е 77", "description": "Безымянный проект тяжёлого танка, рассматривавшийся в качестве альтернативы серии E. Предполагалась установка компактного газотурбинного двигателя, размещение трансмиссии в комовой части корпуса", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICDmiiF4A0gygw_PfMRSwDDMIAAbIBYwACcP4xG-V0CEnd9KjrjeDKwAEAAwIAA3kAAzYE"},
    {"name": "Т-62 с блоком НАР УБ-32", "description": "Обычная Т-62 с 1 изменением: на башню танка установили 3 блока НАР УБ-32, в которые можно установить С-5", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICEGiiGCD4jnOynZsP1ddpsWW_HojeAAKN-zEblUjRSDRFejqdLwEZAQADAgADbQADNgQ"},
    {"name": "Hyundai ", "description": "В комплекте идёт водородный двигатель, дрон и автопилот. (правда стоит он по цене 7 квартир в центре москвы)", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICEmiiGFvIMoeCLvzuO0wvsfwOzlFjAAKU-jEblUjZSESBqhm0eEc2AQADAgADeQADNgQ"},
    {"name": "Кёльнская Пантера", "description": "немецкий танк, который в одиночку принял бой с наступающей 3-й танковой дивизией США в марте 1945 года. ", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICFGiiGKZJpGwUyyxFkN6u3e_GKPoLAAIo9jEbGq1YSBrirlQRxFVLAQADAgADeQADNgQ"},
    {"name": "Т58", "description": "Тяжёлый танк с АЗ и 155 мм пушкой.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICFmiiGO8Xx_wSMdJvPyqpDJmuFl-IAAJg-zEbLl5RSFklzRBoo7pRAQADAgADeQADNgQ"},
    {"name": "VT 1-2", "description": "немецкий танк, разработанный в начале 70-х годов. Отсутствует башня. Имеет 2 пушки, которые вмонтированы прямо в корпус.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICGGiiGTN1bRNoM_US3O9RgShRTMFIAAJd-jEb5XQISeKXfOD4lzndAQADAgADeQADNgQ"},
    {"name": "2А3 Конденсатор-2П", "description": "Советская атомная пушка калибра 406-мм", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICGmiiGYu2UagIVCO404EkoHir6X9FAAIN9jEb5XQAAUlH6HOr3J3plwEAAwIAA3gAAzYE"},
    {"name": "Об. 156О", "description": "Советская опытная огнемётная машина. Жаркий зверь, который сожжет твой пукан еще сильнее чем союзники в кустах", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICHGiiGdH1XYECeIc6Vr2_kBRP1CoEAAJ2-TEblUjZSLQ6bNoooZixAQADAgADeQADNgQ"},
    {"name": "53TP Monstro", "description": "Жуткий, страшный, убийца кустов, иногда он думает что сам куст", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICHmiiGf9UYpG4WwW_NgHe86BOocP5AAIx-jEblUjZSGGt2TlMgv38AQADAgADeQADNgQ"},
    {"name": "Т-34-85 с башней Гайкой", "description": "Легендарная машина, которая начала линейку Т-34-85", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICIGiiGj-olaYdaxn_5rY2JeupmIYIAAIZ8jEblyvpShKQOHWu-V29AQADAgADeQADNgQ"},
    {"name": "FCM F1", "description": "проект французского двухбашенного сверхтяжёлого танка межвоенного периода", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICImiiG_hcTNOcnrfBMQTiOQ5M9gPBAAKK_jEb5XQIScTZgtZDW58rAQADAgADeAADNgQ"},
    {"name": "Karl", "description": "немецкая тяжёлая самоходная мортира периода Второй мировой войны. Всего было построено семь экземпляров.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICJGiiHCJspFD_lK4uYKRipuI6XGiCAAJ3_jEb5XQISQKfluFQawnzAQADAgADeQADNgQ"},
    {"name": "A7V", "description": " немецкий тяжёлый танк времён Первой мировой войны.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICJmiiHYsQRzECJGG0B45ZI2DsQ2hUAAJ2_jEb5XQISddhz8BHTyfhAQADAgADeAADNgQ"},
    {"name": "AGS", "description": "опытный лёгкий авиадесантный танк США 1980-х годов", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICKGiiHkQ3v0aLIpuw8e1YYRpHmXMLAAJX_zEb6o4BSTrnHXIbyOIPAQADAgADeQADNgQ"},
    {"name": "Blitzträger auf E 110", "description": "Потрясение инженерной мысли! Великий научный прогресс! Телепортация, электромагнитный импульс, электрический щит", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICKmiiHnbLhGSF_5IJxJkr_YmxaxV_AAIb-TEb9MP4SKKCW0bew9qAAQADAgADeQADNgQ"},
    {"name": "Объект 299", "description": "Проект предусматривал создание многоцелевой платформы для различных боевых машин на базе одного шасси, включая ракетный танк, тяжелую БМП, САУ и другие.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICLGiiHqzKuU_CK3GsHuyCTHHJNoz4AALb_TEb6o75SOa1RLJjMkGfAQADAgADeAADNgQ"},
    {"name": "Fv 4005", "description": "Огромный британский сквореч...танк с 190 мм орудием и высотой 3 метра", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICLmiiHwMHBqOZxBvnJK1Sx3NzyKZwAAIa9jEbZyL4SBoocggzgln8AQADAgADbQADNgQ"},
    {"name": "М-2001", "description": "Сербский ОБТ на базе М-84 с КОЭП Штора", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICMGiiHzFL0tyfTyIecMuB5CMTg3D6AAIZ_zEb6o75SHdEsranh04oAQADAgADeQADNgQ"},
    {"name": "Крайслер тв-8", "description": "Первый прототип атомного танка, неудачен настолько же-насколько его внешний вид.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICMmiiH1vJFoZkXPiRvwABZwQAAUDuy1gAAlX6MRuVSNlIRSgoTXaGdzMBAAMCAAN5AAM2BA"},
    {"name": "Сентинел", "description": "Австралиский танк с Странным Пулеметом", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICNGiiH4IYWZzOhjdazM0eWAGXZnjNAAI7-jEblUjZSO_39kg2IFDUAQADAgADeQADNgQ"},
    {"name": "У-19", "description": "Прототип САУ с установкой орудия Б-4 на шасси КВ-1", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICNmiiH9GYDMz_4moAAXgeQU752TRqKgACavgxG5VI2UglPWAE81yfagEAAwIAA3gAAzYE"},
    {"name": "БМП-3 с ДЗ Кактус", "description": "Прототип БМП-3 с динамической защитой нового поколения", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICOGiiH_28Xzw0AVqyqH0JME_7z0h8AAPzMRtrX5lI64zCVL3xNgwBAAMCAAN4AAM2BA"},
    {"name": "UDES XX 20", "description": "шведский лёгкий танк (по классификации некоторых авторов — противотанковая самоходная установка) двухсекционной конструкции.", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICOmiiIHlRvVrZGteC7btxHmUnYf6JAAIK-zEbLl5RSFnYXgx_JA1DAQADAgADeAADNgQ"},
    {"name": "H1", "description": "Американский танк, созданный в 1950-х годах", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICPGiiIKvliA7_nFrUsJvFC_nAibVXAAJR9zEbLrwZS85irUjY6oLyAQADAgADeQADNgQ"},
    {"name": "M56 Scorpion с ракетой", "description": "Носитель ракеты на базе М56", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICPmiiINIFv8I6j3Or1RmUBS7I0gABIAACKfcxGy68GUv1m-LB2rRLSwEAAwIAA3kAAzYE"},
    {"name": "К-91", "description": "Тяжелый танк СССР, предположительно должен был являться основной сухопутной боевой единицей на замену тяжелым и средним танкам", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICQGiiIQqlJ3-0wA35Mst3mA9xkd-9AAKmBDIbBFBYSNo9J0gN5OfnAQADAgADeQADNgQ"},
    {"name": "Объект 775", "description": "Ракетный танк, самый низкий танк в мире! 175 см", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICQmiiITOEY4zg0kGLsBkl1AN9RlsJAALF-jEbLl5RSGfUlox-rQg5AQADAgADeQADNgQ"},
    {"name": "Brummbar", "description": "Поговаривают, что он создан на базе Kubelwagen", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICRGiiI3Pe-l17McTnOIks0634zQx5AALkATIbQJOAS2b7fjU3b30oAQADAgADeAADNgQ"},
    {"name": "ЕИС-107", "description": "Гениальное изобретение Кировского завода и компанией Adler", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICRmiiI58hhMIy1cuDIHOEjkXbXxh2AALy-jEbLl5RSL9cN29LQbw5AQADAgADeQADNgQ"},
    {"name": "Танк Леонардо да Винчи", "description": "Классика, не иначе. Фактически первый танк в мире, но на чертежах", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICSGiiI8sQpsdRkeDJ6V4sGxGufAl2AAIV-zEbLl5RSMRyVoYVftj_AQADAgADeAADNgQ"},
    {"name": "Т-90 с забашенным АЗ", "description": "Модернизация легендарного танка Т-90, созданная в Омске в 2004 году", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICSmiiI_Nd6fS0ioSB0ROydsQKS3wbAAJk-jEbt8Y5SBURP4vCdAcDAQADAgADeAADNgQ"},
    {"name": "Fv 205 b O6RblGATOR", "description": "Стал главным позором ветки бабахи на мобилках, рил фигня, а не танк!", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICTGiiJCZlLdXc3WHgOs_pX1xkgUoHAALp-DEbGq1gSA-I-IKuhojCAQADAgADeAADNgQ"},
    {"name": "CC 1 mk 8 Buffalo ", "description": "Проект неизвестной Итальянской ПТ-САУ 1960-ых. Это единственная сохранившиеся реконструкция этого танка.", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICTmiiJGCRaVVjxW7ppYqXFfzOV-g7AAJ-9DEb1RV5SIVmoC-N_JDpAQADAgADeQADNgQ"},
    {"name": "Т-135", "description": "Прототип советского сверхтяжёлого танка, чертежей не сохранилось", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICUGiiJJGFbicowDWngq3V6a2vD_KrAAJ7-zEblUjRSHpmmGMsqYY6AQADAgADeAADNgQ"},
    {"name": "ЯГА", "description": "Изничтожает из кустов всё что есть, всё чего нет. Всё что движется, всё что не движется.", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICUmiiJM7IiJEuo3yPLZklous9CTLiAAKx-TEblUjZSM0kN1fW8GIrAQADAgADeAADNgQ"},
    {"name": "ИС-1", "description": "Первый танк в серии ИС. Пусть и мелкосерийный, но все же дал старт ИС-2. Легенда!", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICVGiiJQ7pBTRdbI1cMOAVASNfSJETAAIa_zEb6o75SBOMKF1h_aztAQADAgADeAADNgQ"},
    {"name": "TK-S 20", "description": "Польская танкетка 2-й мировой, хотя и малютка но уничтожит будь что взглядом", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASn39SQAAKc-mig5WTnosr5osxylC0vpnRg3sbOAAJE-jEb5XQISeA62OaEzn1AAQADAgADbQADNgQ"},
    {"name": "Carro CV3/33", "description": "Итальянская танкетка 1930-х годов, имеет небольшой но очень милый размер, настоящая мета", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASn39SQAAKc-2ig5WSoXtoTJcMrKzIZ7IGQnuZKAAJL-jEb5XQISflQD9S-zWHKAQADAgADbQADNgQ"},
    {"name": "Mark-1", "description": "Первый танк в мире,был изготовлен в Британии.", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAAShvHGfAAPkaKDo-B3C0c9OJ_PaljhichUfGFIAAo78MRvldAhJCGIY2jSp5NEBAAMCAAN4AAM2BA"},
    {"name": "РБТ-5", "description": "ракетный танк, созданный на базе БТ-5 в Советском Союзе в начале 1930-х годов.", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICXGiiJoo7MUK5sMAiLDif0NXEn2-WAAJ1_DEb5XQISaw-PXOGhXPGAQADAgADeAADNgQ"},
    {"name": "Girafe", "description": "анк, который отличается гибкостью и скрытностью. Он способен эффективно атаковать как воздушные, так и наземные цели на дальних расстояниях. Возможность поднимать башню позволяет машине атаковать под неожиданными углами", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICXmiiJq5myUpQApirp25pCC-J--6bAAKh_DEb5XQISWGKxdHfMoTqAQADAgADeAADNgQ"},
    {"name": "TONK", "description": "Маленький танк с одной гусеницей.", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICYGiiJs9di1u8hh_Mf_iyeUFw2FKiAAKq_jEb5XQISZeyLT8AAUqV_AEAAwIAA3kAAzYE"},
    {"name": "R-8 hunter", "description": "Американский опытный тяжёлый танк с двумя пушками-миномётами", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICZGiwquBGQyfN6sX4pxyJDWp6JkRUAAIL-jEb_9BpSfGfVQpClnRRAQADAgADeQADNgQ"},
    {"name": "TOG 1", "description": "Опытный британский танк 1930х гг с башней от Валентайна и огромным корпусом", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICaGiwrEf1h3IAAchZ8cqCTafeNeufDAACIvoxG__QaUlHFOBHB9ZZ7gEAAwIAA3gAAzYE"},
    {"name": "Kugelpanzer", "description": " очень мало известный танк, в который входил только один экипаж", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICaWiwrEdPwZcbvadIm9d3tJl_ZJHJAAKk_TEbWmtwSSBp38hUc2A5AQADAgADeQADNgQ"},
    {"name": "КВ-6", "description": "Советский сверхтяжёлый многобашенный танк с многочисленным вооружением и ракетной установкой «Катюша»", "rarity": "legendary", "image": "AgACAgIAAyEFAASjOpqfAAICbGiwrPWxsrxFGXOPAhEBs9JVPQi-AAK58TEbWmt4SakOa6XiaBAcAQADAgADeQADNgQ"},
    {"name": "Mitsu-108", "description": "Японский тяжёлый танк с тремя башнями", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICbmiwrWeKYuV3g-cqgg3hDrEUPw1HAAK_8TEbWmt4SYiqRiOfseMPAQADAgADeQADNgQ"},
    {"name": "Неуязвимый", "description": "Тяжёлый танк со спаренным 170мм орудием находился в эксплуатации в городе Мирный-13 (Мириниум) имеет почти неуязвимую броню.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICcGiwrawJ_2b40OtTxrdvn-g-jqteAAIF8jEbWmt4SeP0oQTnHn_HAQADAgADeAADNgQ"},
    {"name": "ХТЗ-16", "description": "Эрзац ПТ-САУ Второй Мировой. Бронетрактор вооруженный 45-мм орудием.", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAICcmiwrh_kpt1lg1-ERQMdckhRzfj6AAKE8jEbWmt4SVeJbNgEGrFpAQADAgADeQADNgQ"},
    {"name": "Praying Mantis Tank", "description": "очень странный британский танк у которого 2 пулемета", "rarity": "Super_Legendary", "image": "AgACAgIAAyEFAASjOpqfAAICdGiwrwWsbQnm5txXHGGIvCLqgTy2AAKw8zEbWmt4SYVsgKOtQV6jAQADAgADeQADNgQ"},
    {"name": "Antonov A-40", "description": " летающий танк СССР, который к сожалению не прошел проверку", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAICdmiwrznXChc9T8WrHmonFr_L1ZliAAK88zEbWmt4SQNO_oKf6lBfAQADAgADeQADNgQ"},
    {"name": "СМК", "description": "сверхтяжёлый танк СССР который заменил т 35, который уже устарел", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAICeGiwsVs3_9ygXPgfPzWr9nMk4XsfAALV8zEbWmt4Sb-vrM4P6XjlAQADAgADeQADNgQ"},
    {"name": "Т 100", "description": "брат СМК который тоже не был в бою, и кстати, смк и т 100 послужили для разработки кв 1", "rarity": "epic", "image": "AgACAgIAAyEFAASjOpqfAAICemiwsiKIW-DKUdxKS-ECWD0wFDJ4AALe8zEbWmt4SWL6EHl_HNwBAQADAgADeQADNgQ"},
    {"name": "Skeleton tank", "description": "тот танк британии был выпущен в 1920г, сам он практически без брони", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAICfGiwstW2yP9ZhWwCySPBIcGVPp3vAAKr_jEbWmuASYO3wY1PgnOaAQADAgADeQADNgQ"},
    {"name": "Объект 140", "description": " это похожий танк на т 54, но так и не был выпущен в серийное производство", "rarity": "super_rare", "image": "AgACAgIAAyEFAASjOpqfAAICfmiws1bdmpopCn52TApHWq9VxVWjAAL38zEbWmt4SYuJm9WEDcUrAQADAgADeQADNgQ"},
    {"name": "Объект 545 «Громовержец»","description": "Эксклюзивный прототип с БИУС «Гром», КОЭП «Купол» и адаптивной бронёй. Имеет режим «овербуст» и дрон‑наводчик. В игре: ниже шанс промаха, выше шанс крита.","rarity": "forgotten","image": "https://i.imgur.com/your_exclusive1.jpg"},
    {"name": "Flakpanzer I","description": "Зенитная самоходная установка Германии. На шасси Panzer 1 устанавливалась автопушка Flak 38. Разработка начата в 1941м году фирмой Alkett. Всего изготовлено 26 единиц.","rarity": "common","image": "AgACAgIAAyEFAASjOpqfAAICgGjHvifWecYBszolpQe6s4L-Hj1vAAJA9jEbJ3QgSsSGgVmWYzUfAQADAgADeAADNgQ"},
    {"name": "Голиаф","description": "Немецкая самоходная мина, управляется по проводам","rarity": "common","image": "AgACAgIAAyEFAASjOpqfAAIChGjHvufZN-A-uvN49SnH3xkalr1XAAJQ8DEbuXjIS4wyzWK3urpiAQADAgADeAADNgQ"},
    {"name": "FIAT 2000","description": "Первый итальянский танк, поделка компании Фиат, на момент заказа в 1916м составлявшая конкуренцию британским Mark","rarity": "rare","image": "AgACAgIAAyEFAASjOpqfAAICh2jHv4rnLK4D6AcnJJkd_24Q6T0-AAJZ9jEbJ3QgStIgVc56QzCSAQADAgADbQADNgQ"},
    {"name": "T92","description": "опытный лёгкий танк США 1950-х годов. Разработан инженерами корпорации AAI","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAICiWjHwAYTSEb6ffn01jf0ozF1KxE7AAK59TEbJ3QgStKoruNl7AlgAQADAgADeQADNgQ"},
    {"name": "AELT","description": "танк Австралии. Годы производства-1941 г. Выпущено с конвейера была одна штука. Длина корпуса в  3650 мм. Ширина 2060 мм.","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAICi2jHwGar48grf0LlFZCOrnwK92hTAAK2-DEbJmL5SeJF8-CFl9aCAQADAgADeAADNgQ"},
    {"name": "Vozilo A","description": "Средний танк Югославии 50-х годов, лицензионная копия советского танка Т-34-85.Боевая масса- 33 тонны-34 тонн. В танк вмещалось 5 членов ","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAICjWjHwK7cc0FJrXdltrhc8RUecyauAAI8-TEbJJUJSs5eYbiB8Ea6AQADAgADeAADNgQ"},
    {"name": "Sedena-Henschel HWK-11","description": " мексиканский танк, который вообще впервые был сделан в Германии","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAICj2jHwOpgr5md_uuh5kmSnCLJG72cAAJz_jEbL0bASVLvUmW9johOAQADAgADeQADNgQ"},
    {"name": "HIMAG","description": "Это - легкий танк США. Это отец уже всем известного HSTV, та же самая пушка, но броня гораздо хуже.","rarity": "super_rare","image": "AgACAgIAAyEFAASfG-j5AAImlGjF7AE0e3tci-lh4E0hrbTeQPPdAAJh9jEbCL8xSom0N5zNgYoIAQADAgADeAADNgQ"},
    {"name": "OTOKAR TULPAR","description": "Проект турецкого легкого танка со 120-мм пушкой","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAIClGjHwZSjZ7DpwfZczLlupkHlYfOJAAK-9DEby3chSn6MuCQx40MVAQADAgADeQADNgQ"},
    {"name": "Т-55М6","description": "Машина на базе Т-55 с установленной башней Т-72  и ДЗ Контакт-5","rarity": "super_rare","image": "AgACAgIAAyEFAASjOpqfAAIClmjHweb79tGJGMAURKNn6m_BjQzBAAK2_jEba14QSS-HMwLcuPjeAQADAgADeAADNgQ"},
    {"name": "КВ-85 (Объект 239)","description": "Советский тяжелый танк 1940-1943-х годов. Индекс 85 обозначает калибр основного вооружения.","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAICmGjHxLu0_lBB-ruKQevuAWvfMdTqAAKK_TEbhlMgSmNd_A-CCWCbAQADAgADeQADNgQ"},
    {"name": "Sturmi","description": "Финская САУ. Модернизация немецкого StuG III, где усилили броню и установили экраны; использовалась в боях, показала неплохую эффективность.","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAICm2jHxTzGZsRge4_YmcE5xXOkS0oeAAKs9DEby3chSnjInxZGY1uLAQADAgADeAADNgQ"},
    {"name": "MB-3 Tomoyo III","description": "Бразильский ОБТ.  Модернизация бразильского ОБТ MB-3 Tomoyo, разработанный компанией Bernardini; однако он так и не был запущен в производство и остался на стадии прототипа.","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAICnmjHxYMN7ZWpNwAB8IXVWEGDrIYHzwACRvYxG8t3GUoX8mN8bvQctgEAAwIAA3kAAzYE"},
    {"name": "Т-34-105 Ö","description": "Австрийская модификация танка Т-34. В 60-е годы стоявшие на вооружении Австрии Т-34 морально устарели, и страна решила капитально перевооружаться в плане техники","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAICpmjHxdBTz91lhvtMukVvIeeGLqURAAIu9jEby3cZSvRIcG3Jf_MjAQADAgADeAADNgQ"},
    {"name": "SK-105 Kürassier","description": "Австрийский лёгкий танк 1970-х годов, в австрийских вооружённых силах классифицируется как истребитель танков","rarity": "epic","image": "AgACAgIAAyEFAASjOpqfAAICqGjHxgUMEgxjFqpXqrEqV9howlTxAALV9TEby3cZSnjkN7oXKGI2AQADAgADeAADNgQ"},
    {"name": "SO-122","description": "Опытный образец самоходной артиллерийской установки, созданный в Югославии в 1956 году. На корпус Sherman M4A3 установлена 122-мм пушка. После приобретения у СССР средних танков Т-54, проект SO-122 был закрыт","rarity": "mythical","image": "AgACAgIAAyEFAASfG-j5AAIi9mjElcZ7zavJcMhUotP_aW0_mWTaAAKE9zEby3cZSlxxOkp8yWK7AQADAgADeAADNgQ"},
    {"name": "Т-35","description": "советский тяжёлый танк межвоенного периода, разработанный в 1931–1932 годах. С пятью башнями.","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAICrGjHx49N4HTH_MZI7ARzFvt_p-UQAAI1BDIbElepSTp6jS6tAcWnAQADAgADeAADNgQ"},
    {"name": "С-103","description": "Советский проект 420-мм пушки на шасси тяжëлого тягача, построенного на шасси Т-10","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAICr2jHx9cSJCzGuyhLHAHhBN3yoP6gAAKt9TEbZA6ZSe7YUrt-7QO5AQADAgADeAADNgQ"},
    {"name": "КВ-122","description": "Советский тяжелый, эксперементальный танк с 122мм Д-25Т орудием.","rarity": "mythical","image": "AgACAgIAAyEFAASfG-j5AAIk-WjEgRM5R7Oi-CAeN0lgYWjOzEttAAIL9zEbJ3QgSv4I5G1m1MWZAQADAgADbQADNgQ"},
    {"name": "Объект 906Б","description": "Ракетный лёгкий танк, созданный на базе Объект 906 в 1962 году в СССР","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAICtWjHyF5a2wYYqZ5n9TEOCr-2tL87AALl9jEbJ3QgSqNIPM7pgR0hAQADAgADeAADNgQ"},
    {"name": "С-59 Медведь","description": "САУ, созданная на базе ИС-2 в 1945 году. В качестве вооружения использовались 2 152 мм орудия","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAICuGjHyI28hns7p5rOqMrZrK0ZWOwmAAKk_DEb5XQISVDtaaPdf75KAQADAgADeQADNgQ"},
    {"name": "Puma (LK)","description": "Лёгкий танк со 105 мм орудием, созданный на самой ранней версии БМП Puma","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAICvGjHyRW5UJ-EbNjajRQ2Bp0KosLkAAIh_TEbdGPwSecKVrZgi2g_AQADAgADeQADNgQ"},
    {"name": "ИТ-1","description": "Первый в мире серийный истребитель танков с полностью управляемым вооружением, создан в СССР в 1960-х годах на базе танка Т-62","rarity": "mythical","image": "AgACAgIAAyEFAASjOpqfAAICvmjHyVZ1oHZb9Re-JS1zCParfERjAAInBDIbElepSVxYQiIhxJ_cAQADAgADeAADNgQ"},
    {"name": "A39 Tortoise","description": "британская сверхтяжёлая САУ (1944 г.). Фактически подвижный ДОТ с рекордной бронёй (228 мм) и мощной 94-мм пушкой, но крайне медленный (19 км/ч) и неповоротливый из-за отсутствия башни. Построено всего 6 штук.","rarity": "rare","image": "AgACAgIAAyEFAASfG-j5AAIkD2jF5JVI3Fkbw1ORAhD99RBa62aTAALL9TEbJ3QgSmMEUJb5gOpRAQADAgADeAADNgQ"},
    {"name": "Abrams X","description": "Американский ОБТ будущего. Abrams X оснащён передовой системой вооружения, в частности, 120-мм гладкоствольной пушкой нового поколения — перспективной танковой пушкой XM-360.","rarity": "legendary","image": "AgACAgIAAyEFAASjOpqfAAICwGjHyhh9Hn0GExMX6u_dP8uaXrG3AAJ3-TEbJJUJSixdeBeCYrSPAQADAgADeQADNgQ"},
    {"name": "TAA-85","description": "Проект румынской противотанковой самоходной артиллерийской установки времен холодной войны. Создавался как замена устаревшим ПТ-САУ СУ-100 и СУ-76.","rarity": "legendary","image": "AgACAgIAAyEFAASjOpqfAAICwmjHylPsC-IyyjbvxQdyUCa2glbOAAJj9jEby3cZSllhOctQ4NVgAQADAgADeQADNgQ"},
    {"name": "СУ-100П (Объект 105)","description": "советская пт-сау с 100мм пушкой. Производилась небольшой серией в 1949—1957 годах. Всего было выпущено 16 танков.","rarity": "legendary","image": "AgACAgIAAyEFAASfG-j5AAIlxmjEeA7uiBQiBZ94lgJZqRas8YzyAAJK_DEbJ3QoSjEudo6hJXsjAQADAgADeQADNgQ"},
    {"name": "So-76","description": "Гибрид М-18 и Т-55, собран в Боснии в ходе Боснийской войны. Предполагался как САУ. Единичный экземпляр, участие в боях не принимал","rarity": "legendary","image": "AgACAgIAAyEFAASjOpqfAAICxmjHyujcYmOifvORo8r9LMrjYgj5AAKv9jEbJ3QgSo884xKsoU6hAQADAgADeAADNgQ"},
    {"name": "Т-64А","description": "Первый советский серийный ОБТ с полностью автоматизированным заряжанием, а также установленной 125 мм пушкой","rarity": "legendary","image": "AgACAgIAAyEFAASjOpqfAAICyGjHyxGfieO9yDx-4ZhSk0EH2w47AALD9zEby3cZSg6T7MEYM7lcAQADAgADeQADNgQ"},
    {"name": "Танковый крейсер Осокина","description": "Танк инженера-подполковника Осокина, созданный в 1942 году. ","rarity": "Super_Legendary","image": "AgACAgIAAyEFAASjOpqfAAIC0mjHy7h1iXVThpv54dfxINoVZph6AAKK_TEbyWExSSjRemYgFpODAQADAgADeQADNgQ"},
    {"name": "Терминатор","description": " российская боевая машина поддержки танков (БМПТ). Предназначена для действия в составе танковых формирований с целью поражения противотанковых средств противника.","rarity": "Super_Legendary","image": "AgACAgIAAyEFAASjOpqfAAIC1GjHy-AgEvrfcDnxEHMd2rKrpAI4AAJG_DEbdGPwSfD5BpwMRMerAQADAgADeAADNgQ"},
    {"name": "МТ-ЛБ с 2М-3М","description": "Представляет из себя кустарную установку корабельной зенитной установки 2М-3М на шасси МТ-ЛБ","rarity": "Super_Legendary","image": "AgACAgIAAyEFAASjOpqfAAIC1GjHy-AgEvrfcDnxEHMd2rKrpAI4AAJG_DEbdGPwSfD5BpwMRMerAQADAgADeAADNgQ"},
    {"name": "ИС-152 ","description": "Башня КВ-2, поставленная на шасси тяжёлого танка ИС-2М. Создан для фильма Танк Клим Ворошилов-2","rarity": "Super_Legendary","image": "AgACAgIAAyEFAASjOpqfAAIC2GjHzDvV4nfO5YMyda0yWxW4Rz22AALB8jEbsPWgSbBC8UNAsZdkAQADAgADeAADNgQ"},
    {"name": "КВ-220","description": "Советский опытный тяжелый танк. Единственный образец был произведен в 1941 году, классифицировался как тяжелый танк прорыва и штурмовой тяжелый танк.","rarity": "Super_Legendary","image": "AgACAgIAAyEFAASfG-j5AAIlCGjHw51hEgqwJUzucwABgMhWNmqfSQACGfcxGyd0IEqYfhA2vckESwEAAwIAA3kAAzYE"},
    {"name": "Char Peugeot 1918","description": "Французский танк, созданный во время Первой Мировой. Имеет более мощное 75 мм орудие, установленное в неподвижной рубке","rarity": "Super_Legendary","image": "AgACAgIAAyEFAASfG-j5AAIpA2jHxTXtdqj6xWfUywKq2aOhUgABzwACOfcxG2qOOEpX5Ehc7eYNJwEAAwIAA3gAAzYE"},
    {
        "name": "Т-34 «Призрак ночи»",
        "description": "Легендарный Т-34, окутанный мистическим туманом и светящимися глазами. Пугает врагов своей неуловимостью.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/ghost_t34.jpg"
    },
    {
        "name": "ИС-2 «Кровавый лунатик»",
        "description": "Тяжёлый танк, покрытый кровавыми рунами, который выходит на поле боя только в ночь Хэллоуина.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/bloody_is2.jpg"
    },
    {
        "name": "КВ-1 «Вурдалак»",
        "description": "Старый КВ-1, который оживает в ночь всех святых, чтобы наводить ужас на противников.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/vampire_kv1.jpg"
    },
    {
        "name": "Panther «Тыквенный кошмар»",
        "description": "Немецкий танк с оранжевой раскраской и страшными тыквенными масками на корпусе.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/pumpkin_panther.jpg"
    },
    {
        "name": "Tiger II «Ночной охотник»",
        "description": "Могучий тигр с черной броней и светящимися красными глазами, охотящийся в темноте.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/night_tiger2.jpg"
    },
    {
        "name": "Leopard 2 «Призрачный охотник»",
        "description": "Современный танк с камуфляжем в виде паутины и призрачными эффектами вокруг.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/ghost_leopard2.jpg"
    },
    {
        "name": "M4 Sherman «Зомби»",
        "description": "Американский танк с ржавой броней и следами когтей, словно восставший из мёртвых.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/zombie_sherman.jpg"
    },
    {
        "name": "T-90 «Костяной рыцарь»",
        "description": "Современный танк с бронёй, украшенной изображениями скелетов и черепов.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/bone_knight_t90.jpg"
    },
    {"name": "Object 757 ПТРК РУБИН", "description": "Советский экспериментальный противотанковый ракетный комплекс на базе танка. Отличался низким силуэтом, уникальной формой корпуса и установкой ПТРК для борьбы с бронетехникой противника.", "rarity": "mythical", "image": "AgACAgIAAyEFAASjOpqfAAIBMGiCZh02CyACCfCgQ9QLglpWo4yNAAL19jEbj9URSNcKkcpxMirkAQADAgADdwADNgQ"}
]
halloween_tanks = [
    {
        "name": "Panther G <Vibee> ",
        "description": "Танк который вошел в коллаб с Vibee.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/ghost_t34.jpg"
    },
    {
        "name": "ИС-2 «Кровавый лунатик»",
        "description": "Тяжёлый танк, покрытый кровавыми рунами, который выходит на поле боя только в ночь Хэллоуина.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/bloody_is2.jpg"
    },
    {
        "name": "КВ-1 «Вурдалак»",
        "description": "Старый КВ-1, который оживает в ночь всех святых, чтобы наводить ужас на противников.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/vampire_kv1.jpg"
    },
    {
        "name": "Panther «Тыквенный кошмар»",
        "description": "Немецкий танк с оранжевой раскраской и страшными тыквенными масками на корпусе.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/pumpkin_panther.jpg"
    },
    {
        "name": "Tiger II «Ночной охотник»",
        "description": "Могучий тигр с черной броней и светящимися красными глазами, охотящийся в темноте.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/night_tiger2.jpg"
    },
    {
        "name": "Leopard 2 «Призрачный охотник»",
        "description": "Современный танк с камуфляжем в виде паутины и призрачными эффектами вокруг.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/ghost_leopard2.jpg"
    },
    {
        "name": "M4 Sherman «Зомби»",
        "description": "Американский танк с ржавой броней и следами когтей, словно восставший из мёртвых.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/zombie_sherman.jpg"
    },
    {
        "name": "T-90 «Костяной рыцарь»",
        "description": "Современный танк с бронёй, украшенной изображениями скелетов и черепов.",
        "rarity": "halloween",
        "image": "https://i.imgur.com/bone_knight_t90.jpg"
    },
]

# Добавляем хэллоуинские танки в основной список, если их там нет
for tank in halloween_tanks:
    if not any(t["name"] == tank["name"] for t in tanks):
        tanks.append(tank)

for tank in tanks:
    if "imgur.com/gallery/" in tank["image"]:
        code = tank['image'].split("/")[-1]
        tank["image"] = f"https://i.imgur.com/{code}.jpg"

PREFIX_DROPы =[
    {"name": "🛡️ Щитовой Страж", "rarity": "rare"},
    {"name": "⚡ Молниеносный", "rarity": "epic"},
    {"name": "🔥 Пламенный Вихрь", "rarity": "epic"},
    {"name": "🧠 Тактик", "rarity": "rare"},
    {"name": "🦾 Железный Кулак", "rarity": "legendary"},
    {"name": "👑 Королевский Лорд", "rarity": "legendary"},
    {"name": "🌌 Космический Странник", "rarity": "mythical"},
    {"name": "🌀 Вихрь Битвы", "rarity": "mythical"},
    {"name": "💀 Последний Вздох", "rarity": "mythical"},
    {"name": "🦸 Герой", "rarity": "epic"},
    {"name": "🧙 Магистр", "rarity": "legendary"},
    {"name": "🛠️ Механик", "rarity": "rare"},
    {"name": "🦅 Орлиный Глаз", "rarity": "super_rare"},
    {"name": "🕷️ Теневой Паук", "rarity": "super_rare"},
    {"name": "🦄 Легенда", "rarity": "Super_Legendary"},
]
MISSION_TEMPLATES = {
    "daily": [
        {"id": "tank_open_1", "desc": "📦 Открой 1 танк", "type": "tank_open", "count": 1, "xp": 75},
        {"id": "points_75", "desc": "🎯 Заработай 75 баллов", "type": "points_gain", "count": 75, "xp": 90},
        {"id": "duel_win_1", "desc": "⚔ Победи в одной дуэли", "type": "duel_win", "count": 1, "xp": 90},
        {"id": "casino_play", "desc": "🎰 Играй в /casino", "type": "casino_play", "count": 1, "xp": 60},
        {"id": "clan_checkin", "desc": "🏰 Открой /clan_info", "type": "clan_info", "count": 1, "xp": 45}
    ],
    "weekly": [
        {"id": "tank_open_7", "desc": "📦 Открой 7 танков", "type": "tank_open", "count": 7, "xp": 300},
        {"id": "duel_win_5", "desc": "⚔ Победи в 5 дуэлях", "type": "duel_win", "count": 5, "xp": 270},
        {"id": "points_400", "desc": "💰 Заработай 400 очков", "type": "points_gain", "count": 400, "xp": 300},
        {"id": "use_credit", "desc": "💳 Возьми или заплати за кредит", "type": "credit_use", "count": 1, "xp": 200},
        {"id": "boss_hit", "desc": "💥 Атакуй босса 2 раза", "type": "boss_attack", "count": 2, "xp": 250},
        {"id": "sell_tanks", "desc": "🧯 Продай 1 танк (/selltank)", "type": "tank_sell", "count": 1, "xp": 180},
        {"id": "tank_open_50", "desc": "📦 Открой 50 танков", "type": "tank_open", "count": 50, "xp": 3000},
        {"id": "points_5000", "desc": "💰 Заработай 5000 очков", "type": "points_gain", "count": 5000, "xp": 3000},
    ]
}

PASS_REWARDS = {
    1: {"type": "points", "amount": 100},
    2: {"type": "points", "amount": 150},
    3: {"type": "tank", "rarity": "rare"},
    4: {"type": "points", "amount": 200},
    5: {"type": "tank", "rarity": "super_rare"},
    6: {"type": "points", "amount": 250},
    7: {"type": "prefix", "name": "😈 Хищник"},
    8: {"type": "tank", "rarity": "epic"},
    9: {"type": "points", "amount": 300},
    10: {"type": "tank", "rarity": "legendary"},
    11: {"type": "points", "amount": 305},
    12: {"type": "prefix", "name": "🥶 Призрак"},
    13: {"type": "tank", "rarity": "rare"},
    14: {"type": "points", "amount": 200},
    15: {"type": "prefix", "name": "💀 Последний вздох"},
    16: {"type": "points", "amount": 400},
    17: {"type": "tank", "rarity": "super_rare"},
    18: {"type": "points", "amount": 450},
    19: {"type": "tank", "rarity": "epic"},
    20: {"type": "prefix", "name": "⚔️ Воин Сумрака"},
    21: {"type": "points", "amount": 500},
    22: {"type": "points", "amount": 350},
    23: {"type": "tank", "rarity": "legendary"},
    24: {"type": "points", "amount": 600},
    25: {"type": "tank", "rarity": "Super_Legendary"},
    26: {"type": "points", "amount": 300},
    27: {"type": "tank", "rarity": "epic"},
    28: {"type": "tank", "rarity": "legendary"},
    29: {"type": "points", "amount": 700},
    30: {"type": "points", "amount": 1000},  # Просто баллы или суперлегендарный танк
}

PREMIUM_PASS_REWARDS = {
    1: {"type": "points", "amount": 20000},
    2: {"type": "tank", "rarity": "super_rare"},
    3: {"type": "prefix", "name": "👑 Премиум-Лорд"},
    4: {"type": "tank", "rarity": "epic"},
    5: {"type": "points", "amount": 30000},
    6: {"type": "tank", "rarity": "legendary"},
    7: {"type": "prefix", "name": "💎 Элитный"},
    8: {"type": "tank", "rarity": "mythical"},
    9: {"type": "points", "amount": 40000},
    10: {"type": "tank", "rarity": "Super_Legendary"},
    11: {"type": "points", "amount": 50000},
    12: {"type": "prefix", "name": "🔥 Турбо-Боец"},
    13: {"type": "tank", "rarity": "epic"},
    14: {"type": "points", "amount": 35000},
    15: {"type": "prefix", "name": "🦸 Герой"},
    16: {"type": "points", "amount": 60000},
    17: {"type": "tank", "rarity": "legendary"},
    18: {"type": "points", "amount": 70000},
    19: {"type": "tank", "rarity": "mythical"},
    20: {"type": "prefix", "name": "🦾 Механик"},
    21: {"type": "points", "amount": 80000},
    22: {"type": "points", "amount": 500000},
    23: {"type": "tank", "rarity": "Super_Legendary"},
    24: {"type": "points", "amount": 90000},
    25: {"type": "tank", "rarity": "Super_Legendary"},
    26: {"type": "points", "amount": 60000},
    27: {"type": "tank", "rarity": "mythical"},
    28: {"type": "tank", "rarity": "Super_Legendary"},
    29: {"type": "points", "amount": 1000000},
    30: {"type": "tank", "rarity": "exclusive"},  # Эксклюзивный танк только для премиума!
}

# === Хранилище JSON ===
import random

def trigger_random_event(user):
    event_pool = []
    for e in RANDOM_EVENTS:
        event_pool += [e["type"]] * e["chance"]
    
    selected = random.choice(event_pool)

    if selected == "bonus_points":
        reward = random.randint(10, 30)
        user["points"] += reward
        return f"🎁 Сюрприз! Вы нашли {reward} бонусных баллов!"

    elif selected == "lose_points":
        lost = min(user.get("points", 0), random.randint(500, 1500))
        user["points"] = max(0, user.get("points", 0) - lost)
        return f"💥 Засада! Вы потеряли {lost} баллов..."

    elif selected == "mystery_box":
        from random import choice
        extra_tanks = [t for t in tanks if t["rarity"] in ("epic", "super_rare")]
        extra = choice(extra_tanks)
        collected = user.setdefault("collected", [])
        if extra["name"] not in collected:
            collected.append(extra["name"])
            return f"🧱 Вы нашли загадочную коробку и получили танк: <b>{extra['name']}</b>!"
        else:
            user["points"] += 1500
            return f"📦 В коробке оказался дубликат... но вы получили 1500 баллов!"
    
    elif selected == "nothing":
        memo = random.choice(["Вы ничего не нашли... кроме кота 🐈", "Проехали мимо ямы", "Пустота..."])
        return f"😶 {memo}"

    return None

def load_auction():
    return load_file(AUCTION_FILE)

def save_auction(data):
    save_file(AUCTION_FILE, data)

def load_auction_chats():
    return load_file(AUCTION_CHATS_FILE)

def save_auction_chats(data):
    save_file(AUCTION_CHATS_FILE, data)

def remember_auction_chat(chat_id):
    chats = load_auction_chats()
    chats[str(chat_id)] = {"added": time.time()}
    save_auction_chats(chats)

def update_bank_for_user(user):
    """
    Начисляет ежедневные проценты на сумму в банке.
    Премиум: +20%/сутки, обычные: +10%/сутки.
    Плюс эффекты предметов (bank_rate_add) и бафф клана (bank_rate_add).
    """
    now = time.time()
    bank = user.get("bank", {"amount": 0, "last_update": 0})
    amount = int(bank.get("amount", 0))
    last = bank.get("last_update", 0)

    if amount > 0 and now - last >= 86400:
        days = int((now - last) // 86400)
        try:
            base_rate = PREM_BANK_DAILY_RATE if has_premium(user) else BASE_BANK_DAILY_RATE
        except Exception:
            base_rate = 0.20 if has_premium(user) else 0.10

        add_rate_items = 0.0
        try:
            add_rate_items = get_effect_add(user, "bank_rate_add", 0.0)
        except Exception:
            pass

        add_rate_clan = 0.0
        try:
            add_rate_clan = get_clan_bonuses(user["user_id"]).get("bank_rate_add", 0.0)
        except Exception:
            pass

        rate = base_rate + add_rate_items + add_rate_clan
        for _ in range(days):
            interest = int(amount * rate)
            amount += interest
        add_rate_items = get_effect_add(user, "bank_rate_add", 0.0)
        add_rate_items = cmdr_add(user, "bank_rate_add", add_rate_items)

        bank["amount"] = amount
        bank["last_update"] = now

        # почистим истёкшие эффекты (если используешь эффекты)
        try:
            if cleanup_effects(user):
                pass
        except Exception:
            pass

    user["bank"] = bank
    return user
def load_file(path):
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}


def can_sell_tank(user, tank_name):
    from collections import Counter

    # 1. Получаем все танки пользователя
    all_collected = user.get("collected", [])
    if all_collected.count(tank_name) <= 0:
        return True  # уже нет такого — не важен

    # 2. Получаем редкость этого танка
    this_tank = next((t for t in tanks if t["name"] == tank_name), None)
    if not this_tank:
        return True  # если танк не найден, разрешаем

    rarity = this_tank["rarity"]

    # 3. Подсчитаем сколько танков редкости у игрока
    rarities = [t["rarity"] for t in tanks if t["name"] in all_collected]
    rarity_count = Counter(rarities)

    # 4. Можно продать, если таких танков больше 1
    return rarity_count[rarity] > 1

def save_file(path, data):
    json.dump(data, open(path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)

import random
def check_battlepass_level_up(uid: str):
    data = load_battlepass()
    if "mission_progress" not in data["users"][uid]:
        data["users"][uid]["mission_progress"] = {}
    bp = data["users"][uid]
    changed = False

    while bp["level"] < 30 and bp["xp"] >= (bp["level"] * 100 + 100):
        bp["xp"] -= (bp["level"] * 100 + 100)
        bp["level"] += 1
        changed = True

        if bp["level"] == 15:
            user = get_user(uid)
            prefix = data["reward_15_prefix"]
            user.setdefault("prefixes", []).append(prefix)
            user["prefix"] = prefix
            save_user(uid, user)

        if bp["level"] == 30:
            bp["completed"] = True
            user = get_user(uid)
            import random
            super_legendary = [t["name"] for t in tanks if t["rarity"] == "Super_Legendary"]
            reward = random.choice(super_legendary)
            if reward not in user.get("collected", []):
                user.setdefault("collected", []).append(reward)
            save_user(uid, user)

    if changed:
        save_battlepass(data)
async def reset_missions():
    while True:
        now = time.time()
        data = load_battlepass()
        changed = False

        for uid, user in data["users"].items():
            if now - user.get("last_daily_reset", 0) > 24 * 3600:
                user["daily_done"] = []
                user["last_daily_reset"] = now
                changed = True
            if now - user.get("last_weekly_reset", 0) > 7 * 24 * 3600:
                user["weekly_done"] = []
                user["last_weekly_reset"] = now
                changed = True

        if now - data.get("last_daily_create", 0) > 24 * 3600:
            data["daily_missions"] = generate_missions(2, "daily")
            data["last_daily_create"] = now
            changed = True

        if now - data.get("last_weekly_create", 0) > 7 * 24 * 3600:
            data["weekly_missions"] = generate_missions(2, "weekly")
            data["last_weekly_create"] = now
            changed = True

        if changed:
            save_battlepass(data)
            print("📆 Миссии обновлены")

        await asyncio.sleep(3600)  # Проверка каждый час
def generate_missions(count, kind="daily"):
    return random.sample(MISSION_TEMPLATES[kind], k=min(count, len(MISSION_TEMPLATES[kind])))
def load_battlepass():
    path = BATTLEPASS_FILE
    data = load_file(path)

    # Если файл пустой или повреждён — создаём новый БП
    if not data or "users" not in data or "season" not in data:
        data = {
            "season": 4,
            "name": "Холод",  # ✅ Новый сезон
            "expires": 9999999999,      # можешь указать реальный timestamp
            "levels": 30,
            "reward_15_prefix": "💀 Последний вздох",
            "users": {}
        }
        save_battlepass(data)
    data["daily_missions"] = generate_missions(3, "daily")
    data["weekly_missions"] = generate_missions(3, "weekly")

    return data
def save_battlepass(data): save_file(BATTLEPASS_FILE, data)\


def load_global_stats():
    return load_file(STATS_FILE)

def save_global_stats(data):
    save_file(STATS_FILE, data)

def add_global_stat(key, amount, user_id=None):
    stats = load_global_stats()
    stats.setdefault("casino_spent", 0)
    stats.setdefault("casino_won", 0)
    stats.setdefault("casino_lost", 0)
    stats.setdefault("points_given", 0)
    stats.setdefault("tank_opened", 0)
    stats.setdefault("tank_sold", 0)
    stats.setdefault("unique_users", [])

    stats[key] += amount

    if user_id:
        str_id = str(user_id)
        if str_id not in stats["unique_users"]:
            stats["unique_users"].append(str_id)

    save_global_stats(stats)

def load_file(path):
    import json, os
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}

def save_file(path, data):
    import json
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def load_promos():
    return load_file(PROMO_FILE)

def save_promos(data):
    save_file(PROMO_FILE, data)
def init_battlepass_for_user(uid):
    data = load_battlepass()

    if "users" not in data:
        data["users"] = {}

    if str(uid) not in data["users"]:  # ← 👈 ПРИМЕЧАНИЕ: uid должен быть str
        data["users"][str(uid)] = {
            "xp": 0,
            "level": 0,
            "daily_done": [],
            "weekly_done": [],
            "last_daily_reset": 0,
            "last_weekly_reset": 0,
            "completed": False,
            "claimed_levels": [],
            "mission_progress": {}
        }
        save_battlepass(data)
def load_user_data(): return load_file(USER_DATA_FILE)
def save_user_data(data): save_file(USER_DATA_FILE, data)
def load_clans(): return load_file(CLAN_FILE)
def save_clans(data): save_file(CLAN_FILE, data)

def load_boss_chats():
    return load_file(BOSS_CHATS_FILE)

def save_boss_chats(data):
    save_file(BOSS_CHATS_FILE, data)
def load_boss():
    data = load_file(BOSS_DATA_FILE)
    # Если ключей нет — создаём нового босса
    if "hp" not in data or "state" not in data or "last_reset" not in data:
        data = init_boss()
        save_boss(data)
    return data
def save_boss(data): save_file(BOSS_DATA_FILE, data)
def init_boss():
    now = time.time()
    return {
        "hp": BOSS_HP,
        "max_hp": BOSS_HP,
        "spawn_time": now,
        "last_reset": now,
        "attacks": {},
        "last_attack": {},
        "state": "alive"
    }

def get_user(uid): return load_user_data().get(uid)
def save_user(uid, user): data = load_user_data(); data[uid] = user; save_user_data(data)
def get_top_users(limit=10): return sorted(load_user_data().values(), key=lambda u: u.get("points", 0), reverse=True)[:limit]
def check_flood(uid): now = time.time(); return uid in flood and now - flood[uid] < FLOOD_DELAY or not flood.update({uid: now})
def delete_user_completely(uid: str):
    uid = str(uid)

    # === USER ===
    users = load_user_data()
    if uid in users:
        del users[uid]
        save_user_data(users)

    # === Battlepass ===
    bp = load_battlepass()
    if uid in bp["users"]:
        del bp["users"][uid]
        save_battlepass(bp)

    # === Boss ===
    boss = load_boss()
    changed = False
    if uid in boss.get("attacks", {}):
        del boss["attacks"][uid]
        changed = True
    if uid in boss.get("last_attack", {}):
        del boss["last_attack"][uid]
        changed = True
    if changed:
        save_boss(boss)

    # === Clans ===
    clans = load_clans()
    for name in list(clans):
        if uid in clans[name]["members"]:
            clans[name]["members"].remove(uid)
            if not clans[name]["members"]:
                del clans[name]
    save_clans(clans)
# === Команды ===
# Звёзды (за дубликаты)
STAR_PIECES_PER_STAR = 5       # фрагментов на 1 звезду
STAR_DAMAGE_PER_STAR = 0.15    # +15% урона за каждую ⭐

def ensure_stars(user):
    """Гарантирует структуру user['stars'] = {tank_name: {'stars': int, 'pieces': int}}"""
    if "stars" not in user or not isinstance(user["stars"], dict):
        user["stars"] = {}
    return user["stars"]

def add_star_pieces(user, tank_name, count=1):
    """
    Добавляет 'count' фрагментов звезды к танку.
    Возвращает (made, stars, pieces):
      made  — сколько полных звёзд было получено в этот раз;
      stars — текущее число звёзд у танка;
      pieces — остаток фрагментов (0..STAR_PIECES_PER_STAR-1).
    """
    stars_map = ensure_stars(user)
    entry = stars_map.setdefault(tank_name, {"stars": 0, "pieces": 0})
    entry["pieces"] += max(1, int(count))
    made = 0
    while entry["pieces"] >= STAR_PIECES_PER_STAR:
        entry["pieces"] -= STAR_PIECES_PER_STAR
        entry["stars"] += 1
        made += 1
    return made, entry["stars"], entry["pieces"]

def get_tank_stars(user, tank_name):
    """Возвращает (stars, pieces) для данного танка у пользователя."""
    entry = user.get("stars", {}).get(tank_name, {})
    return int(entry.get("stars", 0)), int(entry.get("pieces", 0))

def star_label(user, tank_name):
    """Короткий лейбл для /mytanks: ' ⭐3 (+45%) 2/5' или ''."""
    s, p = get_tank_stars(user, tank_name)
    if s <= 0 and p <= 0:
        return ""
    bonus = int(s * STAR_DAMAGE_PER_STAR * 100)
    return f" ⭐{s} (+{bonus}%) {p}/{STAR_PIECES_PER_STAR}"

# === EXPEDITIONS (ПОХОДЫ) ===

# Разрешено ли отправлять эксклюзивы/супер-легендарные в поход
EXP_ALLOW_EXCLUSIVE = True

# Слоты походов на игрока (чтобы не отправляли весь гараж разом)
EXP_MAX_ACTIVE = 3

# Настройки уровней похода: hours — длительность;
# points — диапазон награды очков; lose — шанс потери танка;
# star_piece — шанс +1 фрагмента ⭐; item — шанс предмета;
# tank — шанс получить дополнительный танк (из редких пулов)
# === EXPEDITIONS (ПОХОДЫ) ===
EXP_TIERS = {
    "1h":  {"hours": 1,  "reward": (300, 800),    "loss": 0.003},
    "3h":  {"hours": 3,  "reward": (1000, 1500),  "loss": 0.1},
    "6h":  {"hours": 6,  "reward": (2000, 3500),  "loss": 0.2},
    "12h": {"hours": 12, "reward": (3000, 4000), "loss": 0.2},
    "24h": {"hours": 24, "reward": (5000, 20000),"loss": 0.5},
    }
# множители риска по редкости (дорогие — опаснее)
EXP_RARITY_RISK = {
    "common": 1.00,
    "rare": 1.05,
    "super_rare": 1.10,
    "epic": 1.15,
    "mythical": 1.25,
    "legendary": 1.35,
    "Super_Legendary": 1.50,
    "exclusive": 1.60,
    }
EXP_ID_PREFIX = "exp"

import time, random
from datetime import timedelta
from html import escape as h
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import time, random
from datetime import timedelta
from html import escape as h

def ensure_expeditions(user):
    """
    user['exp'] = {
        'active': {id: {'id','tank','tier','start','end'}},
        'log':    [ {id, tank, tier, start, end, result, reward} ... ]
    }
    """
    exp = user.setdefault("exp", {})
    exp.setdefault("active", {})
    exp.setdefault("log", [])
    return exp

def exp_make_id():
    return f"{EXP_ID_PREFIX}_{int(time.time()*1000)}_{random.randint(100,999)}"

def exp_can_send_tank(tank_obj):
    """Если хочешь запретить каких‑то танков (например эксклюзивы) — правь тут."""
    # return tank_obj.get("rarity") not in ("exclusive",)
    return True

def fmt_hms(sec):
    return str(timedelta(seconds=max(0, int(sec))))

def exp_pick_reward_tank(tier_key):
    pool_rar = EXP_TANK_REWARD_RARITIES.get(tier_key, [])
    if not pool_rar:
        return None
    pool = [t for t in tanks if t.get("rarity") in pool_rar]
    if not pool:
        return None
    return random.choice(pool).get("name")

async def cmd_exp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")

    exp = ensure_expeditions(user)
    act = exp.get("active", {})
    if not act:
        return await update.message.reply_text("📭 Активных походов нет.\nЗапустить: /exp_send \"Имя танка\" 12h")

    lines = ["🧭 <b>Активные походы</b>\n"]
    now = time.time()
    for rid, rec in act.items():
        left = int(rec["end"] - now)
        if left > 0:
            lines.append(f"• #{rec['id']} — {h(rec['tank'])} • {rec['tier']} • осталось: <b>{fmt_hms(left)}</b>")
        else:
            lines.append(f"• #{rec['id']} — {h(rec['tank'])} • {rec['tier']} • <b>вернулся!</b> /exp_claim {rec['id']}")

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

async def cmd_exp_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    if not context.args:
        return await update.message.reply_text(
            "Использование:\n"
            "<code>/exp_send \"Имя танка\" 12h</code>\n"
            f"Доступно: {', '.join(EXP_TIERS.keys())}",
            parse_mode="HTML"
        )

    # Соберём аргументы вида: "Имя танка" 12h (если без кавычек — работаем по остатку)
    text = update.message.text.replace("/exp_send", "", 1).strip()
    try:
        import shlex
        parts = shlex.split(text)
    except Exception:
        parts = context.args

    if len(parts) < 2:
        return await update.message.reply_text("❗ Укажите имя танка в кавычках и длительность (например 12h).")

    tank_name = " ".join(parts[:-1]).strip().strip('"').strip()
    tier_key = parts[-1].lower()

    if tier_key not in EXP_TIERS:
        return await update.message.reply_text("❌ Неверная длительность. Доступно: " + ", ".join(EXP_TIERS.keys()))

    # проверки
    coll = user.get("collected", [])
    if tank_name not in coll:
        return await update.message.reply_text("❌ У вас нет такого танка.")

    # лимит активных походов
    exp = ensure_expeditions(user)
    if len(exp["active"]) >= EXP_MAX_ACTIVE:
        return await update.message.reply_text("❌ Достигнут лимит активных походов.")

    # нельзя отправлять танк, который уже в походе
    for rec in exp["active"].values():
        if rec.get("tank") == tank_name:
            return await update.message.reply_text("❌ Этот танк уже в походе.")

    # запрет некоторых танков (опционально)
    tank_obj = next((t for t in tanks if t["name"] == tank_name), None)
    if not tank_obj:
        return await update.message.reply_text("⚠️ Танк не найден.")
    if not exp_can_send_tank(tank_obj):
        return await update.message.reply_text("⚠️ Этот танк нельзя отправлять в поход.")

    cfg = EXP_TIERS[tier_key]
    eid = exp_make_id()
    start = time.time()
    end = start + cfg["hours"] * 3600

    exp["active"][eid] = {
        "id": eid,
        "tank": tank_name,
        "tier": tier_key,
        "start": int(start),
        "end": int(end),
    }
    save_user(uid, user)

    await update.message.reply_text(
        f"🧭 Поход начат!\n"
        f"🚜 {h(tank_name)} • {tier_key}\n"
        f"⏳ Вернётся через: <b>{fmt_hms(end - start)}</b>\n"
        f"Забрать награду: /exp_claim {eid}",
        parse_mode="HTML"
    )

async def cmd_exp_claim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    exp = ensure_expeditions(user)
    act = exp.get("active", {})

    if not context.args:
        return await update.message.reply_text("Использование: /exp_claim <id|all>")

    arg = context.args[0].strip().lower()
    ids = []
    if arg == "all":
        ids = list(act.keys())
    else:
        ids = [arg] if arg in act else []

    if not ids:
        return await update.message.reply_text("❌ Неверный id похода или он уже забран.")

    now = time.time()
    total_pts = 0
    lines = []
    for eid in ids:
        rec = act.get(eid)
        if not rec:
            continue
        # ещё не вернулся?
        if now < rec["end"]:
            left = int(rec["end"] - now)
            lines.append(f"• #{eid} — {h(rec['tank'])} ещё в пути ({fmt_hms(left)})")
            continue

        tier = rec["tier"]
        cfg = EXP_TIERS.get(tier, {"reward": (100, 200), "loss": 0.01})
        tank_name = rec["tank"]
        tank_obj = next((t for t in tanks if t["name"] == tank_name), {})
        rarity = tank_obj.get("rarity", "common")

        # итог: шанс пропажи
        risk = cfg["loss"] * EXP_RARITY_RISK.get(rarity, 1.0)
        lost = (random.random() < risk)

        reward = 0
        if not lost:
            mn, mx = cfg["reward"]
            reward = random.randint(mn, mx)
            user["points"] = user.get("points", 0) + reward
            total_pts += reward
            lines.append(f"✅ #{eid} — {h(tank_name)} вернулся. Награда: +{reward} баллов.")
        else:
            # потеря танка
            try:
                coll = user.get("collected", [])
                if tank_name in coll:
                    coll.remove(tank_name)
                lines.append(f"💥 #{eid} — {h(tank_name)} <b>пропал</b> в походе…")
            except Exception:
                lines.append(f"💥 #{eid} — {h(tank_name)} пропал.")

        # переносим в лог
        exp["log"].insert(0, {
            "id": rec["id"],
            "tank": tank_name,
            "tier": tier,
            "start": rec["start"],
            "end": rec["end"],
            "result": "lost" if lost else "ok",
            "reward": reward,
        })
        # удаляем из активных
        act.pop(eid, None)

    save_user(uid, user)

    if not lines:
        return await update.message.reply_text("ℹ️ Не найдено походов, готовых к выдаче.")
    lines.append(f"\n💰 Сумма наград: <b>{total_pts}</b>")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")
async def cmd_exp_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    if not context.args:
        return await update.message.reply_text("Использование: /exp_cancel <id>")

    eid = context.args[0].strip()
    exp = ensure_expeditions(user)
    act = exp.get("active", {})
    rec = act.get(eid)
    if not rec:
        return await update.message.reply_text("❌ Поход не найден.")

    # просто отменяем, без наград/потерь
    act.pop(eid, None)
    save_user(uid, user)
    await update.message.reply_text(f"🛑 Поход #{eid} с танком {h(rec['tank'])} отменён.", parse_mode="HTML")


# === USER AUCTIONS ===
USER_AUCTIONS_FILE = "user_auctions.json"
USER_AUCTION_FEE = 0.10           # 10% «сгорает»
USER_AUCTION_MIN_STEP = 50        # минимальный шаг ставки (можешь изменить)

def load_user_auctions():
    data = load_file(USER_AUCTIONS_FILE)
    if not data:
        data = {"next_id": 1, "auctions": {}}
    if "next_id" not in data:
        data["next_id"] = 1
    if "auctions" not in data:
        data["auctions"] = {}
    return data

def save_user_auctions(data):
    save_file(USER_AUCTIONS_FILE, data)

from datetime import timedelta

def _user_auction_brief(a):
    # Вспомогательная строка статуса
    left = max(0, int(a["end_time"] - time.time()))
    timer = str(timedelta(seconds=left))
    top = a.get("highest_bid", 0)
    return f"#{a['id']} • {a['tank_name']} • Топ: {top} • До конца: {timer}"

def _get_top_bids_desc(bids, users, limit=3):
    if not bids:
        return "—"
    parts = []
    for i, (uid, amount) in enumerate(sorted(bids.items(), key=lambda x: x[1], reverse=True)[:limit], 1):
        uname = users.get(uid, {}).get("username", "??")
        parts.append(f"{i}. @{uname} — {amount}")
    return "\n".join(parts)

async def finalize_user_auction(app, aid: str):
    data = load_user_auctions()
    auc = data["auctions"].get(str(aid))
    if not auc or not auc.get("active"):
        return False

    now = time.time()
    if now < auc["end_time"]:
        return False

    auc["active"] = False  # закрываем
    save_user_auctions(data)

    owner = get_user(auc["owner_id"])
    if not owner:
        # хозяин не найден — просто отменяем
        try:
            await app.bot.send_message(auc["owner_id"], f"❌ Ваш пользовательский аукцион #{auc['id']} отменён: владелец не найден.")
        except:
            pass
        return True

    # Проверяем, что владелец всё ещё имеет танк
    if auc["tank_name"] not in owner.get("collected", []):
        try:
            await app.bot.send_message(owner["user_id"], f"❌ Аукцион #{auc['id']} отменён — танк больше не в вашей коллекции.")
        except:
            pass
        return True

    bids = auc.get("bids", {})
    if not bids:
        # Нет ставок
        try:
            await app.bot.send_message(owner["user_id"], f"😕 Аукцион #{auc['id']} завершён без ставок.")
        except:
            pass
        return True

    # Определяем победителя среди тех, у кого достаточно очков сейчас
    sorted_bidders = sorted(bids.items(), key=lambda x: x[1], reverse=True)
    winner_id = None
    winner_bid = 0
    for uid, amount in sorted_bidders:
        u = get_user(uid)
        if u and user_available_points(u) >= int(amount) and uid != owner["user_id"]:
            winner_id = uid
            winner_bid = int(amount)
            break

    if not winner_id:
        # Никто не может оплатить
        try:
            await app.bot.send_message(owner["user_id"], f"😕 Аукцион #{auc['id']} завершён: ни у кого нет достаточных средств.")
        except:
            pass
        return True

    winner = get_user(winner_id)

    # Списываем с победителя
    winner["points"] -= winner_bid

    # Начисляем владельцу 90%
    owner_gain = int(winner_bid * (1 - USER_AUCTION_FEE))
    owner["points"] += owner_gain

    # Передаём танк
    if auc["tank_name"] in owner.get("collected", []):
        owner["collected"].remove(auc["tank_name"])
    if auc["tank_name"] not in winner.get("collected", []):
        winner.setdefault("collected", []).append(auc["tank_name"])

    save_user(owner["user_id"], owner)
    save_user(winner["user_id"], winner)

    # Сообщения
    try:
        await app.bot.send_message(
            owner["user_id"],
            f"🏁 Ваш пользовательский аукцион #{auc['id']} завершён!\n"
            f"Победитель: @{winner['username']}\n"
            f"Ставка: {winner_bid}\n"
            f"Зачислено вам: {owner_gain} (10% комиссия сгорела)\n"
            f"Передан танк: {auc['tank_name']}"
        )
    except:
        pass

    try:
        await app.bot.send_message(
            winner["user_id"],
            f"🎉 Вы победили в пользовательском аукционе #{auc['id']}!\n"
            f"Танк: {auc['tank_name']}\n"
            f"Ставка: {winner_bid}\n"
            f"Танк добавлен в вашу коллекцию."
        )
    except:
        pass

    return True

# /uauc_start <название танка> <стартовая цена>
# /uauc — список активных пользовательских аукционов
async def cmd_uauc_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала используйте /tank для создания профиля.")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Пример: /uauc_start Tiger 1000\n(последний аргумент — стартовая цена)")
        return

    try:
        start_price = int(context.args[-1])
        if start_price <= 0:
            raise ValueError
    except:
        await update.message.reply_text("❗ Стартовая цена должна быть положительным числом.")
        return

    tank_name = " ".join(context.args[:-1]).strip()
    tank_obj = next((t for t in tanks if t["name"].lower() == tank_name.lower()), None)
    if not tank_obj:
        await update.message.reply_text("❌ Такой танк не найден.")
        return

    if tank_obj["name"] not in user.get("collected", []):
        await update.message.reply_text("❌ У вас нет этого танка в коллекции.")
        return

    # запрет временного танка
    try:
        if _is_temp_tank(user, tank_obj["name"]) or tank_obj["name"] == SPEC_TANK_NAME:
            await update.message.reply_text("❌ Временный танк нельзя выставлять на аукцион.")
            return
    except Exception:
        pass

    if not can_give_tank(user, tank_obj["name"]):
        await update.message.reply_text("❌ Вы не можете выставить этот танк — это единственный этой редкости у вас.")
        return

    data = load_user_auctions()
    aid = str(data["next_id"])
    data["next_id"] += 1

    now = time.time()
    end_time = now + AUCTION_DURATION

    data["auctions"][aid] = {
        "id": int(aid),
        "owner_id": uid,
        "tank_name": tank_obj["name"],
        "start_price": start_price,
        "highest_bid": 0,
        "highest_bidder": None,
        "bids": {},
        "start_time": now,
        "end_time": end_time,
        "active": True
    }
    save_user_auctions(data)

    await update.message.reply_text(
        f"✅ Пользовательский аукцион #{aid} создан!\n"
        f"Танк: {tank_obj['name']} {RARITY_EMOJIS.get(tank_obj.get('rarity',''), '')}\n"
        f"Стартовая цена: {start_price}\n"
        f"⏳ Время: 10 минут (сбрасывается при перебитии)\n\n"
        f"Сделать ставку: /uauc_bid {aid} <сумма>\n"
        f"Все аукционы: /uauc"
    )

async def cmd_uauc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        link = f"https://t.me/{context.bot.username}?start=uauc"
        await update.message.reply_text("🔒 Список пользовательских аукционов доступен только в ЛС.\n" f"Откройте здесь: {link}")
        return

    data = load_user_auctions()
    auctions = [a for a in data["auctions"].values() if a.get("active")]
    if not auctions:
        await update.message.reply_text("📭 Сейчас нет активных пользовательских аукционов.")
        return

    users = load_user_data()
    lines = ["🏷 <b>Пользовательские аукционы</b>:\n"]
    for a in sorted(auctions, key=lambda x: x["end_time"]):
        owner = users.get(a["owner_id"], {})
        owner_name = owner.get("username", "??")
        top = a.get("highest_bid", 0)
        leader = users.get(a.get("highest_bidder", ""), {})
        leader_name = leader.get("username", "—") if a.get("highest_bidder") else "—"
        left = max(0, int(a["end_time"] - time.time()))
        lines.append(
            f"#{a['id']} • <b>{a['tank_name']}</b> "
            f"({RARITY_EMOJIS.get(next((t['rarity'] for t in tanks if t['name']==a['tank_name']), ''), '')})\n"
            f"👤 Владелец: @{owner_name}\n"
            f"💰 Текущая ставка: <b>{top}</b> (лидер: @{leader_name})\n"
            f"⏳ До конца: <b>{str(timedelta(seconds=left))}</b>\n"
            f"Ставить: <code>/uauc_bid {a['id']} сумма</code>\n"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")
    
# /uauc_bid <id> <amount> — сделать ставку
async def cmd_uauc_bid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала используйте /tank.")
        return

    if len(context.args) != 2:
        await update.message.reply_text("Использование: /uauc_bid <id> <сумма>")
        return

    aid_str, amount_str = context.args
    if not aid_str.isdigit():
        await update.message.reply_text("❌ Неверный ID аукциона.")
        return

    try:
        amount = int(amount_str)
        if amount <= 0:
            raise ValueError
    except:
        await update.message.reply_text("❌ Сумма должна быть положительным числом.")
        return

    data = load_user_auctions()
    auc = data["auctions"].get(aid_str)
    if not auc or not auc.get("active"):
        await update.message.reply_text("⏳ Этот аукцион не активен или не найден.")
        return

    now = time.time()
    if now >= auc["end_time"] - 2:
        await update.message.reply_text("⏳ Аукцион завершён или вот-вот завершится.")
        return

    # Нельзя ставить на свой аукцион
    if auc["owner_id"] == uid:
        await update.message.reply_text("🙃 Нельзя ставить на собственный аукцион.")
        return

    # Проверяем минимальную ставку и шаг
    min_required = max(auc["start_price"], auc.get("highest_bid", 0) + USER_AUCTION_MIN_STEP if auc.get("highest_bid", 0) > 0 else auc["start_price"])
    if amount < min_required:
        await update.message.reply_text(f"❗ Ставка должна быть ≥ {min_required}. Шаг: {USER_AUCTION_MIN_STEP}.")
        return

    # Проверка средств (как в обычном аукционе — без «заморозки», но требуем наличие)
    if user.get("points", 0) < amount:
        await update.message.reply_text("💸 Недостаточно баллов для такой ставки.")
        return

    # Применяем ставку
    auc["highest_bid"] = amount
    auc["highest_bidder"] = uid
    auc.setdefault("bids", {})[uid] = amount
    auc["end_time"] = time.time() + AUCTION_DURATION  # сброс таймера на 10 минут
    data["auctions"][aid_str] = auc
    save_user_auctions(data)

    await update.message.reply_text(
        f"✅ Ставка {amount} принята! Таймер аукциона #{aid_str} сброшен на 10 минут."
    )

# /uauc_cancel <id> — владелец может отменить до первой ставки
async def cmd_uauc_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    if len(context.args) != 1 or not context.args[0].isdigit():
        await update.message.reply_text("Использование: /uauc_cancel <id>")
        return

    aid_str = context.args[0]
    data = load_user_auctions()
    auc = data["auctions"].get(aid_str)
    if not auc or not auc.get("active"):
        await update.message.reply_text("❌ Аукцион не найден или уже завершён.")
        return

    if auc["owner_id"] != uid:
        await update.message.reply_text("⛔ Только владелец может отменить свой аукцион.")
        return

    if auc.get("bids"):
        await update.message.reply_text("🚫 Нельзя отменить аукцион после появления ставок.")
        return

    auc["active"] = False
    save_user_auctions(data)
    await update.message.reply_text(f"🗑 Пользовательский аукцион #{aid_str} отменён.")

async def user_auction_watcher(app):
    print("[USER_AUCTION] Фоновая задача запущена")
    while True:
        try:
            data = load_user_auctions()
            for aid, auc in list(data["auctions"].items()):
                if auc.get("active") and time.time() >= auc.get("end_time", 0):
                    # Закрываем и финализируем
                    await finalize_user_auction(app, aid)
                    # Сохраним флаг «не активен» уже проставлен внутри финализации
            await asyncio.sleep(5)
        except Exception as e:
            print(f"[USER_AUCTION ERROR] {e}")
            await asyncio.sleep(5)

# === EXCLUSIVE (для Премиум-пасса) ===
RARITY_EMOJIS["exclusive"] = "🧿 Эксклюзив"
RARITY_POINTS["exclusive"] = 0          # очки за выпадение не даём
RARITY_WEIGHTS["exclusive"] = 0         # не выпадает в /tank

# Эксклюзивный танк Премиум-пасса (замени image на свой file_id при желании)
EXCLUSIVE_TANK = {
    "name": "T‑99 «Призрак»",
    "description": (
        "Экспериментальный «невидимый» ОБТ: термокамуфляж, пассивный РЛ‑профиль, лазерная ПТУР и активная защита «Штором». "
        "В игре: минимальный шанс промаха и повышенный крит по уязвимым зонам."
    ),
    "rarity": "exclusive",
    # замените на свой Telegram file_id (рекомендуется) или стабильный URL:
    "image": "https://i.imgur.com/your_exclusive2.jpg"
}

# Добавим в пул танков, если ещё не добавлен
if not any(t.get("name") == EXCLUSIVE_TANK["name"] for t in tanks):
    tanks.append(EXCLUSIVE_TANK)

async def cmd_give_passplus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может выдавать Батл Пасс+.")
        return
    if len(context.args) < 1:
        await update.message.reply_text("Используй: /give_passplus <user_id или @username>")
        return

    target = context.args[0]
    users = load_user_data()
    user = None
    if target.isdigit():
        user = users.get(str(target))
    elif target.startswith("@"):
        username = target[1:].lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break
    else:
        username = target.lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break

    if not user:
        await update.message.reply_text("❌ Пользователь не найден.")
        return

    user["passplus"] = True
    save_user(user["user_id"], user)
    await update.message.reply_text(
        f"✅ Батл Пасс+ выдан пользователю @{user['username']}!"
    )
    try:
        await context.bot.send_message(
            chat_id=user["user_id"],
            text="🎟️ Вам выдан Батл Пасс+! Теперь вы можете получать премиум-награды в /pass.",
            parse_mode="HTML"
        )
    except:
        pass

def has_passplus(user):
    return user.get("passplus", False)
import random

async def start_auction(context, tank=None, admin=False):
    # Выбрать случайный танк, если не задан
    if not tank:
        tank = random.choice(tanks)
    auction = {
        "tank": tank,
        "start_time": time.time(),
        "end_time": time.time() + AUCTION_DURATION,
        "highest_bid": 0,
        "highest_bidder": None,
        "bids": {},
        "active": True,
        "admin": admin
    }
    save_auction(auction)

    text = (
        f"{'👑 <b>Админский аукцион!</b>' if admin else '🏆 <b>Аукцион!</b>'}\n"
        f"На кону: <b>{tank['name']}</b> {RARITY_EMOJIS.get(tank['rarity'], '')}\n"
        f"💰 Делайте ставки поинтами!\n"
        f"⏳ Время: 10 минут\n"
        f"Ставка перебита? Таймер сбрасывается!\n"
        f"Победитель получит танк в коллекцию!"
    )
    chats = load_auction_chats()
    for chat_id in chats:
        try:
            await context.bot.send_message(chat_id=int(chat_id), text=text, parse_mode="HTML")
        except Exception as e:
            print(f"[Аукцион] Не удалось отправить в {chat_id}: {e}")

def save_manual_auction(data):
    save_file("manual_auction.json", data)

def load_manual_auction():
    return load_file("manual_auction.json")

async def cmd_manual_auction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может запускать ручной аукцион.")
        return

    if not context.args:
        await update.message.reply_text("Используй: /manual_auction <название танка>")
        return

    name = " ".join(context.args)
    tank = next((t for t in tanks if t["name"].lower() == name.lower()), None)
    if not tank:
        await update.message.reply_text("❌ Танк не найден.")
        return

    now = time.time()
    auction = {
        "tank": tank,
        "start_time": now,
        "end_time": now + AUCTION_DURATION,
        "highest_bid": 0,
        "highest_bidder": None,
        "bids": {},
        "active": True
    }
    save_manual_auction(auction)
    msg = (
        f"🏆 <b>Тайный аукцион!</b>\n"
        f"На кону: <b>{tank['name']}</b> {RARITY_EMOJIS.get(tank['rarity'], '')}\n"
        f"{tank['description']}\n\n"
        f"Сделать ставку: <code>/manual_bid сумма</code>\n"
        f"⏳ Время: 10 минут"
    )
    for chat_id in load_auction_chats():
        try:
            await context.bot.send_message(int(chat_id), msg, parse_mode="HTML")
        except Exception as e:
            print(f"[Ручной аукцион] Не удалось отправить в {chat_id}: {e}")
    await update.message.reply_text("✅ Ручной аукцион запущен!")

async def cmd_start_auction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может запускать аукцион.")
        return

    tank = None
    if context.args:
        name = " ".join(context.args)
        tank = next((t for t in tanks if t["name"].lower() == name.lower()), None)
        if not tank:
            await update.message.reply_text("❌ Танк не найден.")
            return
    await start_auction(context, tank=tank, admin=True)
    await update.message.reply_text("✅ Аукцион запущен!")
    
async def cmd_auc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    auction = load_auction()  # или load_manual_auction() для ручного аукциона
    now = time.time()
    if not auction.get("active") or now >= auction.get("end_time", 0):
        await update.message.reply_text("🏆 Сейчас нет активного аукциона.")
        return

    tank = auction["tank"]
    name = tank["name"]
    desc = tank["description"]
    emoji = RARITY_EMOJIS.get(tank["rarity"], "❓")
    image = tank["image"]
    end_time = auction["end_time"]
    timer = max(0, int(end_time - now))
    timer_str = str(timedelta(seconds=timer))

    # Топ ставок
    bids = auction.get("bids", {})
    if not bids:
        bids_text = "Пока никто не сделал ставку."
    else:
        users = load_user_data()
        sorted_bids = sorted(bids.items(), key=lambda x: x[1], reverse=True)
        bids_text = "<b>Топ ставок:</b>\n"
        for i, (uid, amount) in enumerate(sorted_bids, 1):
            username = users.get(uid, {}).get("username", "??")
            bids_text += f"{i}. @{username} — <b>{amount}</b> поинтов\n"

    msg = (
        f"🏆 <b>Аукцион!</b>\n"
        f"Танк: <b>{name}</b> {emoji}\n"
        f"{desc}\n\n"
        f"⏳ До конца: <b>{timer_str}</b>\n"
        f"{bids_text}\n\n"
        f"Сделать ставку: <code>/bid сумма</code>"
    )

    try:
        await update.message.reply_photo(
            photo=image,
            caption=msg,
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"[AUC PHOTO ERROR] {e}")
        await update.message.reply_text(msg, parse_mode="HTML")
async def cmd_event(update: Update, context: ContextTypes.DEFAULT_TYPE):
    boss = load_boss()
    now = time.time()
    if boss["state"] == "sleeping":
        wake_time = boss["last_reset"] + BOSS_SLEEP_TIME
        boss_timer = max(0, int(wake_time - now))
        boss_status = f"😴 Босс спит. Пробуждение через: {str(timedelta(seconds=boss_timer))}. Команда /bossinfo"
    else:
        end_time = boss["last_reset"] + BOSS_ALIVE_TIME
        boss_timer = max(0, int(end_time - now))
        boss_status = f"💀 Босс в бою! Уйдёт в спячку через: {str(timedelta(seconds=boss_timer))}. Команда /bossinfo"

    vote = load_daily_vote()
    now_dt = datetime.datetime.now()
    today = now_dt.date().isoformat()
    next_day = (now_dt + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    vote_timer = int((next_day - now_dt).total_seconds())
    vote_status = f"🗳 Новое голосование через: {str(timedelta(seconds=vote_timer))}. Команда /votestatus"

    auction = load_auction()
    if auction.get("active"):
        auction_timer = max(0, int(auction["end_time"] - time.time()))
        auction_status = f"🏆 Аукцион завершится через: {str(timedelta(seconds=auction_timer))}. Команда /auc"
    else:
        auction_status = "🏆 Сейчас нет активного аукциона."

    msg = f"{boss_status}\n{vote_status}\n{auction_status}"
    await update.message.reply_text(msg)

async def cmd_bid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    auction = load_auction()
    remember_auction_chat(update.effective_chat.id)

    now = time.time()
    # Не даём делать ставку, если до конца аукциона < 2 сек
    if not auction.get("active") or now >= auction.get("end_time", 0) - 2:
        await update.message.reply_text("⏳ Сейчас нет активного аукциона или аукцион вот-вот завершится.")
        return

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Используй: /bid <сумма>")
        return

    amount = int(context.args[0])
    if user["points"] < amount:
        await update.message.reply_text("❌ Недостаточно поинтов.")
        return

    if amount <= auction["highest_bid"]:
        await update.message.reply_text(f"❗ Ставка должна быть выше текущей ({auction['highest_bid']}).")
        return

    auction["highest_bid"] = amount
    auction["highest_bidder"] = uid
    auction["bids"][uid] = amount
    auction["end_time"] = time.time() + AUCTION_DURATION  # сброс таймера
    auction["active"] = True
    save_auction(auction)

    # Проверяем, что ставка сохранилась
    auction_check = load_auction()
    if auction_check["highest_bidder"] != uid:
        await update.message.reply_text("❗ Ваша ставка не засчиталась, попробуйте ещё раз.")
        return

    await update.message.reply_text(f"✅ Ваша ставка {amount} поинтов принята! Таймер сброшен на 10 минут.")

async def finish_auction(app):
    auction = load_auction()
    now = time.time()
    if not auction.get("active") or now < auction.get("end_time", 0):
        return False

    auction["active"] = False
    save_auction(auction)

    chats = load_auction_chats()
    bids = auction.get("bids", {}) or {}
    tank_name = auction.get("tank", {}).get("name")

    if not bids:
        text = "😕 Аукцион завершён без победителя."
        for chat_id in chats:
            try: await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
            except Exception as e: print(f"[АУКЦИОН] Не удалось отправить в {chat_id}: {e}")
        return True

    # сортируем по ставке
    sorted_bidders = sorted(bids.items(), key=lambda x: x[1], reverse=True)
    winner_id = None
    winner_bid = 0

    # ищем первого, у кого ХВАТИТ (points+bank)
    for uid, amount in sorted_bidders:
        u = get_user(uid)
        if not u:
            continue
        if user_available_points(u) >= int(amount):
            winner_id = uid
            winner_bid = int(amount)
            break

    if not winner_id:
        text = "😕 Аукцион завершён: ни у кого из участников не хватило средств для оплаты."
        for chat_id in chats:
            try: await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
            except Exception as e: print(f"[АУКЦИОН] Не удалось отправить в {chat_id}: {e}")
        return True

    winner = get_user(winner_id)
    # Списываем оплату с points+bank
    if not charge_user_from_available(winner, winner_bid):
        # Страховка: не должно сюда дойти после проверки, но на всякий
        text = "😕 Аукцион завершён: победитель не смог оплатить."
        for chat_id in chats:
            try: await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
            except Exception as e: print(f"[АУКЦИОН] Не удалось отправить в {chat_id}: {e}")
        return True

    # Выдаём танк
    if tank_name and tank_name not in winner.get("collected", []):
        winner.setdefault("collected", []).append(tank_name)
    save_user(winner["user_id"], winner)

    # Итог
    text = (
        f"🏅 Победитель аукциона: @{winner.get('username','?')}!\n"
        f"Танк <b>{h(tank_name)}</b> добавлен в коллекцию!\n"
        f"💳 Списано: <b>{winner_bid}</b>"
    )
    for chat_id in chats:
        try: await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
        except Exception as e: print(f"[АУКЦИОН] Не удалось отправить в {chat_id}: {e}")
    return True

async def cmd_manual_bid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    auction = load_manual_auction()
    now = time.time()
    if not auction.get("active") or now >= auction.get("end_time", 0):
        await update.message.reply_text("⏳ Сейчас нет активного ручного аукциона.")
        return

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Используй: /manual_bid <сумма>")
        return

    amount = int(context.args[0])
    if user["points"] < amount:
        await update.message.reply_text("❌ Недостаточно поинтов.")
        return

    if amount <= auction["highest_bid"]:
        await update.message.reply_text(f"❗ Ставка должна быть выше текущей ({auction['highest_bid']}).")
        return

    auction["highest_bid"] = amount
    auction["highest_bidder"] = uid
    auction["bids"][uid] = amount
    auction["end_time"] = time.time() + AUCTION_DURATION  # сброс таймера
    auction["active"] = True
    save_manual_auction(auction)

    await update.message.reply_text(f"✅ Ваша ставка {amount} поинтов принята! Таймер сброшен на 10 минут.")


async def manual_auction_watcher(app):
    print("[MANUAL_AUCTION] Фоновая задача стартовала!")
    while True:
        try:
            auction = load_manual_auction()
            now = time.time()
            if auction.get("active") and now >= auction.get("end_time", 0):
                auction["active"] = False
                save_manual_auction(auction)
                chats = load_auction_chats()

                bids = auction.get("bids", {}) or {}
                tank_name = auction.get("tank", {}).get("name")

                if not bids:
                    text = "😕 Ручной аукцион завершён без победителя."
                    for chat_id in chats:
                        try: await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
                        except Exception as e: print(f"[MANUAL_AUCTION] Не удалось отправить в {chat_id}: {e}")
                    continue

                sorted_bidders = sorted(bids.items(), key=lambda x: x[1], reverse=True)
                winner_id, winner_bid = None, 0
                for uid, amount in sorted_bidders:
                    u = get_user(uid)
                    if u and user_available_points(u) >= int(amount):
                        winner_id, winner_bid = uid, int(amount)
                        break

                if not winner_id:
                    text = "😕 Ручной аукцион завершён: ни у кого нет средств для оплаты."
                    for chat_id in chats:
                        try: await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
                        except Exception as e: print(f"[MANUAL_AUCTION] Не удалось отправить в {chat_id}: {e}")
                    continue

                winner = get_user(winner_id)
                if charge_user_from_available(winner, winner_bid):
                    # выдаём танк
                    if tank_name and tank_name not in winner.get("collected", []):
                        winner.setdefault("collected", []).append(tank_name)
                    save_user(winner["user_id"], winner)
                    text = (
                        f"🏁 Тайный аукцион завершён!\n"
                        f"Победитель: @{winner.get('username','?')}\n"
                        f"Ставка: {winner_bid}\n"
                        f"Танк: <b>{h(tank_name)}</b>"
                    )
                else:
                    text = "😕 Ручной аукцион завершён: победитель не смог оплатить."

                for chat_id in chats:
                    try: await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
                    except Exception as e: print(f"[MANUAL_AUCTION] Не удалось отправить в {chat_id}: {e}")
        except Exception as e:
            print(f"[MANUAL_AUCTION ERROR] {e}")
        await asyncio.sleep(5)

async def cmd_bank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("Сначала напишите /tank")

    user = update_bank_for_user(user)
    save_user(uid, user)

    bal = int(user.get("bank", {}).get("amount", 0))
    await update.message.reply_text(
        f"🏦 <b>Ваш счёт в банке:</b>\n"
        f"💰 Вложено: <b>{bal}</b> очков\n"
        f"📈 Проценты начисляются каждый день (+10%)\n\n"
        f"Пополнить: <code>/bank_deposit 250</code>\n"
        f"Снять: <code>/bank_withdraw 250</code> или <code>/bank_withdraw all</code>",
        parse_mode="HTML"
    )


async def cmd_bank_deposit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not user:
        return await update.message.reply_text("Сначала используйте /tank")

    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Используй: /bank_deposit 100")

    amount = int(context.args[0])
    if amount <= 0:
        return await update.message.reply_text("❌ Сумма должна быть больше 0.")
    if user.get("points", 0) < amount:
        return await update.message.reply_text("❌ Недостаточно баллов.")

    user = update_bank_for_user(user)
    user["points"] -= amount
    bank = user.setdefault("bank", {"amount": 0, "last_update": 0})
    bank["amount"] = int(bank.get("amount", 0)) + amount
    bank["last_update"] = time.time()
    save_user(uid, user)

    await update.message.reply_text(
        f"💰 Вы внесли <b>{amount}</b> в банк. Начисление процентов началось.",
        parse_mode="HTML"
    )


async def cmd_bank_withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Снять либо всю сумму (/bank_withdraw all), либо конкретную часть (/bank_withdraw 250).
    """
    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not user:
        return await update.message.reply_text("Сначала используйте /tank")

    # Обновим проценты перед операцией
    user = update_bank_for_user(user)
    save_user(uid, user)

    bank = user.get("bank", {"amount": 0, "last_update": 0})
    available = int(bank.get("amount", 0))

    if available <= 0:
        return await update.message.reply_text("❌ У вас нет баллов в банке.")

    # По умолчанию снимаем всё
    to_withdraw = available

    if context.args:
        arg = context.args[0].lower()
        if arg not in ("all", "всё", "все"):
            if not arg.isdigit():
                return await update.message.reply_text("Используйте: /bank_withdraw <сумма> или /bank_withdraw all")
            to_withdraw = int(arg)
            if to_withdraw <= 0:
                return await update.message.reply_text("❌ Сумма должна быть больше 0.")
            if to_withdraw > available:
                return await update.message.reply_text(f"❌ Недостаточно средств в банке. Доступно: {available}.")

    # Выплата указанной суммы
    user["points"] = int(user.get("points", 0)) + to_withdraw
    user["bank"]["amount"] = available - to_withdraw
    if user["bank"]["amount"] == 0:
        # если вывели всё — обнулим таймер начисления
        user["bank"]["last_update"] = 0

    save_user(uid, user)

    await update.message.reply_text(
        f"✅ Вы сняли <b>{to_withdraw}</b> баллов.\n"
        f"🏦 Остаток в банке: <b>{user['bank']['amount']}</b>",
        parse_mode="HTML"
    )

from datetime import timedelta

async def cmd_bank_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала /tank.")
        return

    bank = user.get("bank", {})
    last_update = bank.get("last_update", 0)
    amount = bank.get("amount", 0)

    if amount <= 0:
        await update.message.reply_text("🏦 В банке нет средств.")
        return

    now = time.time()
    elapsed = now - last_update
    cooldown = 86400  # 24 часа

    if elapsed >= cooldown:
        await update.message.reply_text("🏦 Проценты уже начислены или готовы к начислению.")
        return

    left = cooldown - elapsed
    left_td = timedelta(seconds=int(left))

    await update.message.reply_text(
        f"🏦 До следующего начисления процентов осталось: <b>{str(left_td)}</b>.\n"
        f"Текущий баланс в банке: <b>{amount}</b> очков.",
        parse_mode="HTML"
    )

import time

async def cmd_give_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id

    # Только для владельца бота
    if uid != OWNER_ID:
        await update.message.reply_text("❌ Только создатель бота может выдавать премиум.")
        return

    if len(context.args) != 2:
        await update.message.reply_text("❗ Использование:\n/give_premium <user_id> <дней>")
        return

    try:
        target_id = str(int(context.args[0]))
        days = int(context.args[1])

        if days <= 0:
            await update.message.reply_text("⚠️ Кол-во дней должно быть больше 0.")
            return

        users = load_user_data()

        if target_id not in users:
            await update.message.reply_text("❌ Пользователь не найден.")
            return

        now = time.time()
        user = users[target_id]
        current = user.get("premium_until", 0)

        # Если премиум уже активен — продлеваем от текущего
        if current > now:
            new_end = current + days * 86400
        else:
            new_end = now + days * 86400

        user["premium_until"] = new_end
        save_user_data(users)

        until_str = time.strftime("%d.%m.%Y", time.localtime(new_end))

        await update.message.reply_text(
            f"👑 Премиум для пользователя {target_id} до <b>{until_str}</b>",
            parse_mode="HTML"
        )

    except Exception as e:
        await update.message.reply_text(
            f"❌ Ошибка: {e}\nПример:\n<code>/give_premium 123456789 7</code>",
            parse_mode="HTML"
        )

async def cmd_give_points(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    
    # Разрешено только владельцу бота
    if uid != OWNER_ID:
        await update.message.reply_text("❌ Только владелец может использовать эту команду.")
        return

    if len(context.args) != 2:
        await update.message.reply_text("❗ Использование: /give_points <user_id> <amount>")
        return

    target_id_str, amount_str = context.args

    try:
        target_id = str(int(target_id_str))
        amount = int(amount_str)

        if amount <= 0:
            await update.message.reply_text("📛 Сумма должна быть больше 0.")
            return

        users = load_user_data()

        if target_id not in users:
            await update.message.reply_text("❌ Пользователь не найден.")
            return

        users[target_id]["points"] += amount
        save_user_data(users)

        await update.message.reply_text(
            f"✅ Пользователю {target_id} добавлено {amount} баллов!"
        )

    except ValueError:
        await update.message.reply_text("🚫 Неверный формат. Должно быть число.")
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

async def cmd_delete_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("❌ Только владелец бота может удалять пользователей.")
        return

    if not context.args:
        await update.message.reply_text("✏️ Используй: /delete_user <user_id>")
        return

    uid = context.args[0]

    try:
        delete_user_completely(uid)
        await update.message.reply_text(f"✅ Пользователь {uid} полностью удалён.")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка при удалении: {e}")

MINE_REWARDS = [
    "❌", "❌", "❌", "❌",             # 4 × проигрыш
    "⚪", "⚪", "⚪",                   # 3 × 0.5
    "🟢",                             # 1 × 1
    "🔷",                             # 1 × 2
    "💎"                              # 1 × 5
]
MINE_VALUES = {
    "❌": 0,
    "⚪": 0.5,
    "🟢": 1,
    "🔷": 2,
    "💎": 5
}

import datetime as dt

async def cmd_daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    username = update.effective_user.username or update.effective_user.first_name

    if not user:
        await update.message.reply_text("⚠️ Сначала /tank для создания профиля.")
        return

    now_day = datetime.now().strftime("%Y-%m-%d")
    if user.get("daily_claimed") == now_day:
        await update.message.reply_text("🕒 Вы уже получали ежедневный бонус сегодня.")
    else:
        # 🎁 Выдаём очки только топ-10
        top_users = get_top_users(10)
        top_ids = [u["user_id"] for u in top_users]

        if uid not in top_ids:
            await update.message.reply_text("🔒 /daily доступен только топ-10 игрокам.")
            return

        reward = random.randint(25, 50)
        user["points"] += reward
        user["daily_claimed"] = now_day
        await update.message.reply_text(
            f"🎁 @{username}, вы получили <b>{reward}</b> очков за ежедневный вход!",
            parse_mode="HTML"
        )

    # 🎖 Префикс: взятие и снятие
    update_top_prefixes()

    save_user(uid, user)


from datetime import timedelta
import time
import platform
import psutil

def seconds_to_hms(seconds: int) -> str:
    """Форматирует число секунд в H:MM:SS безопасно."""
    return str(timedelta(seconds=max(0, int(seconds))))

async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Показывает статус бота/сервера:
    - всего игроков и активных за 12ч
    - CPU, RAM
    - аптайм системы
    """
    try:
        # Разрешить только в ЛС (по желанию оставь/убери блок)
        if update.effective_chat and update.effective_chat.type != "private":
            await update.message.reply_text("📩 Пожалуйста, используйте эту команду в личке.")
            return

        # Пользователи: всего и активные за последние 12ч
        users = load_user_data()
        total_users = len(users)
        now = time.time()
        active_12h = sum(1 for u in users.values() if now - u.get("last_active", 0) < 12 * 3600)

        # Системные метрики
        cpu = psutil.cpu_percent(interval=0.5)  # короткая выборка
        mem = psutil.virtual_memory()
        used_mb = mem.used // (1024 * 1024)
        total_mb = mem.total // (1024 * 1024)

        # Аптайм ОС
        try:
            boot_ts = psutil.boot_time()
            uptime_str = seconds_to_hms(int(time.time() - boot_ts))
        except Exception:
            uptime_str = "—"

        # Доп. информация о платформе
        os_info = f"{platform.system()} {platform.release()}"
        py_info = platform.python_version()

        text = (
            "📊 <b>Статус бота</b>\n\n"
            f"👥 Всего игроков: <b>{total_users}</b>\n"
            f"🟢 Активных за 12ч: <b>{active_12h}</b>\n\n"
            f"🧠 CPU: <b>{cpu}%</b>\n"
            f"💾 RAM: <b>{used_mb}/{total_mb} MB</b>\n"
            f"🕐 Аптайм системы: <b>{uptime_str}</b>\n\n"
            f"🐍 Python: <b>{py_info}</b>"
        )

        await update.message.reply_text(text, parse_mode="HTML")
    except Exception as e:
        # На случай, если нет error handler — покажем причину и залогируем
        try:
            await update.message.reply_text(f"❌ Ошибка: <code>{e}</code>", parse_mode="HTML")
        except Exception:
            pass
        print(f"[STATUS ERROR] {e}")
import random
import asyncio


from telegram import BotCommandScopeAllGroupChats, BotCommand

async def set_group_commands(app):
    commands = [
        BotCommand("tank", "Получить танк"),
        BotCommand("duel", "Сразиться с игроком"),
        BotCommand("shop", "Открыть магазин"),
        BotCommand("boss", "Атаковать босса"),
        BotCommand("points", "Мои баллы"),
        BotCommand("ranks", "Моя лига"),
    ]

    await app.bot.set_my_commands(commands, scope=BotCommandScopeAllGroupChats())



from random import choice, randint
import asyncio

SLOT_SYMBOLS = ["🌟", "💎", "💣", "❌ ", "🍋","🍒"]

def get_slot_multiplier(a, b, c):
    if a == b == c:
        return 5
    elif a == b or b == c or a == c:
        return 2
    return 0

import asyncio

# Вероятности для слотов (RTP можно подстроить)
BASE_SLOTS_P_TRIPLE = 0.001
BASE_SLOTS_P_PAIR   = 0.050
PREM_SLOTS_P_TRIPLE = 0.010
PREM_SLOTS_P_PAIR   = 0.100
ITEM_SLOTS_P_TRIPLE = 0.010
ITEM_SLOTS_P_PAIR   = 0.100

def spin_with_probs(symbols, p_triple: float, p_pair: float):
    r = random.random()
    if r < p_triple:
        s = random.choice(symbols)
        return [s, s, s]
    elif r < p_triple + p_pair:
        s = random.choice(symbols)
        other = random.choice([x for x in symbols if x != s])
        idx = random.randrange(3)
        res = [s, s, s]
        res[idx] = other
        return res
    else:
        return random.sample(symbols, 3)

def get_slots_probs(user):
    # 1) базовый источник
    if has_effect_flag(user, "slots_luck"):
        p3, p2 = ITEM_SLOTS_P_TRIPLE, ITEM_SLOTS_P_PAIR
    elif has_premium(user):
        p3, p2 = PREM_SLOTS_P_TRIPLE, PREM_SLOTS_P_PAIR
    else:
        p3, p2 = BASE_SLOTS_P_TRIPLE, BASE_SLOTS_P_PAIR

    # 2) бонусы командира (если есть)
    try:
        b = get_commander_bonuses(user)
    except Exception:
        b = {}
    p2 += float(b.get("slots_pair_bonus", 0.0))
    p3 += float(b.get("slots_triple_bonus", 0.0))

    # 3) капы (не даём уйти в мусор)
    p2 = max(0.0, min(0.98, p2))
    p3 = max(0.0, min(0.98, p3))
    # не даём сумме превысить 0.98 (оставляем ≥2% на “полностью разные”)
    s = p2 + p3
    if s > 0.98:
        k = 0.98 / s
        p2 *= k; p3 *= k

    return p3, p2

def adjust_probs_with_clan_bonus(user, p3: float, p2: float):
    """Добавляет к шансу пары весь бонус, к тройке — 30% бонуса. Кап — 0.98 суммарно."""
    try:
        bonus = get_clan_bonuses(user["user_id"]).get("slots_pair_bonus", 0.0)
    except Exception:
        bonus = 0.0
    if bonus > 0:
        p2 += bonus
        p3 += bonus * 0.3
        # кап по-отдельности
        p2 = min(0.98, p2); p3 = min(0.98, p3)
        # кап суммарный
        s = p2 + p3
        if s > 0.98:
            k = 0.98 / s
            p2 *= k; p3 *= k
    return p3, p2

async def start_slots_game(update: Update, context: ContextTypes.DEFAULT_TYPE, bet: int):
    uid = str(update.effective_user.id)
    user = get_user(uid)

    if user["points"] < bet:
        await update.message.reply_text("Недостаточно очков!")
        return

    user["points"] -= bet
    save_user(uid, user)

    spin_msg = await update.message.reply_text("🎰 | ▓ | ▓ | ▓ |\n⏳ Крутим барабаны...")

    # базовые вероятности (твоя функция)
    p3, p2 = get_slots_probs(user)
    # клановый бонус
    p3, p2 = adjust_probs_with_clan_bonus(user, p3, p2)

    finals = spin_with_probs(SLOT_SYMBOLS, p3, p2)
    mult = get_slot_multiplier(*finals)
    win = bet * mult

    result_text = f"🎰 | {finals[0]} | {finals[1]} | {finals[2]} |\n"
    if mult == 5:
        result_text += f"\n🎉 <b>ДЖЕКПОТ!</b> Вы выиграли: <b>{win}</b> очков (x5)"
        user["points"] += win
    elif mult == 2:
        result_text += f"\n🎉 Победа! Вы выиграли: <b>{win}</b> очков (x2)"
        user["points"] += win
    else:
        result_text += f"\n💥 Вы ничего не выиграли."

    save_user(uid, user)
    await spin_msg.edit_text(result_text, parse_mode="HTML")

    add_global_stat("casino_spent", bet, uid)
    if win > 0:
        add_global_stat("casino_won", win, uid)
    else:
        add_global_stat("casino_lost", bet, uid)

    try:
        check_mission(uid, "casino_play", 1)
    except Exception:
        pass

async def cmd_casino_slots(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    

    if not user:
        await update.message.reply_text("Сначала используйте /tank.")
        return

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Пример: /casino 5")
        return

    bet = int(context.args[0])

    if bet <= 0 or user["points"] < bet:
        await update.message.reply_text("Недостаточно очков или ставка некорректна.")
        return

    await start_slots_game(update, context, bet)
    check_mission(uid, "casino_play", 1)

async def cmd_casino_mines(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not user:
        await update.message.reply_text("Сначала используйте /tank.")
        return

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Пример: /casino_mines 25")
        return

    bet = int(context.args[0])
    if bet <= 0 or user["points"] < bet:
        await update.message.reply_text("Недостаточно баллов или ставка некорректна.")
        return

    # Сохраняем данные игры
    context.user_data[uid] = {
        "mines_bet": bet,
        "mines_field": random.sample(MINE_REWARDS, 9)
    }

    # Рисуем кнопки 3x3
    keyboard = []
    for i in range(0, 9, 3):
        row = [
            InlineKeyboardButton(str(i + j + 1), callback_data=f"mine_click:{i + j}")
            for j in range(3)
        ]
        keyboard.append(row)

    await update.message.reply_text(
        f"💣 Сапёр начат!\nСтавка: {bet} баллов.\nВыберите одну из 9 клеток:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )  # ⬅️ вот этой скобки не хватало!
    

async def mine_click_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)

    game = context.user_data.get(uid)
    
    # Проверка: есть ли активная игра
    if not game or "mines_field" not in game or "mines_bet" not in game:
        await query.message.edit_text("❌ Игра не найдена или устарела.")
        return

    # Проверка: сообщение должно содержать индекс клетки
    try:
        index = int(query.data.split(":")[1])
        symbol = game["mines_field"][index]
    except Exception as e:
        await query.message.edit_text("❌ Некорректная клетка.")
        print("[mine_click_handler] Ошибка индекса:", e)
        return

    bet = game["mines_bet"]
    mult = MINE_VALUES.get(symbol, 0)
    win = int(bet * mult)

    # Баланс-проверка
    if user["points"] < bet:
        await query.message.edit_text("💸 Недостаточно очков.")
        return

    user["points"] -= bet
    if win > 0:
        user["points"] += win
        text = f"{symbol} Победа! 🎉 Вы выиграли <b>{win}</b> очков (x{mult})"
    else:
        text = f"{symbol} 💥 Увы! Вы проиграли {bet} очков."

    # Удаляем активную игру
    del context.user_data[uid]
    save_user(uid, user)

    await query.message.edit_text(text, parse_mode="HTML")

async def cmd_casino_dice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not user:
        await update.message.reply_text("Сначала используйте /tank.")
        return

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Пример: /casino_dice 20")
        return

    bet = int(context.args[0])
    if bet <= 0 or user["points"] < bet:
        await update.message.reply_text("Недостаточно баллов или ставка некорректна.")
        return

    user["points"] -= bet
    save_user(uid, user)

    rolled = random.randint(1, 6)
    multiplier = {
        1: 0,
        2: 1,
        3: 1.5,
        4: 2,
        5: 3,
        6: 5
    }[rolled]

    text = f"🎲 Выпало число: <b>{rolled}</b>\n"

    if multiplier > 0:
        win = int(bet * multiplier)
        user["points"] += win
        save_user(uid, user)
        text += f"🎉 Победа! Вы выиграли <b>{win}</b> (x{multiplier})"
    else:
        text += f"💥 Увы, вы проиграли {bet} очков."

    await update.message.reply_text(text, parse_mode="HTML")



TOP_PREFIXES = {
    0: "👑 Чемпион",
    1: "🔥 Серебряный",
    2: "⭐ Бронзовый"
}

async def hourly_prefix_update():
    while True:
        print("[PREFIX] Обновление префиксов в топе...")

        users = load_user_data()
        top = get_top_users(10)  # Можно и больше

        top_ids = [u["user_id"] for u in top]

        # Назначаем новым лидерам
        for index, u in enumerate(top[:3]):
            uid = u["user_id"]
            user = users.get(uid)
            prefix = TOP_PREFIXES.get(index)
            if not user:
                continue

            user.setdefault("prefixes", [])
            if prefix not in user["prefixes"]:
                user["prefixes"].append(prefix)

            if user.get("prefix") not in TOP_PREFIXES.values():
                user["prefix"] = prefix  # установить префикс топа, если нет своего

            users[uid] = user

        # Стираем у тех, кто спал
        for uid, user in users.items():
            if not user:
                continue
            updated = False
            current_prefix = user.get("prefix")
            if current_prefix in TOP_PREFIXES.values() and user["user_id"] not in top_ids[:3]:
                user["prefix"] = ""  # сброс
                updated = True
            if "prefixes" in user:
                old_len = len(user["prefixes"])
                user["prefixes"] = [p for p in user["prefixes"] if p not in TOP_PREFIXES.values() or user["user_id"] in top_ids[:3]]
                if len(user["prefixes"]) != old_len:
                    updated = True
            if updated:
                users[uid] = user

        save_user_data(users)
        print("[PREFIX] Префиксы обновлены!")
        await asyncio.sleep(3600)  # ждем 1 час

async def cmd_pass(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)

    # гарантируем запись в БП
    init_battlepass_for_user(uid)
    data = load_battlepass()
    bp = data["users"].get(uid)
    if not bp:
        # крайне редкий случай, если файл БП пустился между вызовами
        init_battlepass_for_user(uid)
        data = load_battlepass()
        bp = data["users"][uid]

    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала используйте /tank для создания профиля.")
        return

    # дальше используйте user безопасно
    is_plus = bool(user.get("passplus"))
    level = int(context.args[0]) if context.args else bp["level"]
    level = max(1, min(level, 30))

    reward = PASS_REWARDS.get(level)
    premium_reward = PREMIUM_PASS_REWARDS.get(level)

    text = f"<b>🎟 Боевой Пропуск — Уровень {level}/30</b>\n"
    text += f"🏅 Текущий уровень: <b>{bp['level']}</b>\n"
    text += f"🔥 XP: <b>{bp['xp']}/{bp['level'] * 100 + 100}</b>\n\n"

    # Бесплатная награда
    if reward:
        text += "<b>🎁 Бесплатная награда:</b>\n"
        if reward["type"] == "points":
            text += f"• <b>{reward['amount']} баллов</b>\n"
        elif reward["type"] == "tank":
            text += f"• 🚜 Рандомный танк ({RARITY_EMOJIS.get(reward['rarity'], '❓')})\n"
        elif reward["type"] == "prefix":
            text += f"• 📛 Префикс: <b>{reward['name']}</b>\n"
    else:
        text += "• —\n"

    # Премиум-награда
    text += "<b>👑 Премиум-награда:</b>\n"
    if premium_reward:
        if is_plus:
            if premium_reward["type"] == "points":
                text += f"• <b>{premium_reward['amount']} баллов</b>\n"
            elif premium_reward["type"] == "tank":
                text += f"• 🚜 Рандомный танк ({RARITY_EMOJIS.get(premium_reward['rarity'], '❓')})\n"
            elif premium_reward["type"] == "prefix":
                text += f"• 📛 Префикс: <b>{premium_reward['name']}</b>\n"
        else:
            text += "• 🔒 Доступно только с Батл Пасс+\n"
    else:
        text += "• —\n"

    claimed = level in bp.get("claimed_levels", [])
    is_claimable = (bp["level"] >= level or bp.get("completed")) and not claimed
    text += "\n" + ("✅ Уже получено!" if claimed else ("🎁 Награда доступна!" if is_claimable else "🔒 Уровень ещё не достигнут или уже получен."))

    # Кнопки навигации/забора (оставьте как у вас)
    keyboard = []
    nav_row = []
    if level > 1:
        nav_row.append(InlineKeyboardButton("◀️ Назад", callback_data=f"pass_nav:{level - 1}"))
    if level < 30:
        nav_row.append(InlineKeyboardButton("▶️ Вперёд", callback_data=f"pass_nav:{level + 1}"))
    if nav_row:
        keyboard.append(nav_row)
    if is_claimable:
        keyboard.append([InlineKeyboardButton("🎁 Забрать награду", callback_data=f"pass_claim:{level}")])
    # есть ли вообще что забирать
    claimable_any = any(pass_is_claimable(bp, lvl) for lvl in range(1, 31))
    if claimable_any:
        keyboard.append([InlineKeyboardButton("🎁 Забрать всё", callback_data="pass_claim_all")])

    await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))

import shlex

async def cmd_grant_tank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Только владелец бота
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец бота может выдавать танки.")
        return

    if not context.args:
        await update.message.reply_text(
            "Использование:\n"
            "• /grant_tank <user_id|@username> \"Название танка\"\n"
            "Примеры:\n"
            "• /grant_tank 123456789 \"Объект 545 «Громовержец»\"\n"
            "• /grant_tank @nickname \"T‑99 «Призрак»\"",
            parse_mode="HTML"
        )
        return

    # Разбор аргументов: target + имя в кавычках
    try:
        raw = update.message.text.replace("/grant_tank", "", 1).strip()
        parts = shlex.split(raw)
        if len(parts) < 2:
            raise ValueError
        target_ref = parts[0]
        tank_name = " ".join(parts[1:])
    except Exception:
        await update.message.reply_text("❗ Укажи цель и имя танка в кавычках. Пример: /grant_tank @user \"Объект 545 «Громовержец»\"")
        return

    # Находим пользователя по id или username
    users = load_user_data()
    target = None
    if target_ref.isdigit():
        target = users.get(str(int(target_ref)))
    elif target_ref.startswith("@"):
        uname = target_ref[1:].lower()
        for u in users.values():
            if u.get("username", "").lower() == uname:
                target = u
                break
    if not target:
        await update.message.reply_text("❌ Пользователь не найден (нет профиля /tank).")
        return

    uid = target["user_id"]
    user = get_user(uid)
    if not user:
        await update.message.reply_text("❌ У пользователя нет профиля. Сначала он должен написать /tank.")
        return

    # Ищем танк по названию (без учёта регистра)
    tank_obj = next((t for t in tanks if t.get("name","").lower() == tank_name.lower()), None)
    if not tank_obj:
        # Подскажем похожие варианты
        name_low = tank_name.lower()
        variants = [t["name"] for t in tanks if name_low in t["name"].lower()]
        hint = "\n".join("• " + v for v in variants[:10]) if variants else "—"
        await update.message.reply_text(
            "❌ Танк не найден в пуле.\n"
            "Проверь точное имя или выбери из похожих:\n" + hint
        )
        return

    # Выдаём: если уже есть — добавим фрагмент ⭐, иначе положим в коллекцию
    user.setdefault("collected", [])
    got_text = ""
    if tank_obj["name"] in user["collected"]:
        try:
            made, stars_now, pieces_now = add_star_pieces(user, tank_obj["name"], 1)
            save_user(uid, user)
            if made > 0:
                bonus = int(stars_now * STAR_DAMAGE_PER_STAR * 100)
                got_text = f"Дубликат: +1 фрагмент ⭐ → ⭐{stars_now} (+{bonus}%), {pieces_now}/{STAR_PIECES_PER_STAR}"
            else:
                got_text = f"Дубликат: +1 фрагмент ⭐ — {pieces_now}/{STAR_PIECES_PER_STAR}"
        except Exception:
            got_text = "Танк уже был в коллекции."
    else:
        user["collected"].append(tank_obj["name"])
        save_user(uid, user)
        got_text = "Танк добавлен в коллекцию."

    # Ответ админу
    await update.message.reply_text(
        f"🧿 Выдан танк: <b>{h(tank_obj['name'])}</b> ({RARITY_EMOJIS.get(tank_obj.get('rarity',''), '❓')})\n"
        f"Игроку: @{user.get('username','?')}\n"
        f"{got_text}",
        parse_mode="HTML"
    )

    # Уведомление игроку (если бот может написать в ЛС)
    try:
        await context.bot.send_message(
            chat_id=int(uid),
            text=f"🎁 Вам выдан танк: <b>{h(tank_obj['name'])}</b> ({RARITY_EMOJIS.get(tank_obj.get('rarity',''), '❓')}).",
            parse_mode="HTML"
        )
    except Exception:
        pass

async def callback_pass_claim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = str(query.from_user.id)
    level = int(query.data.split(":")[1])

    data = load_battlepass()
    init_battlepass_for_user(uid)
    bp = data["users"][uid]
    user = get_user(uid)
    claimed = bp.setdefault("claimed_levels", [])

    if level > bp["level"]:
        await query.answer("🔒 Уровень ещё не достигнут", show_alert=True)
        return
    if level in claimed:
        await query.answer("✅ Награда уже получена", show_alert=True)
        return

    reward = PASS_REWARDS.get(level)
    premium_reward = PREMIUM_PASS_REWARDS.get(level)
    txt = f"🎁 Награда за <b>{level}</b>:\n"

    # Бесплатная награда
    if reward["type"] == "points":
        amount = reward["amount"]
        user["points"] += amount
        txt += f"• +{amount} баллов\n"
    elif reward["type"] == "tank":
        rarity = reward["rarity"]
        choices = [t for t in tanks if t["rarity"] == rarity]
        select = random.choice(choices)
        if select["name"] not in user["collected"]:
            user["collected"].append(select["name"])
        txt += f"• 🚜 {select['name']} ({RARITY_EMOJIS.get(select['rarity'], '')})\n"
    elif reward["type"] == "prefix":
        p = reward["name"]
        user.setdefault("prefixes", []).append(p)
        user["prefix"] = p
        txt += f"• 📛 Префикс {p}\n"

    # Премиум-награда (батл пасс +)
    if premium_reward:
        if user.get("passplus"):
            txt += "<b>👑 Премиум-награда:</b>\n"
            if premium_reward["type"] == "points":
                amount = premium_reward["amount"]
                user["points"] += amount
                txt += f"• +{amount} баллов\n"
            elif premium_reward["type"] == "tank":
                rarity = premium_reward["rarity"]
                choices = [t for t in tanks if t["rarity"] == rarity]
                select = random.choice(choices)
                if select["name"] not in user["collected"]:
                    user["collected"].append(select["name"])
                txt += f"• 🚜 {select['name']} ({RARITY_EMOJIS.get(select['rarity'], '')})\n"
            elif premium_reward["type"] == "prefix":
                p = premium_reward["name"]
                user.setdefault("prefixes", []).append(p)
                user["prefix"] = p
                txt += f"• 📛 Префикс {p}\n"
        else:
            txt += "\n<b>👑 Премиум-награда:</b>\n• 🔒 Доступно только с Батл Пасс+!"

    claimed.append(level)
    save_user(uid, user)
    save_battlepass(data)

    await query.message.edit_text(
        txt + "\n\nНажми /pass чтобы продолжить!",
        parse_mode="HTML"
    )
    
async def callback_pass_nav(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = str(query.from_user.id)
    level = int(query.data.split(":")[1])

    # Загружаем нужный уровень сразу
    data = load_battlepass()
    init_battlepass_for_user(uid)
    bp = data["users"][uid]
    user = get_user(uid)

    reward = PASS_REWARDS.get(level)
    claimed = level in bp.get("claimed_levels", [])
    is_claimable = (bp["level"] >= level or bp.get("completed")) and not claimed

    text = f"<b>🎟 Боевой Пропуск — Уровень {level}/30</b>\n"
    text += f"🏅 Текущий уровень: <b>{bp['level']}</b>\n"
    text += f"🔥 XP: <b>{bp['xp']}/{bp['level'] * 100 + 100}</b>\n\n"

    if reward["type"] == "points":
        text += f"🎁 Награда: <b>{reward['amount']} баллов</b>\n"
    elif reward["type"] == "tank":
        rarity = reward["rarity"]
        emoji = RARITY_EMOJIS.get(rarity, "❓")
        text += f"🎁 Награда: 🚜 Рандомный танк ({emoji})\n"
    elif reward["type"] == "prefix":
        text += f"🎁 Награда: 📛 Префикс: <b>{reward['name']}</b>\n"

    if claimed:
        text += "\n✅ Уже получено!"
    elif is_claimable:
        text += "\n🎁 Награда доступна!"
    else:
        text += "\n🔒 Уровень ещё не достигнут или уже получен."

    keyboard = []
    nav_row = []

    if level > 1:
        nav_row.append(InlineKeyboardButton("◀️ Назад", callback_data=f"pass_nav:{level - 1}"))
    if level < 30:
        nav_row.append(InlineKeyboardButton("▶️ Вперёд", callback_data=f"pass_nav:{level + 1}"))
    if nav_row:
        keyboard.append(nav_row)

    if is_claimable:
        keyboard.append([InlineKeyboardButton("🎁 Забрать награду", callback_data=f"pass_claim:{level}")])

    await query.edit_message_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
async def cmd_missions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    init_battlepass_for_user(uid)
    username = update.effective_user.username or update.effective_user.first_name

    data = load_battlepass()
    init_battlepass_for_user(uid)
    user = data["users"][uid]

    msg = "<b>🎯 Твои активные миссии</b>\n"

    msg += "\n🗓️ Ежедневные:\n"
    for m in data["daily_missions"]:
        done = m["id"] in user.get("daily_done", [])
        check = "✅" if done else "▫️"
        msg += f"{check} {m['desc']}\n"

    msg += "\n📅 Еженедельные:\n"
    for m in data["weekly_missions"]:
        done = m["id"] in user.get("weekly_done", [])
        check = "✅" if done else "▫️"
        msg += f"{check} {m['desc']}\n"

    await update.message.reply_text(msg, parse_mode="HTML")

def check_mission(uid: str, mtype: str, amount: int = 1):
    """
    Увеличивает прогресс миссий пользователя по типу mtype на amount и закрывает завершённые.
    Возвращает список кортежей завершённых миссий: (kind, desc, xp), где kind = "daily" | "weekly".
    Требуются функции/константы:
      - load_battlepass, save_battlepass, init_battlepass_for_user, check_battlepass_level_up
      - has_premium, PREM_BP_XP_MULT (опц.), get_effect_mult (опц.)
      - get_clan_bonuses (опц.), kbz_register_completion (опц.)
      - get_user, save_user
    """
    # загрузка БП и инициализация пользователя
    data = load_battlepass()
    init_battlepass_for_user(uid)
    data = load_battlepass()
    bp = data["users"][uid]

    completed = []
    # прогресс по типам событий
    progress = bp.setdefault("mission_progress", {})
    progress[mtype] = progress.get(mtype, 0) + amount

    # множитель XP
    u = get_user(uid)
    xp_mult = 1.0
    try:
        # премиум множитель (если есть)
        if has_premium(u):
            xp_mult *= PREM_BP_XP_MULT
    except Exception:
        pass
    try:
        # предметный эффект
        xp_mult *= get_effect_mult(u, "bp_xp_mult", 1.0)
    except Exception:
        pass
    try:
        # клановый бафф (прибавка)
        xp_mult *= (1.0 + get_clan_bonuses(uid).get("bp_xp_mult", 0.0))
    except Exception:
        pass

    # хелпер проверки многосоставных миссий
    def is_multi_satisfied(mis: dict) -> bool:
        conds = mis.get("conditions", [])
        if not conds:
            return False
        logic = str(mis.get("logic", "AND")).upper()
        checks = []
        for c in conds:
            t = c.get("type")
            need = int(c.get("count", 0))
            have = int(progress.get(t, 0))
            checks.append(have >= need)
        return any(checks) if logic == "OR" else all(checks)

    # хелпер выдачи наград за миссию
    def grant_mission(kind: str, mis: dict):
        nonlocal u
        # XP для боевого пропуска
        gained_xp = int(int(mis.get("xp", 0)) * xp_mult)
        bp["xp"] += gained_xp

        # Бонус игроку за reward_points (если указан у миссии)
        if mis.get("reward_points"):
            try:
                u["points"] = u.get("points", 0) + int(mis["reward_points"])
                save_user(uid, u)
            except Exception:
                pass
        try:
            league_award(uid, "pass_mission", 1)
        except Exception:
            pass

        # заносим в списки выполненных
        if kind == "daily":
            bp.setdefault("daily_done", []).append(mis["id"])
        else:
            bp.setdefault("weekly_done", []).append(mis["id"])

        # КБЗ (клановые задачи) — фиксируем выполнение
        try:
            kbz_register_completion(uid, "daily" if kind == "daily" else "weekly", mis["id"])
        except Exception:
            pass

        completed.append((kind, mis.get("desc", ""), gained_xp))

    # --- DAILY ---
    for m in data.get("daily_missions", []):
        # если уже закрыли — пропускаем
        if m["id"] in bp.get("daily_done", []):
            continue

        # одиночная задача
        if "type" in m and "count" in m:
            if m["type"] == mtype and progress.get(mtype, 0) >= int(m["count"]):
                grant_mission("daily", m)
                continue

        # многосоставная задача (conditions + logic)
        if "conditions" in m:
            if is_multi_satisfied(m):
                grant_mission("daily", m)

    # --- WEEKLY ---
    for m in data.get("weekly_missions", []):
        if m["id"] in bp.get("weekly_done", []):
            continue

        if "type" in m and "count" in m:
            if m["type"] == mtype and progress.get(mtype, 0) >= int(m["count"]):
                grant_mission("weekly", m)
                continue

        if "conditions" in m:
            if is_multi_satisfied(m):
                grant_mission("weekly", m)

    # сохранить изменения и обработать ап уровней БП
    save_battlepass(data)
    if completed:
        try:
            check_battlepass_level_up(uid)
        except Exception:
            pass

    return completed
async def cmd_battlepass(update: Update, context: ContextTypes.DEFAULT_TYPE):
    
    uid = str(update.effective_user.id)
    init_battlepass_for_user(uid)
    data = load_battlepass()  # перезагружаем после инициализации!
    bp = data["users"][uid]
    username = update.effective_user.username or update.effective_user.first_name

    data = load_battlepass()
    init_battlepass_for_user(uid)
    bp = data["users"][uid]

    msg = (
        f"🎟 <b>Боевой Пропуск — Сезон 2</b>\n"
        f"📛 <i>{data['name']}</i>\n"
        f"🎯 <b>@{username}</b>\n\n"
        f"📊 Уровень: <b>{bp['level']}/30</b>\n"
        f"🔥 Опыт: <b>{bp['xp']} / {bp['level']*100 + 100}</b>\n\n"
        f"🗓 Ежедневных миссий: {len(bp['daily_done'])} выполнено\n"
        f"📅 Еженедельных миссий: {len(bp['weekly_done'])} выполнено\n"
    )

    if bp["level"] >= 15 and "prefix_rewarded" not in bp:
        msg += "\n🎁 <b>На 15 уровне получите префикс:</b> 💀 Смерч"
    if bp["level"] >= 30 and not bp["completed"]:
        msg += "\n🏆 <b>На 30 уровне вы получите:</b> 🎖️ Суперлегендарный танк!"

    if bp["completed"]:
        msg += "\n✅ Вы завершили весь Боевой Пропуск!"

    await update.message.reply_text(msg, parse_mode="HTML")

async def cmd_addbp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # 1) Доступ только владельцу
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец бота может использовать эту команду.")
        return

    # 2) Разбор аргументов: /addbp <user_id|@username> <xp>
    #    Или: в ответ на сообщение — /addbp <xp>
    users = load_user_data()

    target_id = None
    xp = None

    # Вариант "реплай": /addbp <xp>
    if update.message.reply_to_message and len(context.args) == 1:
        try:
            xp = int(context.args[0])
        except Exception:
            await update.message.reply_text("❗ Неверный формат XP. Пример: /addbp 250 (в ответ на сообщение)")
            return
        target_id = str(update.message.reply_to_message.from_user.id)

    # Вариант явного указания цели: /addbp <user|@username> <xp>
    elif len(context.args) == 2:
        target_ref = context.args[0].strip()
        xp_str = context.args[1].strip()

        # XP
        try:
            xp = int(xp_str)
        except Exception:
            await update.message.reply_text("❗ XP должно быть числом. Пример: /addbp @user 250")
            return

        # Определяем целевой uid
        if target_ref.isdigit():
            if target_ref in users:
                target_id = target_ref
            else:
                # вдруг пришло число, но такого профиля нет
                await update.message.reply_text("❌ Пользователь с таким ID не найден (нет профиля /tank).")
                return
        else:
            # @username или просто username
            uname = target_ref.lstrip("@").lower()
            for uid, u in users.items():
                if u.get("username", "").lower() == uname:
                    target_id = uid
                    break
            if not target_id:
                await update.message.reply_text("❌ Пользователь не найден по username (нет профиля /tank).")
                return
    else:
        await update.message.reply_text(
            "Использование:\n"
            "• /addbp @username 250\n"
            "• /addbp 123456789 250\n"
            "• (в ответ на сообщение) /addbp 250",
            parse_mode="HTML"
        )
        return

    # Валидация XP
    if xp is None or xp <= 0:
        await update.message.reply_text("❗ XP должно быть положительным числом.")
        return

    # 3) Инициализируем БП для пользователя (если надо)
    init_battlepass_for_user(target_id)
    bp = load_battlepass()
    # повторная гарантия — защищаемся от гонок
    if target_id not in bp["users"]:
        init_battlepass_for_user(target_id)
        bp = load_battlepass()

    # 4) Добавляем XP и апаем уровни
    bp_user = bp["users"][target_id]
    bp_user["xp"] = int(bp_user.get("xp", 0)) + xp
    save_battlepass(bp)

    # Ап уровней (и выдача наград по ходу, если у тебя реализовано)
    try:
        check_battlepass_level_up(target_id)
    except Exception as e:
        print(f"[ADDBP LEVELUP] {e}")

    # 5) Ответ владельцу
    try:
        tuser = users.get(target_id) or {}
        tname = tuser.get("username") or target_id
        await update.message.reply_text(
            f"✅ Добавлено {xp} XP БП пользователю @{tname}.\n"
            f"Текущий уровень: {bp['users'][target_id]['level']} | XP: {bp['users'][target_id]['xp']}",
            parse_mode="HTML"
        )
    except Exception:
        await update.message.reply_text(f"✅ Добавлено {xp} XP БП (uid {target_id}).")

    # 6) Пытаемся уведомить цель (если она открывала ЛС бота)
    try:
        await context.bot.send_message(
            chat_id=int(target_id),
            text=f"🎟 Вам добавлено {xp} XP Боевого Пропуска админом.",
            parse_mode="HTML"
        )
    except Exception:
        pass

def user_available_points(u: dict) -> int:
    """points + bank.amount (без процентов)."""
    try:
        pts = int(u.get("points", 0))
    except Exception:
        pts = 0
    try:
        bank_amt = int(u.get("bank", {}).get("amount", 0))
    except Exception:
        bank_amt = 0
    return max(0, pts) + max(0, bank_amt)

def charge_user_from_available(u: dict, amount: int) -> bool:
    """
    Списывает amount с points+bank. Возвращает True, если удалось полностью.
    Логика: сначала списываем из points, остаток — из bank.amount.
    """
    amt = int(amount)
    if amt <= 0:
        return True
    avail = user_available_points(u)
    if avail < amt:
        return False

    # списываем из points
    pts = int(u.get("points", 0))
    take_pts = min(pts, amt)
    u["points"] = pts - take_pts
    left = amt - take_pts

    if left > 0:
        bank = u.setdefault("bank", {"amount": 0, "last_update": 0})
        bank_amt = int(bank.get("amount", 0))
        bank["amount"] = bank_amt - left
        # сбросим last_update, чтобы проценты не считались «с прошлого времени»
        bank["last_update"] = time.time()
        u["bank"] = bank

    return True

# === Boss damage helper ===
BOSS_DAMAGE_RANGES = {
    "common": (1000, 3000),
    "rare": (4000, 6000),
    "super_rare": (7000, 9000),
    "epic": (10000, 12000),
    "mythical": (13000, 20000),
    "legendary": (21000, 30000),
    "super_legendary": (31000, 50000),  # на всякий, если где-то в нижнем регистре
    "Super_Legendary": (31000, 50000),  # основной вариант в твоём пуле
    "exclusive": (60000,100000),
}

def compute_boss_damage(rarity: str, is_prem: bool, user: dict = None) -> int:
    dmg_min, dmg_max = BOSS_DAMAGE_RANGES.get(rarity, (100, 300))
    dmg = random.randint(dmg_min, dmg_max)
    if user:
        dmg = int(dmg * (1.0 + get_commander_bonuses(user).get("boss_dmg_mult", 0.0)))
    if is_prem:
        dmg = int(dmg * PREM_BOSS_DMG_MULT)
    return dmg

import random
from datetime import timedelta

def roll_boss_event_with_bonus(user: dict) -> dict:
    """Роллим событие босса с учётом баффа boss_event_boost от клана."""
    base = list(BOSS_EVENTS) if 'BOSS_EVENTS' in globals() else [{"key":"none","title":"","weight":1}]
    try:
        boost = get_clan_bonuses(user["user_id"]).get("boss_event_boost", 0.0)
    except Exception:
        boost = 0.0

    names = [e["key"] for e in base]
    weights = [e["weight"] for e in base]

    if boost > 0:
        good = {"inspiration","lucky","double_shot","precision_shot","chain_reaction","overpenetration","adrenaline"}
        weights = []
        for e in base:
            w = e["weight"]
            if e["key"] in good:
                w *= (1.0 + boost)   # увеличиваем шанс “хороших” событий
            weights.append(w)

    key = random.choices(names, weights=weights, k=1)[0]
    return next(e for e in base if e["key"] == key)

from datetime import timedelta

from datetime import timedelta
import time, random
from html import escape as h

async def cmd_boss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    uid = str(update.effective_user.id)
    username = update.effective_user.username or update.effective_user.first_name

    # Константы с фолбэками
    BOSS_ATTACK_COOLDOWN_ = int(globals().get("BOSS_ATTACK_COOLDOWN", 0))
    BOSS_SLEEP_TIME_      = int(globals().get("BOSS_SLEEP_TIME", 24 * 3600))
    EXTRA_P         = float(globals().get("BOSS_EXTRA_ATTACK_CHANCE", 0.10))
    EXTRA_MAX_CHAIN = int(globals().get("BOSS_EXTRA_ATTACK_MAX_CHAIN", 1))

    user = get_user(uid)
    if not user:
        await context.bot.send_message(chat_id, "⚠️ Сначала /tank для создания профиля.")
        return

    # запомним чат в рассылку босса
    try:
        boss_chats = load_boss_chats()
        if str(chat_id) not in boss_chats:
            boss_chats[str(chat_id)] = {"added": time.time()}
            save_boss_chats(boss_chats)
    except Exception:
        pass

    boss = load_boss()
    now = time.time()

    # Босс спит
    if boss.get("state", "alive") == "sleeping":
        next_awake = boss.get("last_reset", now) + BOSS_SLEEP_TIME_
        remaining = max(0, int(next_awake - now))
        await context.bot.send_message(chat_id, f"😴 Босс спит. Пробуждение через {str(timedelta(seconds=remaining))}.")
        return

    # Босс уже повержён
    if boss.get("hp", 0) <= 0:
        await context.bot.send_message(chat_id, "💤 Босс уже побеждён. Ждите нового.")
        return

    # КД
    last_attack = boss.get("last_attack", {}).get(uid, 0)
    if now - last_attack < BOSS_ATTACK_COOLDOWN_:
        wait = int(BOSS_ATTACK_COOLDOWN_ - (now - last_attack))
        await context.bot.send_message(chat_id, f"🕒 Подождите: {str(timedelta(seconds=wait))}")
        return

    # Спец‑режим: блокировки и запрет защитникам атаковать Босса
    try:
        s = load_spec()
        if s.get("active"):
            block_until = float(s.get("blocked", {}).get(uid, 0))
            if time.time() < block_until:
                left = int(block_until - time.time())
                await context.bot.send_message(chat_id, f"🚫 Вы заблокированы от /boss ещё {str(timedelta(seconds=left))}.")
                return
            if uid in s.get("defenders", {}) and s["defenders"][uid].get("alive", True):
                await context.bot.send_message(chat_id, "🛡 Вы на стороне Босса. Используйте /spec_strike для ударов по игрокам.")
                return
    except Exception:
        pass

    # Выбор танка
    tanks_list = list(user.get("collected", []))
    if not tanks_list:
        await context.bot.send_message(chat_id, "📦 У вас нет танков. Используйте /tank.")
        return
    tank_name = random.choice(tanks_list)
    tank = next((t for t in tanks if t["name"] == tank_name), None)
    if not tank:
        await context.bot.send_message(chat_id, "⚠️ Не удалось найти ваши танки. Попробуйте ещё раз.")
        return

    rarity = tank.get("rarity", "")
    emoji = RARITY_EMOJIS.get(rarity, "")

    # События (удача/неудача)
    def _roll_event():
        try:    return roll_boss_event_with_bonus(user)
        except: return {"key": "none", "title": "", "weight": 1}

    def _apply_event(dmg, r, ev):
        try:    return apply_boss_event(user, dmg, r, ev)
        except: return dmg, "", False

    # Звёздный множитель выбранного танка
    try:
        s_count, _ = get_tank_stars(user, tank_name)
        star_mult = (1.0 + STAR_DAMAGE_PER_STAR * s_count) if s_count > 0 else 1.0
        star_tag = f" (⭐{s_count})" if s_count > 0 else ""
    except Exception:
        star_mult = 1.0
        star_tag = ""

    # 1) Базовый урон
    base = compute_boss_damage(rarity, has_premium(user))

    # 2) Бафф предметов
    try:
        boss_mult = float(get_effect_mult(user, "boss_dmg_mult", 1.0))
    except Exception:
        boss_mult = 1.0
    dmg = int(base * boss_mult)

    # 3) Клановые баффы
    clan_bon = {}
    try:
        clan_bon = get_clan_bonuses(uid)
        dmg = int(dmg * (1.0 + float(clan_bon.get("boss_dmg_mult", 0.0))))
    except Exception:
        pass

    # 4) Эвент
    ev = _roll_event()
    dmg, ev_text, need_save_user = _apply_event(dmg, rarity, ev)

    # ⭐ множитель
    if star_mult != 1.0:
        dmg = int(dmg * star_mult)

    # === Повторная атака по шансу ===
    total_damage = dmg
    extra_info = ""
    chain = 0
    while chain < EXTRA_MAX_CHAIN and random.random() < EXTRA_P:
        add = compute_boss_damage(rarity, has_premium(user))
        if boss_mult != 1.0:
            add = int(add * boss_mult)
        try:
            add = int(add * (1.0 + float(clan_bon.get("boss_dmg_mult", 0.0))))
        except Exception:
            pass
        ev2 = _roll_event()
        add, ev2_text, need_save2 = _apply_event(add, rarity, ev2)
        # ⭐ множитель на повторную атаку
        if star_mult != 1.0:
            add = int(add * star_mult)
        if need_save2:
            need_save_user = True
        total_damage += add
        extra_info += f"\n🔁 Повторная атака: +<b>{add}</b> урона{ev2_text}{star_tag}"
        chain += 1

    # почистим эффекты и сохраним при необходимости
    changed = False
    try:
        if cleanup_effects(user):
            changed = True
    except Exception: pass
    if need_save_user:
        changed = True
    if changed:
        save_user(uid, user)

    # === СПЕЦ‑РЕЖИМ: перехват урона защитниками ===
    try:
        s = load_spec()
        if s.get("active") and s.get("defenders"):
            defenders = {k:v for k,v in s["defenders"].items() if v.get("alive", True)}
            if defenders and uid not in defenders:
                # защитник с наименьшим числом перехватов
                pick = sorted(defenders.items(), key=lambda x: int(x[1].get("hits", 0)))[0]
                did, drec = pick[0], pick[1]
                duser = get_user(did)

                # защитник теряет случайный НЕвременный танк и баллы
                lost_name = None
                try:
                    pool = [n for n in duser.get("collected", []) if not _is_temp_tank(duser, n)]
                    if pool:
                        lost_name = random.choice(pool)
                        duser["collected"].remove(lost_name)
                except Exception:
                    pass
                duser["points"] = max(0, int(duser.get("points", 0)) - int(globals().get("SPEC_POINTS_LOSS_PER_HIT", 1000)))
                drec["hits"] = int(drec.get("hits", 0)) + 1
                if drec["hits"] >= int(globals().get("SPEC_DEFENDER_HIT_LIMIT", 3)):
                    drec["alive"] = False
                s["defenders"][did] = drec
                save_user(did, duser); save_spec(s)

                # Сообщения
                try:
                    dname = get_user(did).get("username","??")
                except Exception:
                    dname = "??"
                lines = [f"🛡 Удар по Боссу перехвачен защитником @{dname} ({drec['hits']}/{int(globals().get('SPEC_DEFENDER_HIT_LIMIT',3))})."]
                if lost_name:
                    lines.append(f"— Потерял танк: <b>{h(lost_name)}</b>")
                lines.append(f"— Потерял баллов: {int(globals().get('SPEC_POINTS_LOSS_PER_HIT', 1000))}")
                if not drec.get("alive", True):
                    lines.append("☠ Защитник выбыл из строя.")
                await context.bot.send_message(chat_id, "\n".join(lines), parse_mode="HTML")
                # урон НЕ идёт по боссу
                return
    except Exception as e:
        print(f"[SPEC INTERCEPT] {e}")

    # 5) Применяем урон по боссу
    boss["hp"] = max(0, int(boss.get("hp", 0)) - int(total_damage))
    boss.setdefault("attacks", {})
    boss["attacks"][uid] = int(boss["attacks"].get(uid, 0)) + int(total_damage)
    boss.setdefault("last_attack", {})[uid] = now
    save_boss(boss)

    # Текст
    bonus_str = ""
    if boss_mult != 1.0:
        bonus_str += f" (x{boss_mult:.2f})"
    if ev_text:
        bonus_str += ev_text
    if star_tag:
        bonus_str += star_tag
    if extra_info:
        bonus_str += extra_info

    txt = (
        f"💥 @{username} атаковал БОССА танком <b>{h(tank_name)}</b> ({emoji}) и нанёс <b>{total_damage}</b> урона{bonus_str}!\n"
        f"💀 Осталось у БОССА: <b>{boss['hp']}/{boss.get('max_hp', 0)}</b>"
    )
    await context.bot.send_message(chat_id, txt, parse_mode="HTML")

    # Победа
    if boss["hp"] == 0:
        await context.bot.send_message(chat_id, "🎉 БОСС побеждён! Ждите награды...")
        try:
            await reward_boss_winners(context, boss)
        except Exception as e:
            print(f"[BOSS REWARD ERROR] {e}")
        return

    # Миссия
    try:
        check_mission(uid, "boss_attack", 1)
    except Exception:
        pass
# === /tanks (ЛС): все танки + кнопка "Показать недостающие" ===
# === /tanks (ЛС): по редкостям, переключатель "Недостающие" ===
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

TANKS_PAGE_SIZE = 60  # строк на страницу

# Нормализация редкости
def norm_rarity(r: str) -> str:
    if not r:
        return r
    if r.lower() == "super_legendary":
        return "Super_Legendary"
    return r

# Порядок вывода редкостей (от самых редких к обычным)
RARITY_ORDERED = [
    "exclusive",         # 🧿 Эксклюзив (если есть)
    "forgotten",
    "Super_Legendary",   # 🔴
    "legendary",         # 🟡
    "mythical",          # 🟠
    "epic",              # 🟣
    "super_rare",        # 🔵
    "rare",              # 🟢
    "common",            # ⚪
]

def _rarity_label(r: str) -> str:
    return RARITY_EMOJIS.get(r, r)

def _build_sections_lines(owned_set, mode="all"):
    """
    Возвращает список строк (заголовки+позиции) по всем редкостям в нужном порядке.
    В 'all' — без крестиков; в 'missing' — только недостающие с ❌.
    """
    # Подготовим индекс танков по редкости
    by_rarity = {r: [] for r in RARITY_ORDERED}
    for t in tanks:
        rr = norm_rarity(t.get("rarity"))
        if rr not in by_rarity:
            # если встретилась редкость вне списка — добавим в конец
            by_rarity.setdefault(rr, [])
        by_rarity[rr].append(t["name"])

    # Сортировка по алфавиту внутри редкостей
    for r in by_rarity:
        by_rarity[r] = sorted(by_rarity[r], key=lambda s: s.lower())

    lines = []
    total_all = len(tanks)

    for r in RARITY_ORDERED:
        pool = by_rarity.get(r, [])
        if not pool:
            continue

        if mode == "missing":
            missing = [n for n in pool if n not in owned_set]
            if not missing:
                continue  # в этом режиме пропускаем разделы, где ничего не не хватает
            header = f"{_rarity_label(r)} — не хватает: {len(missing)}/{len(pool)}"
            lines.append(header)
            for n in missing:
                lines.append(f"❌ {n}")
        else:
            have = sum(1 for n in pool if n in owned_set)
            header = f"{_rarity_label(r)} — {have}/{len(pool)}"
            lines.append(header)
            for n in pool:
                # в режиме "все" — без крестиков и без галочек, просто список
                lines.append(f"• {n}")

    return lines, total_all

def _render_tanks_view(owned_set, mode="all", page=1):
    lines, total_all = _build_sections_lines(owned_set, mode=mode)

    total_lines = len(lines)
    total_pages = max(1, (total_lines + TANKS_PAGE_SIZE - 1) // TANKS_PAGE_SIZE)
    page = max(1, min(page, total_pages))
    start = (page - 1) * TANKS_PAGE_SIZE
    end = start + TANKS_PAGE_SIZE
    subset = lines[start:end]

    if mode == "missing":
        missing_total = sum(1 for t in tanks if t["name"] not in owned_set)
        title = f"🧩 <b>Недостающие по редкостям</b>\nНе хватает: <b>{missing_total}/{total_all}</b> • Стр {page}/{total_pages}\n\n"
    else:
        title = f"📚 <b>Все танки по редкостям</b>\nСобрано: <b>{len(owned_set)}/{total_all}</b> • Стр {page}/{total_pages}\n\n"

    text = title + ("\n".join(subset) if subset else "—")

    # Кнопки
    buttons = []
    # Переключатель режима
    if mode == "all":
        buttons.append([InlineKeyboardButton("🔍 Показать недостающие", callback_data="tanks_view:missing:1")])
    else:
        buttons.append([InlineKeyboardButton("📋 Показать все", callback_data="tanks_view:all:1")])

    # Навигация
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton("◀️", callback_data=f"tanks_view:{mode}:{page-1}"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("▶️", callback_data=f"tanks_view:{mode}:{page+1}"))
    if nav:
        buttons.append(nav)

    kb = InlineKeyboardMarkup(buttons)
    return text, kb

async def cmd_tanks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Только ЛС
    if update.effective_chat.type != "private":
        link = f"https://t.me/{context.bot.username}?start=tanks"
        await update.message.reply_text(
            "🔒 Команда доступна только в личных сообщениях.\n"
            f"Откройте здесь: {link}"
        )
        return

    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала используйте /tank для создания профиля.")
        return

    owned = set(user.get("collected", []))
    text, kb = _render_tanks_view(owned_set=owned, mode="all", page=1)
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)

async def tanks_view_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # Только ЛС
    if query.message.chat.type != "private":
        await query.answer("Только в ЛС бота.", show_alert=True)
        return

    uid = str(query.from_user.id)
    user = get_user(uid)
    if not user:
        await query.edit_message_text("⚠️ Сначала используйте /tank для создания профиля.")
        return

    try:
        _, mode, page_str = query.data.split(":")
        page = int(page_str)
    except Exception:
        mode, page = "all", 1

    owned = set(user.get("collected", []))
    text, kb = _render_tanks_view(owned_set=owned, mode=mode, page=page)
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
import random
import time
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

# --- Ивентовая редкость ---
RARITY_EMOJIS["halloween"] = "🎃 Хэллоуинская"
RARITY_POINTS["halloween"] = 50
RARITY_WEIGHTS["halloween"] = 5  # очень редкая

# --- Ивентовая валюта ---
# Конфетки — ивентовая валюта
def add_candies(uid: str, amount: int):
    user = get_user(uid)
    if not user:
        return False
    user["candies"] = user.get("candies", 0) + amount
    save_user(uid, user)
    return True
ITEMS = {}

# --- Хэллоуинский босс с механиками ---
HALLOWEEN_BOSS_ID = "halloween_boss"

def spawn_halloween_boss():
    boss = load_boss()
    boss["id"] = HALLOWEEN_BOSS_ID
    boss["hp"] = boss.get("max_hp", 5000000) * 1.5  # +50% HP
    boss["state"] = "alive"
    boss["special_abilities"] = {
        "scary_roar": {"active": True, "duration": 600},  # -20% урона
        "shadow_shield": {"active": True, "duration": 600},  # отражение 10%
        "curse": {"active": True, "duration": 600},  # дебаффы
    }
    boss["phase"] = 1
    save_boss(boss)

def halloween_boss_phase_check(boss):
    if boss["hp"] <= boss["max_hp"] * 0.5 and boss.get("phase", 1) == 1:
        boss["phase"] = 2
        # Усиливаем способности, например
        boss["special_abilities"]["scary_roar"]["duration"] = 1200
        boss["special_abilities"]["shadow_shield"]["duration"] = 1200
        save_boss(boss)

# --- Хэллоуинские кейсы и предметы ---
ITEMS["halloween_case"] = {
    "name": "🎃 Хэллоуинский кейс",
    "rarity": "halloween",
    "description": "Содержит хэллоуинские скины, префиксы и баффы.",
    "use": {"type": "crate", "pool": "halloween_pool", "consume": True}
}

ITEMS["witch_cauldron"] = {
    "name": "🧙‍♀️ Ведьмин котёл",
    "rarity": "halloween",
    "description": "Увеличивает шанс выпадения редких танков.",
    "use": {"type": "effect", "key": "rare_drop_bonus", "mult": 0.15, "duration_sec": 3600, "consume": True}
}

ITEMS["jack_lantern"] = {
    "name": "🎃 Фонарик Джека",
    "rarity": "halloween",
    "description": "+10% урона по боссу на 1 час.",
    "use": {"type": "effect", "key": "boss_dmg_mult", "mult": 1.10, "duration_sec": 3600, "consume": True}
}

ITEMS["ghostly_cloak"] = {
    "name": "👻 Призрачный плащ",
    "rarity": "halloween",
    "description": "Временно скрывает профиль от других игроков.",
    "use": {"type": "effect", "key": "hide_profile", "mult": 1.0, "duration_sec": 3600, "consume": True}
}

# --- Тематические миссии ---
MISSION_TEMPLATES["daily"].extend([
    {"id": "halloween_duel_win", "desc": "Победи 3 раза в дуэлях в хэллоуинский период", "type": "duel_win", "count": 3, "xp": 100},
    {"id": "halloween_open_cases", "desc": "Открой 5 хэллоуинских кейсов", "type": "case_open", "count": 5, "xp": 80},
    {"id": "halloween_boss_attack", "desc": "Атакуй хэллоуинского босса 2 раза", "type": "boss_attack", "count": 2, "xp": 120},
])

# --- Атмосферные эффекты в чатах ---
async def halloween_chat_effects(app):
    import asyncio
    import random
    emojis = ["🎃", "👻", "🕸️", "🦇", "🧙‍♀️"]
    messages = [
        "Хэллоуин уже близко! Готовьтесь к страшным сражениям!",
        "Появились призрачные танки... Будьте осторожны!",
        "Соберите хэллоуинские кейсы и получите уникальные награды!",
    ]
    while True:
        chats = load_boss_chats()
        msg = random.choice(messages) + " " + random.choice(emojis)
        for cid in chats:
            try:
                await app.bot.send_message(int(cid), msg)
            except Exception:
                pass
        await asyncio.sleep(3600)  # раз в час

# --- Хэллоуинский магазин ---
async def cmd_halloween_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    candies = user.get("candies", 0) if user else 0

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎃 Купить Хэллоуинский кейс (50 конфеток)", callback_data="buy_halloween_case")],
        [InlineKeyboardButton("🧙‍♀️ Ведьмин котёл (30 конфеток)", callback_data="buy_witch_cauldron")],
        [InlineKeyboardButton("🎃 Фонарик Джека (20 конфеток)", callback_data="buy_jack_lantern")],
        [InlineKeyboardButton("👻 Призрачный плащ (40 конфеток)", callback_data="buy_ghostly_cloak")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="menu:back")]
    ])

    await update.message.reply_text(
        f"🍬 Ваш баланс: {candies} конфеток\n"
        "Выберите товар для покупки:",
        reply_markup=keyboard
    )

# --- Обработка покупок в хэллоуинском магазине ---
async def halloween_shop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    candies = user.get("candies", 0)

    if query.data == "buy_halloween_case":
        if candies < 50:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 50
        add_item(uid, "halloween_case", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Хэллоуинский кейс!")

    elif query.data == "buy_witch_cauldron":
        if candies < 30:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 30
        add_item(uid, "witch_cauldron", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Ведьмин котёл!")

    elif query.data == "buy_jack_lantern":
        if candies < 20:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 20
        add_item(uid, "jack_lantern", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Фонарик Джека!")

    elif query.data == "buy_ghostly_cloak":
        if candies < 40:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 40
        add_item(uid, "ghostly_cloak", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Призрачный плащ!")

    elif query.data == "menu:back":
        await query.edit_message_text("Главное меню", reply_markup=menu_kb(uid))


    
async def reward_boss_winners(context, boss_data):
    attacks = boss_data.get("attacks", {})
    if not attacks:
        return

    users = load_user_data()
    # сортировка по урону
    sorted_players = sorted(attacks.items(), key=lambda x: x[1], reverse=True)
    top3 = sorted_players[:3]

    # награды
    prizes = [100000, 50000, 10000]
    texts = []

    for i, (uid, dmg) in enumerate(top3):
        u = users.get(uid)
        if not u:
            continue
        reward = prizes[i]
        u["points"] = u.get("points", 0) + reward
        users[uid] = u
        medal = "🥇" if i == 0 else ("🥈" if i == 1 else "🥉")
        uname = u.get("username", "??")
        texts.append(f"{medal} @{uname} — {dmg} урона, +{reward} баллов")

    # сохранить пользователей
    save_user_data(users)

    # итоги
    if texts:
        text = "🏆 БОСС повержен! Награды:\n\n" + "\n".join(texts)
    else:
        text = "🏆 БОСС повержен! Но участников для награды не найдено."

    # рассылаем в чаты
    boss_chats = load_boss_chats()
    for cid in boss_chats:
        try:
            await context.bot.send_message(int(cid), text, parse_mode="HTML")
        except Exception as e:
            print(f"[notify error] {e}")

    # финально: усыпить босса
    try:
        boss_data["state"] = "sleeping"
        boss_data["hp"] = 0
        boss_data["last_reset"] = time.time()
        save_boss(boss_data)
    except Exception as e:
        print(f"[BOSS SAVE ERROR] {e}")

    # Снять спец-режим и убрать временные танки защитников
    try:
        s = load_spec()
        if s.get("active"):
            clan = s.get("clan")
            C = load_clans()
            for uid in C.get(clan, {}).get("members", []):
                u = get_user(uid)
                if not u: continue
                _remove_temp_tanks(u)
                save_user(uid, u)
            spec_clear()
    except Exception as e:
        print(f"[SPEC END ON BOSS DEATH] {e}")

    # (опционально) выгрузить «мародёров» на рынок, если реализовано
    try:
        if "marauders_flush_to_market" in globals():
            await marauders_flush_to_market(context.application, announce=True)
    except Exception as e:
        print(f"[MARAUDERS FLUSH] {e}")
def try_wake_boss(app=None):
    boss = load_boss()
    now = time.time()
    if boss["state"] == "sleeping":
        wake_time = boss["last_reset"] + BOSS_SLEEP_TIME
        if now >= wake_time:
            boss = init_boss()
            boss["state"] = "alive"
            boss["last_reset"] = now
            save_boss(boss)
            # Рассылка только если app передан
            if app:
                msg = "💀 Новый БОСС пробудился! Используйте /boss чтобы атаковать!"
                for cid in load_boss_chats():
                    try:
                        asyncio.create_task(app.bot.send_message(int(cid), msg))
                    except Exception as e:
                        print(f"[BOSS NOTIFY ERROR] {e}")
            return True
    return False
async def boss_cycle_checker(app):
    print("[BOSS] Фоновая задача стартовала!")
    while True:
        try:
            boss = load_boss()
            now = time.time()
            if boss["state"] == "sleeping":
                wake_time = boss["last_reset"] + BOSS_SLEEP_TIME
                sleep_time = max(0, wake_time - now)
                print(f"[BOSS] Спит, осталось {sleep_time} сек")
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                # Пробуждение!
                boss = init_boss()
                boss["state"] = "alive"
                boss["last_reset"] = time.time()
                save_boss(boss)
                print("[BOSS] Пробудился!")
                msg = "💀 Новый БОСС пробудился! Используйте /boss чтобы атаковать!"
                for cid in load_boss_chats():
                    try:
                        await app.bot.send_message(int(cid), msg)
                    except Exception as e:
                        print(f"[BOSS NOTIFY ERROR] {e}")
            elif boss["state"] == "alive":
                # Если босс жив, но HP = 0, усыпляем сразу!
                if boss["hp"] <= 0:
                    print("[BOSS] HP = 0, усыпляем!")
                    boss["state"] = "sleeping"
                    boss["hp"] = 0
                    boss["last_reset"] = time.time()
                    save_boss(boss)
                    msg = "😴 Босс ушёл в спячку. Он вернётся через 1 день."
                    for cid in load_boss_chats():
                        try:
                            await app.bot.send_message(int(cid), msg)
                        except Exception as e:
                            print(f"[BOSS SLEEP NOTIFY ERROR] {e}")
                    continue  # чтобы не заснуть снова!
                end_time = boss["last_reset"] + BOSS_ALIVE_TIME
                sleep_time = max(0, end_time - now)
                print(f"[BOSS] Жив, осталось {sleep_time} сек")
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                boss["state"] = "sleeping"
                boss["hp"] = 0
                boss["last_reset"] = time.time()
                save_boss(boss)
                msg = "😴 Босс ушёл в спячку. Он вернётся через 1 день."
                for cid in load_boss_chats():
                    try:
                        await app.bot.send_message(int(cid), msg)
                    except Exception as e:
                        print(f"[BOSS SLEEP NOTIFY ERROR] {e}")
            else:
                boss = init_boss()
                boss["state"] = "alive"
                boss["last_reset"] = time.time()
                save_boss(boss)
        except Exception as e:
            print(f"[BOSS ERROR] {e}")
        await asyncio.sleep(1)
async def cmd_bosstop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    boss = load_boss()
    attacks = boss.get("attacks", {})

    if not attacks:
        await update.message.reply_text("📭 Пока никто не атаковал босса.")
        return

    users = load_user_data()
    top = sorted(attacks.items(), key=lambda x: x[1], reverse=True)

    msg = "🏆 <b>Топ урона по боссу</b>:\n\n"
    for i, (uid, dmg) in enumerate(top[:10], start=1):
        uname = users.get(uid, {}).get("username", "??")
        msg += f"{i}. {at_no_mention(uname)} — {dmg} урона\n"

    msg += f"\n💀 Осталось HP: {boss['hp']}/{boss['max_hp']}"
    await update.message.reply_text(msg, parse_mode="HTML")

def try_new_vote(app=None):
    vote = load_daily_vote()
    now = datetime.datetime.now()
    today = now.date().isoformat()
    if vote.get("today") != today:
        try:
            complete_vote_day()
        except Exception as e:
            print(f"[VOTE] Ошибка завершения: {e}")
        tank_names = [t["name"] for t in tanks]
        options = random.sample(tank_names, 2)
        vote_data = {
            "today": today,
            "options": options,
            "votes": {},
            "winner": None
        }
        save_daily_vote(vote_data)
        if app:
            msg = (
                f"🗳 <b>Новое голосование!</b>\n"
                f"Сегодня участвуют: <b>{options[0]}</b> и <b>{options[1]}</b>\n"
                "Голосуй через /vote"
            )
            for chat_id in load_vote_chats():
                try:
                    asyncio.create_task(app.bot.send_message(int(chat_id), msg, parse_mode="HTML"))
                except Exception as e:
                    print(f"[VOTE NOTIFY ERROR] {e}")
        return True
    return False

def try_end_auction(app=None):
    auction = load_auction()
    now = time.time()
    if auction.get("active") and now >= auction["end_time"]:
        auction["active"] = False
        save_auction(auction)
        chats = load_auction_chats()
        if auction["highest_bidder"]:
            winner = get_user(auction["highest_bidder"])
            winner["points"] -= auction["highest_bid"]
            if auction["tank"]["name"] not in winner.get("collected", []):
                winner["collected"].append(auction["tank"]["name"])
            save_user(winner["user_id"], winner)
            text = (
                f"🏅 Победитель аукциона: @{winner['username']}!\n"
                f"Танк <b>{auction['tank']['name']}</b> добавлен в коллекцию!"
            )
        else:
            text = "😕 Аукцион завершён без победителя."
        if app:
            for chat_id in chats:
                try:
                    asyncio.create_task(app.bot.send_message(int(chat_id), text, parse_mode="HTML"))
                except Exception as e:
                    print(f"[АУКЦИОН] Не удалось отправить в {chat_id}: {e}")
        return True
    return False

async def notify_boss_awake(app):
    chats = load_boss_chats()
    text = "💀 Новый БОСС пробудился! Используйте /boss чтобы атаковать!"
    for chat_id in chats:
        try:
            await app.bot.send_message(int(chat_id), text)
        except Exception as e:
            print(f"[BOSS NOTIFY ERROR] {e}")

async def cmd_bossinfo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try_wake_boss(context.application)
    boss = load_boss()
    now = time.time()

    state = boss.get("state", "alive")
    hp = boss.get("hp", 0)
    max_hp = boss.get("max_hp", 100000)
    last_reset = boss.get("last_reset", now)
    attacks = boss.get("attacks", {})

    hp_percent = round((hp / max_hp) * 100)

    if state == "sleeping":
        next_awake = last_reset + BOSS_SLEEP_TIME
        remaining = max(0, next_awake - now)
        remaining_str = str(timedelta(seconds=int(remaining)))

        msg = (
            f"😴 <b>Босс сейчас спит</b>\n"
            f"⏰ Пробуждение через: <b>{remaining_str}</b>\n"
            f"💀 Последнее HP перед отдыхом: <b>{hp}/{max_hp}</b>"
        )

    else:
        next_sleep = last_reset + BOSS_ALIVE_TIME
        remaining = max(0, next_sleep - now)
        remaining_str = str(timedelta(seconds=int(remaining)))

        msg = (
            f"🧟 <b>Босс в бою!</b>\n"
            f"❤️ HP: <b>{hp}/{max_hp}</b> ({hp_percent}%)\n"
            f"⏳ Уходит в спячку через: <b>{remaining_str}</b>\n"
            f"👥 Удары по боссу от <b>{len(attacks)}</b> игрок(ов)"
        )

    await update.message.reply_text(msg, parse_mode="HTML")

def calculate_duel_exp(user, is_win=True):
    rank_index = user.get("rank_index", 0)
    if is_win:
        exp = BASE_WIN_EXP - int(rank_index * RANK_SCALING_FACTOR)
        return max(exp, 1)
    else:
        exp = BASE_LOSS_EXP - int(rank_index * RANK_SCALING_FACTOR)
        return min(exp, -1)

def add_duel_exp(user, amount):
    messages = []

    old_rank_index = user["rank_index"]
    user["rank_exp"] += amount

    # Понижение лиги
    while user["rank_exp"] < 0 and user["rank_index"] > 0:
        user["rank_index"] -= 1
        previous_rank = RANKS[user["rank_index"]]
        user["rank_exp"] += previous_rank["max_exp"]

    # Защита: если это самая низкая лига, прогресс не уходит в минус
    if user["rank_index"] == 0 and user["rank_exp"] < 0:
        user["rank_exp"] = 0
        
    # 🔼 ПОВЫШЕНИЕ РАНГА
    while user["rank_index"] < len(RANKS) - 1:
        current_rank = RANKS[user["rank_index"]]
        if current_rank["max_exp"] == 0:
            break

        if user["rank_exp"] >= current_rank["max_exp"]:
            user["rank_exp"] -= current_rank["max_exp"]
            user["rank_index"] += 1
            new_rank = RANKS[user["rank_index"]]
            messages.append(f"🆙 Поздравляем!\nВы перешли в новую лигу: <b>{new_rank['name']}</b>!")
        else:
            break

    return "\n".join(messages) if messages else None

# Временное хранилище вызовов дуэлей
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

pending_duels = {}  # Временное хранилище вызовов)

# Команда /duel
pending_duels = {}  # временное хранилище

from telegram import InlineKeyboardMarkup, InlineKeyboardButton

async def cmd_duel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users = load_user_data()
    uid = str(update.effective_user.id)
    username = (update.effective_user.username or update.effective_user.first_name).lower()

    if len(context.args) != 1:
        await update.message.reply_text("⚔️ Используй: /duel @username")
        return

    # КД у вызывающего
    now = time.time()
    me = users.get(uid)
    if me and me.get("duel_cd_until", 0) > now:
        left = me["duel_cd_until"] - now
        await update.message.reply_text(f"⏳ Дуэль недоступна. Кулдаун: {format_hms(left)}")
        return

    target_username = context.args[0].lstrip("@").lower()
    if target_username == username:
        await update.message.reply_text("🙃 Нельзя вызвать самого себя.")
        return

    # Поиск соперника
    opponent_id = None
    for u_id, u in users.items():
        if u.get("username", "").lower() == target_username:
            opponent_id = u_id
            break

    if not opponent_id:
        await update.message.reply_text("❌ Противник не найден.")
        return

    player = users.get(uid)
    enemy = users.get(opponent_id)
    if not player or not enemy:
        await update.message.reply_text("❌ У одного из игроков нет профиля. Используй /tank")
        return

    # КД у соперника
    if enemy.get("duel_cd_until", 0) > now:
        left = enemy["duel_cd_until"] - now
        await update.message.reply_text(f"⏳ Противник на кулдауне ещё {format_hms(left)}.")
        return

    # Сохраняем вызов
    pending_duels[opponent_id] = uid

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Принять", callback_data=f"duel_accept:{uid}:{opponent_id}"),
            InlineKeyboardButton("❌ Отказаться", callback_data=f"duel_decline:{uid}:{opponent_id}")
        ]
    ])

    await update.message.reply_text(
        f"⚔️ @{player['username']} вызывает @{enemy['username']} на дуэль!\n"
        f"@{enemy['username']}, вы принимаете вызов?",
        reply_markup=keyboard
    )

# Обработка кнопок дуэли
async def duel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    parts = query.data.split(":")
    if len(parts) != 3:
        return

    action, attacker_id, defender_id = parts
    uid = str(query.from_user.id)
    if uid != defender_id:
        await query.answer("❌ Это не ваш вызов.", show_alert=True)
        return

    users = load_user_data()
    attacker, defender = users.get(attacker_id), users.get(defender_id)

    # Удаляем кнопки после любого действия
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except Exception:
        pass

    if action == "duel_decline":
        pending_duels.pop(defender_id, None)
        await query.message.reply_text("❌ Дуэль отклонена.")
        return

    if not attacker or not defender:
        await query.message.reply_text("❌ Один из игроков не найден.")
        return

    # Проверка на актуальность вызова
    if pending_duels.get(defender_id) != attacker_id:
        await query.message.reply_text("❌ Вызов не найден или устарел.")
        return

    # КД у обоих перед стартом боя
    now = time.time()
    if attacker.get("duel_cd_until", 0) > now:
        left = attacker["duel_cd_until"] - now
        await query.message.reply_text(f"⏳ @{attacker['username']} ещё на кулдауне {format_hms(left)}.")
        return
    if defender.get("duel_cd_until", 0) > now:
        left = defender["duel_cd_until"] - now
        await query.message.reply_text(f"⏳ @{defender['username']} ещё на кулдауне {format_hms(left)}.")
        return

    # Танки
    tanks1 = list(attacker.get("collected", []))
    tanks2 = list(defender.get("collected", []))

    if not tanks1 or not tanks2:
        await query.message.reply_text("❌ У кого-то нет танков для дуэли.")
        pending_duels.pop(defender_id, None)
        return

    duel_id = generate_duel_id()
    random.shuffle(tanks1)
    random.shuffle(tanks2)
    tanks1 = tanks1[:MAX_TANKS_PER_PLAYER]
    tanks2 = tanks2[:MAX_TANKS_PER_PLAYER]

    hp1, hp2 = 5000, 5000
    log_lines = []
    max_hits = max(len(tanks1), len(tanks2))

    for i in range(max_hits):
        if hp1 <= 0 or hp2 <= 0:
            break
        if i < len(tanks1):
            t = next((t for t in tanks if t["name"] == tanks1[i]), None)
            if t:
                dmg, line = process_attack(attacker, defender, t)
                hp2 -= dmg
                log_lines.append(line)
        if i < len(tanks2):
            t = next((t for t in tanks if t["name"] == tanks2[i]), None)
            if t:
                dmg, line = process_attack(defender, attacker, t)
                hp1 -= dmg
                log_lines.append(line)

    hp1 = max(0, hp1)
    hp2 = max(0, hp2)

    if hp1 > hp2:
        winner, loser = attacker, defender
    elif hp2 > hp1:
        winner, loser = defender, attacker
    else:
        winner = random.choice([attacker, defender])
        loser = defender if winner == attacker else attacker

    # Выдаём кулдаун обоим
    cd_until = time.time() + DUEL_COOLDOWN
    attacker["duel_cd_until"] = cd_until
    defender["duel_cd_until"] = cd_until

    # Награды
    winner["points"] += WIN_REWARD
    loser["points"] = max(0, loser.get("points", 0) - LOSS_PENALTY)

    # Миссии
    check_mission(winner["user_id"], "duel_win", 1)
    check_mission(winner["user_id"], "points_gain", WIN_REWARD)

    # Ранг-опыт
    xp_win = calculate_duel_exp(winner, True)
    xp_lose = calculate_duel_exp(loser, False)
    lvl_msg = add_duel_exp(winner, xp_win)
    add_duel_exp(loser, -abs(xp_lose))

    winner["duel_wins"] = winner.get("duel_wins", 0) + 1
    winner["duel_total"] = winner.get("duel_total", 0) + 1
    loser["duel_total"] = loser.get("duel_total", 0) + 1

    save_user(winner["user_id"], winner)
    save_user(loser["user_id"], loser)

    full_log = "\n".join(log_lines)
    save_duel_log(attacker["user_id"], duel_id, full_log)
    save_duel_log(defender["user_id"], duel_id, full_log)

    pending_duels.pop(defender_id, None)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=(
            f"🏁 <b>Поединок завершён!</b>\n\n"
            f"❤️ @{attacker['username']} — {hp1} HP\n"
            f"💚 @{defender['username']} — {hp2} HP\n\n"
            f"🏆 Побеждает: <b>@{winner['username']}</b>\n"
            f"💰 +{WIN_REWARD} баллов | 📉 -{LOSS_PENALTY} у проигравшего\n"
            f"📈 +{xp_win} XP, -{abs(xp_lose)} XP\n"
            f"⏳ Кулдаун дуэлей: {format_hms(DUEL_COOLDOWN)} у обоих\n"
            f"📂 Лог боя: /log {duel_id} (в ЛС)"
        ),
        parse_mode="HTML"
    )

# /log <DUEL_ID> — лог боя в ЛС
async def cmd_duel_log(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        return await update.message.reply_text("🔒 Команда работает только в ЛС.")

    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not context.args:
        return await update.message.reply_text("🧾 Используйте пример: /log ABC123")

    duel_id = context.args[0].upper()
    logs = user.get("duel_logs", {})

    if duel_id not in logs:
        return await update.message.reply_text("❌ Лог не найден. Проверь ID.")

    await update.message.reply_text(
        f"📜 <b>Лог боя #{duel_id}</b>:\n\n{logs[duel_id]}",
        parse_mode="HTML"
    )
    
import random, string
MISS_CHANCE = 0.15
CRIT_CHANCE = 0.15

RARITY_DMG = {
    "common": 600,
    "rare": 900,
    "super_rare": 950,
    "epic": 1000,
    "mythical": 1200,
    "legendary": 1500,
    "Super_Legendary": 2000,
    "exclusive": 3000,
    "super_legendary": 2000,
    "halloween":5000
}

def generate_duel_id(length=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def save_duel_log(uid, duel_id, log):
    user = get_user(uid)
    logs = user.setdefault("duel_logs", {})
    logs[duel_id] = log
    logs = dict(list(logs.items())[-10:])
    user["duel_logs"] = logs
    save_user(uid, user)

def process_attack(attacker, defender, tank):
    name = tank["name"]
    rarity = tank["rarity"].lower()
    base_dmg = RARITY_DMG.get(rarity, 200)

    # базовые шансы
    miss = MISS_CHANCE
    crit = CRIT_CHANCE

    # бонус эксклюзива (как у тебя)
    if rarity == "exclusive":
        miss = max(0.0, MISS_CHANCE * 0.66)
        crit = min(0.9, CRIT_CHANCE + 0.05)

    roll = random.random()
    uname1 = attacker["username"]
    uname2 = defender["username"]

    if roll < miss:
        return 0, f"😬 <b>@{uname1}</b> ➡ <b>@{uname2}</b>\n🚫 <b>{name}</b>: Промах!\n"

    dmg = base_dmg * (2 if roll > 1 - crit else 1)
    dmg = int(dmg * (1.0 + get_commander_bonuses(attacker).get("duel_dmg_mult", 0.0)))

    # Прем умножитель (если есть)
    if 'has_premium' in globals() and has_premium(attacker):
        try:
            dmg = int(dmg * PREM_DUEL_DMG_MULT)
        except Exception:
            dmg = int(dmg * 1.10)
    else:
        dmg = int(dmg)

    # Эффекты предметов
    try:
        dmg = int(dmg * get_effect_mult(attacker, "duel_dmg_mult", 1.0))
        dmg = int(dmg * get_effect_mult(defender, "duel_taken_mult", 1.0))
    except Exception:
        pass

    # КЛАН-бафф атакующего
    try:
        bon_atk = get_clan_bonuses(attacker["user_id"])
        dmg = int(dmg * (1.0 + bon_atk.get("duel_dmg_mult", 0.0)))
    except Exception:
        pass

    if roll > 1 - crit:
        return dmg, f"💥 <b>@{uname1}</b> ➡ <b>@{uname2}</b>\n🔥 <b>{name}</b>: КРИТ! {dmg} урона!\n"
    else:
        return dmg, f"🎯 <b>@{uname1}</b> ➡ <b>@{uname2}</b>\n<b>{name}</b>: наносит {dmg} урона\n"
MAX_TANKS_PER_PLAYER = 10
WIN_REWARD = 10
LOSS_PENALTY = 5



async def cmd_duel_log(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        return await update.message.reply_text("🔒 Команда работает только в ЛС.")

    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not context.args:
        return await update.message.reply_text("🧾 Используйте пример: /log ABC123")

    duel_id = context.args[0].upper()
    logs = user.get("duel_logs", {})

    if duel_id not in logs:
        return await update.message.reply_text("❌ Лог не найден. Проверь ID.")

    await update.message.reply_text(
        f"📜 <b>Лог боя #{duel_id}</b>:\n\n{logs[duel_id]}",
        parse_mode="HTML"
    )

INVESTOR_ID = 1148587822 # id инвестора

async def cmd_addpromo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in [OWNER_ID, INVESTOR_ID]:
        await update.message.reply_text("⛔ Только владелец или инвестор могут создавать промо.")
        return

    if len(context.args) < 5:
        await update.message.reply_text("❗ Пример:\n/addpromo summer 100 20 7 @canal1 @canal2")
        return

    code = context.args[0].lower()
    try:
        points = int(context.args[1])
        limit = int(context.args[2])
        days = int(context.args[3])
        channels = context.args[4:]
    except:
        return await update.message.reply_text("⚠️ Проверь формат: /addpromo <код> <баллы> <лимит> <дней> @канал...")

    promos = load_promos()
    if code in promos:
        return await update.message.reply_text("❌ Такой промокод уже существует.")

    expires = int(time.time()) + days * 86400
    promos[code] = {
        "points": points,
        "limit": limit,
        "expires": expires,
        "channels": channels,
        "users": [],
        "created_by": update.effective_user.id
    }

    save_promos(promos)

    channel_list = "\n".join(channels)
    await update.message.reply_text(
        f"✅ Промо <b>{code}</b> создан!\n"
        f"💰 Баллов: {points}\n"
        f"👥 Лимит: {limit} использований\n"
        f"📅 Действует до: <b>{time.strftime('%d.%m.%Y', time.localtime(expires))}</b>\n"
        f"📢 Подписки:\n{channel_list}",
        parse_mode="HTML"
    )

async def cmd_promo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    username = update.effective_user.username or update.effective_user.first_name

    if not context.args:
        return await update.message.reply_text("❗ Используйте: /promo <код>")

    code = context.args[0].lower()
    promos = load_promos()

    if code not in promos:
        return await update.message.reply_text("❌ Промокод не найден.")

    promo = promos[code]

    if uid in promo["users"]:
        return await update.message.reply_text("🛑 Вы уже активировали этот промокод.")

    if len(promo["users"]) >= promo["limit"]:
        return await update.message.reply_text("🚫 Лимит использования промокода исчерпан.")

    if time.time() > promo["expires"]:
        return await update.message.reply_text("⌛ Срок действия промокода истёк.")

    # Проверка подписки на каждый канал
    for channel in promo["channels"]:
        try:
            member = await context.bot.get_chat_member(channel, int(uid))
            if member.status not in ["member", "administrator", "creator"]:
                raise Exception("not_subscribed")
        except:
            return await update.message.reply_text(
                f"📛 Вы не подписаны на {channel}. Пожалуйста, подпишитесь и попробуйте снова.")

    # Выдача баллов
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ У вас нет профиля. Напишите /tank для начала.")

    user["points"] += promo["points"]
    promo["users"].append(uid)
    save_user(uid, user)
    save_promos(promos)

    await update.message.reply_text(f"🎁 Промо <b>{code}</b> активирован! Вы получили <b>{promo['points']} баллов</b>.", parse_mode="HTML")

async def cmd_battlelog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not user or not user.get("battle_log"):
        await update.message.reply_text("🕹 У вас пока нет истории боёв.")
        return

    log = user["battle_log"]
    lines = ["🎖 <b>История последних боёв:</b>\n"]

    for entry in log[:10]:  # можно увеличить
        result = "✅ Победа" if entry["result"] == "win" else "❌ Поражение"
        color = "🟢" if entry["result"] == "win" else "🔴"
        lines.append(
            f"{color} <b>{result}</b> против @{entry['enemy']} ({entry['time']})\n"
            f"🔹 Вы: {entry['my_tank']} | 🆚 {entry['enemy_tank']}\n"
            f"📈 XP: {'+' if entry['xp'] > 0 else ''}{entry['xp']} XP\n"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

import time  # если не импортирован

# === PREMIUM CONFIG ===
PREMIUM_PREFIX = "👑 TITAN Premium"  # уникальный префикс премиума
PREM_SLOTS_P_TRIPLE = 0.040  # 3.2% три одинаковых (слегка выгоднее обычных)
PREM_SLOTS_P_PAIR   = 0.5  # 42.4% ровно пара
# RTP премиума ~ 100.8% (слегка в пользу премиума) — можно подкрутить по желанию

BASE_SLOTS_P_TRIPLE = 0.028  # 2.8% (близко к естественным 2.78%)
BASE_SLOTS_P_PAIR   = 0.416  # 41.6% (близко к естественным 41.67%)
# RTP обычных ~ 97.2% (как у тебя по равновероятным барабанам)

PREM_BOSS_DMG_MULT = 1.5   # +15% урона по боссу
PREM_DUEL_DMG_MULT = 1.5   # +10% урона в дуэлях
PREM_BANK_DAILY_RATE = 0.10 # +20% в сутки на банк для премиума
BASE_BANK_DAILY_RATE = 0.05 # +10% в сутки для обычных
PREM_BP_XP_MULT = 1.25      # +25% опыта для боевого пропуска

def has_premium(user) -> bool:
    try:
        return float(user.get("premium_until", 0)) > time.time()
    except:
        return False

async def cmd_prem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid) or {}
    active = has_premium(user)
    until = user.get("premium_until", 0)
    until_str = time.strftime('%d.%m.%Y %H:%M', time.localtime(until)) if active else "—"

    text = (
        "👑 <b>Премиум</b>\n"
        "Доступно только за реальные деньги. Для покупки — напишите: @d1fflI\n\n"
        "Что даёт премиум:\n"
        "• 🎰 Улучшенные шансы в слотах (чуть выше пары/тройки)\n"
        "• 💥 Больше урона по Боссу (+15%)\n"
        "• ⚔️ Больше урона в дуэлях (+10%)\n"
        "• 🏦 Банк: +20% в сутки (обычным +10%)\n"
        "• 🎟 Больше XP в Боевой Пропуск (+25% от миссий)\n"
        f"• 📛 Уникальный префикс: <b>{PREMIUM_PREFIX}</b>\n\n"
        f"Статус: <b>{'Активен' if active else 'Нет'}</b>\n"
        f"До: <b>{until_str}</b>"
    )
    await update.message.reply_text(text, parse_mode="HTML")

async def cmd_liga(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        uid = str(update.effective_user.id)
        user = get_user(uid)

        if not user:
            await update.message.reply_text("⚠️ Сначала используйте /tank, чтобы создать профиль.")
            return

        rank_index = user.get("rank_index", 0)
        rank_exp = user.get("rank_exp", 0)

        # Безопасность index
        if rank_index < 0 or rank_index >= len(RANKS):
            await update.message.reply_text("❌ Ошибка: ваш ранг не распознан. Используйте /tank.")
            return

        rank_data = RANKS[rank_index]
        rank_name = rank_data["name"]
        max_exp = rank_data["max_exp"] or '∞'

        await update.message.reply_text(
            f"🏅 <b>Ваша Лига</b>\n"
            f"🌟 {rank_name}\n"
            f"📈 Прогресс: <b>{rank_exp}/{max_exp}</b>",
            parse_mode="HTML"
        )

    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка в /liga: <code>{e}</code>", parse_mode="HTML")
        print(f"[ERROR] /liga: {e}")
    
# Кэш для запомненных media_group_id
processed_media_group_ids = set()

async def handle_sender_chat_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.message

        # Проверка: это пост от канала
        if not message or not message.sender_chat:
            return

        mgid = message.media_group_id

        if mgid:
            # Убедимся: если уже обрабатывали — выходим ✅
            if mgid in processed_media_group_ids:
                return
            # Добавляем в память
            processed_media_group_ids.add(mgid)

        # Отвечаем один раз: либо на одиночный пост, либо на начало группы
        await context.bot.send_message(
            chat_id=message.chat.id,
            text="🔽 Нажмите /tank, чтобы начать собирать свою коллекцию!",
            reply_to_message_id=message.message_id  # ОТВЕТ НА ПОСТ
        )

    except Exception as e:
        print(f"[Ошибка в handle_sender_chat_post]: {e}")

async def handle_channel_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.message

        # Проверим, что сообщение — это форвард из канала
        if not message or not hasattr(message, "forward_from_chat"):
            return  # это не форвард или вообще не сообщение

        if message.forward_from_chat and message.forward_from_chat.type == "channel":
            await context.bot.send_message(
                chat_id=message.chat.id,
                text="🔽 Нажмите /tank, чтобы начать собирать свою коллекцию!",
                reply_to_message_id=message.message_id  # главное! вложенный ответ
            )

    except Exception as e:
        print(f"[Ошибка в handle_channel_post]: {e}")
# /start
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    user = users.get(uid)
    args = context.args
    banned = load_banned_users()
    if uid in banned:
        await update.message.reply_text("🚫 Вы заблокированы и не можете использовать бота.")
        return

    # Создание профиля, если нет
    if not user:
        username = update.effective_user.username or update.effective_user.first_name
        user = {
            "user_id": uid,
            "username": username,
            "points": 0,
            "last_use": 0,
            "rank_index": 0,
            "rank_exp": 0,
            "last_active": time.time(),
            "collected": [],
            "battle_log": [],
            "clan": None,
            "duel_wins": 0,
            "duel_total": 0,
            "referrals": [],
        }
        users[uid] = user

    # Реферальная система
    if args and args[0].startswith("ref"):
        ref_id = args[0][3:]
        if ref_id != uid and ref_id in users:
            # Проверяем, не был ли уже приглашён этим рефералом
            if "ref_by" not in user:
                user["ref_by"] = ref_id
                users[uid] = user
                users[ref_id]["points"] += 100
                users[ref_id].setdefault("referrals", []).append(uid)
                save_user_data(users)
                await context.bot.send_message(
                    chat_id=ref_id,
                    text=f"🎉 Вы пригласили нового игрока! +100 баллов."
                )

    save_user_data(users)

    await update.message.reply_text(
        "👋 Привет! Я — Танковый Бот!\n"
        "🛡 Напиши /tank чтобы получить танк по шансам!\n"
        "📘 /command — список команд!\n\n"
        "🔗 Получи свою реферальную ссылку: /ref"
    )

async def cmd_ref(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    link = f"https://t.me/{context.bot.username}?start=ref{uid}"
    await update.message.reply_text(
        f"🔗 Ваша реферальная ссылка:\n{link}\n"
        "Приглашайте друзей и получайте +100 баллов за каждого!"
    )

import datetime as dt

def log_battle(user, result, enemy_name, my_tank, enemy_tank, xp):
    log_entry = {
        "result": result,  # "win" или "lose"
        "enemy": enemy_name,
        "my_tank": my_tank,
        "enemy_tank": enemy_tank,
        "xp": xp,  # положительный или отрицательный
        "time": datetime.now().strftime("%d.%m %H:%M")
    }
    user.setdefault("battle_log", []).insert(0, log_entry)  # новые — в начало
    # Можно обрезать лог, чтобы не рос бесконечно
    user["battle_log"] = user["battle_log"][:20]

# /tank — С шансами выпадения
from telegram.constants import ChatMemberStatus
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import Optional, Union, Sequence, Tuple

# === Обязательная подписка на канал ===
REQUIRED_CHANNEL = "@CardTankGame"  # канал, на который обязательно быть подписанным

from telegram.constants import ChatMemberStatus
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

async def ensure_required_sub(update, context):
    """
    True — если пользователь подписан на REQUIRED_CHANNEL.
    False — если нет (покажем кнопку «Подписаться» и попросим повторить команду).
    Бот должен быть админом канала.
    """
    try:
        uid = int(update.effective_user.id)
        ch = REQUIRED_CHANNEL
        try:
            member = await context.bot.get_chat_member(chat_id=ch, user_id=uid)
            status = getattr(member, "status", None)
            if status in (ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
                return True
            reason = f"Статус: {status}"
        except Exception as e:
            reason = str(e)

        link = f"https://t.me/{str(ch).lstrip('@')}"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📢 Подписаться", url=link)]])
        msg = (
            f"🔒 Чтобы использовать эту команду, подпишитесь на {ch} и повторите:\n"
            f"<code>/tank</code>\n\n(Причина: {reason})"
        )
        if getattr(update, "message", None):
            await update.message.reply_text(msg, parse_mode="HTML", reply_markup=kb)
        else:
            await context.bot.send_message(update.effective_chat.id, msg, parse_mode="HTML", reply_markup=kb)
        return False
    except Exception as e:
        # Если вдруг не удалось проверить — не блокируем, но логируем
        print(f"[SUB CHECK ERROR] {e}")
        return True


# === /tank с проверкой подписки ===
import time, random
from datetime import timedelta

async def cmd_tank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # 1) Проверка подписки (обязательная)
    ok = await ensure_required_sub(update, context)
    if not ok:
        return

    # 2) Инициализация
    uid = str(update.effective_user.id)
    username = update.effective_user.username or update.effective_user.first_name
    chat_id = update.effective_chat.id
    now = time.time()
    banned = load_banned_users()
    if uid in banned:
        await update.message.reply_text("🚫 Вы заблокированы и не можете использовать бота.")
        return

    # запомним чат для аукциона/босса (если есть)
    try:
        remember_auction_chat(chat_id)
    except Exception:
        pass

    # профиль
    users = load_user_data()
    if uid not in users:
        users[uid] = {
            "user_id": uid,
            "username": username,
            "points": 0,
            "last_use": 0,
            "rank_index": 0,
            "rank_exp": 0,
            "last_active": now,
            "collected": [],
            "stars": {},  # звёзды
            "battle_log": [],
            "clan": None,
            "duel_wins": 0,
            "duel_total": 0,
            "settings": {"show_drop_image": True, "hide_profile": False},
        }
        save_user_data(users)

    user = users[uid]
    user["last_active"] = now
    user["username"] = username

    # 3) КД
    try:
        base_cd = int(COOLDOWN)
    except Exception:
        base_cd = 0
    try:
        is_premium = bool(has_premium(user))
    except Exception:
        is_premium = False
    cd = base_cd // 2 if is_premium else base_cd
    if user.get("last_use", 0) > 0 and now - user["last_use"] < cd:
        wait_time = int(cd - (now - user["last_use"]))
        await context.bot.send_message(chat_id, f"🕒 Подождите: {str(timedelta(seconds=wait_time))}")
        return

    # 4) Выбор редкости и конкретного танка
    try:
        rarity_weights = dict(RARITY_WEIGHTS)
    except Exception:
        rarity_weights = {}
        for t in tanks:
            rarity_weights[t.get("rarity", "common")] = rarity_weights.get(t.get("rarity","common"), 0) + 1

    if is_premium:
        for k in ("rare", "super_rare", "epic", "legendary", "mythical"):
            if k in rarity_weights:
                rarity_weights[k] = int(rarity_weights[k] * 2) or 1

    rarities = list(rarity_weights.keys())
    weights = list(rarity_weights.values())
    chosen_rarity = random.choices(rarities, weights=weights, k=1)[0]

    rarity_to_tanks = {}
    for t in tanks:
        rarity_to_tanks.setdefault(t.get("rarity", "common"), []).append(t)
    pool = rarity_to_tanks.get(chosen_rarity, []) or list(tanks)
    tank = random.choice(pool)

    name = tank.get("name", "???")
    desc = tank.get("description", "")
    emoji = RARITY_EMOJIS.get(tank.get("rarity", ""), "❓")
    image = tank.get("image")
    try:
        points_gain = int(RARITY_POINTS.get(tank.get("rarity", ""), 1))
    except Exception:
        points_gain = 1

    # 5) Статистика и профиль
    try:
        add_global_stat("tank_opened", 1, uid)
    except Exception:
        pass

    is_new = False
    if name not in user.get("collected", []):
        user["collected"].append(name)
        is_new = True

    user["points"] = int(user.get("points", 0)) + points_gain
    pg_mult = 1.0 + get_commander_bonuses(user).get("points_gain_mult", 0.0)
    points_gain = int(points_gain * pg_mult)
    user["points"] = int(user.get("points", 0)) + points_gain
    user["last_use"] = now
    if is_halloween_active():
        base = 1 if random.random() < 0.12 else 0
        if base:
            add = int(get_global_add("candies_add", 0.0))
            mult = float(get_global_mult("candies_mult", 1.0))
            amt = max(1, int(base * mult) + add)
            add_candies(uid, amt)
            try:
                await context.bot.send_message(chat_id, f"🍬 Вы нашли {amt} конфетку(и)!")
            except: pass

    # чаты босса
    try:
        boss_chats = load_boss_chats()
        if str(chat_id) not in boss_chats:
            boss_chats[str(chat_id)] = {"added": now}
            save_boss_chats(boss_chats)
    except Exception:
        pass

    # Сохраняем профиль
    save_user(uid, user)

    # 6) Миссии/ивенты
    try:
        completed1 = check_mission(uid, "tank_open", 1)
    except Exception:
        completed1 = []
    try:
        completed2 = check_mission(uid, "points_gain", points_gain)
    except Exception:
        completed2 = []
    for typ, desc_m, xp in (completed1 + completed2):
        try:
            await context.bot.send_message(chat_id, f"✅ Миссия выполнена: {desc_m} — +{xp} XP для /pass!")
        except Exception:
            pass

    # 7) Сообщение игроку
    user_mention = f"<a href='tg://user?id={update.effective_user.id}'>{update.effective_user.first_name}</a>"
    caption = (
        f"<b>{h(name)}</b> ({emoji})\n"
        f"{h(desc)}\n\n"
        f"🎯 {user_mention}, вы получили <b>{points_gain}</b> балл(ов).\n"
        f"Всего: <b>{user['points']}</b>\n"
    )

    # 8) Дубликат → фрагмент звезды
    if not is_new:
        made, stars_now, pieces_now = add_star_pieces(user, name, 1)
        save_user(uid, user)
        try:
            if made > 0:
                bonus = int(stars_now * STAR_DAMAGE_PER_STAR * 100)
                await context.bot.send_message(
                    chat_id,
                    f"🧩 Дубликат: +1 фрагмент ⭐ для <b>{h(name)}</b> → ⭐{stars_now} (+{bonus}%)",
                    parse_mode="HTML"
                )
            else:
                await context.bot.send_message(
                    chat_id,
                    f"🧩 Дубликат: +1 фрагмент ⭐ для <b>{h(name)}</b> — {pieces_now}/{STAR_PIECES_PER_STAR}",
                    parse_mode="HTML"
                )
        except Exception:
            pass

    # 9) Настройка «Показывать картинку при /tank»
    show_img = True
    try:
        show_img = bool(user.get("settings", {}).get("show_drop_image", True))
    except Exception:
        show_img = True

    if show_img and image:
        try:
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=image,
                caption=caption,
                parse_mode="HTML",
                reply_to_message_id=getattr(update.message, "message_id", None)
            )
        except Exception as e:
            print(f"[TANK PHOTO ERROR] {e}")
            await context.bot.send_message(chat_id, caption + "\n⚠️ Картинка не загрузилась.", parse_mode="HTML")
    else:
        await context.bot.send_message(chat_id, caption, parse_mode="HTML")

async def callback_confirm_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)

    users = load_user_data()
    user = users.get(uid)

    if not user:
        await query.edit_message_text("⚠️ Сначала используйте /tank.")
        return

    now = time.time()
    if has_premium(user):
        until = time.strftime('%d.%m.%Y', time.localtime(user["premium_until"]))
        await query.edit_message_text(f"👑 У вас уже есть Премиум до <b>{until}</b>.", parse_mode="HTML")
        return

    if user.get("points", 0) < 1000:
        await query.edit_message_text("❌ Недостаточно очков. Требуется 1000.")
        return

    # Активируем
    user["points"] -= 1000
    user["premium_until"] = now + 7 * 86400
    save_user_data(users)

    until = time.strftime('%d.%m.%Y', time.localtime(user["premium_until"]))

    await query.edit_message_text(
        f"🎉 <b>Премиум активирован!</b>\n"
        f"👑 Действует до <b>{until}</b>\n"
        f"/tank теперь доступен чаще, шанс выше!",
        parse_mode="HTML"
    )

import time

def has_premium(user):
    try:
        return float(user.get("premium_until", 0)) > time.time()
    except:
        return False

async def cmd_get_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "👑 Премиум можно купить только в ЛС.\n"
            "Напишите мне в личку",
            parse_mode="HTML"
        )
        return
    uid = str(update.effective_user.id)         # 🔥 ЭТОГО НЕ ХВАТАЛО
    user = get_user(uid)    
    # остальной код: проверка баланса, выдача премиума и т.д.

    if not user:
        await update.message.reply_text("⚠️ Сначала используйте /tank для создания профиля.")
        return

    try:
        premium_until = float(user.get("premium_until", 0))

        if premium_until > time.time():
            until_str = time.strftime('%d.%m.%Y', time.localtime(premium_until))
            await update.message.reply_text(
                f"👑 У вас активен Премиум до <b>{until_str}</b>.",
                parse_mode="HTML"
            )
        else:
            await update.message.reply_text("❌ У вас пока нет Премиума.")

    except Exception as e:
        await update.message.reply_text(f"❗ Ошибка чтения премиума: {e}")

import time

PREMIUM_PREFIX = "👑 Премиум"

async def cmd_buy_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👑 Премиум продаётся только за реальные деньги.\n"
        "Для покупки — напишите @d1fflI",
        parse_mode="HTML"
    )

def premium_autofarm(user):
    now = time.time()
    last = user.get("premium_autofarm", 0)
    if has_premium(user) and now - last >= 3600:
        user["points"] += 1
        user["premium_autofarm"] = now
        save_user(user["user_id"], user)

async def cmd_bonus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    username = update.effective_user.username or update.effective_user.first_name
    chat_id = update.effective_chat.id

    users = load_user_data()
    user = users.get(uid)

    # Проверка: есть профиль и бонус не выдан
    if not user:
        await update.message.reply_text("Сначала используйте /tank для создания профиля.")
        return

    if user.get("bonus_given"):
        await update.message.reply_text("🎁 Вы уже получали бонус за подписку.")
        return

    # Список телеграм-каналов
    channels = ["@cardTankGame","@News_Chat_Hab"]

    not_subscribed = []

    for channel in channels:
        try:
            member = await context.bot.get_chat_member(chat_id=channel, user_id=uid)
            status = member.status
            if status not in ["member", "creator", "administrator"]:
                not_subscribed.append(channel)
        except Exception as e:
            not_subscribed.append(channel)

    if not_subscribed:
        msg = "😕 Чтобы получить бонус, подпишитесь на каналы:\n"
        for ch in not_subscribed:
            msg += f"👉 {ch}\n"
        await update.message.reply_text(msg)
        return

    # ✅ Всё ок — выдаём бонус
    user["points"] += 10
    user["bonus_given"] = True
    users[uid] = user
    save_user_data(users)

    await update.message.reply_text(
        f"🎉 Спасибо, @{username}! Вы подписались на каналы и получили +10 баллов!\n"
        f"💰 Теперь у вас {user['points']} баллов."
    )


def remove_inactive_users(threshold_days=7):
    now = time.time()
    threshold = threshold_days * 86400  # секунд в сутках
    users = load_user_data()
    clans = load_clans()
    removed = []

    for uid, user in list(users.items()):
        last = user.get("last_active") or user.get("last_use", 0)
        if now - last > threshold:
            # Удаляем из клана, если есть
            if user.get("clan"):
                clan = user["clan"]
                if clan in clans and uid in clans[clan]["members"]:
                    clans[clan]["members"].remove(uid)
                    # Если клан стал пуст — удаляем
                    if not clans[clan]["members"]:
                        del clans[clan]
            removed.append((uid, user["username"]))
            del users[uid]

    if removed:
        print(f"🧹 Удалено неактивных пользователей: {len(removed)}")
        for uid, uname in removed:
            print(f" - @{uname} ({uid})")

    save_user_data(users)
    save_clans(clans)
    
# /points
async def cmd_points(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    username = update.effective_user.username or update.effective_user.first_name
    await update.message.reply_text(
        f"🎯 @{username}, у вас {user['points'] if user else 0} балл(ов)."
    )
# /profile
from datetime import timedelta

from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import timedelta

from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import timedelta

# === PROFILE ===
import time
from datetime import timedelta
from telegram import InlineKeyboardMarkup, InlineKeyboardButton

def make_progress_bar(current, maximum, length=12):
    if not maximum or maximum == "∞":
        return "∞"
    try:
        current = max(0, int(current))
        maximum = max(1, int(maximum))
    except Exception:
        return "—"
    filled = int(length * current / maximum)
    empty = max(0, length - filled)
    return "█" * filled + "░" * empty

async def cmd_profile(update, context):
    """
    Профиль игрока:
    - /profile                — мой профиль
    - /profile 123456789      — по user_id
    - /profile @username      — по @юзернейму
    - /profile username       — по юзернейму без @
    Учитывает настройку settings.hide_profile (скрывать профиль от других).
    """
    chat_id = update.effective_chat.id
    users_arg = context.args

    # 1) Определяем чей профиль показывать
    if users_arg:
        arg = users_arg[0]
        target_user = None

        # Поиск по user_id
        if arg.isdigit():
            target_user = get_user(str(arg))
        # Поиск по username
        elif arg.startswith("@"):
            uname = arg[1:].lower()
            for u in load_user_data().values():
                if u.get("username", "").lower() == uname:
                    target_user = u
                    break
        else:
            uname = arg.lower()
            for u in load_user_data().values():
                if u.get("username", "").lower() == uname:
                    target_user = u
                    break

        user = target_user
        is_self = (user is not None and str(update.effective_user.id) == user.get("user_id"))
    else:
        # Свой профиль
        uid = str(update.effective_user.id)
        user = get_user(uid)
        is_self = True

    if not user:
        await context.bot.send_message(chat_id, "⚠️ Профиль не найден. Используйте /tank для создания.")
        return

    # 2) Скрытие профиля (если смотрим чужой)
    # кто смотрит
    viewer_uid = str(update.effective_user.id)
    owner_uid = str(user.get("user_id"))

    # если владелец включил скрытие — никому, кроме него самого, не показываем
    if user.get("settings", {}).get("hide_profile", False) and viewer_uid != owner_uid:
        await update.message.reply_text("🔒 Этот профиль скрыт пользователем.")
        return

    # 3) Данные профиля
    try:
        premium_until = float(user.get("premium_until", 0))
    except Exception:
        premium_until = 0.0
    premium_status = f"👑 <b>Премиум до {time.strftime('%d.%m.%Y', time.localtime(premium_until))}</b>" if premium_until > time.time() else "—"

    now = time.time()
    cd = COOLDOWN if isinstance(COOLDOWN, (int, float)) else 0
    last_use = float(user.get("last_use", 0))
    cd_left = int(cd - (now - last_use))
    cooldown = f"⏳ <b>Следующий танк через:</b> {str(timedelta(seconds=cd_left))}" if cd_left > 0 else "✅ <b>Новый танк доступен!</b>"

    collected = user.get("collected", [])
    clan_name = user.get("clan", "—")

    # Лига
    rank_index = int(user.get("rank_index", 0))
    rank_exp = int(user.get("rank_exp", 0))
    if rank_index < 0 or rank_index >= len(RANKS):
        rank_name = "—"
        max_exp = "∞"
    else:
        rank_name = RANKS[rank_index]["name"]
        max_exp = RANKS[rank_index]["max_exp"] or "∞"

    # Красивый прогресс-бар (если max_exp не ∞)
    if max_exp == "∞":
        pbar = "∞"
        prog_line = f"📈 <b>{rank_exp}/{max_exp}</b>"
    else:
        pbar = make_progress_bar(rank_exp, max_exp, length=12)
        prog_line = f"📈 <b>{rank_exp}/{max_exp}</b>  {pbar}"

    prefix = user.get("prefix", "")
    prefix_line = f"📛 <b>{prefix}</b>\n" if prefix else ""

    # Дуэли
    wins = int(user.get("duel_wins", 0))
    total = int(user.get("duel_total", 0))
    winrate = round((wins / total) * 100) if total > 0 else 0
    stats_line = f"🏆 <b>{wins} побед</b> из <b>{total}</b> дуэлей ({winrate}%)\n" if total > 0 else "🏆 <b>Нет дуэлей</b>\n"

    ensure_commander(user)
    cmeta = get_commander(user)
    cmdr_line = f"🧑‍✈️ <b>Командир:</b> {cmeta['emoji']} {h(cmeta['name'])}\n" if cmeta else "🧑‍✈️ <b>Командир:</b> —\n"

    # Банк
    bank = user.get("bank", {"amount": 0})
    bank_line = f"🏦 <b>Банк:</b> {int(bank.get('amount', 0))} баллов\n"

    # Кредит
    credit = user.get("credit")
    if credit:
        due_time = credit.get("taken_at", 0) + credit.get("due_seconds", 0)
        is_overdue = now > due_time
        credit_line = (
            f"💳 <b>Кредит:</b> {int(credit.get('amount', 0))} баллов\n"
            f"⏰ {'Просрочен!' if is_overdue else 'Не просрочен'}"
        )
    else:
        credit_line = "💳 <b>Кредит:</b> —"

    # Клан (ссылка на /clan_info)
    if clan_name and clan_name != "—":
        clan_line = f"🏰 <b>Клан:</b> <a href='https://t.me/{context.bot.username}?start=claninfo'>{h(clan_name)}</a>\n"
    else:
        clan_line = "🏰 <b>Клан:</b> —\n"

    # Заголовок
    title = f"👤 <b>Профиль @{h(user.get('username', user.get('user_id', '??')))}</b>\n"

    caption = (
        f"{title}"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{prefix_line}"
        f"💰 <b>Баллы:</b> {int(user.get('points', 0))}\n"
        f"{bank_line}"
        f"{credit_line}\n"
        f"🛡️ <b>Танков:</b> {len(collected)} / {len(tanks)}\n"
        f"{clan_line}"
        f"{cmdr_line}"     # ← вот здесь
        f"{stats_line}"
        f"{premium_status}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🏅 <b>Лига:</b> {h(rank_name)}\n"
        f"{cooldown}"
    )
    # Кнопки только если смотришь свой профиль
    if is_self:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎲 Мои танки", callback_data="profile_mytanks")],
            [InlineKeyboardButton("🎒 Инвентарь", callback_data="profile_inventory")],
            [InlineKeyboardButton("📘 Каталог предметов", callback_data="profile_items_info")],
            [InlineKeyboardButton("🏰 Клан", callback_data="profile_clan")]
        ])
    else:
        keyboard = None

    # 4) Попробуем отправить с аватаркой; fallback — текстом
    try:
        photos = await context.bot.get_user_profile_photos(user_id=int(user["user_id"]), limit=1)
        if photos.total_count > 0:
            file_id = photos.photos[0][0].file_id
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=file_id,
                caption=caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        else:
            await context.bot.send_message(chat_id, caption, parse_mode="HTML", reply_markup=keyboard)
    except Exception:
        await context.bot.send_message(
            chat_id,
            caption,
            parse_mode="HTML",
            reply_markup=keyboard
        )
async def send_inventory(uid: str, chat_id: int, context: ContextTypes.DEFAULT_TYPE, page: int = 1):
    user = get_user(uid)
    inv = user.get("items", {})
    entries = [(code, cnt) for code, cnt in inv.items()]
    entries.sort(key=lambda x: ITEMS.get(x[0], {}).get("name", x[0]).lower())

    PAGE = 10
    total = len(entries)
    total_pages = max(1, (total + PAGE - 1) // PAGE)
    page = max(1, min(page, total_pages))
    start = (page - 1) * PAGE
    subset = entries[start:start+PAGE]

    # активные эффекты (кратко)
    changed = cleanup_effects(user)
    if changed:
        save_user(uid, user)
    active = user.get("effects", [])
    eff_lines = []
    if active:
        for e in sorted(active, key=lambda z: z["expires"]):
            left = int(e["expires"] - time.time())
            if left <= 0: 
                continue
            key = e["key"]
            mult = e.get("mult", 1.0)
            h = left // 3600
            m = (left % 3600) // 60
            s = left % 60
            eff_name = {
                "boss_dmg_mult": "Босс урон x",
                "duel_dmg_mult": "Дуэли урон x",
                "duel_taken_mult": "Дуэли броня x",
                "slots_luck": "Удача в слотах",
                "bp_xp_mult": "БП XP x",
                "bank_rate_add": "Плюс к ставке банка +"
            }.get(key, key)
            if key in ("slots_luck",):
                eff_lines.append(f"• {eff_name} — {h:02d}:{m:02d}:{s:02d}")
            elif key == "bank_rate_add":
                eff_lines.append(f"• {eff_name}{mult:+.2f} — {h:02d}:{m:02d}:{s:02d}")
            else:
                eff_lines.append(f"• {eff_name}{mult:.2f} — {h:02d}:{m:02d}:{s:02d}")

    if not subset and not eff_lines:
        text = "🎒 Инвентарь пуст."
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🔄 Обновить", callback_data="inv_page:1")]])
    else:
        lines = []
        for code, cnt in subset:
            meta = ITEMS.get(code, {"name": code, "rarity": ""})
            label = meta["name"]
            rarity = meta.get("rarity", "")
            emoji = RARITY_EMOJIS.get(rarity, "") if rarity else ""
            lines.append(f"• {label} {emoji} — x{cnt}")
        inv_block = "\n".join(lines) if lines else "—"

        text = "🎒 <b>Инвентарь</b>\n"
        if eff_lines:
            text += "Активные эффекты:\n" + "\n".join(eff_lines) + "\n\n"
        text += inv_block

        buttons = []
        for code, cnt in subset:
            meta = ITEMS.get(code, {})
            if meta.get("use"):
                buttons.append([InlineKeyboardButton(f"Использовать: {meta['name']}", callback_data=f"useitem:{code}")])
        # Навигация
        nav = []
        if total_pages > 1:
            page = max(1, min(page, total_pages))
            if page > 1:
                nav.append(InlineKeyboardButton("◀️", callback_data=f"inv_page:{page-1}"))
            if page < total_pages:
                nav.append(InlineKeyboardButton("▶️", callback_data=f"inv_page:{page+1}"))
        if nav:
            buttons.append(nav)
        kb = InlineKeyboardMarkup(buttons)

    await context.bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=kb)

async def inventory_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    try:
        page = int(query.data.split(":")[1])
    except:
        page = 1
    await query.message.delete()
    await send_inventory(uid, query.message.chat.id, context, page=page)

async def use_item_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    if not user:
        await query.answer("Профиль не найден.", show_alert=True)
        return

    code = query.data.split(":", 1)[1]
    meta = ITEMS.get(code)
    if not meta:
        await query.answer("Неизвестный предмет.", show_alert=True)
        return
    if user_item_count(user, code) <= 0:
        await query.answer("У вас нет такого предмета.", show_alert=True)
        return

    use = meta.get("use", {})
    utype = use.get("type")
    applied_msg = None

    if utype == "effect":
        key = use["key"]
        mult = float(use["mult"])
        dur = int(use["duration_sec"])
        push_effect(user, key, mult, dur)
        remove_item(user, code, 1)
        save_user(uid, user)
        if key == "slots_luck":
            applied_msg = f"🍀 Удача в слотах активирована на {dur//60} мин."
        elif key == "bank_rate_add":
            applied_msg = f"🏦 Ставка банка увеличена на +{mult*100:.0f}% на {dur//3600} ч."
        else:
            applied_msg = "✅ Эффект активирован."
    elif utype == "crate":
        pool = use.get("pool", "default")
        prize_code = weighted_pick(ITEM_CRATE_POOLS.get(pool, []))
        prize_name = ITEMS.get(prize_code, {}).get("name", prize_code)
        remove_item(user, code, 1)
        save_user(uid, user)
        add_item(uid, prize_code, 1)
        applied_msg = f"🎁 Вы открыли кейс и получили: «{prize_name}»"
    else:
        await query.answer("Этот предмет нельзя использовать.", show_alert=True)
        return

    try:
        await query.message.edit_text(f"{applied_msg}", parse_mode="HTML")
    except:
        await context.bot.send_message(query.message.chat.id, f"{applied_msg}", parse_mode="HTML")
        
async def profile_buttons_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    username = user.get("username", "??") if user else "??"
    chat_id = query.message.chat.id

    if query.data == "profile_mytanks":
        # Сообщение в чат о нажатии кнопки
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"📦 @{username} нажал на кнопку <b>Мои танки</b>",
            parse_mode="HTML"
        )
        # Вывод коллекции танков
        if not user or not user.get("collected"):
            await query.message.reply_text("📦 У вас пока нет танков. Используйте /tank.")
            return
        msg = "🗂️ Ваша коллекция танков:\n\n"
        for name in user["collected"]:
            t = next((x for x in tanks if x["name"] == name), None)
            if t:
                emoji = RARITY_EMOJIS.get(t["rarity"], "")
                msg += f"• {name} {emoji}\n"
        await query.message.reply_text(msg)

    elif query.data == "profile_inventory":
        await context.bot.send_message(chat_id, f"🧭 Открываю инвентарь @{username}...")
        await send_inventory(uid, chat_id, context, page=1)

    elif query.data == "profile_items_info":
        await cmd_items_info(update, context)

    elif query.data == "profile_clan":
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"🏰 @{username} нажал на кнопку <b>Клан</b>",
            parse_mode="HTML"
        )
        # Вывод информации о клане
        if not user or not user.get("clan"):
            await query.message.reply_text("❌ Вы не в клане.")
            return
        clan_name = user["clan"]
        clans = load_clans()
        clan = clans.get(clan_name)
        if not clan:
            await query.message.reply_text("❌ Клан не найден.")
            return
        leader = get_user(clan['created_by'])
        deputy = get_user(clan.get('deputy')) if clan.get('deputy') else None
        created_ts = clan.get("created_at")
        if created_ts:
            created_at = time.strftime('%d.%m.%Y', time.localtime(created_ts))
        else:
            created_at = "неизвестно"
        member_count = len(clan["members"])
        msg = (
            f"🏰 <b>Клан: {clan_name}</b>\n"
            f"👑 Лидер: @{leader['username']}\n"
            f"🧭 Заместитель: @{deputy['username'] if deputy else '—'}\n"
            f"🗓 Создан: {created_at}\n"
            f"👥 Участников: {member_count}/{clan.get('max_members', 10)}\n"
            f"🏆 Лига: Пока не определена\n"
        )
        await query.message.reply_text(msg, parse_mode="HTML")
from telegram import InlineKeyboardMarkup, InlineKeyboardButton

# === INVENTORY COMMAND ===
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram import Update
from telegram.ext import ContextTypes

INV_PAGE_SIZE = 10

def render_inventory(uid: str, page: int = 1):
    user = get_user(uid)
    inv = user.get("items", {})
    entries = sorted(inv.items(), key=lambda x: ITEMS.get(x[0], {}).get("name", x[0]).lower())

    # Активные эффекты (очищаем истёкшие)
    changed = cleanup_effects(user)
    if changed:
        save_user(uid, user)
    active = user.get("effects", [])

    # Разбивка предметов по страницам
    total = len(entries)
    total_pages = max(1, (total + INV_PAGE_SIZE - 1) // INV_PAGE_SIZE)
    page = max(1, min(page, total_pages))
    start = (page - 1) * INV_PAGE_SIZE
    subset = entries[start:start + INV_PAGE_SIZE]

    # Шапка и активные эффекты
    lines = []
    lines.append(f"🎒 <b>Инвентарь</b> • Стр {page}/{total_pages}\n")

    if active:
        eff_lines = []
        now = time.time()
        for e in sorted(active, key=lambda z: z["expires"]):
            left = int(e["expires"] - now)
            if left <= 0:
                continue
            h = left // 3600
            m = (left % 3600) // 60
            s = left % 60
            key = e.get("key")
            mult = e.get("mult", 1.0)
            name = {
                "boss_dmg_mult": "Урон по Боссу x",
                "duel_dmg_mult": "Урон в дуэлях x",
                "duel_taken_mult": "Броня в дуэлях x",
                "slots_luck": "Удача в слотах",
                "bp_xp_mult": "XP БП x",
                "bank_rate_add": "Ставка банка +",
            }.get(key, key)
            if key == "slots_luck":
                eff_lines.append(f"• {name} — {h:02d}:{m:02d}:{s:02d}")
            elif key == "bank_rate_add":
                eff_lines.append(f"• {name}{mult:+.2f} — {h:02d}:{m:02d}:{s:02d}")
            else:
                eff_lines.append(f"• {name}{mult:.2f} — {h:02d}:{m:02d}:{s:02d}")
        if eff_lines:
            lines.append("Активные эффекты:")
            lines.extend(eff_lines)
            lines.append("")

    # Предметы
    if not subset:
        lines.append("— Пусто —")
    else:
        for code, cnt in subset:
            meta = ITEMS.get(code, {"name": code, "rarity": ""})
            label = meta["name"]
            rarity = meta.get("rarity", "")
            emoji = RARITY_EMOJIS.get(rarity, "") if rarity else ""
            lines.append(f"• {label} {emoji} — x{cnt}")

    text = "\n".join(lines)

    # Кнопки
    buttons = []
    # Кнопки "Использовать" для текущей страницы
    for code, cnt in subset:
        meta = ITEMS.get(code, {})
        if meta.get("use"):
            buttons.append([InlineKeyboardButton(f"Использовать: {meta['name']}", callback_data=f"useitem:{code}")])

    # Навигация
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton("◀️", callback_data=f"inv_page:{page-1}"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("▶️", callback_data=f"inv_page:{page+1}"))
    if nav:
        buttons.append(nav)

    kb = InlineKeyboardMarkup(buttons)
    return text, kb

async def cmd_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Только ЛС
    if update.effective_chat.type != "private":
        link = f"https://t.me/{context.bot.username}?start=inventory"
        await update.message.reply_text(
            "🔒 Инвентарь доступен только в личных сообщениях.\n"
            f"Откройте здесь: {link}"
        )
        return

    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала используйте /tank для создания профиля.")
        return

    text, kb = render_inventory(uid, page=1)
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)

async def inventory_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)

    try:
        page = int(query.data.split(":")[1])
    except:
        page = 1

    text, kb = render_inventory(uid, page=page)
    try:
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
    except:
        await context.bot.send_message(query.message.chat.id, text, parse_mode="HTML", reply_markup=kb)

async def use_item_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    if not user:
        await query.answer("Профиль не найден.", show_alert=True)
        return

    code = query.data.split(":", 1)[1]
    meta = ITEMS.get(code)
    if not meta:
        await query.answer("Неизвестный предмет.", show_alert=True)
        return
    if user_item_count(user, code) <= 0:
        await query.answer("У вас нет такого предмета.", show_alert=True)
        return

    use = meta.get("use", {})
    utype = use.get("type")

    # Применение эффекта (временный бафф)
    if utype == "effect":
        key = use["key"]
        mult = float(use["mult"])
        dur = int(use["duration_sec"])
        push_effect(user, key, mult, dur)
        remove_item(user, code, 1)
        save_user(uid, user)
        text = "✅ Эффект активирован."
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад к инвентарю", callback_data="inv_page:1")]])
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
        return

    # Открытие кейса (коробки)
    if utype == "crate":
        pool = use.get("pool", "default")
        pool_data = ITEM_CRATE_POOLS.get(pool, [])
        if not pool_data:
            await query.answer("Пул предметов пуст.", show_alert=True)
            return
        prize_code = weighted_pick(pool_data)
        prize_name = ITEMS.get(prize_code, {}).get("name", prize_code)
        # списываем кейс и добавляем приз
        remove_item(user, code, 1)
        save_user(uid, user)
        add_item(uid, prize_code, 1)

        text = f"🎁 Вы открыли кейс и получили: «{prize_name}»"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад к инвентарю", callback_data="inv_page:1")]])
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
        return

    await query.answer("Этот предмет нельзя использовать.", show_alert=True)

async def cmd_items_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Унифицированные данные о чате и способ отправки
    chat = update.effective_chat
    chat_id = chat.id if chat else None
    is_private = (chat and chat.type == "private")

    # Если не ЛС — даём ссылку для перехода
    if not is_private:
        link = f"https://t.me/{context.bot.username}?start=items"
        text = f"🔒 Доступно только в ЛС.\nОткройте здесь: {link}"
        if update.message:
            await update.message.reply_text(text)
        elif update.callback_query and chat_id:
            # В колбэке update.message == None, отправим новое сообщение в чат
            await context.bot.send_message(chat_id, text)
        return

    # Сформируем каталог предметов (по редкостям)
    lines = ["📘 <b>Каталог предметов</b>\n"]
    # Порядок как у танков (при необходимости подправь)
    order = [
        "Super_Legendary", "legendary", "mythical",
        "epic", "super_rare", "rare", "common", "exclusive"
    ]
    by_rarity = {}
    for code, meta in ITEMS.items():
        r = meta.get("rarity", "common")
        by_rarity.setdefault(r, []).append((code, meta))

    for r in order:
        arr = by_rarity.get(r, [])
        if not arr:
            continue
        arr.sort(key=lambda x: x[1]["name"].lower())
        lines.append(f"\n{RARITY_EMOJIS.get(r, r)}")
        for code, meta in arr:
            lines.append(f"• <b>{meta['name']}</b> — {meta['description']}")

    text = "\n".join(lines)

    # Отправляем в ЛС — одинаково работает и из команды, и из callback
    await context.bot.send_message(chat_id, text, parse_mode="HTML")

async def cmd_myprefixes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "📛 Посмотреть и выбрать префиксы можно только в личке с ботом.",
            parse_mode="HTML"
        )
        return

    uid = str(update.effective_user.id)
    user = get_user(uid)  # ← вот это добавь!

    if not user:
        return await update.message.reply_text("⚠️ У вас нет профиля.")

    prefixes = user.get("prefixes", [])
    active = user.get("prefix", "")

    if not prefixes:
        return await update.message.reply_text("📛 У вас ещё нет префиксов.")

    text = "📛 <b>Ваши префиксы:</b>\n\n"
    buttons = []

    for p in prefixes:
        check = "✅ " if p == active else "▫️"
        text += f"{check} <b>{p}</b>\n"
        row = []
        if p != active:
            row.append(InlineKeyboardButton(f"Выбрать", callback_data=f"setprefix:{p}"))
            row.append(InlineKeyboardButton(f"Продать", callback_data=f"sellprefix:{p}"))
        else:
            row.append(InlineKeyboardButton("Активен", callback_data="noop"))
        buttons.append(row)

    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="HTML"
    )

async def cmd_giveprefix(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может выдавать кастомные префиксы.")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Использование: /giveprefix <user_id или @username> <префикс>")
        return

    target = context.args[0]
    prefix = " ".join(context.args[1:])

    # Поиск пользователя по user_id или username
    users = load_user_data()
    user = None
    if target.isdigit():
        user = users.get(str(target))
    elif target.startswith("@"):
        username = target[1:].lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break
    else:
        username = target.lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break

    if not user:
        await update.message.reply_text("❌ Пользователь не найден.")
        return

    # Добавляем префикс
    user.setdefault("prefixes", [])
    if prefix not in user["prefixes"]:
        user["prefixes"].append(prefix)
    user["prefix"] = prefix
    save_user(user["user_id"], user)

    await update.message.reply_text(
        f"✅ Префикс <b>{prefix}</b> выдан пользователю @{user['username']}!",
        parse_mode="HTML"
    )

async def prefix_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    if not user:
        return await query.edit_message_text("⚠️ У вас нет профиля.")

    data = query.data

    if data.startswith("setprefix:"):
        name = data.split(":", 1)[1]
        if name not in user.get("prefixes", []):
            return await query.edit_message_text("❌ У вас нет такого префикса.")
        user["prefix"] = name
        save_user(uid, user)
        await query.edit_message_text(f"✅ Префикс <b>{name}</b> установлен!", parse_mode="HTML")

    elif data.startswith("sellprefix:"):
        name = data.split(":", 1)[1]
        if name not in user.get("prefixes", []):
            return await query.edit_message_text("❌ У вас нет такого префикса.")
        if name == user.get("prefix", ""):
            return await query.edit_message_text("❌ Нельзя продать активный префикс.")
        sell_price = 5000  # как в команде
        prefixes = user["prefixes"]
        prefixes.remove(name)
        user["prefixes"] = prefixes
        user["points"] = user.get("points", 0) + sell_price
        save_user(uid, user)
        await query.edit_message_text(
            f"✅ Префикс <b>{name}</b> продан за {sell_price} баллов.",
            parse_mode="HTML"
        )

    elif data == "noop":
        # Просто игнорируем нажатие на активный префикс
        await query.answer()

from telegram import InlineKeyboardMarkup, InlineKeyboardButton

async def cmd_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "🛒 Команда <b>/shop</b> доступна только в <b>личных сообщениях</b> боту.\n"
            "Нажмите сюда 👉 <a href='https://t.me/CartTanks_Bot?start=shop'>открыть магазин</a>",
            parse_mode="HTML",
            disable_web_page_preview=True
        )
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💵 Танковый Бокс (4000)", callback_data="buy_epicbox")],
        [InlineKeyboardButton("💵 Обычный кейс (1000)", callback_data="buy_case_common")],
        [InlineKeyboardButton("💵 Редкий кейс (2000)", callback_data="buy_case_rare")],
        [InlineKeyboardButton("💵 Суперредкий кейс (3500)", callback_data="buy_case_super_rare")],
        [InlineKeyboardButton("💵 Нищий кейс (2000)", callback_data="buy_case_poor")],
        [InlineKeyboardButton("📛 Префикс-Бокс (25000)", callback_data="buy_prefixbox")],
        [InlineKeyboardButton("⚡ Ультра-Кейс (10000)", callback_data="buy_ultrabox")],
        [InlineKeyboardButton("🎁 Кейс предметов (10000)", callback_data="buy_item_case10k")],
        [InlineKeyboardButton("🎖 Командир‑Бокс (20000)", callback_data="buy_cmd_case")],
    ])

    await update.message.reply_text(
        "🛒 <b>Магазин</b>\n\n"
        "💵 <b>Танковый Бокс</b> — эпический или легендарный танк (4000)\n"
        "💵 <b>Обычный кейс</b> — только обычные танки (1000)\n"
        "💵 <b>Редкий кейс</b> — только редкие танки (2000)\n"
        "💵 <b>Суперредкий кейс</b> — только суперредкие танки (3500)\n"
        "💵 <b>Нищий кейс</b> — может быть пустым, либо даст обычный/редкий/суперредкий танк (2000)\n"
        "📛 <b>Префикс-Бокс</b> — случайный префикс (25000)\n"
        "🎁 <b>Кейс предметов</b> — предметы и баффы (10000)\n"
        "⚡ <b>Ультра-Кейс</b> — топ-танк или уникальный префикс (10000)\n"
        "💵 <b>Командр-Бокс</b> — Командир который дает разные плюшки (20000)\n",
        parse_mode="HTML",
        reply_markup=keyboard
    )

async def shop_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    selected = query.data.strip()

    if not user:
        await query.edit_message_text("⚠️ Сначала используйте /tank.")
        return

    # Танковый Бокс (эпик+легендарный)
    if selected == "buy_epicbox":
        price = 4000
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 4000.")
        user["points"] -= price
        pool = [t for t in tanks if t["rarity"] in ("epic", "legendary")]
        reward = random.choice(pool)
        name = reward["name"]
        desc = reward["description"]
        emoji = RARITY_EMOJIS.get(reward["rarity"], "❓")
        image = reward["image"]
        reward_points = RARITY_POINTS.get(reward["rarity"], 1)
        if name not in user.get("collected", []):
            user["collected"].append(name)
        user["points"] += reward_points
        save_user(uid, user)
        await query.message.delete()
        return await context.bot.send_photo(
            chat_id=uid,
            photo=image,
            caption=(
                f"📦 <b>Вы открыли Танковый Бокс!</b>\n\n"
                f"<b>{name}</b> {emoji}\n"
                f"{desc}\n\n"
                f"🎯 +{reward_points} балл(ов)"
            ),
            parse_mode="HTML"
        )

    # Обычный кейс
    elif selected == "buy_case_common":
        price = 1000
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 1000.")
        user["points"] -= price
        pool = [t for t in tanks if t["rarity"] == "common"]
        reward = random.choice(pool)
        if reward["name"] not in user.get("collected", []):
            user["collected"].append(reward["name"])
        save_user(uid, user)
        await query.message.delete()
        return await context.bot.send_message(
            uid,
            f"📦 <b>Обычный кейс</b>\nВам выпал танк: <b>{reward['name']}</b> {RARITY_EMOJIS.get(reward['rarity'], '')}",
            parse_mode="HTML"
        )

    # Редкий кейс
    elif selected == "buy_case_rare":
        price = 2000
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 2000.")
        user["points"] -= price
        pool = [t for t in tanks if t["rarity"] == "rare"]
        reward = random.choice(pool)
        if reward["name"] not in user.get("collected", []):
            user["collected"].append(reward["name"])
        save_user(uid, user)
        await query.message.delete()
        return await context.bot.send_message(
            uid,
            f"📦 <b>Редкий кейс</b>\nВам выпал танк: <b>{reward['name']}</b> {RARITY_EMOJIS.get(reward['rarity'], '')}",
            parse_mode="HTML"
        )


    
    # Суперредкий кейс
    elif selected == "buy_case_super_rare":
        price = 3500
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 3500.")
        user["points"] -= price
        pool = [t for t in tanks if t["rarity"] == "super_rare"]
        reward = random.choice(pool)
        if reward["name"] not in user.get("collected", []):
            user["collected"].append(reward["name"])
        save_user(uid, user)
        await query.message.delete()
        return await context.bot.send_message(
            uid,
            f"📦 <b>Суперредкий кейс</b>\nВам выпал танк: <b>{reward['name']}</b> {RARITY_EMOJIS.get(reward['rarity'], '')}",
            parse_mode="HTML"
        )

    # Нищий кейс
    elif selected == "buy_case_poor":
        price = 2000
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 2000.")
        user["points"] -= price
        roll = random.randint(1, 100)
        if roll <= 30:
            msg = "📦 <b>Нищий кейс</b>\nПусто! Вам не повезло..."
        elif roll <= 60:
            pool = [t for t in tanks if t["rarity"] == "common"]
            reward = random.choice(pool)
            if reward["name"] not in user.get("collected", []):
                user["collected"].append(reward["name"])
            msg = f"📦 <b>Нищий кейс</b>\nВам выпал обычный танк: <b>{reward['name']}</b> {RARITY_EMOJIS.get(reward['rarity'], '')}"
        elif roll <= 85:
            pool = [t for t in tanks if t["rarity"] == "rare"]
            reward = random.choice(pool)
            if reward["name"] not in user.get("collected", []):
                user["collected"].append(reward["name"])
            msg = f"📦 <b>Нищий кейс</b>\nВам выпал редкий танк: <b>{reward['name']}</b> {RARITY_EMOJIS.get(reward['rarity'], '')}"
        else:
            pool = [t for t in tanks if t["rarity"] == "super_rare"]
            reward = random.choice(pool)
            if reward["name"] not in user.get("collected", []):
                user["collected"].append(reward["name"])
            msg = f"📦 <b>Нищий кейс</b>\nВам выпал суперредкий танк: <b>{reward['name']}</b> {RARITY_EMOJIS.get(reward['rarity'], '')}"
        save_user(uid, user)
        await query.message.delete()
        return await context.bot.send_message(uid, msg, parse_mode="HTML")

    # Префикс-бокс
    elif selected == "buy_prefixbox":
        price = 25000
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 25000.")
        user["points"] -= price

        rarities = [p["rarity"] for p in PREFIX_DROPS]
        weights = [PREFIX_WEIGHTS.get(r, 0) for r in rarities]
        reward = random.choices(PREFIX_DROPS, weights=weights, k=1)[0]
        prefix = reward["name"]
        rarity = reward["rarity"]
        emoji = RARITY_EMOJIS.get(rarity, "📛")

        user.setdefault("prefixes", [])
        new = False
        if prefix not in user["prefixes"]:
            user["prefixes"].append(prefix)
            new = True

        user["prefix"] = prefix
        save_user(uid, user)

        await query.message.delete()
        return await context.bot.send_message(
            chat_id=uid,
            text=(
                f"📛 <b>Префикс-Бокс открыт!</b>\n\n"
                f"{'🆕 Вы получили новый префикс!' if new else '📌 Такой префикс у вас уже был.'}\n\n"
                f"🎖 Новый префикс: <b>{prefix}</b> {emoji}\n"
                f"Выбран как активный!"
            ),
            parse_mode="HTML"
        )

    # Кейс предметов (10000) — ВНЕ ветки префикс-бокса!
    elif selected == "buy_item_case10k":
        price = 10000
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 10000.")
        user["points"] -= price
        save_user(uid, user)

        # Выдаём предмет-кейс, который открывается в инвентаре
        # Требует, чтобы в ITEMS был предмет "crate_premium" (use: {"type": "crate", "pool": "premium"})
        add_item(uid, "crate_premium", 1)

        await query.message.delete()
        return await context.bot.send_message(
            uid,
            "🎁 Вы купили «Премиум-кейс предметов». Откройте его: /inventory → Использовать.",
            parse_mode="HTML"
        )

    elif selected == "buy_cmd_case":
        price = 20000
        if user.get("points", 0) < price:
            return await query.edit_message_text(f"❌ Недостаточно баллов. Нужно {price}.")
        user["points"] -= price
        ensure_commander(user)
        # пул — сначала неоткрытые, иначе любой с компенсацией
        not_owned = [c for c in COMMANDERS if c not in user["commanders"]]
        if not_owned:
            code = random.choice(not_owned)
            user["commanders"].append(code)
            user["commander"] = code  # автоустановим
            meta = COMMANDERS[code]
            msg = f"🎖 Вы открыли: {meta['emoji']} <b>{meta['name']}</b>\n{meta['desc']}\n\nУстановлен как текущий."
        else:
            # дубликат → компенсация
            code = random.choice(list(COMMANDERS.keys()))
            comp = 3000
            user["points"] += comp
            meta = COMMANDERS[code]
            msg = f"🎖 Дубликат: {meta['emoji']} <b>{meta['name']}</b>\nКомпенсация: +{comp} баллов."
        save_user(uid, user)
        await query.message.delete()
        return await context.bot.send_message(uid, msg, parse_mode="HTML")

    # Ультра-Кейс
    elif selected == "buy_ultrabox":
        price = 10000
        if user["points"] < price:
            return await query.edit_message_text("❌ Недостаточно баллов. Нужно 10000.")
        user["points"] -= price
        roll = random.randint(1, 100)
        if roll <= 60:
            pool = [t for t in tanks if t["rarity"] in ("epic", "legendary", "mythical", "Super_Legendary")]
            reward = random.choice(pool)
            msg = (
                f"⚡ <b>Ультра-Кейс открыт!</b>\n\n"
                f"<b>{reward['name']}</b> {RARITY_EMOJIS.get(reward['rarity'], '')}\n"
                f"{reward['description']}\n"
            )
            if reward["name"] not in user.get("collected", []):
                user["collected"].append(reward["name"])
        else:
            prefix = random.choice([
                "👑 Ультра-Лорд", "🔥 Бессмертный", "💎 Элитный", "⚡ Турбо-Боец", "🦾 Механик", "🦸 Герой"
            ])
            user.setdefault("prefixes", [])
            if prefix not in user["prefixes"]:
                user["prefixes"].append(prefix)
            user["prefix"] = prefix
            msg = (
                f"⚡ <b>Ультра-Кейс открыт!</b>\n\n"
                f"📛 <b>Вам выпал уникальный префикс:</b> <b>{prefix}</b>\n"
                f"Он уже установлен в вашем профиле!"
            )
        save_user(uid, user)
        await query.message.delete()
        return await context.bot.send_message(uid, msg, parse_mode="HTML")

    # Fallback (на всякий случай)
    else:
        return await query.answer("Неизвестная покупка.", show_alert=True)
    
async def cmd_check_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("Нет профиля. Используй /tank")
        return

    if has_premium(user):
        dt = time.strftime('%d.%m.%Y %H:%M', time.localtime(user['premium_until']))
        await update.message.reply_text(f"👑 Премиум активен до: {dt}")
    else:
        await update.message.reply_text("💤 У вас нет Премиума.")

# /top
async def cmd_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    top = get_top_users()
    if not top:
        await update.message.reply_text("📭 Пока никто не набрал баллов.")
        return

    msg = "🏆 Топ игроков:\n\n"
    for i, user in enumerate(top, 1):
        name = user.get("username") or user.get("first_name") or "Без имени"
        msg += f"{i}. {name} — {user['points']} балл(ов)\n"
    await update.message.reply_text(msg)

def build_tank_filter_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("Все", callback_data="filter_all"),
            InlineKeyboardButton("Обычные ⚪", callback_data="filter_common"),
            InlineKeyboardButton("Редкие 🟢", callback_data="filter_rare")
        ],
        [
            InlineKeyboardButton("С.Редкие 🔵", callback_data="filter_super_rare"),
            InlineKeyboardButton("Эпические 🟣", callback_data="filter_epic"),
            InlineKeyboardButton("Мифические 🟠", callback_data="filter_mythical")
        ],
        [
            InlineKeyboardButton("Легендарные 🟡", callback_data="filter_legendary"),
            InlineKeyboardButton("Супер Легендарные 🔴", callback_data="filter_Super_Legendary")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

# === ROULETTE ===
# Игрок выбирает либо цвет (red/black/green | красное/черное/зелёное), либо число 0..36
# Выплата:
# - Угадал цвет (красный/черный): x2
# - Угадал цвет "зелёный" при выпадении 0: x9
# - Угадал точное число (например, 31): x10
# КД: 5 часов, минимальная ставка: 10 000

ROULETTE_COOLDOWN = 5 * 60    # 5 часов
ROULETTE_MIN_BET = 10_0000

# Стандартные красные числа европейской рулетки (0 — зелёный)
RED_NUMBERS = {
    1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36
}
def roulette_color(n: int) -> str:
    if n == 0:
        return "green"
    return "red" if n in RED_NUMBERS else "black"

COLOR_ALIASES = {
    "red": "red", "r": "red", "красное": "red", "красный": "red", "крас": "red",
    "black": "black", "b": "black", "черное": "black", "чёрное": "black", "черный": "black", "чёрный": "black", "чер": "black",
    "green": "green", "g": "green", "зелёное": "green", "зеленое": "green", "зел": "green", "зеленый": "green", "зелёный": "green"
}
COLOR_EMOJI = {"red": "🔴", "black": "⚫", "green": "🟢"}

def _fmt_hms(seconds: int) -> str:
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

async def cmd_roulette(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала используйте /tank.")
        return

    if not context.args or len(context.args) < 2:
        return await update.message.reply_text(
            "🎡 Рулетка — правила:\n"
            "• Цвет: красный/чёрный — x2, зелёный — x9\n"
            "• Число 0..36 — x10\n"
            f"• Минимальная ставка: {ROULETTE_MIN_BET}\n"
            "Примеры:\n"
            "<code>/roulette 100000 red</code>\n"
            "<code>/roulette 150000 31</code>\n"
            "<code>/roulette 200000 green</code>",
            parse_mode="HTML"
        )

    # КД
    now = time.time()
    cd_until = user.get("roulette_cd_until", 0)
    if now < cd_until:
        left = cd_until - now
        return await update.message.reply_text(f"⏳ Рулетка доступна через: { _fmt_hms(left) }")

    # Ставка
    bet_str = context.args[0]
    if not bet_str.isdigit():
        return await update.message.reply_text("❌ Ставка должна быть числом.")
    bet = int(bet_str)
    if bet < ROULETTE_MIN_BET:
        return await update.message.reply_text(f"❌ Минимальная ставка: {ROULETTE_MIN_BET}")
    if user.get("points", 0) < bet:
        return await update.message.reply_text("💸 Недостаточно баллов.")

    # Выбор игрока: цвет или число
    choice_str = " ".join(context.args[1:]).strip().lower().replace("ё", "е")
    is_number_bet = choice_str.isdigit()
    number_choice = None
    color_choice = None

    if is_number_bet:
        number_choice = int(choice_str)
        if number_choice < 0 or number_choice > 36:
            return await update.message.reply_text("❌ Число должно быть в диапазоне 0..36.")
    else:
        color_choice = COLOR_ALIASES.get(choice_str)
        if color_choice not in ("red", "black", "green"):
            return await update.message.reply_text("❌ Укажите цвет: red/black/green или красное/чёрное/зелёное.")

    # Списываем ставку
    user["points"] -= bet
    # Выставляем КД
    user["roulette_cd_until"] = now + ROULETTE_COOLDOWN

    # Спин
    spin = random.randint(0, 36)
    spin_color = roulette_color(spin)
    mult = 0

    if is_number_bet:
        mult = 10 if spin == number_choice else 0
    else:
        if color_choice == "green":
            mult = 9 if spin == 0 else 0
        else:
            mult = 2 if spin_color == color_choice else 0

    win = bet * mult
    if win > 0:
        user["points"] += win

    save_user(uid, user)

    # Статистика казино
    add_global_stat("casino_spent", bet, uid)
    if win > 0:
        add_global_stat("casino_won", win, uid)
    else:
        add_global_stat("casino_lost", bet, uid)

    # Миссия БП
    try:
        check_mission(uid, "casino_play", 1)
    except Exception:
        pass

    # Ответ
    spin_emoji = COLOR_EMOJI.get(spin_color, "")
    choice_text = f"{number_choice}" if is_number_bet else f"{COLOR_EMOJI[color_choice]} {color_choice.upper()}"
    result_text = (
        f"🎡 <b>Рулетка</b>\n"
        f"Выпало: <b>{spin}</b> {spin_emoji}\n"
        f"Ставка: <b>{bet}</b>\n"
        f"Вы выбрали: <b>{choice_text}</b>\n"
    )
    if win > 0:
        result_text += f"🏆 Выигрыш: <b>{win}</b> (x{mult})\n"
    else:
        result_text += "❌ Не повезло в этот раз.\n"

    left_next = user["roulette_cd_until"] - time.time()
    result_text += f"\n⏳ Следующая игра через: <b>{_fmt_hms(left_next)}</b>"

    await update.message.reply_text(result_text, parse_mode="HTML")

# === Boss random events (расширено) ===
BOSS_EVENTS = [
    {"key": "none", "title": "", "weight": 40},
    {"key": "uranium_shield", "title": "🛡 Урановый щит", "weight": 10},
    {"key": "risky_attack", "title": "🩸 Рисковая атака", "weight": 15},
    {"key": "inspiration", "title": "💪 Воодушевление", "weight": 10},
    {"key": "lucky", "title": "☘️ Удачник", "weight": 3},
    {"key": "double_shot", "title": "🔁 Двойной залп", "weight": 8},
    {"key": "ammo_jam", "title": "⚙️ Заклинило затвор", "weight": 3},
    {"key": "precision_shot", "title": "🎯 Выстрел в люк", "weight": 7},
    {"key": "chain_reaction", "title": "💥 Цепная реакция", "weight": 6},
    {"key": "ricochet", "title": "🪙 Рикошет", "weight": 5},
    {"key": "repair_drones", "title": "🛠 Дроны-ремонтники", "weight": 5},
    {"key": "overpenetration", "title": "🚀 Сверхпробитие", "weight": 3},
    {"key": "adrenaline", "title": "⚡ Адреналин", "weight": 5},
]
def roll_boss_event() -> dict:
    names = [e["key"] for e in BOSS_EVENTS]
    weights = [e["weight"] for e in BOSS_EVENTS]
    key = random.choices(names, weights=weights, k=1)[0]
    return next(e for e in BOSS_EVENTS if e["key"] == key)

def apply_boss_event(user: dict, damage: int, rarity: str, event: dict) -> tuple[int, str, bool]:
    key = event["key"]
    title = event.get("title", "")
    text = ""
    changed = False
    if key == "none":
        return damage, text, changed
    if key == "uranium_shield":
        return max(0, int(damage * 0.80)), f"\n{title}: −20% урона", changed
    if key == "risky_attack":
        if random.random() < 0.30:
            lose = min(50, int(user.get("points", 0)))
            user["points"] = max(0, user.get("points", 0) - lose)
            return damage, f"\n{title}: −{lose} очков за риск", True
        return damage, f"\n{title}: без потерь", changed
    if key == "inspiration":
        if rarity in {"mythical", "legendary", "Super_Legendary", "exclusive"}:
            return int(damage * 1.30), f"\n{title}: +30% (мифик+)", changed
        return damage, f"\n{title}: без эффекта (редкость ниже мифика)", changed
    if key == "lucky":
        if random.random() < 0.02:
            return int(damage * 10), f"\n{title}: КРИТ-удача! x10 урон", changed
        return damage, f"\n{title}: удача не сработала", changed
    if key == "double_shot":
        return int(damage * 1.50), f"\n{title}: +50% урона", changed
    if key == "ammo_jam":
        return 0, f"\n{title}: урон = 0", changed
    if key == "precision_shot":
        return int(damage * 1.80), f"\n{title}: +80% урона", changed
    if key == "chain_reaction":
        extra = random.randint(1000, 3000)
        return damage + extra, f"\n{title}: +{extra} урона", changed
    if key == "ricochet":
        return int(damage * 0.10), f"\n{title}: 90% урона потеряно (рикошет)", changed
    if key == "repair_drones":
        red = random.randint(500, 1500)
        return max(0, damage - red), f"\n{title}: −{red} от урона (босс подтянул ремонтников)", changed
    if key == "overpenetration":
        return damage * 2, f"\n{title}: x2 урон", changed
    if key == "adrenaline":
        mult = 1.40 if int(user.get("points", 0)) < 1000 else 1.10
        return int(damage * mult), f"\n{title}: {'+40%' if mult > 1.1 else '+10%'} к урону", changed
    return damage, text, changed

from html import escape as h
from telegram.error import BadRequest

async def safe_cq_answer(query, text=None, show_alert=False):
    try:
        await query.answer(text=text, show_alert=show_alert)
    except BadRequest as e:
        # «Query is too old...» — игнорируем
        if "query is too old" in str(e).lower() or "query id is invalid" in str(e).lower():
            pass
        else:
            raise

async def edit_or_send_fallback(query, context, text, kb):
    """
    Пытается отредактировать сообщение. Если нельзя редактировать — отправляет новое.
    На 'message is not modified' — ничего не делает (вообще не шлём дубль).
    """
    try:
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
        return "edited"
    except BadRequest as e:
        msg = str(e).lower()
        if "not modified" in msg:
            return "ignored"
        if "message to edit not found" in msg or "can't be edited" in msg:
            await context.bot.send_message(query.message.chat.id, text, parse_mode="HTML", reply_markup=kb)
            return "sent"
        # остальные ошибки — пробрасываем наверх (пусть увидим в логах)
        raise

MYTANKS_PAGE_SIZE = 60  # сколько строк на страницу (под лимит 4096 символов)
RARITY_ORDERED = [
    "exclusive",
    "forgotten",
    "Super_Legendary",
    "legendary",
    "mythical",
    "epic",
    "super_rare",
    "rare",
    "common",
]

def norm_rarity(r):
    return "Super_Legendary" if (r or "").lower() == "super_legendary" else r

def _rarity_label(r):
    return "Все" if r == "all" else RARITY_EMOJIS.get(r, r)

def _mytanks_filtered_lines(user, rarity):
    """Вывод строк: '• имя (эмодзи) ⭐x(+yy%) p/N' с фильтром по редкости."""
    names = sorted(user.get("collected", []), key=lambda s: s.lower())
    out = []
    for name in names:
        t = next((x for x in tanks if x["name"] == name), None)
        if not t:
            continue
        r = norm_rarity(t.get("rarity", ""))
        if rarity != "all" and r != rarity:
            continue
        emoji = RARITY_EMOJIS.get(r, "")
        out.append(f"• {h(name)} {emoji}{star_label(user, name)}")
    return out

def _mytanks_kb(rarity, page, total_pages):
    # Фильтры (2 ряда)
    filt1 = [
        InlineKeyboardButton(("✅ " if rarity=="all" else "") + "Все", callback_data=f"mytanks:all:1"),
        InlineKeyboardButton(("✅ " if rarity=="common" else "") + "⚪", callback_data=f"mytanks:common:1"),
        InlineKeyboardButton(("✅ " if rarity=="rare" else "") + "🟢", callback_data=f"mytanks:rare:1"),
        InlineKeyboardButton(("✅ " if rarity=="super_rare" else "") + "🔵", callback_data=f"mytanks:super_rare:1"),
    ]
    filt2 = [
        InlineKeyboardButton(("✅ " if rarity=="epic" else "") + "🟣", callback_data=f"mytanks:epic:1"),
        InlineKeyboardButton(("✅ " if rarity=="mythical" else "") + "🟠", callback_data=f"mytanks:mythical:1"),
        InlineKeyboardButton(("✅ " if rarity=="legendary" else "") + "🟡", callback_data=f"mytanks:legendary:1"),
        InlineKeyboardButton(("✅ " if rarity=="Super_Legendary" else "") + "🔴", callback_data=f"mytanks:Super_Legendary:1"),
        InlineKeyboardButton(("✅ " if rarity=="forgotten" else "") + "🟤", callback_data=f"mytanks:forgotten:1"),
    ]
    # Навигация
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton("◀️", callback_data=f"mytanks:{rarity}:{page-1}"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("▶️", callback_data=f"mytanks:{rarity}:{page+1}"))
    rows = [filt1, filt2]
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(rows)

BOSS_DAMAGE_RANGES["forgotten"] = (45000, 80000)  # между Super_Legendary и exclusive
EXP_RARITY_RISK["forgotten"] = 1.58
RARITY_DMG["forgotten"] = 2500  # между 2000 (Super_Legendary) и 3000 (exclusive)


def _mytanks_render(user, rarity="all", page=1):
    rarity = rarity if rarity in RARITY_ORDERED or rarity == "all" else "all"
    lines = _mytanks_filtered_lines(user, rarity)
    total = len(lines)
    total_pages = max(1, (total + MYTANKS_PAGE_SIZE - 1) // MYTANKS_PAGE_SIZE)
    page = max(1, min(page, total_pages))
    start = (page - 1) * MYTANKS_PAGE_SIZE
    end = start + MYTANKS_PAGE_SIZE
    subset = lines[start:end]

    title = f"🗂️ <b>Мои танки</b> • фильтр: <b>{_rarity_label(rarity)}</b>\n" \
            f"Всего: <b>{total}</b> • Стр <b>{page}/{total_pages}</b>\n\n"
    text = title + ("\n".join(subset) if subset else "—")
    kb = _mytanks_kb(rarity, page, total_pages)
    return text, kb

# Безопасные колбэки
async def safe_cq_answer(query, text=None, show_alert=False):
    try:
        await query.answer(text=text, show_alert=show_alert)
    except BadRequest as e:
        m = str(e).lower()
        if "query is too old" in m or "query id is invalid" in m:
            pass
        else:
            raise

async def edit_or_send_fallback(query, context, text, kb):
    try:
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
        return "edited"
    except BadRequest as e:
        msg = str(e).lower()
        if "not modified" in msg:
            return "ignored"
        if "message to edit not found" in msg or "can't be edited" in msg:
            await context.bot.send_message(query.message.chat.id, text, parse_mode="HTML", reply_markup=kb)
            return "sent"
        raise

# Команда /mytanks
async def cmd_mytanks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user or not user.get("collected"):
        await update.message.reply_text("📦 У вас пока нет танков. Используйте /tank.")
        return
    text, kb = _mytanks_render(user, rarity="all", page=1)
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)

# Колбэк пагинации/фильтров
async def mytanks_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await safe_cq_answer(q)

    try:
        _, rarity, page_str = q.data.split(":")
        page = int(page_str)
    except Exception:
        rarity, page = "all", 1

    uid = str(q.from_user.id)
    user = get_user(uid)
    if not user or not user.get("collected"):
        try:
            await q.edit_message_text("📦 У вас пока нет танков.")
        except Exception:
            await context.bot.send_message(q.message.chat.id, "📦 У вас пока нет танков.")
        return

    # антидубль: не делать дважды одно и то же для одного message_id
    last_key = ("mytanks_last", q.message.message_id)
    cur_val = (rarity, page)
    if context.user_data.get(last_key) == cur_val:
        return

    text, kb = _mytanks_render(user, rarity=rarity, page=page)
    try:
        await edit_or_send_fallback(q, context, text, kb)
    except BadRequest:
        try:
            await context.bot.send_message(q.message.chat.id, text, parse_mode="HTML", reply_markup=kb)
        except Exception:
            pass
    context.user_data[last_key] = cur_val
from telegram.error import BadRequest

async def handle_tank_filter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    try:
        await query.answer()
    except BadRequest:
        pass

    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not user or not user.get("collected"):
        try:
            await query.edit_message_text("📦 У вас пока нет танков.")
        except Exception:
            await context.bot.send_message(query.message.chat.id, "📦 У вас пока нет танков.")
        return

    filter_key = query.data.replace("filter_", "")
    # Фильтрация
    filtered = []
    for name in user["collected"]:
        t = next((x for x in tanks if x["name"] == name), None)
        if not t:
            continue
        if filter_key != "all":
            if filter_key == "Super_Legendary":
                if t["rarity"] != "Super_Legendary":
                    continue
            else:
                if t["rarity"] != filter_key:
                    continue
        emoji = RARITY_EMOJIS.get(t["rarity"], "")
        filtered.append(f"• {name} {emoji}")

    header = f"🗂️ Танки ({'все' if filter_key=='all' else filter_key}): {len(filtered)}"
    text = "\n".join([header, ""] + (filtered or ["—"]))
    chunks = split_text_by_limit(text)

    # Пытаемся отредактировать первое сообщение
    try:
        await query.edit_message_text(
            chunks[0],
            reply_markup=build_tank_filter_keyboard()
        )
    except BadRequest as e:
        # если «message is not modified» или нельзя редактировать — шлём новое
        await context.bot.send_message(query.message.chat.id, chunks[0], reply_markup=build_tank_filter_keyboard())

    # Остальные куски — новыми сообщениями
    for extra in chunks[1:]:
        await context.bot.send_message(query.message.chat.id, extra)
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

async def cmd_selltank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("💡 Продажа танков доступна только в личных сообщениях.")
        return

    uid = str(update.effective_user.id)
    user = get_user(uid)
    sellable_tanks = filter_sellable_tanks(user)

    if not sellable_tanks:
        await update.message.reply_text("📦 У вас нет танков, которые можно продать.")
        return

    context.user_data["sell_select"] = []

    # Формируем клавиатуру
    keyboard = []
    for name in sorted(set(sellable_tanks)):
        tank = next((t for t in tanks if t["name"] == name), None)
        emoji = RARITY_EMOJIS.get(tank["rarity"], "")
        selected = name in context.user_data.get("sell_select", [])
        check = "✅ " if selected else ""
        keyboard.append([
            InlineKeyboardButton(f"{check}{name} {emoji}", callback_data=f"sell_select:{name}")
        ])

    keyboard.append([
        InlineKeyboardButton("💰 Продать выбранное", callback_data="sell_confirm"),
        InlineKeyboardButton("❌ Отмена", callback_data="cancel_sell")
    ])

    await update.message.reply_text(
        "🧯 Выберите танки для продажи:\nНажимая по ним — галочка появится.\nПосле этого нажмите «Продать выбранное».",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    check_mission(uid, "tank_sell", 1)
async def callback_sell_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)

    tank_name = query.data.split(":", 1)[1]
    selected = context.user_data.setdefault("sell_select", [])

    # Переключаем выбор
    if tank_name in selected:
        selected.remove(tank_name)
    else:
        selected.append(tank_name)

    # Перерисовываем клавиатуру
    sellable_tanks = filter_sellable_tanks(user)
    keyboard = []

    for name in sorted(set(sellable_tanks)):
        tank = next((t for t in tanks if t["name"] == name), None)
        emoji = RARITY_EMOJIS.get(tank["rarity"], "")
        check = "✅ " if name in selected else ""
        keyboard.append([
            InlineKeyboardButton(f"{check}{name} {emoji}", callback_data=f"sell_select:{name}")
        ])

    keyboard.append([
        InlineKeyboardButton("💰 Продать выбранное", callback_data="sell_confirm"),
        InlineKeyboardButton("❌ Отмена", callback_data="cancel_sell")
    ])

    await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
async def callback_sell_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = str(query.from_user.id)
    user = get_user(uid)
    selected = context.user_data.get("sell_select", [])

    if not selected:
        return await query.edit_message_text("❗ Вы ничего не выбрали для продажи.")

    # Проверяем — можно ли продавать выбранные:
    allowed = filter_sellable_tanks(user)
    confirmed = [name for name in selected if name in allowed]

    if not confirmed:
        return await query.edit_message_text(
            "❌ Выбранные танки невозможно продать.\n"
            "Убедитесь, что вы не продаете последний танк редкости."
        )

    total = 0
    msg = "💰 <b>Вы выбрали для продажи:</b>\n"
    for name in confirmed:
        tank = next((t for t in tanks if t["name"] == name), None)
        price = max(RARITY_POINTS.get(tank["rarity"], 1) // 2, 1)
        total += price
        emoji = RARITY_EMOJIS.get(tank["rarity"], "")
        msg += f"• {name} {emoji} — <b>{price}</b> баллов\n"

    msg += f"\n🎯 Итого вы получите: <b>{total}</b> баллов\n"
    msg += "Вы уверены, что хотите продать эти танки?"

    keyboard = [
        [InlineKeyboardButton("✅ Подтвердить продажу", callback_data="sell_do")],
        [InlineKeyboardButton("❌ Отмена", callback_data="cancel_sell")]
    ]

    context.user_data["sell_select"] = confirmed  # сохраняем только разрешённые

    await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

from collections import Counter

def can_sell_selected_tanks(user, selected_names):
    """
    Проверяет, что после продажи выбранных танков у игрока останется хотя бы один танк каждой редкости.
    """
    all_collected = user.get("collected", []).copy()
    # Удаляем выбранные танки из копии коллекции
    for name in selected_names:
        if name in all_collected:
            all_collected.remove(name)
    # Считаем, какие редкости останутся
    rarities_left = [t["rarity"] for t in tanks if t["name"] in all_collected]
    rarity_count = Counter(rarities_left)
    # Для каждой редкости, которую игрок продаёт, должно остаться хотя бы 1 танк этой редкости
    for name in selected_names:
        tank = next((t for t in tanks if t["name"] == name), None)
        if not tank:
            continue
        rarity = tank["rarity"]
        if rarity_count[rarity] < 1:
            return False  # после продажи не останется ни одного танка этой редкости
    return True

async def callback_sell_do(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = str(query.from_user.id)
    user = get_user(uid)
    selected = context.user_data.get("sell_select", [])

    # ВАЖНО! Проверка:
    if not can_sell_selected_tanks(user, selected):
        await query.edit_message_text(
            "❌ Вы не можете продать выбранные танки — после продажи у вас не останется ни одного танка одной из редкостей.\n"
            "Оставьте хотя бы один танк каждой редкости!",
            parse_mode="HTML"
        )
        return

    total = 0
    for name in selected:
        if name in user.get("collected", []):
            tank = next((t for t in tanks if t["name"] == name), None)
            if tank:
                price = max(RARITY_POINTS.get(tank["rarity"], 1) // 2, 1)
                total += price
                user["collected"].remove(name)

    user["points"] += total
    save_user(uid, user)
    context.user_data["sell_select"] = []

    await query.edit_message_text(
        f"✅ Продажа завершена!\nВы получили <b>{total}</b> баллов.",
        parse_mode="HTML"
    )
    check_mission(uid, "tank_sell", 1)
    
async def callback_sell_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["sell_select"] = []
    await query.edit_message_text("❌ Продажа отменена.")


async def cmd_botstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("❌ Это доступно только владельцу.")

    stats = load_global_stats()

    msg = (
        f"📊 <b>Глобальная статистика бота:</b>\n\n"
        f"🎰 Всего потрачено в казино: <b>{stats.get('casino_spent', 0)}</b>\n"
        f"💰 Всего выиграно: <b>{stats.get('casino_won', 0)}</b>\n"
        f"💸 Проиграно: <b>{stats.get('casino_lost', 0)}</b>\n\n"
        f"📤 Переведено баллов: <b>{stats.get('points_given', 0)}</b>\n"
        f"📦 Танков открыто: <b>{stats.get('tank_opened', 0)}</b>\n"
        f"🧾 Танков продано: <b>{stats.get('tank_sold', 0)}</b>\n"
        f"👥 Уникальных пользователей: <b>{len(stats.get('unique_users', []))}</b>"
    )
    
    await update.message.reply_text(msg, parse_mode="HTML")

async def selltank_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    page_str = query.data.replace("selltank_page_", "")
    try:
        page = int(page_str)
    except ValueError:
        await query.edit_message_text("⚠️ Неверный номер страницы.")
        return

    uid = str(query.from_user.id)
    users = load_user_data()
    user = users.get(uid)

    if not user:
        await query.edit_message_text("⚠️ Профиль не найден.")
        return

    owned = user.get("collected", [])
    if not owned:
        await query.edit_message_text("📦 У вас нет танков для продажи.")
        return

    items_per_page = 5
    total_pages = (len(owned) - 1) // items_per_page + 1
    start = page * items_per_page
    end = start + items_per_page
    tanks_page = owned[start:end]

    msg = f"📦 <b>Ваши танки ({len(owned)}):</b>\n\n"
    buttons = []

    for tank_name in tanks_page:
        tank = next((t for t in tanks if t["name"] == tank_name), None)
        if not tank:
            continue
        rarity = tank["rarity"]
        price = max(RARITY_POINTS.get(rarity, 1) // 2, 1)
        emoji = RARITY_EMOJIS.get(rarity, "")
        msg += f"▫️ {tank_name} {emoji} — <b>{price}</b> очков\n"
        buttons.append([
            InlineKeyboardButton(f"Продать {tank_name}", callback_data=f"sell_{tank_name}")
        ])

    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("◀️ Назад", callback_data=f"selltank_page_{page - 1}"))
    if end < len(owned):
        nav_buttons.append(InlineKeyboardButton("▶️ Вперёд", callback_data=f"selltank_page_{page + 1}"))

    if nav_buttons:
        buttons.append(nav_buttons)

    await query.edit_message_text(
        text=msg,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="HTML"
    )

async def callback_selltank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = str(query.from_user.id)
    users = load_user_data()
    user = users.get(uid)

    tank_name = query.data.replace("sell_", "")
    
    tank = next((t for t in tanks if t["name"] == tank_name), None)
    if not tank:
        await query.edit_message_text("❌ Танк не найден.")
        return

    if not can_sell_tank(user, tank_name):
        await query.edit_message_text(
            f"⚠️ Вы не можете продать <b>{tank_name}</b> — "
            f"это ваш единственный танк редкости {RARITY_EMOJIS.get(tank['rarity'], '❓')}.\n"
            "Один танк каждой редкости должен оставаться в коллекции для участия в дуэлях.",
            parse_mode="HTML"
        )
        return

    # если можно — продаём
    rarity = tank["rarity"]
    price = max(1, RARITY_POINTS.get(rarity, 1) // 2)

    user["points"] += price
    if tank_name in user["collected"]:
        user["collected"].remove(tank_name)

    save_user(uid, user)

    await query.edit_message_text(
        f"💰 <b>{tank_name}</b> продан за {price} баллов.",
        parse_mode="HTML"
    )
    check_mission(uid, "tank_sell", 1)

# /help
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

async def cmd_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = "https://graph.org/Komandy-Tanks-Card-Game-08-25"
    text = (
        "📘 <b>Полный список команд и функций бота:</b>\n"
        "👉 Читайте в статье:"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Открыть статью", url=url)]
    ])

    await update.message.reply_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
        disable_web_page_preview=True
    )
# Приветствие при добавлении бота в группу
async def greet_bot_chat_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.my_chat_member.new_chat_member.status == ChatMemberStatus.MEMBER:
        chat = update.effective_chat
        await context.bot.send_message(
            chat.id,
            "🤖 Привет! Я Танковый Бот!\n"
            "📦 Напиши /tank, чтобы собрать коллекцию танков!\n"
            "📘 /command — команды"
        )

async def cmd_ranktop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users = load_user_data()

    # отфильтруем только тех, у кого есть ранг
    ranked_users = [u for u in users.values() if u.get('rank_index') is not None]

    # сортируем по индексу ранга (от большего к меньшему)
    top_by_rank = sorted(ranked_users, key=lambda u: u.get('rank_index', 0), reverse=True)[:10]

    if not top_by_rank:
        await update.message.reply_text("📭 Ранговый топ пока пуст.")
        return

    msg = "🏆 <b>Топ игроков по рангам</b>:\n\n"

    for i, user in enumerate(top_by_rank, 1):
        username = user.get("username") or "Без имени"
        rank_index = user.get('rank_index', 0)
        rank_exp = user.get('rank_exp', 0)
        rank_data = RANKS[rank_index]
        rank_name = rank_data["name"]
        max_exp = rank_data["max_exp"] or "∞"
        msg += f"{i}. @{username} — 🏅 <b>{rank_name}</b> ({rank_exp}/{max_exp})\n"

    await update.message.reply_text(msg, parse_mode="HTML")

async def cmd_give(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    sender = get_user(uid)
    chat_id = update.effective_chat.id

    if not sender:
        await context.bot.send_message(chat_id, "❗ Сначала используйте /tank для создания профиля.")
        return

    if len(context.args) != 2:
        await context.bot.send_message(chat_id, "✏️ Использование: <code>/give @username 100</code>", parse_mode="HTML")
        return

    target_username = context.args[0].lstrip("@").lower()
    try:
        amount = int(context.args[1])
    except ValueError:
        await context.bot.send_message(chat_id, "❌ Сумма должна быть числом.")
        return

    if amount <= 0:
        await context.bot.send_message(chat_id, "❌ Сумма должна быть больше 0.")
        return

    if sender.get("points", 0) < amount:
        await context.bot.send_message(chat_id, f"❌ У вас недостаточно баллов. Сейчас: {sender['points']}")
        return
    add_global_stat("points_given", amount, uid)

    # Найдём получателя
    users = load_user_data()
    recipient_id = None
    for u_id, u in users.items():
        username = u.get("username", "").lower()
        if username == target_username:
            recipient_id = u_id
            break

    if recipient_id is None:
        await context.bot.send_message(chat_id, "🚫 Пользователь не найден. Возможно, он ещё не использовал /tank.")
        return

    if uid == recipient_id:
        await context.bot.send_message(chat_id, "🙄 Вы не можете передавать баллы себе.")
        return

    # Передаём
    recipient = users[recipient_id]
    sender["points"] -= amount
    recipient["points"] += amount

    # Обновим
    users[uid] = sender
    users[recipient_id] = recipient
    save_user_data(users)

    await context.bot.send_message(
        chat_id,
        f"🎁 @{sender['username']} передал {amount} баллов игроку @{recipient['username']}!"
    )

async def cmd_mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может выдавать мут.")
        return
    if len(context.args) < 2:
        await update.message.reply_text("Используй: /mute <user_id или @username> <минут>")
        return

    target = context.args[0]
    try:
        minutes = int(context.args[1])
    except:
        await update.message.reply_text("Время мута должно быть числом (минуты).")
        return

    users = load_user_data()
    user = None
    if target.isdigit():
        user = users.get(str(target))
    elif target.startswith("@"):
        username = target[1:].lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break
    else:
        username = target.lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break

    if not user:
        await update.message.reply_text("❌ Пользователь не найден.")
        return

    user["muted_until"] = time.time() + minutes * 60
    save_user(user["user_id"], user)
    await update.message.reply_text(
        f"✅ Пользователь @{user['username']} получил мут на {minutes} минут."
    )

async def cmd_unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может снимать мут.")
        return
    if len(context.args) < 1:
        await update.message.reply_text("Используй: /unmute <user_id или @username>")
        return

    target = context.args[0]
    users = load_user_data()
    user = None
    if target.isdigit():
        user = users.get(str(target))
    elif target.startswith("@"):
        username = target[1:].lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break
    else:
        username = target.lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break

    if not user:
        await update.message.reply_text("❌ Пользователь не найден.")
        return

    user["muted_until"] = 0
    save_user(user["user_id"], user)
    await update.message.reply_text(
        f"✅ Мут с пользователя @{user['username']} снят."
    )



# === КЛАНЫ ===

async def cmd_clan_create(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()
    chat_id = update.effective_chat.id

    if uid not in users:
        await update.message.reply_text("👤 Сначала используйте /tank для создания профиля.")
        return

    if users[uid].get("clan"):
        await update.message.reply_text("❌ Вы уже состоите в клане.")
        return

    if not context.args:
        await update.message.reply_text("✏️ Пример: <code>/clan_create RedTanks</code>", parse_mode="HTML")
        return

    name = context.args[0]
    if name in clans:
        await update.message.reply_text("🚫 Клан с таким названием уже существует.")
        return

    clans[name] = {
    "members": [uid],
    "created_by": uid,
    "created_at": time.time(),
    "max_members": CLAN_DEFAULT_MAX_MEMBERS,
    "join_type": "open",
    "deputy": None,
    "bank": 0  # ← клановый банк
}

    save_user_data(users)
    save_clans(clans)

    await update.message.reply_text(f"🏰 Клан <b>{name}</b> создан!", parse_mode="HTML")

async def cmd_clan_bank_deposit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()
    user = users.get(uid)
    if not user or not user.get("clan"):
        await update.message.reply_text("❌ Вы не в клане.")
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Используй: /clan_bank_deposit <сумма>")
        return
    amount = int(context.args[0])
    if amount <= 0 or user["points"] < amount:
        await update.message.reply_text("❌ Недостаточно баллов.")
        return
    clan_name = user["clan"]
    clans[clan_name]["bank"] += amount
    user["points"] -= amount
    save_user_data(users)
    save_clans(clans)
    await update.message.reply_text(
        f"✅ Вы внесли {amount} баллов в банк клана {clan_name}.\n"
        f"Баланс клана: {clans[clan_name]['bank']}"
    )
    
async def cmd_clan_bank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()
    user = users.get(uid)
    if not user or not user.get("clan"):
        await update.message.reply_text("❌ Вы не в клане.")
        return
    clan_name = user["clan"]
    bank = clans[clan_name].get("bank", 0)
    await update.message.reply_text(
        f"🏦 Банк клана <b>{clan_name}</b>: <b>{bank}</b> баллов",
        parse_mode="HTML"
    )

async def cmd_clan_bank_withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()
    user = users.get(uid)
    if not user or not user.get("clan"):
        await update.message.reply_text("❌ Вы не в клане.")
        return
    clan_name = user["clan"]
    clan = clans[clan_name]
    if uid not in [clan["created_by"], clan.get("deputy")]:
        await update.message.reply_text("⛔ Только лидер или зам могут снимать баллы из банка клана.")
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Используй: /clan_bank_withdraw <сумма>")
        return
    amount = int(context.args[0])
    if amount <= 0 or clan["bank"] < amount:
        await update.message.reply_text("❌ Недостаточно баллов в банке клана.")
        return
    clan["bank"] -= amount
    user["points"] += amount
    save_user_data(users)
    save_clans(clans)
    await update.message.reply_text(
        f"✅ Вы сняли {amount} баллов из банка клана {clan_name}.\n"
        f"Баланс клана: {clan['bank']}"
    )

def clean_clan_members():
    clans = load_clans()
    changed = False
    for clan in clans.values():
        unique_members = list(dict.fromkeys(clan["members"]))  # сохраняет порядок, убирает дубли
        if len(unique_members) != len(clan["members"]):
            clan["members"] = unique_members
            changed = True
    if changed:
        save_clans(clans)

async def cmd_clan_clean(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может чистить кланы.")
        return
    clans = load_clans()
    changed = False
    for clan in clans.values():
        unique_members = list(dict.fromkeys(clan["members"]))
        if len(unique_members) != len(clan["members"]):
            clan["members"] = unique_members
            changed = True
    if changed:
        save_clans(clans)
        await update.message.reply_text("✅ Дубли участников в кланах удалены!")
    else:
        await update.message.reply_text("ℹ️ Дублей не найдено.")

async def cmd_clan_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()

    if uid not in users:
        await update.message.reply_text("📦 Сначала используйте /tank.")
        return

    if users[uid].get("clan"):
        await update.message.reply_text("❌ Вы уже в клане.")
        return

    if not context.args:
        await update.message.reply_text("✏️ Пример: <code>/clan_join RedTanks</code>", parse_mode="HTML")
        return

    name = context.args[0]
    if name not in clans:
        await update.message.reply_text("🚫 Клан не найден.")
        return

    # --- Вот тут проверка типа клана ---
    join_type = clans[name].get("join_type", "open")
    if join_type == "closed":
        await update.message.reply_text("🔒 Этот клан закрыт для вступления.")
        return
    if join_type == "invite":
        await update.message.reply_text("📨 В этот клан можно вступить только по приглашению.")
        return

    max_members = clans[name].get("max_members", 10)
    if len(clans[name]["members"]) >= max_members:
        await update.message.reply_text("🚫 Клан достиг лимита участников.")
        return

    # если всё норм — вступаем
    clans[name]["members"].append(uid)
    users[uid]["clan"] = name
    save_user_data(users)
    save_clans(clans)

    await update.message.reply_text(f"✅ Вы вступили в клан <b>{name}</b>!", parse_mode="HTML")

async def cmd_admin_panels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Команда доступна только создателю бота.")
        return

    user_id = update.effective_user.id
    await update.message.reply_text(
        f"""👑 <b>Админ-панель</b>

        🧾 Ваш ID: <code>{user_id}</code>

        🛠 <b>Управление ботом:</b>
        • /delete_user &lt;user_id&gt;
        • /give_premium &lt;user_id&gt; &lt;дней&gt;
        • /give_points &lt;user_id&gt; &lt;баллы&gt;
        • /botstats — Глобальная статистика
        • /addpromo &lt;код&gt; &lt;баллы&gt; &lt;лимит&gt; &lt;дней&gt; @канал1 @канал2
        • /addbp &lt;xp&gt; — XP в боевой пропуск
        • /credit_forgive &lt;user_id&gt; — простить долг (если реализуешь)
        • /credit_list — список текущих кредитов (если реализуешь)

        ❗️ Эти действия <b>необратимы</b>. Будь осторожен.
        """,
        parse_mode="HTML"
    )
async def cmd_clan_leave(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()
    user = users.get(uid)

    if not user or not user.get("clan"):
        await update.message.reply_text("📭 Вы не состоите в клане.")
        return

    clan_name = user["clan"]

    if clan_name not in clans:
        users[uid]["clan"] = None
        save_user_data(users)
        await update.message.reply_text("⚠️ Клан уже не существует.")
        return

    # Удаляем участника из клана
    if uid in clans[clan_name]["members"]:
        clans[clan_name]["members"].remove(uid)

    # Удаляем клан, если он пуст
    if not clans[clan_name]["members"]:
        del clans[clan_name]
        await update.message.reply_text(
            f"🚪 Вы покинули клан <b>{clan_name}</b>.\n"
            f"❌ Клан был удалён, т.к. в нём не осталось участников.",
            parse_mode="HTML"
        )
    else:
        await update.message.reply_text(
            f"🚪 Вы покинули клан <b>{clan_name}</b>.",
            parse_mode="HTML"
        )

    # Обновляем профиль
    users[uid]["clan"] = None
    save_user_data(users)
    save_clans(clans)

async def cmd_clan_members(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()

    user = users.get(uid)
    if not user or not user.get("clan"):
        await update.message.reply_text("❌ Вы не состоите в клане.")
        return

    clan_name = user["clan"]
    if clan_name not in clans:
        await update.message.reply_text("⚠️ Клан не найден.")
        return

    msg = f"👥 Участники клана <b>{clan_name}</b>:\n\n"
    for member_uid in clans[clan_name]["members"]:
        member = users.get(member_uid)
        if member:
            msg += f"• @{member['username']} — {member['points']} балл(ов)\n"

    await update.message.reply_text(msg, parse_mode="HTML")

async def cmd_clan_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users = load_user_data()
    clans = load_clans()

    clan_scores = []
    for clan_name, data in clans.items():
        total_points = sum(users.get(uid, {}).get("points", 0) for uid in data["members"])
        clan_scores.append((clan_name, total_points, len(data["members"])))

    if not clan_scores:
        await update.message.reply_text("📭 Пока нет кланов.")
        return

    clan_scores.sort(key=lambda x: x[1], reverse=True)

    msg = "🏆 Топ 10 кланов:\n\n"
    for i, (name, points, members) in enumerate(clan_scores[:10], 1):
        msg += f"{i}. <b>{name}</b> — {points} балл(ов), {members} участника(ов)\n"

    await update.message.reply_text(msg, parse_mode="HTML")

async def cmd_tournament_leave(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    tournament = load_tournament()
    if "players" not in tournament or uid not in tournament["players"]:
        await update.message.reply_text("Вы не зарегистрированы в турнире.")
        return
    tournament["players"].remove(uid)
    # Удаляем выбор танков, баффы, очки, если были
    tournament.get("picks", {}).pop(uid, None)
    tournament.get("buffs", {}).pop(uid, None)
    tournament.get("flames", {}).pop(uid, None)
    save_tournament(tournament)
    await update.message.reply_text("✅ Вы вышли из турнира.")

async def cmd_clan_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    clans = load_clans()
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "⚙️ Настройки клана доступны только в ЛС.\n"
            "Напишите мне сюда 👉 https://t.me/CartTanks_Bot?start=settings",
            parse_mode="HTML"
        )
        return

    # остальной код cmd_clan_settings...

    if not user or not user.get("clan"):
        await update.message.reply_text("❌ Вы не в клане.")
        return

    clan_name = user["clan"]
    clan = clans.get(clan_name)
    if not clan:
        return await update.message.reply_text("❌ Клан не найден.")

    is_leader = clan["created_by"] == uid
    is_deputy = clan.get("deputy") == uid
    
    if not (is_leader or is_deputy):
        await update.message.reply_text("❌ Только лидер или зам может использовать эту команду.")
        return

    join_type_label = {
        "open": "🔓 Открытый",
        "invite": "📨 По приглашению",
        "closed": "🔒 Закрытый"
    }

    msg = (
        f"⚙️ Настройки клана <b>{clan_name}</b>\n\n"
        f"👑 Лидер: @{get_user(clan['created_by'])['username']}\n"
        f"👥 Участников: {len(clan['members'])}/{clan.get('max_members', 10)}\n"
        f"🛡 Присоединение: {join_type_label[clan.get('join_type', 'open')]}\n"
        f"🧭 Заместитель: @{get_user(clan.get('deputy'))['username'] if clan.get('deputy') else '—'}"
    )

    buttons = []

    if is_leader:
        buttons += [
            [InlineKeyboardButton("👤 Назначить заместителя", callback_data="set_deputy")],
            [InlineKeyboardButton("🔁 Передать лидерство", callback_data="transfer_leader")],
            [InlineKeyboardButton("🗑 Удалить клан", callback_data="delete_clan")],
        ]

    buttons += [
        [InlineKeyboardButton("📄 Тип присоединения", callback_data="set_join_type")],
        [InlineKeyboardButton("👢 Удалить участника", callback_data="kick_member")],
        [InlineKeyboardButton("✅ Просмотреть участников", callback_data="view_members")],
        [InlineKeyboardButton("⬆️ Увеличить лимит клана", callback_data="expand_clan")],
    ]

    await update.message.reply_text(msg, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(buttons))

from html import escape as h
import time

# /clan_info [clan_name]
# === /clan_info (с данью, описанием и девизом) ===
from html import escape as h
import time
from typing import Optional

def get_user_clan(uid: str) -> Optional[str]:
    u = get_user(uid)
    return (u or {}).get("clan")

def _format_tribute_for_info(c: dict, viewer_uid: Optional[str] = None) -> str:
    """
    Универсальный вывод дани. Поддерживает оба формата:
    1) daily_tribute: {"amount": int, "last_day": "...", "warns": {uid: n}}
    2) tribute_cfg:   {"period": "day"/"month", "amount": int, "paid":{uid:sum}, "warns":{uid:w}}
    """
    # 1) Ежедневная дань
    dtb = c.get("daily_tribute")
    if isinstance(dtb, dict):
        amount = int(dtb.get("amount", 0))
        if amount > 0:
            line = f"💸 Ежедневная дань: <b>{amount}</b>"
            if viewer_uid and viewer_uid in c.get("members", []):
                if viewer_uid in (c.get("created_by"), c.get("deputy")):
                    line += " (🆓 вы освобождены)"
                else:
                    warns = int(dtb.get("warns", {}).get(viewer_uid, 0))
                    line += f" | Предупреждений: <b>{warns}/3</b>"
            return line

    # 2) Периодическая дань (день/месяц)
    trib = c.get("tribute_cfg", {})
    period = trib.get("period")
    amount = int(trib.get("amount", 0))
    if period in ("day", "month") and amount > 0:
        period_txt = "ежедневно" if period == "day" else "ежемесячно"
        line = f"💸 Дань: {period_txt} — <b>{amount}</b>"
        if viewer_uid and viewer_uid in c.get("members", []):
            if viewer_uid in (c.get("created_by"), c.get("deputy")):
                line += " (🆓 вы освобождены)"
            else:
                paid = int(trib.get("paid", {}).get(viewer_uid, 0))
                warns = int(trib.get("warns", {}).get(viewer_uid, 0))
                line += f" | Ваша оплата: <b>{paid}/{amount}</b>, предупреждений: <b>{warns}/3</b>"
        return line

    return "💸 Дань: —"

# /clan_info [название_клана]
# === /clan_info (с данью + начисление за миссию "Открой /clan_info") ===
from html import escape as h
import time
from typing import Optional

def get_user_clan(uid: str) -> Optional[str]:
    u = get_user(uid)
    return (u or {}).get("clan")

def _format_tribute_for_info(c: dict, viewer_uid: Optional[str] = None) -> str:
    # 1) Ежедневная дань (daily_tribute)
    dtb = c.get("daily_tribute")
    if isinstance(dtb, dict):
        amount = int(dtb.get("amount", 0))
        if amount > 0:
            line = f"💸 Ежедневная дань: <b>{amount}</b>"
            if viewer_uid and viewer_uid in c.get("members", []):
                if viewer_uid in (c.get("created_by"), c.get("deputy")):
                    line += " (🆓 вы освобождены)"
                else:
                    warns = int(dtb.get("warns", {}).get(viewer_uid, 0))
                    line += f" | Предупреждений: <b>{warns}/3</b>"
            return line

    # 2) Периодическая дань (tribute_cfg)
    trib = c.get("tribute_cfg", {})
    period = trib.get("period")
    amount = int(trib.get("amount", 0))
    if period in ("day", "month") and amount > 0:
        period_txt = "ежедневно" if period == "day" else "ежемесячно"
        line = f"💸 Дань: {period_txt} — <b>{amount}</b>"
        if viewer_uid and viewer_uid in c.get("members", []):
            if viewer_uid in (c.get("created_by"), c.get("deputy")):
                line += " (🆓 вы освобождены)"
            else:
                paid = int(trib.get("paid", {}).get(viewer_uid, 0))
                warns = int(trib.get("warns", {}).get(viewer_uid, 0))
                line += f" | Ваша оплата: <b>{paid}/{amount}</b>, предупреждений: <b>{warns}/3</b>"
        return line

    return "💸 Дань: —"

from datetime import timedelta

def _fmt_league_progress(xp: int):
    """Возвращает (текст уровня, строка прогресса, список бонусов-строк)."""
    try:
        tier = league_tier_for_xp(xp)
        name = tier["name"]
        bonus = tier.get("bonus", {}) or {}
    except Exception:
        name, bonus = "—", {}

    # Следующая ступень (минимальный порог > xp)
    try:
        nxt_candidates = [t for t in LEAGUE_TIERS if t["xp"] > xp]
        if nxt_candidates:
            nxt = min(nxt_candidates, key=lambda t: t["xp"])
            need = nxt["xp"] - xp
            prog = f"📈 ХР лиги: <b>{xp}</b> • до <b>{nxt['name']}</b>: <b>+{need}</b>"
        else:
            prog = f"📈 ХР лиги: <b>{xp}</b> • максимум"
    except Exception:
        prog = f"📈 ХР лиги: <b>{xp}</b>"

    # Красивый вывод бонусов
    try:
        lines = format_buffs_for_view(bonus)  # у тебя уже есть такая функция
    except Exception:
        # Фолбэк, если функции нет
        lines = []
        labels = {
            "boss_dmg_mult": "💥 Урон по Боссу",
            "bp_xp_mult": "🎟 XP БП",
            "duel_dmg_mult": "⚔️ Урон в дуэлях",
            "bank_rate_add": "🏦 Ставка банка",
            "slots_pair_bonus": "🎰 Шансы в слотах",
        }
        for k, v in bonus.items():
            lab = labels.get(k, k)
            if isinstance(v, (int, float)):
                lines.append(f"{lab}: +{v*100:.0f}%")
            else:
                lines.append(f"{lab}: {v}")
        if not lines:
            lines = ["—"]

    return name, prog, lines

from datetime import timedelta
from html import escape as h  # на всякий

async def cmd_clan_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clans = load_clans()
    viewer_uid = str(update.effective_user.id)

    # клан: свой или указанный аргументом
    if context.args:
        cname = " ".join(context.args)
        if cname not in clans:
            return await update.message.reply_text("❌ Клан не найден.")
    else:
        if "get_user_clan" in globals():
            cname = get_user_clan(viewer_uid)
        else:
            u = get_user(viewer_uid)
            cname = (u or {}).get("clan")
        if not cname:
            return await update.message.reply_text("❌ Вы не в клане и не указали клан.")

    c = clans[cname]
    leader = get_user(c.get("created_by")) if c.get("created_by") else None
    deputy = get_user(c.get("deputy")) if c.get("deputy") else None
    created_ts = c.get("created_at", 0)
    created_at = time.strftime('%d.%m.%Y', time.localtime(created_ts)) if created_ts else "неизвестно"
    members = c.get("members", [])
    bank = int(c.get("bank", 0))
    desc = (c.get("desc") or "").strip()
    motto = (c.get("motto") or "").strip()

    # Дань
    if "_format_tribute_for_info" in globals():
        tribute_line = _format_tribute_for_info(c, viewer_uid)
    else:
        tribute_line = "💸 Дань: —"

    lines = [
        f"🏰 <b>Клан: {h(cname)}</b>",
        f"👑 Лидер: {at_no_mention(leader.get('username')) if leader else '—'}",
        f"🧭 Заместитель: {at_no_mention(deputy.get('username')) if deputy else '—'}",
        f"🗓 Создан: {created_at}",
        f"👥 Участников: {len(members)}",
        f"🏦 Банк: <b>{bank}</b>",
        tribute_line,
        "📝 Описание:\n" + (h(desc) if desc else "—"),
        "🎖 Девиз: " + (h(motto) if motto else "—"),
    ]

    # === БЛОК ЛИГИ КЛАНА (опционален, если модуль подключён) ===
    try:
        if "ensure_clan_league" in globals() and "get_clan_league_xp" in globals() and "league_tier_for_xp" in globals():
            ensure_clan_league(cname)
            xp = get_clan_league_xp(cname)
            tier = league_tier_for_xp(xp)
            tier_name = tier.get("name", "—")

            # Прогресс до следующего уровня
            next_levels = [t for t in LEAGUE_TIERS if t.get("xp", 0) > xp] if "LEAGUE_TIERS" in globals() else []
            if next_levels:
                nxt = min(next_levels, key=lambda t: t["xp"])
                need = nxt["xp"] - xp
                prog_line = f"📈 ХР лиги: <b>{xp}</b> • до <b>{nxt['name']}</b>: <b>+{need}</b>"
            else:
                prog_line = f"📈 ХР лиги: <b>{xp}</b> • максимум"

            # Бонусы лиги
            bonus_lines = []
            try:
                if "format_buffs_for_view" in globals():
                    bonus_lines = format_buffs_for_view(tier.get("bonus", {}))
                else:
                    labels = {
                        "boss_dmg_mult": "💥 Урон по Боссу",
                        "bp_xp_mult": "🎟 XP БП",
                        "duel_dmg_mult": "⚔️ Урон в дуэлях",
                        "bank_rate_add": "🏦 Ставка банка",
                        "slots_pair_bonus": "🎰 Шансы в слотах",
                    }
                    for k, v in (tier.get("bonus", {}) or {}).items():
                        lab = labels.get(k, k)
                        if isinstance(v, (int, float)):
                            bonus_lines.append(f"{lab}: +{v*100:.0f}%")
                        else:
                            bonus_lines.append(f"{lab}: {v}")
                    if not bonus_lines:
                        bonus_lines = ["—"]
            except Exception:
                bonus_lines = ["—"]

            lines.append("\n🏆 <b>Лига клана</b>")
            lines.append(f"• Уровень: <b>{tier_name}</b>")
            lines.append(f"• {prog_line}")
            if bonus_lines:
                lines.append("• Бонусы лиги:")
                for bl in bonus_lines:
                    lines.append(f"   • {bl}")

            # Текущая война лиги (если идёт)
            try:
                if "load_league" in globals():
                    st = load_league()
                    if st.get("clans") and cname in st["clans"]:
                        left = max(0, int(st["end_ts"] - time.time()))
                        medals = int(st.get("medals", {}).get(cname, 0))
                        ranks = sorted(st["clans"], key=lambda c2: st["medals"].get(c2, 0), reverse=True)
                        place = ranks.index(cname) + 1 if cname in ranks else None
                        lines.append("\n⚔️ <b>Война Лиги</b>")
                        lines.append(f"• Место: <b>{place}/{len(st['clans'])}</b> • 🏅 <b>{medals}</b>")
                        lines.append(f"• До конца: <b>{str(timedelta(seconds=left))}</b>")

                        # Топ вкладчиков (без упоминаний)
                        contrib = st.get("contrib", {}).get(cname, {})
                        if contrib:
                            users = load_user_data()
                            top = sorted(contrib.items(), key=lambda x: x[1], reverse=True)[:5]
                            if top:
                                lines.append("• Топ вклада:")
                                for i, (u_id, m) in enumerate(top, 1):
                                    uname = users.get(u_id, {}).get("username", "??")
                                    lines.append(f"   {i}. {at_no_mention(uname)} — 🏅{m}")
            except Exception as e:
                print(f"[CLAN_INFO LEAGUE BLOCK] {e}")
    except Exception as e:
        print(f"[LEAGUE BLOCK ERROR] {e}")
    # === КОНЕЦ БЛОКА ЛИГИ ===

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

    # Миссии/КБЗ (если у тебя были)
    try:
        if not context.args:
            check_mission(viewer_uid, "clan_info", 1)
    except Exception:
        pass
    try:
        if 'kbz_ensure_tasks_for_clan' in globals():
            kbz_ensure_tasks_for_clan(cname)
        kbz_register_completion(viewer_uid, "daily", "clan_checkin")
    except Exception:
        pass
async def clan_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = str(query.from_user.id)
    users = load_user_data()
    clans = load_clans()
    user = users.get(uid)

    if not user or not user.get("clan"):
        await query.edit_message_text("❌ Вы не в клане.")
        return

    clan_name = user["clan"]
    clan = clans.get(clan_name)

    if not clan:
        await query.edit_message_text("⚠️ Клан не найден.")
        return

    is_leader = uid == clan.get("created_by")
    is_deputy = uid == clan.get("deputy")

    # Просмотр участников
    if query.data == "view_members":
        msg = f"👥 Участники клана <b>{clan_name}</b>:\n"
        for member_id in clan["members"]:
            member = users.get(member_id)
            if member:
                msg += f"• @{member['username']} ({member['points']} балл.)\n"
        await query.edit_message_text(msg, parse_mode="HTML")

    # Назначить зама
    elif query.data == "set_deputy":
        if not is_leader:
            await query.answer("❌ Вы не лидер клана.", show_alert=True)
            return

        keyboard = []
        for mid in clan["members"]:
            if mid == uid:
                continue
            u = get_user(mid)
            keyboard.append([InlineKeyboardButton(f"Назначить @{u['username']}", callback_data=f"apply_deputy:{mid}")])

        await query.edit_message_text("👤 Выберите заместителя:", reply_markup=InlineKeyboardMarkup(keyboard))

    elif query.data.startswith("apply_deputy:"):
        deputy_id = query.data.split(":")[1]
        clan["deputy"] = deputy_id
        save_clans(clans)
        deputy = get_user(deputy_id)
        await query.edit_message_text(f"✅ Назначен заместителем: @{deputy['username']}")

    # Передача лидерства
    elif query.data == "transfer_leader":
        if not is_leader:
            await query.answer("❌ Вы не лидер клана.", show_alert=True)
            return

        keyboard = []
        for mid in clan["members"]:
            if mid != uid:
                u = get_user(mid)
                keyboard.append([InlineKeyboardButton(f"➡️ Передать @{u['username']}", callback_data=f"apply_transfer:{mid}")])

        await query.edit_message_text("🔁 Передать лидерство кому:", reply_markup=InlineKeyboardMarkup(keyboard))

    elif query.data.startswith("apply_transfer:"):
        new_leader = query.data.split(":")[1]
        old_leader = clan["created_by"]
        clan["created_by"] = new_leader
        clan["deputy"] = old_leader
        save_clans(clans)
        await query.edit_message_text(f"👑 Лидерство передано @{get_user(new_leader)['username']}.")

    # Удалить участника
    elif query.data == "kick_member":
        if not is_leader:
            await query.answer("❌ Только лидер может удалять участников.", show_alert=True)
            return

        keyboard = []
        for mid in clan["members"]:
            if mid not in [clan["created_by"], clan.get("deputy")]:
                u = get_user(mid)
                keyboard.append([InlineKeyboardButton(f"Удалить @{u['username']}", callback_data=f"kick:{mid}")])

        if not keyboard:
            await query.edit_message_text("❌ Нет участников для удаления.")
            return

        await query.edit_message_text("👢 Кого удалить из клана?", reply_markup=InlineKeyboardMarkup(keyboard))

    elif query.data.startswith("kick:"):
        target = query.data.split(":")[1]
        if target in clan["members"]:
            clan["members"].remove(target)
            users[target]["clan"] = None
            save_user(target, users[target])
            save_clans(clans)
            await query.edit_message_text(f"✅ @{users[target]['username']} исключён из клана.")
        else:
            await query.edit_message_text("🚫 Участник не найден.")

    # Изменить тип вступления
    elif query.data == "set_join_type":
        if not is_leader:
            await query.answer("❌ Только лидер может менять режим.", show_alert=True)
            return

        keyboard = [
            [InlineKeyboardButton("🔓 Открытый", callback_data="joinmode:open")],
            [InlineKeyboardButton("📨 По заявке", callback_data="joinmode:invite")],
            [InlineKeyboardButton("🔒 Закрытый", callback_data="joinmode:closed")]
        ]
        await query.edit_message_text("📄 Выберите режим вступления:", reply_markup=InlineKeyboardMarkup(keyboard))

    elif query.data.startswith("joinmode:"):
        mode = query.data.split(":")[1]
        clan["join_type"] = mode
        save_clans(clans)
        await query.edit_message_text(f"Режим вступления изменён: {mode.upper()}")

    # Удалить клан
    elif query.data == "delete_clan":
        if not is_leader:
            await query.answer("❌ Только лидер может удалить клан.", show_alert=True)
            return

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("⚠️ Подтвердить", callback_data="confirm_delclan")],
            [InlineKeyboardButton("❌ Отмена", callback_data="clan_settings")]
        ])
        await query.edit_message_text("🗑 Удалить клан? Это действие необратимо!", reply_markup=keyboard)

    elif query.data == "confirm_delclan":
        for mid in clan["members"]:
            u = get_user(mid)
            if u:
                u["clan"] = None
                save_user(mid, u)
        del clans[clan_name]
        save_clans(clans)
        await query.edit_message_text(f"🗑 Клан <b>{clan_name}</b> удалён.", parse_mode="HTML")

    # Увеличить лимит
    elif query.data == "expand_clan":
        if not is_leader:
            await query.answer("❌ Только лидер может увеличивать лимит.", show_alert=True)
            return

        current = clan.get("max_members", 10)
        price = 10

        if current >= 100:
            await query.edit_message_text("🚫 Максимальный размер клана — 100.")
            return

        if user.get("points", 0) < price:
            await query.edit_message_text("❌ Недостаточно очков.")
            return

        keyboard = [
            [InlineKeyboardButton("✅ Подтвердить", callback_data="confirm_expand_clan")],
            [InlineKeyboardButton("❌ Отмена", callback_data="clan_settings")]
        ]
        await query.edit_message_text(
            f"⬆️ Увеличить лимит с {current} до {current + 1} за {price} очков?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data == "confirm_expand_clan":
        if not is_leader:
            await query.answer("❌ Только лидер может.", show_alert=True)
            return

        current = clan.get("max_members", 10)
        price = 10

        if current >= 100:
            await query.edit_message_text("🚫 Нельзя больше 100 участников.")
            return

        if user.get("points", 0) < price:
            await query.edit_message_text("❗ Недостаточно очков.")
            return

        user["points"] -= price
        clan["max_members"] = current + 1

        save_user(uid, user)
        save_clans(clans)

        await query.edit_message_text(
            f"✅ Лимит увеличен: <b>{current + 1}</b> участников.\n💰 Списано: <b>{price}</b> очков.",
            parse_mode="HTML"
    
        )

import time
import datetime
import random

DAILY_VOTE_FILE = "daily_vote.json"

def load_vote_chats():
    return load_file("vote_chats.json")

def save_vote_chats(data):
    save_file("vote_chats.json", data)

def remember_vote_chat(chat_id):
    chats = load_vote_chats()
    chats[str(chat_id)] = {"added": time.time()}
    save_vote_chats(chats)

def load_daily_vote():
    path = DAILY_VOTE_FILE
    if not os.path.exists(path):
        start_new_vote_sync()  # 🔄 создаём голосование синхронно (описано ниже!)
    return load_file(path)

def start_new_vote_sync():
    today = datetime.date.today().isoformat()
    tank_names = [t["name"] for t in tanks]
    options = random.sample(tank_names, 2)

    vote_data = {
        "today": today,
        "options": options,
        "votes": {},
        "winner": None
    }

    save_daily_vote(vote_data)
    print(f"[VOTE] Новое голосование было создано (ручной запуск): {options}")

def save_daily_vote(data):
    save_file(DAILY_VOTE_FILE, data)

from telegram.constants import ParseMode

async def start_new_vote(bot=None):  # ← передаём bot
    today = datetime.date.today().isoformat()
    tank_names = [t["name"] for t in tanks]
    options = random.sample(tank_names, 2)

    vote_data = {
        "today": today,
        "options": options,
        "votes": {},
        "winner": None
    }

    save_daily_vote(vote_data)
    print(f"[VOTE] Новое голосование: {options[0]} vs {options[1]}")

    # ✅ Рассылка во все чаты
    if bot:
        chats = load_vote_chats()
        text = (
            f"🗳 <b>Ежедневное голосование!</b>\n\n"
            f"Сегодня участвуют:\n"
            f"🅰 <b>{options[0]}</b>\n"
            f"🅱 <b>{options[1]}</b>\n\n"
            f"Голосуйте командой:\n"
            f"/vote <название танка>"
        )

        for chat_id in chats:
            try:
                await bot.send_message(chat_id=int(chat_id), text=text, parse_mode=ParseMode.HTML)
            except Exception as e:
                print(f"[❌ VOTE] Не удалось отправить в {chat_id}: {e}")

def complete_vote_day():
    vote = load_daily_vote()

    if vote.get("winner"): return  # уже завершено

    votes = vote.get("votes", {})
    options = vote.get("options", [])
    if not options: return

    count1 = sum(1 for v in votes.values() if v == options[0])
    count2 = sum(1 for v in votes.values() if v == options[1])

    winner = options[0] if count1 >= count2 else options[1]
    vote["winner"] = winner
    save_daily_vote(vote)

    users = load_user_data()
    rewarded = 0

    for uid, data in users.items():
        if winner in data.get("collected", []):
            data["points"] += 10
            save_user(uid, data)
            rewarded += 1

    print(f"[VOTE] Победил {winner}! Наградили: {rewarded} игроков.")


async def daily_vote_scheduler(app):
    print("[VOTE] Фоновая задача стартовала!")
    while True:
        try:
            vote = load_daily_vote()
            now = datetime.datetime.now()
            today = now.date().isoformat()
            next_day = (now + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            sleep_time = (next_day - now).total_seconds()
            if vote.get("today") != today:
                try:
                    complete_vote_day()
                except Exception as e:
                    print(f"[VOTE] Ошибка завершения: {e}")
                tank_names = [t["name"] for t in tanks]
                options = random.sample(tank_names, 2)
                vote_data = {
                    "today": today,
                    "options": options,
                    "votes": {},
                    "winner": None
                }
                save_daily_vote(vote_data)
                # --- РАССЫЛКА О СТАРТЕ ---
                msg = (
                    f"🗳 <b>Новое голосование!</b>\n"
                    f"Сегодня участвуют: <b>{options[0]}</b> и <b>{options[1]}</b>\n"
                    "Голосуй через /vote"
                )
                for chat_id in load_vote_chats():
                    try:
                        await app.bot.send_message(int(chat_id), msg, parse_mode="HTML")
                    except Exception as e:
                        print(f"[VOTE NOTIFY ERROR] {e}")
                print("[VOTE] Новое голосование создано и разослано!")
            await asyncio.sleep(sleep_time)
        except Exception as e:
            print(f"[VOTE ERROR] {e}")
            await asyncio.sleep(10)



async def cmd_vote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try_new_vote(context.application)
    uid = str(update.effective_user.id)
    vote = load_daily_vote()
    today = datetime.date.today().isoformat()

    if vote.get("today") != today:
        await update.message.reply_text("🥱 Сегодняшнее голосование ещё не началось.")
        return

    tank1, tank2 = vote["options"]

    if not context.args:
        msg = (
            "📦 <b>Голосование дня!</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"🔹 {tank1}\n"
            f"🔸 {tank2}\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "💡 <b>Для голосования скопируй название танка:</b>\n"
            f"<code>{tank1}</code>  или  <code>{tank2}</code>\n"
            "\n"
            "Пример: <code>/vote Gravedigger</code>"
        )
        await update.message.reply_text(msg, parse_mode="HTML")
        return

    # ... остальной код голосования ...
    if uid in vote.get("votes", {}):
        await update.message.reply_text("❌ Вы уже голосовали сегодня.")
        return


    tank = " ".join(context.args).strip()
    if tank not in vote["options"]:
        return await update.message.reply_text("❌ Выберите один из двух доступных танков.")

    vote["votes"][uid] = tank
    save_daily_vote(vote)
    await update.message.reply_text(f"✅ Вы проголосовали за <b>{tank}</b>!", parse_mode="HTML")
    remember_vote_chat(update.effective_chat.id)

async def cmd_votestatus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try_new_vote(context.application)
    vote = load_daily_vote()
    if not vote or "options" not in vote:
        return await update.message.reply_text("📭 Голосование ещё не началось.")

    count1 = sum(1 for v in vote["votes"].values() if v == vote["options"][0])
    count2 = sum(1 for v in vote["votes"].values() if v == vote["options"][1])

    await update.message.reply_text(
        f"📊 <b>Голосование дня:</b>\n"
        f"🅰 {vote['options'][0]} — <b>{count1}</b> голосов\n"
        f"🅱 {vote['options'][1]} — <b>{count2}</b> голосов",
        parse_mode="HTML"
    )
    remember_vote_chat(update.effective_chat.id)

import time, datetime as dt

HALLOWEEN_START = dt.datetime(2025, 10, 28, 0, 0)
HALLOWEEN_END   = dt.datetime(2025, 11, 27, 23, 59, 59)
HALLOWEEN_ENABLED = True  # можешь вручную включать/выключать

def is_halloween_active() -> bool:
    if not HALLOWEEN_ENABLED:
        return False
    now = dt.datetime.now()
    return HALLOWEEN_START <= now <= HALLOWEEN_END

# === HALLOWEEN EVENTS ===
HALLOWEEN_MIN_GAP = 2 * 3600          # мин. пауза между ивентами (2ч)
HALLOWEEN_MEAN_INTERVAL = 8 * 3600    # средний интервал (8ч)
HALLOWEEN_MIN_DUR = 30 * 60           # 30 мин
HALLOWEEN_MAX_DUR = 2 * 3600          # 2 часа

def load_event_state():
    st = load_file(EVENT_STATE_FILE) if os.path.exists(EVENT_STATE_FILE) else {}
    if not isinstance(st, dict): st = {}
    st.setdefault("mods", {"add": {}, "mult": {}})
    st.setdefault("active_event", None)
    st.setdefault("next_event_at", 0.0)
    return st

def save_event_state(st: dict):
    save_file(EVENT_STATE_FILE, st)

def get_global_add(key: str, default: float = 0.0) -> float:
    return float(load_event_state().get("mods", {}).get("add", {}).get(key, default))

def get_global_mult(key: str, default: float = 1.0) -> float:
    return float(load_event_state().get("mods", {}).get("mult", {}).get(key, default))

def _set_global_mods(add: dict, mult: dict):
    st = load_event_state()
    st["mods"] = {"add": add or {}, "mult": mult or {}}
    save_event_state(st)

def _clear_global_mods():
    _set_global_mods({}, {})

HALLOWEEN_EVENTS = {
    # — мгновенные —
    "treat_candy_rain": {
        "kind": "instant",
        "weight": 3,
        "run": "CANDY_RAIN",  # раздаём конфетки всем активным (см. ниже)
        "title": "🍬 Конфетный ливень!"
    },
    # — баффы (на время) —
    "ghost_slots": {
        "kind": "timed",
        "weight": 3,
        "mods": {"add": {"slots_pair_bonus": 0.12, "slots_triple_bonus": 0.007}, "mult": {}},
        "title": "👻 Призрачные слоты: +шанс пары/тройки"
    },
    "boss_blessing": {
        "kind": "timed",
        "weight": 2,
        "mods": {"add": {}, "mult": {"boss_dmg_mult": 1.25}},
        "title": "💥 Благословение: +25% урона по Боссу"
    },
    "double_points": {
        "kind": "timed",
        "weight": 2,
        "mods": {"add": {}, "mult": {"points_gain_mult": 2.0}},
        "title": "🎯 Двойные баллы за дроп"
    },
    "candy_boost": {
        "kind": "timed",
        "weight": 3,
        "mods": {"add": {"candies_add": 1}, "mult": {"candies_mult": 1.5}},
        "title": "🍭 Буст конфет: +1 и x1.5 к дропу"
    },
    # (по желанию оставь редкий трюк)
    # "trick_halve": {"kind":"instant","weight":1,"run":"HALVE_POINTS","title":"😈 Trick! −50% всем"}
}

async def halloween_event_watcher(app):
    print("[HALLOWEEN] watcher started")
    # первичное планирование
    st = load_event_state()
    if is_halloween_active() and not st.get("active_event") and float(st.get("next_event_at", 0)) <= 0:
        _schedule_next_halloween_event()

    while True:
        try:
            if not is_halloween_active():
                # вне сезона — погасить ивент/моды и не шевелиться
                st = load_event_state()
                if st.get("active_event"):
                    await _stop_halloween_event(app, silent=True)
                _clear_global_mods()
                await asyncio.sleep(30)
                continue

            st = load_event_state()
            now = time.time()
            ev = st.get("active_event")

            # завершение
            if ev and now >= float(ev.get("end", 0)):
                await _stop_halloween_event(app)
                await asyncio.sleep(5)
                continue

            # старт запланированного
            if not ev:
                nxt = float(st.get("next_event_at", 0))
                if nxt and now >= nxt:
                    key = _pick_halloween_event()
                    await _start_halloween_event(app, key)
            await asyncio.sleep(5)
        except Exception as e:
            print(f"[HALLOWEEN WATCHER ERROR] {e}")
            await asyncio.sleep(5)

def _pick_halloween_event():
    import random
    names = list(HALLOWEEN_EVENTS.keys())
    weights = [HALLOWEEN_EVENTS[k]["weight"] for k in names]
    return random.choices(names, weights=weights, k=1)[0]

def _schedule_next_halloween_event(now=None):
    import random, time
    now = now or time.time()
    st = load_event_state()
    wait = HALLOWEEN_MIN_GAP + random.expovariate(1.0 / HALLOWEEN_MEAN_INTERVAL)
    st["next_event_at"] = now + wait
    save_event_state(st)
    return st["next_event_at"]

async def _start_halloween_event(app, key: str, duration: Optional[int] = None, by_admin: bool = False):
    import random, time, datetime as _dt
    cfg = HALLOWEEN_EVENTS.get(key)
    if not cfg:
        return False, "Неизвестный ивент."
    title = cfg.get("title") or key

    if cfg["kind"] == "instant":
        if cfg.get("run") == "CANDY_RAIN":
            # Раздать конфетки активным игрокам (онлайновым за последние 12ч)
            users = load_user_data()
            now = time.time()
            active = [u for u in users.values() if now - u.get("last_active", 0) < 12*3600]
            give = random.randint(1, 3)
            for u in active:
                u["candies"] = u.get("candies", 0) + give
                users[u["user_id"]] = u
            save_user_data(users)
            for chat_id in BROADCAST_CHATS:
                try:
                    await app.bot.send_message(chat_id,
                        f"🍬 Конфетный ливень! Активные игроки получили по {give} конфетки.", parse_mode="HTML")
                except: pass
            _schedule_next_halloween_event()
            return True, title

        if cfg.get("run") == "HALVE_POINTS":
            affected = halve_all_users_points()
            mark_global_halve(affected)
            await broadcast_global_halve(app)
            _schedule_next_halloween_event()
            return True, title

    # timed
    add = cfg["mods"]["add"]; mult = cfg["mods"]["mult"]
    dur = int(duration or random.randint(HALLOWEEN_MIN_DUR, HALLOWEEN_MAX_DUR))
    st = load_event_state()
    st["active_event"] = {"type": key, "start": time.time(), "end": time.time() + dur, "mods": {"add": add, "mult": mult}}
    save_event_state(st)
    _set_global_mods(add, mult)

    ttl = str(_dt.timedelta(seconds=dur))
    for cid in BROADCAST_CHATS:
        try:
            await app.bot.send_message(cid, f"{title}\nДлите��ьность: {ttl}", parse_mode="HTML")
        except: pass
    return True, title


async def _stop_halloween_event(app, silent=False):
    st = load_event_state()
    ev = st.get("active_event")
    if not ev:
        return False, "Нет активного ивента."
    _clear_global_mods()
    st["active_event"] = None
    save_event_state(st)
    if not silent:
        for cid in BROADCAST_CHATS:
            try: await app.bot.send_message(cid, "⏱ Хэллоуин‑ивент завершён.")
            except: pass
    _schedule_next_halloween_event()
    return True, "Завершён."



# === credits.py ===
import time
from datetime import timedelta

MAX_CREDIT = 3000000
CREDIT_DURATION = 43200  # 24 часа
OVERDUE_PENALTY_MULTIPLIER = 2


def has_credit(user):
    return "credit" in user and user["credit"] is not None


def auto_credit_repay(user, context=None):
    credit = user.get("credit")
    if not credit:
        return user

    now = time.time()
    due_time = credit["taken_at"] + credit["due_seconds"]
    debt = credit["amount"]

    if now <= due_time:
        # Срок не вышел — ничего не делаем
        return user

    total_due = int(debt * OVERDUE_PENALTY_MULTIPLIER)
    if user.get("points", 0) >= total_due:
        user["points"] -= total_due
        credit.setdefault("history", []).append({
            "event": "overdue_paid",
            "amount": total_due,
            "time": now
        })
        user["credit"] = None

        if context:
            try:
                context.bot.send_message(
                    chat_id=user["user_id"],
                    text=f"⚠️ Ваш кредит просрочен и погашен с пеней. Списано {total_due} баллов."
                )
            except:
                pass

    return user


# === КОМАНДА: /credit ===
async def cmd_credit(update, context):
    uid = str(update.effective_user.id)
    user = get_user(uid)

    if not has_credit(user):
        return await update.message.reply_text("✅ У вас нет активного кредита.")

    credit = user["credit"]
    now = time.time()
    due_time = credit["taken_at"] + credit["due_seconds"]
    remaining = credit["amount"]
    is_overdue = now > due_time
    time_left = abs(int(now - due_time))

    msg = f"💳 Кредит: <b>{remaining}</b> баллов\n"
    msg += f"⏰ {'Просрочен на' if is_overdue else 'Осталось'}: <b>{timedelta(seconds=time_left)}</b>\n"
    if is_overdue:
        msg += f"📉 После следующего дохода будет списано: <b>{int(remaining * OVERDUE_PENALTY_MULTIPLIER)}</b> баллов\n"

    await update.message.reply_text(msg, parse_mode="HTML")

async def cmd_credit_take(update, context):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    check_mission(uid, "credit_use", 1)

    if user.get("credit"):
        return await update.message.reply_text("❌ У вас уже есть активный кредит.")

    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("💡 Используй: /credit_take <сумма>")

    base_amount = int(context.args[0])
    if base_amount <= 0 or base_amount > 300:
        return await update.message.reply_text("⚠️ Можно взять от 1 до 300 баллов.")

    total_due = int(base_amount * 1.5)
    now = time.time()

    user["points"] += base_amount
    user["credit"] = {
        "original": base_amount,
        "amount": total_due,
        "taken_at": now,
        "due_seconds": 86400,
        "history": [{
            "event": "take",
            "amount": base_amount,
            "final_due": total_due,
            "time": now
        }]
    }

    save_user(uid, user)

    await update.message.reply_text(
        f"✅ Вы взяли <b>{base_amount}</b> баллов в долг.\n"
        f"💥 Вернуть нужно будет <b>{total_due}</b> баллов (включая +50%).\n"
        f"⏰ Срок: 24 часа.",
        parse_mode="HTML"
    )

async def cmd_boss_respawn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может возрождать босса.")
        return

    boss = init_boss()
    boss["state"] = "alive"
    boss["last_reset"] = time.time()
    save_boss(boss)

    msg = "💀 Босс был вручную возрождён! Используйте /boss чтобы атаковать!"
    boss_chats = load_boss_chats()
    for cid in boss_chats:
        try:
            await context.bot.send_message(int(cid), msg)
        except Exception as e:
            print(f"[BOSS RESPAWN NOTIFY ERROR] {e}")

    await update.message.reply_text("✅ Босс возрождён!")

async def cmd_credit_pay(update, context):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    credit = user.get("credit")
    check_mission(uid, "credit_use", 1)

    if not credit:
        return await update.message.reply_text("✅ У вас нет активного кредита.")

    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("💡 Использование: /credit_pay <сумма>")

    amount = int(context.args[0])
    if amount <= 0:
        return await update.message.reply_text("❌ Сумма должна быть больше 0.")

    now = time.time()
    if user.get("points", 0) < amount:
        return await update.message.reply_text(
            f"⚠️ У вас только {user['points']} баллов, требуется {amount}."
        )

    # Выплачиваем любую сумму
    user["points"] -= amount
    credit["amount"] -= amount
    credit.setdefault("history", []).append({
        "event": "repay_partial",
        "amount": amount,
        "time": now
    })

    # Полностью погасил?
    if credit["amount"] <= 0:
        user["credit"] = None
        save_user(uid, user)
        return await update.message.reply_text(
            "🎉 Кредит полностью погашен! Спасибо за платёж 💰"
        )

    # Ещё есть остаток
    save_user(uid, user)
    await update.message.reply_text(
        f"✅ Вы заплатили <b>{amount}</b> баллов.\n"
        f"📉 Осталось долга: <b>{credit['amount']}</b> баллов.",
        parse_mode="HTML"
    )

async def cmd_credit_history(update, context):
    uid = str(update.effective_user.id)
    user = get_user(uid)

    credit = user.get("credit")
    history = credit.get("history") if credit else None

    if history:
        msg = "📑 <b>История по кредиту:</b>\n\n"
        for entry in history:
            t = time.strftime("%d.%m %H:%M", time.localtime(entry["time"]))
            event = entry["event"]
            amount = entry["amount"]

            label = {
                "take": "💳 Взято",
                "repay_partial": "💸 Частичный платёж",
                "repay_manual_premium": "💸 Выплата вручную (досрочно)",
                "overdue_paid": "⚠️ Автоматическое списание"
            }.get(event, "📌 Другое")

            msg += f"{label}: <b>{amount}</b> баллов — {t}\n"

        await update.message.reply_text(msg, parse_mode="HTML")
    else:
        await update.message.reply_text(
            "ℹ️ <b>У вас пока нет активного кредита и истории по нему.</b>\n\n"
            "Вы можете взять кредит командой: <code>/credit_take 100</code>\n"
            "После оплаты вы сможете посмотреть тут все транзакции.",
            parse_mode="HTML"
        )
from collections import Counter

def filter_sellable_tanks(user):
    """
    Вернёт список танков, которые можно продать,
    исключая последние по каждой редкости
    """
    all_collected = user.get("collected", [])
    rarities = [t["rarity"] for t in tanks if t["name"] in all_collected]
    rarity_count = Counter(rarities)

    sellable = []

    for name in all_collected:
        tank = next((t for t in tanks if t["name"] == name), None)
        if not tank:
            continue
        rarity = tank["rarity"]
        if rarity_count[rarity] > 1:
            sellable.append(name)

    return sellable
def load_boss_chats():
    return load_file("boss_chats.json")

async def notify_boss_awake(app):
    chats = load_boss_chats()
    text = "💀 Новый БОСС пробудился! Используйте /boss чтобы атаковать!"
    for chat_id in chats:
        try:
            await app.bot.send_message(int(chat_id), text)
        except Exception as e:
            print(f"[BOSS NOTIFY ERROR] {e}")

async def notify_new_vote(app, tank1, tank2):
    chats = load_vote_chats()
    text = (
        f"🗳 <b>Новое голосование!</b>\n"
        f"Сегодня участвуют: <b>{tank1}</b> и <b>{tank2}</b>\n"
        "Голосуй через /vote"
    )
    for chat_id in chats:
        try:
            await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
        except Exception as e:
            print(f"[VOTE NOTIFY ERROR] {e}")

async def notify_auction_end(app, auction):
    chats = load_auction_chats()
    bids = auction.get("bids", {}) or {}

    if not bids:
        text = "😕 Аукцион завершён без победителя."
    else:
        # ищем первого, кто реально может оплатить
        sorted_bidders = sorted(bids.items(), key=lambda x: x[1], reverse=True)
        winner_id, winner_bid = None, 0
        for uid, amount in sorted_bidders:
            u = get_user(uid)
            if u and user_available_points(u) >= int(amount):
                if charge_user_from_available(u, int(amount)):
                    winner_id, winner_bid = uid, int(amount)
                    # выдаём танк
                    tank_name = auction.get("tank", {}).get("name")
                    if tank_name and tank_name not in u.get("collected", []):
                        u.setdefault("collected", []).append(tank_name)
                    save_user(u["user_id"], u)
                    text = (
                        f"🏅 Победитель аукциона: @{u.get('username','?')}!\n"
                        f"Танк <b>{h(tank_name)}</b> добавлен в коллекцию!\n"
                        f"💳 Списано: <b>{winner_bid}</b>"
                    )
                    break
        else:
            text = "😕 Аукцион завершён: ни один из участников не смог оплатить."

    for chat_id in chats:
        try:
            await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
        except Exception as e:
            print(f"[АУКЦИОН] Не удалось отправить в {chat_id}: {e}")

def load_auction():
    data = load_file(AUCTION_FILE)
    if "next_start" not in data:
        data["next_start"] = 0
    return data

def save_auction(data):
    save_file(AUCTION_FILE, data)

async def auto_auction_scheduler(app):
    print("[AUTO_AUCTION] Фоновая задача стартовала!")
    while True:
        auction = load_auction()
        now = time.time()
        # Завершение аукциона, если он был активен и закончился
        if auction.get("active") and now >= auction.get("end_time", 0):
            auction["active"] = False
            save_auction(auction)
            chats = load_auction_chats()
            if auction.get("highest_bidder"):
                winner = get_user(auction["highest_bidder"])
                winner["points"] -= auction["highest_bid"]
                if auction["tank"]["name"] not in winner.get("collected", []):
                    winner["collected"].append(auction["tank"]["name"])
                save_user(winner["user_id"], winner)
                text = (
                    f"🏅 Победитель аукциона: @{winner['username']}!\n"
                    f"Танк <b>{auction['tank']['name']}</b> добавлен в коллекцию!"
                )
            else:
                text = "😕 Аукцион завершён без победителя."
            for chat_id in chats:
                try:
                    await app.bot.send_message(int(chat_id), text, parse_mode="HTML")
                except Exception as e:
                    print(f"[АУКЦИОН] Не удалось отправить в {chat_id}: {e}")
            # Ждём интервал перед новым аукционом
            await asyncio.sleep(AUCTION_INTERVAL)
        # Запуск нового аукциона, если нет активного
        auction = load_auction()
        now = time.time()
        if not auction.get("active") or now >= auction.get("end_time", 0):
            eligible = [t for t in tanks if t["rarity"] in ("legendary", "Super_Legendary")]
            tank = random.choice(eligible)
            auction = {
                "tank": tank,
                "start_time": now,
                "end_time": now + AUCTION_DURATION,
                "highest_bid": 0,
                "highest_bidder": None,
                "bids": {},
                "active": True,
                "admin": False
            }
            save_auction(auction)
            msg = (
                f"🚚 <b>Завоз на аукцион!</b>\n"
                f"Сегодня разыгрывается: <b>{tank['name']}</b> {RARITY_EMOJIS.get(tank['rarity'], '')}\n"
                f"{tank['description']}\n\n"
                f"Сделать ставку: <code>/bid сумма</code>\n"
                f"⏳ Время: 10 минут"
            )
            for chat_id in load_auction_chats():
                try:
                    await app.bot.send_message(int(chat_id), msg, parse_mode="HTML")
                except Exception as e:
                    print(f"[AUTO_AUCTION NOTIFY ERROR] {e}")
        # Ждём до конца текущего аукциона
        auction = load_auction()
        sleep_time = max(5, int(auction.get("end_time", now+5) - time.time()))
        await asyncio.sleep(sleep_time)

# === ТУРНИР ===
def load_tournament():
    return load_file("tournament.json")

def save_tournament(data):
    save_file("tournament.json", data)

async def cmd_tournament_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    tournament = load_tournament()
    if "players" not in tournament:
        tournament["players"] = []
    if uid in tournament["players"]:
        await update.message.reply_text("Вы уже зарегистрированы в турнире!")
        return
    if len(tournament["players"]) >= 32:
        await update.message.reply_text("Регистрация завершена! Ждите старта турнира.")
        return
    tournament["players"].append(uid)
    save_tournament(tournament)
    await update.message.reply_text("✅ Вы зарегистрированы в турнире! Инструкция отправлена в ЛС.")

    # Сообщение в ЛС
    try:
        msg = (
            "🏆 <b>Вы зарегистрированы в турнире!</b>\n\n"
            "❗ <b>ВНИМАНИЕ:</b> Команду <code>/tournament_pick</code> нужно писать только в ЛС бота!\n\n"
            "Выберите 5 танков разной редкости и их порядок (названия в кавычках):\n"
            "<code>/tournament_pick \"TF-5\" \"Type 10\" \"T110E5\" \"Object 906\" \"M4 Sherman\"</code>\n\n"
            "<b>Бонусы по редкости:</b>\n"
            "⚪ Обычный — 🛡️ -10% урона по танку\n"
            "🟢 Редкий — 💥 +10% к урону\n"
            "🔵 Суперредкий — 🎯 +10% шанс промаха соперника\n"
            "🟣 Эпический — 🔥 1 раз за бой двойной урон\n"
            "🟠 Мифический — 💊 1 раз за бой +300 HP\n"
            "🟡 Легендарный — 🛡️ +10% к защите и 💥 +10% к урону\n"
            "🔴 Супер Легендарный — 💣 1 раз за бой соперник пропускает ход\n"
        )
        await context.bot.send_message(chat_id=uid, text=msg, parse_mode="HTML")
    except Exception as e:
        print(f"[TOURNAMENT JOIN LС ERROR] {e}")
def get_tank_rarity(name):
    for t in tanks:
        if t["name"] == name:
            return t["rarity"]
    return None

import shlex

async def cmd_tournament_pick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("❗ Команду /tournament_pick используйте только в ЛС бота!")
        return

    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("Сначала создайте профиль через /tank.")
        return

    text = update.message.text.replace('/tournament_pick', '', 1).strip()
    try:
        picked = [name.strip() for name in shlex.split(text)]
    except Exception:
        await update.message.reply_text("Ошибка разбора команды. Используйте кавычки для названий с пробелами.")
        return

    if len(picked) != 5:
        await update.message.reply_text(
            "Выберите ровно 5 танков: /tournament_pick \"Танк 1\" \"Танк 2\" \"Танк 3\" \"Танк 4\" \"Танк 5\""
        )
        return

    if any(name not in user.get("collected", []) for name in picked):
        await update.message.reply_text("У вас нет одного из выбранных танков в коллекции.")
        return

    rarities = [get_tank_rarity(name) for name in picked]
    if len(set(rarities)) != 5:
        await update.message.reply_text("Выберите танки разных редкостей!")
        return

    tournament = load_tournament()
    tournament.setdefault("picks", {})[uid] = picked
    save_tournament(tournament)
    await update.message.reply_text("✅ Ваши танки для турнира сохранены!")

async def cmd_tournament_form_groups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может формировать группы.")
        return
    tournament = load_tournament()
    players = tournament.get("players", [])
    if len(players) != 32:
        await update.message.reply_text(f"Сейчас зарегистрировано {len(players)} игроков. Нужно 32.")
        return
    random.shuffle(players)
    groups = {}
    for i in range(8):
        groups[f"G{i+1}"] = players[i*4:(i+1)*4]
    tournament["groups"] = groups
    # Формируем расписание боёв для каждой группы
    schedule = {}
    for group_name, group_players in groups.items():
        pairs = []
        for i in range(len(group_players)):
            for j in range(i+1, len(group_players)):
                pairs.append([group_players[i], group_players[j]])
        schedule[group_name] = pairs
    tournament["schedule"] = schedule
    save_tournament(tournament)
    await update.message.reply_text("✅ Группы сформированы! Список можно посмотреть командой /tournament_groups")

async def cmd_tournament_groups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tournament = load_tournament()
    groups = tournament.get("groups", {})
    users = load_user_data()
    msg = "🏆 <b>Группы турнира:</b>\n"
    for group_name, group_players in groups.items():
        msg += f"\n<b>{group_name}:</b>\n"
        for uid in group_players:
            username = users.get(uid, {}).get("username", "??")
            msg += f"• @{username}\n"
    await update.message.reply_text(msg, parse_mode="HTML")

async def cmd_tournament_players(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может смотреть список участников.")
        return
    tournament = load_tournament()
    players = tournament.get("players", [])
    users = load_user_data()
    msg = "👥 <b>Участники турнира:</b>\n"
    for i, uid in enumerate(players, 1):
        username = users.get(uid, {}).get("username", "??")
        msg += f"{i}. @{username} ({uid})\n"
    await update.message.reply_text(msg, parse_mode="HTML")

def random_event():
    events = [
        ("🌧️ Дождь! Урон снижен на 20%.", lambda dmg: int(dmg * 0.8)),
        ("💣 Мина! Один из танков пропускает ход.", lambda dmg: 0),
        ("🛡️ Укрепление! Урон снижен на 10%.", lambda dmg: int(dmg * 0.9)),
        ("🔥 Пожар! Оба теряют 100 HP.", None),  # обработать отдельно
        ("", lambda dmg: dmg)  # без события
    ]
    event, func = random.choice(events)
    return event, func

async def tournament_duel(uid1, uid2, context):
    users = load_user_data()
    tournament = load_tournament()
    picks = tournament["picks"]
    buffs = tournament.get("buffs", {})
    tanks1 = picks[uid1]
    tanks2 = picks[uid2]
    hp1, hp2 = 5000, 5000
    log = []
    for round_num, (t1, t2) in enumerate(zip(tanks1, tanks2), 1):
        tank1 = next(t for t in tanks if t["name"] == t1)
        tank2 = next(t for t in tanks if t["name"] == t2)
        dmg1 = RARITY_DMG[tank1["rarity"].lower()]
        dmg2 = RARITY_DMG[tank2["rarity"].lower()]

        # Применяем баффы (пример: броня)
        if "armor" in buffs.get(uid1, []):
            dmg2 = int(dmg2 * 0.9)
        if "armor" in buffs.get(uid2, []):
            dmg1 = int(dmg1 * 0.9)

        # Рандомное событие
        event, func = random_event()
        if func:
            dmg1 = func(dmg1)
            dmg2 = func(dmg2)
        if "Пожар" in event:
            hp1 -= 100
            hp2 -= 100

        hp2 -= dmg1
        hp1 -= dmg2
        log.append(
            f"Раунд {round_num}: {tank1['name']} наносит {dmg1} урона | {tank2['name']} наносит {dmg2} урона. {event}"
        )
    # Победитель
    if hp1 > hp2:
        winner = uid1
        result = "Победа"
    elif hp2 > hp1:
        winner = uid2
        result = "Поражение"
    else:
        winner = None
        result = "Ничья"

    # Начисление огоньков (пример)
    tournament.setdefault("flames", {})
    if winner == uid1:
        tournament["flames"][uid1] = tournament["flames"].get(uid1, 0) + 30
        tournament["flames"][uid2] = tournament["flames"].get(uid2, 0) + 10
    elif winner == uid2:
        tournament["flames"][uid2] = tournament["flames"].get(uid2, 0) + 30
        tournament["flames"][uid1] = tournament["flames"].get(uid1, 0) + 10
    else:
        tournament["flames"][uid1] = tournament["flames"].get(uid1, 0) + 15
        tournament["flames"][uid2] = tournament["flames"].get(uid2, 0) + 15
    save_tournament(tournament)

    # Лог боя в ЛС обоим игрокам и админу
    users = load_user_data()
    msg = f"🏁 Бой завершён!\n{result}!\n\nЛог боя:\n" + "\n".join(log)
    await context.bot.send_message(chat_id=uid1, text=msg)
    await context.bot.send_message(chat_id=uid2, text=msg)
    await context.bot.send_message(chat_id=OWNER_ID, text=msg)

async def cmd_tournament_stat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    tournament = load_tournament()
    group = None
    for gname, members in tournament.get("groups", {}).items():
        if uid in members:
            group = gname
            break
    flames = tournament.get("flames", {}).get(uid, 0)
    picks = tournament.get("picks", {}).get(uid, [])
    msg = (
        f"🏆 <b>Ваша статистика в турнире</b>\n"
        f"Группа: {group or '—'}\n"
        f"Огоньки: {flames}\n"
        f"Выбранные танки: {', '.join(picks) if picks else '—'}\n"
        # Можно добавить победы/поражения/ничьи, если считаешь
    )
    await update.message.reply_text(msg, parse_mode="HTML")

from telegram import InlineKeyboardMarkup, InlineKeyboardButton

async def cmd_tournament_battle_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может запускать турнирные битвы.")
        return
    if len(context.args) != 2:
        await update.message.reply_text("Используй: /tournament_battle_admin @user1 @user2")
        return

    users = load_user_data()
    def get_uid(username):
        username = username.lstrip("@").lower()
        for uid, u in users.items():
            if u.get("username", "").lower() == username:
                return uid
        return None

    uid1 = get_uid(context.args[0])
    uid2 = get_uid(context.args[1])
    if not uid1 or not uid2:
        await update.message.reply_text("❌ Один из пользователей не найден.")
        return

    # Кнопка "Готов"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Готов к бою", callback_data=f"tournament_ready:{uid1}:{uid2}")]
    ])
    msg1 = (
        f"🏆 Турнирный бой!\n"
        f"Ваш соперник: @{users[uid2]['username']}\n"
        f"У вас есть 30 минут, чтобы нажать кнопку 'Готов к бою'.\n"
        f"Если не нажмёте — автопоражение."
    )
    msg2 = (
        f"🏆 Турнирный бой!\n"
        f"Ваш соперник: @{users[uid1]['username']}\n"
        f"У вас есть 30 минут, чтобы нажать кнопку 'Готов к бою'.\n"
        f"Если не нажмёте — автопоражение."
    )
    await context.bot.send_message(chat_id=uid1, text=msg1, reply_markup=keyboard)
    await context.bot.send_message(chat_id=uid2, text=msg2, reply_markup=keyboard)

    # Сохраняем статус ожидания боя
    tournament = load_tournament()
    tournament.setdefault("pending_battles", {})[f"{uid1}_{uid2}"] = {
        "ready": [],
        "start_time": time.time()
    }
    save_tournament(tournament)
    if update.message:
        await update.message.reply_text("✅ Бой назначен! Ожидаем готовности игроков.")
    else:
        await context.bot.send_message(update.effective_chat.id, "✅ Бой назначен! Ожидаем готовности игроков.")

async def tournament_ready_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = str(query.from_user.id)
    _, uid1, uid2 = query.data.split(":")
    battle_id = f"{uid1}_{uid2}"
    tournament = load_tournament()
    battle = tournament.get("pending_battles", {}).get(battle_id)
    if not battle:
        await query.answer("Бой не найден или уже завершён.", show_alert=True)
        return
    if uid not in [uid1, uid2]:
        await query.answer("Это не ваш бой.", show_alert=True)
        return
    if uid in battle["ready"]:
        await query.answer("Вы уже подтвердили готовность.", show_alert=True)
        return

    now = time.time()
    if now - battle["start_time"] > 1800:  # 30 минут
        not_ready = [u for u in [uid1, uid2] if u not in battle["ready"]]
        users = load_user_data()
        for u in not_ready:
            try:
                await context.bot.send_message(int(u), "⏰ Вы не подтвердили готовность — автопоражение.")
            except: pass
        await context.bot.send_message(
            chat_id=OWNER_ID,
            text=f"Автопоражение: {' и '.join('@'+users[u]['username'] for u in not_ready)}"
        )
        del tournament["pending_battles"][battle_id]
        save_tournament(tournament)
        await query.answer("Время ожидания истекло. Бой завершён автопоражением.", show_alert=True)
        return

    battle["ready"].append(uid)
    save_tournament(tournament)
    await query.answer("Готовность подтверждена!", show_alert=True)

    # Если оба готовы — бот сам проводит бой!
    if len(battle["ready"]) == 2:
        winner, log = await tournament_duel(uid1, uid2, context)
        users = load_user_data()
        msg = f"🏁 Бой завершён!\nПобедитель: @{users[winner]['username']}\n\nЛог боя:\n" + "\n".join(log)
        await context.bot.send_message(chat_id=uid1, text=msg)
        await context.bot.send_message(chat_id=uid2, text=msg)
        await context.bot.send_message(chat_id=OWNER_ID, text=msg)
        del tournament["pending_battles"][battle_id]
        save_tournament(tournament)

async def tournament_autofail_checker(app):
    while True:
        tournament = load_tournament()
        now = time.time()
        to_remove = []
        for battle_id, battle in tournament.get("pending_battles", {}).items():
            if len(battle["ready"]) < 2 and now - battle["start_time"] > 1800:  # 30 минут
                uid1, uid2 = battle_id.split("_")
                not_ready = [uid for uid in [uid1, uid2] if uid not in battle["ready"]]
                users = load_user_data()
                for uid in not_ready:
                    try:
                        await app.bot.send_message(int(uid), "⏰ Вы не подтвердили готовность — автопоражение.")
                    except: pass
                await app.bot.send_message(
                    chat_id=OWNER_ID,
                    text=f"Автопоражение: {' и '.join('@'+users[uid]['username'] for uid in not_ready)}"
                )
                to_remove.append(battle_id)
        for battle_id in to_remove:
            del tournament["pending_battles"][battle_id]
        save_tournament(tournament)
        await asyncio.sleep(60)

async def tournament_duel(uid1, uid2, context):
    tournament = load_tournament()
    picks = tournament["picks"]
    buffs1 = tournament.get("buffs", {}).get(uid1, [])
    buffs2 = tournament.get("buffs", {}).get(uid2, [])
    tanks1 = picks[uid1]
    tanks2 = picks[uid2]
    hp1, hp2 = 5000, 5000

    # Применяем баффы "ремонт"
    if "repair" in buffs1:
        hp1 += 500
    if "repair" in buffs2:
        hp2 += 500

    log = []
    mine_used1 = mine_used2 = False
    superhit_used1 = superhit_used2 = False

    for round_num, (t1, t2) in enumerate(zip(tanks1, tanks2), 1):
        tank1 = next(t for t in tanks if t["name"] == t1)
        tank2 = next(t for t in tanks if t["name"] == t2)
        dmg1 = RARITY_DMG.get(tank1["rarity"].lower(), 200)
        dmg2 = RARITY_DMG.get(tank2["rarity"].lower(), 200)

        # Бафф "броня"
        if "armor" in buffs1:
            dmg2 = int(dmg2 * 0.9)
        if "armor" in buffs2:
            dmg1 = int(dmg1 * 0.9)

        # Бафф "мина" — соперник пропускает ход (только 1 раз за бой)
        if "mine" in buffs1 and not mine_used2:
            dmg2 = 0
            mine_used2 = True
            event = "💣 Мина! Второй игрок пропустил ход."
        elif "mine" in buffs2 and not mine_used1:
            dmg1 = 0
            mine_used1 = True
            event = "💣 Мина! Первый игрок пропустил ход."
        else:
            event = ""

        # Бафф "суперудар" — двойной урон (только 1 раз за бой)
        if "superhit" in buffs1 and not superhit_used1:
            dmg1 *= 2
            superhit_used1 = True
            event += " 🔥 Суперудар! Первый игрок наносит двойной урон."
        if "superhit" in buffs2 and not superhit_used2:
            dmg2 *= 2
            superhit_used2 = True
            event += " 🔥 Суперудар! Второй игрок наносит двойной урон."

        # Рандомное событие
        rand_event, func = random_event()
        if func:
            dmg1 = func(dmg1)
            dmg2 = func(dmg2)
        if "Пожар" in rand_event:
            hp1 -= 100
            hp2 -= 100

        hp2 -= dmg1
        hp1 -= dmg2
        log.append(
            f"Раунд {round_num}: {tank1['name']} наносит {dmg1} урона | {tank2['name']} наносит {dmg2} урона.\n"
            f"{event}\n{rand_event if rand_event else ''}"
        )

    # Победитель и начисление огоньков (как раньше)
    if hp1 > hp2:
        winner = uid1
        flames1, flames2 = 30, 10
        result = f"Победитель: @{get_user(uid1)['username']}"
    elif hp2 > hp1:
        winner = uid2
        flames1, flames2 = 10, 30
        result = f"Победитель: @{get_user(uid2)['username']}"
    else:
        winner = None
        flames1 = flames2 = 15
        result = "Ничья!"

    tournament.setdefault("flames", {})
    tournament["flames"][uid1] = tournament["flames"].get(uid1, 0) + flames1
    tournament["flames"][uid2] = tournament["flames"].get(uid2, 0) + flames2

    # После боя баффы исчезают
    if buffs1:
        tournament["buffs"][uid1] = []
    if buffs2:
        tournament["buffs"][uid2] = []
    save_tournament(tournament)

    users = load_user_data()
    msg = (
        f"🏁 <b>Бой завершён!</b>\n"
        f"{result}\n\n"
        f"<b>Лог боя:</b>\n" + "\n".join(log) + "\n\n"
        f"🔥 <b>Огоньки:</b>\n"
        f"@{users[uid1]['username']}: +{flames1}\n"
        f"@{users[uid2]['username']}: +{flames2}"
    )
    await context.bot.send_message(chat_id=uid1, text=msg, parse_mode="HTML")
    await context.bot.send_message(chat_id=uid2, text=msg, parse_mode="HTML")
    await context.bot.send_message(chat_id=OWNER_ID, text=msg, parse_mode="HTML")
    return winner, log


async def cmd_tournament_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    tournament = load_tournament()
    flames = tournament.get("flames", {}).get(uid, 0)
    msg = (
        f"🏪 <b>Турнирный магазин</b>\n"
        f"У вас: <b>{flames}</b> огоньков\n\n"
        "Доступные баффы (действуют на весь отряд, на 1 бой):\n"
        "1. 🛡️ Броня (-10% урона по всем танкам) — 20 огоньков (/buy_buff armor)\n"
        "2. 💣 Мина (1 раз за бой соперник пропускает ход) — 25 огоньков (/buy_buff mine)\n"
        "3. 🔥 Суперудар (1 раз за бой один танк наносит двойной урон) — 30 огоньков (/buy_buff superhit)\n"
        "4. 💊 Ремонт (+500 HP к отряду) — 15 огоньков (/buy_buff repair)\n"
        "5. 🕵️ Шпион (узнать порядок танков соперника) — 18 огоньков (/buy_buff spy)\n"
    )
    await update.message.reply_text(msg, parse_mode="HTML")

async def cmd_buy_buff(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    tournament = load_tournament()
    flames = tournament.get("flames", {}).get(uid, 0)
    if not context.args:
        await update.message.reply_text("Используй: /buy_buff <название>")
        return
    buff = context.args[0]
    prices = {
        "armor": 20,
        "mine": 25,
        "superhit": 30,
        "repair": 15,
        "spy": 18
    }
    names = {
        "armor": "🛡️ Броня",
        "mine": "💣 Мина",
        "superhit": "🔥 Суперудар",
        "repair": "💊 Ремонт",
        "spy": "🕵️ Шпион"
    }
    if buff not in prices:
        await update.message.reply_text("Такого баффа нет в магазине.")
        return
    if flames < prices[buff]:
        await update.message.reply_text("Недостаточно огоньков.")
        return
    # Списываем огоньки и выдаём бафф
    tournament["flames"][uid] -= prices[buff]
    tournament.setdefault("buffs", {}).setdefault(uid, []).append(buff)
    save_tournament(tournament)
    await update.message.reply_text(f"✅ Бафф {names[buff]} куплен! Он будет применён в следующем бою.")

async def cmd_remove_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может снимать премиум.")
        return
    if len(context.args) < 1:
        await update.message.reply_text("Используй: /remove_premium <user_id или @username>")
        return

    target = context.args[0]
    users = load_user_data()
    user = None
    if target.isdigit():
        user = users.get(str(target))
    elif target.startswith("@"):
        username = target[1:].lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break
    else:
        username = target.lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                user = u
                break

    if not user:
        await update.message.reply_text("❌ Пользователь не найден.")
        return

    user["premium_until"] = 0
    save_user(user["user_id"], user)
    await update.message.reply_text(
        f"✅ Премиум у пользователя @{user['username']} снят."
    )

from collections import Counter

def can_give_tank(user, tank_name):
    all_collected = user.get("collected", [])
    if all_collected.count(tank_name) <= 0:
        return False  # нет такого танка

    this_tank = next((t for t in tanks if t["name"] == tank_name), None)
    if not this_tank:
        return False  # танк не найден

    rarity = this_tank["rarity"]
    rarities = [t["rarity"] for t in tanks if t["name"] in all_collected]
    rarity_count = Counter(rarities)
    # Можно передать, если таких танков этой редкости больше 1
    return rarity_count[rarity] > 1

async def cmd_give_tank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    sender = users.get(uid)

    if not sender:
        await update.message.reply_text("Сначала создайте профиль через /tank.")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Используй: /give_tank <user_id или @username> <название танка>")
        return

    target = context.args[0]
    tank_name = " ".join(context.args[1:])

    # Найти получателя
    recipient = None
    if target.isdigit():
        recipient = users.get(str(target))
    elif target.startswith("@"):
        username = target[1:].lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                recipient = u; break
    else:
        username = target.lower()
        for u in users.values():
            if u.get("username", "").lower() == username:
                recipient = u; break

    if not recipient:
        await update.message.reply_text("❌ Пользователь не найден.")
        return

    # проверки владения и запретов
    if tank_name not in sender.get("collected", []):
        await update.message.reply_text("❌ У вас нет такого танка в коллекции.")
        return

    try:
        if _is_temp_tank(sender, tank_name) or tank_name == SPEC_TANK_NAME:
            await update.message.reply_text("❌ Временный танк нельзя передавать.")
            return
    except Exception:
        pass

    if not can_give_tank(sender, tank_name):
        await update.message.reply_text(
            "❌ Вы не можете передать этот танк — это ваш единственный танк этой редкости."
        )
        return

    # передача
    sender["collected"].remove(tank_name)
    if tank_name not in recipient.get("collected", []):
        recipient.setdefault("collected", []).append(tank_name)
    save_user(sender["user_id"], sender)
    save_user(recipient["user_id"], recipient)

    await update.message.reply_text(
        f"✅ Танк <b>{h(tank_name)}</b> передан пользователю @{recipient.get('username','?')}!",
        parse_mode="HTML"
    )
    try:
        await context.bot.send_message(
            chat_id=recipient["user_id"],
            text=f"🎁 Вам передан танк <b>{h(tank_name)}</b> от @{sender.get('username','?')}!",
            parse_mode="HTML"
        )
    except:
        pass
# === ITEMS SYSTEM (временные эффекты) ===
# user["items"] = {"kit_enhanced": 2, ...}
# user["effects"] = [{"key": "boss_dmg_mult", "mult": 1.10, "expires": 1711111111.0}, ...]

# Используем те же эмодзи редкостей, что и для танков (RARITY_EMOJIS)
ITEMS = {
    "kit_enhanced": {
        "name": "Набор улучшенного оборудования",
        "rarity": "rare",
        "description": "На 1 час: +10% к урону по Боссу.",
        "use": {"type": "effect", "key": "boss_dmg_mult", "mult": 1.10, "duration_sec": 3600, "consume": True}
    },
    "overclock_core": {
        "name": "Перегрузочное ядро",
        "rarity": "epic",
        "description": "На 1 час: +20% к урону по Боссу.",
        "use": {"type": "effect", "key": "boss_dmg_mult", "mult": 1.20, "duration_sec": 3600, "consume": True}
    },
    "duelist_serum": {
        "name": "Сыворотка Дуэлянта",
        "rarity": "epic",
        "description": "На 1 час: +15% урона в дуэлях.",
        "use": {"type": "effect", "key": "duel_dmg_mult", "mult": 1.15, "duration_sec": 3600, "consume": True}
    },
    "shield_module": {
        "name": "Щитовой модуль",
        "rarity": "rare",
        "description": "На 1 час: -10% входящего урона в дуэлях.",
        "use": {"type": "effect", "key": "duel_taken_mult", "mult": 0.90, "duration_sec": 3600, "consume": True}
    },
    "lucky_token": {
        "name": "Талисман удачи",
        "rarity": "super_rare",
        "description": "На 30 минут: улучшенные шансы в слотах.",
        "use": {"type": "effect", "key": "slots_luck", "mult": 1.0, "duration_sec": 1800, "consume": True}
    },
    "bp_booster": {
        "name": "Бустер Боевого Пропуска",
        "rarity": "epic",
        "description": "На 1 час: +50% XP за миссии БП.",
        "use": {"type": "effect", "key": "bp_xp_mult", "mult": 1.50, "duration_sec": 3600, "consume": True}
    },
    "bank_voucher": {
        "name": "Ваучер Банка",
        "rarity": "rare",
        "description": "На 24 часа: +5% к дневной ставке банка.",
        "use": {"type": "effect", "key": "bank_rate_add", "mult": 0.05, "duration_sec": 86400, "consume": True}
    },
    # кейсы (коробки) — открываются в инвентаре
    "crate_random": {
        "name": "Коробка с рандомным предметом",
        "rarity": "super_rare",
        "description": "Открой, чтобы получить случайный предмет.",
        "use": {"type": "crate", "pool": "default", "consume": True}
    },
    "crate_premium": {
        "name": "Премиум-кейс предметов",
        "rarity": "legendary",
        "description": "Редкие и эпические предметы с лучшими шансами.",
        "use": {"type": "crate", "pool": "premium", "consume": True}
    },
}

# Пулы выпадения для коробок
ITEM_CRATE_POOLS = {
    "default": [
        ("kit_enhanced", 50),
        ("shield_module", 25),
        ("duelist_serum", 15),
        ("lucky_token", 10),
    ],
    "premium": [
        ("overclock_core", 25),
        ("duelist_serum", 25),
        ("bp_booster", 20),
        ("lucky_token", 15),
        ("bank_voucher", 15),
    ]
}

# Малый шанс выбить предмет при /tank
ITEM_DAILY_DROP_CHANCE = 0.03  # 3%
ITEM_DAILY_DROP_TABLE = [
    ("kit_enhanced", 60),
    ("lucky_token", 25),
    ("shield_module", 15),
]

def weighted_pick(pairs):
    import random
    names = [p[0] for p in pairs]
    weights = [p[1] for p in pairs]
    return random.choices(names, weights=weights, k=1)[0]

def add_item(uid: str, code: str, count: int = 1):
    user = get_user(uid)
    if not user:
        return False
    inv = user.setdefault("items", {})
    inv[code] = inv.get(code, 0) + count
    save_user(uid, user)
    return True

def remove_item(user: dict, code: str, count: int = 1) -> bool:
    inv = user.setdefault("items", {})
    have = inv.get(code, 0)
    if have < count:
        return False
    if have == count:
        del inv[code]
    else:
        inv[code] = have - count
    return True

def user_item_count(user: dict, code: str) -> int:
    return int(user.get("items", {}).get(code, 0))

# === Временные эффекты ===
def cleanup_effects(user: dict) -> bool:
    """Удаляет просроченные эффекты, возвращает True если было изменение."""
    now = time.time()
    effs = user.get("effects", [])
    if not effs:
        return False
    new_effs = [e for e in effs if e.get("expires", 0) > now]
    if len(new_effs) != len(effs):
        user["effects"] = new_effs
        return True
    return False

def push_effect(user: dict, key: str, mult: float, duration_sec: int):
    now = time.time()
    eff = {"key": key, "mult": float(mult), "expires": now + int(duration_sec)}
    user.setdefault("effects", []).append(eff)

def get_effect_mult(user: dict, key: str, default: float = 1.0) -> float:
    cleanup_effects(user)
    total = 1.0
    for e in user.get("effects", []):
        if e.get("key") == key:
            total *= float(e.get("mult", 1.0))
    return total if total != 1.0 else default

def get_effect_add(user: dict, key: str, default: float = 0.0) -> float:
    cleanup_effects(user)
    total = 0.0
    for e in user.get("effects", []):
        if e.get("key") == key:
            total += float(e.get("mult", 0.0))
    return total if total != 0.0 else default

def has_effect_flag(user: dict, key: str) -> bool:
    cleanup_effects(user)
    for e in user.get("effects", []):
        if e.get("key") == key:
            return True
    return False

# === TITAN RAID (усиленный босс + рейды по 1-3 игрока) ===
TITAN_FILE = "titan_raid.json"

# Расписание
RAID_PREP_TIME = 24 * 3600           # 24ч на сбор команд до пробуждения
RAID_ALIVE_TIME = 48 * 3600          # 48ч активен Титан
RAID_INTERVAL_MIN = 7 * 24 * 3600    # следующая подготовка через 7 дней
RAID_INTERVAL_MAX = 14 * 24 * 3600   # ... или до 14 дней (случайно)

# Характеристики титана
RAID_TITAN_HP = 10000000           # много HP

# Бой и участие
RAID_MAX_TEAM_SIZE = 5
RAID_ATTACK_COOLDOWN = 60*60      # 1 час кд на /raid_attack (на игрока)
RAID_TEAM_MULT = {1: 0.75, 2: 0.90, 3: 1.00}  # штраф/множитель урона по размеру команды

# Награды
# Топ-1,2,3 — фикс команда (делятся поровну между участниками)
RAID_TOP1_TEAM_POINTS = 100_000
RAID_TOP2_TEAM_POINTS = 50_000
RAID_TOP3_TEAM_POINTS = 10_000

# Остальные команды — пропорционально нанесённому урону.
# Пример из ТЗ: 40_000 урона => 200-400 очков (значит 1 очко ≈ 100-200 урона)
RAID_PROP_MIN_DMG_PER_POINT = 10    # 1 очко за 100 урона
RAID_PROP_MAX_DMG_PER_POINT = 20    # ... до 200 урона

def load_titan():
    data = load_file(TITAN_FILE)
    if not data:
        now = time.time()
        data = {
            "state": "sleeping",            # sleeping | preparing | active
            "prep_until": 0,                # когда заканчивается подготовка (start активной фазы)
            "spawn_time": 0,                # момент пробуждения (start активной фазы)
            "end_time": 0,                  # конец активной фазы
            "next_prep": now + random.randint(RAID_INTERVAL_MIN, RAID_INTERVAL_MAX),
            "hp": 0,
            "max_hp": RAID_TITAN_HP,
            "teams": {},                    # name -> {owner, members[], created, total_dmg, members_dmg{uid: dmg}}
            "member_team": {},              # uid -> team_name
            "last_attack": {}               # uid -> ts
        }
        save_titan(data)
    # гарантии ключей
    data.setdefault("member_team", {})
    data.setdefault("teams", {})
    data.setdefault("last_attack", {})
    data.setdefault("max_hp", RAID_TITAN_HP)
    return data

def save_titan(data):
    save_file(TITAN_FILE, data)

def team_mult(size: int) -> float:
    return RAID_TEAM_MULT.get(size, 0.75)

def rank_teams_by_damage(teams: dict):
    # возвращает [(team_name, total_dmg), ...] по убыванию
    pairs = [(name, info.get("total_dmg", 0)) for name, info in teams.items()]
    pairs.sort(key=lambda x: x[1], reverse=True)
    return pairs
from html import escape as h

def _find_user_id_by_ref(ref):
    """
    Возвращает uid (строкой) по @username или числовому id.
    Ищет среди пользователей (load_user_data()).
    """
    ref = str(ref or "").strip()
    users = load_user_data()
    # числовой id
    if ref.isdigit() or (ref.startswith("-") and ref[1:].isdigit()):
        return str(int(ref)) if ref in users else None
    # @username
    if ref.startswith("@"):
        uname = ref[1:].lower()
    else:
        uname = ref.lower()
    for uid, u in users.items():
        if u.get("username","").lower() == uname:
            return uid
    return None

# /raid_info — статус титана, таймеры, топ команд
async def cmd_raid_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raid = load_titan()
    state = raid.get("state", "sleeping")
    now = time.time()

    if state == "sleeping":
        until = max(0, int(raid.get("next_prep", now) - now))
        msg = (
            "😴 Титан отдыхает.\n"
            f"🗓 Подготовка к рейду начнётся через: {str(timedelta(seconds=until))}"
        )

    elif state == "preparing":
        left = max(0, int(raid.get("prep_until", now) - now))
        teams = raid.get("teams", {})
        msg = (
            "🛡 <b>Подготовка к рейду</b>\n"
            f"⏳ До пробуждения титана: <b>{str(timedelta(seconds=left))}</b>\n"
            f"🧑‍🤝‍🧑 Команд создано: <b>{len(teams)}</b>\n"
            "Соберите команду: <code>/raid_create &lt;имя_команды&gt;</code> и "
            "<code>/raid_join &lt;имя_команды&gt;</code>\n"
            "Макс. 1–3 игрока в команде. После пробуждения состав заблокируется."
        )

    else:  # active
        left = max(0, int(raid.get("end_time", now) - now))
        msg = (
            "🔥 <b>Рейд активен!</b>\n"
            f"💀 HP титана: <b>{raid['hp']}/{raid['max_hp']}</b>\n"
            f"⏳ До конца: <b>{str(timedelta(seconds=left))}</b>\n"
            "Атакуйте: <code>/raid_attack</code>"
        )

    # Топ команд — экранируем имя команды
    if raid.get("teams"):
        ranks = rank_teams_by_damage(raid["teams"])[:5]
        if ranks:
            msg += "\n\n🏆 <b>Топ команд</b>:\n"
            for i, (name, dmg) in enumerate(ranks, 1):
                msg += f"{i}. {h(name)} — {dmg}\n"

    await update.message.reply_text(msg, parse_mode="HTML")

# /raid_create <имя>
async def cmd_raid_create(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")

    raid = load_titan()
    if raid.get("state") != "preparing":
        return await update.message.reply_text("⏳ Команды можно собирать только в период подготовки.")

    if not context.args:
        return await update.message.reply_text("Используйте: /raid_create <имя_команды>")

    name = " ".join(context.args).strip()
    if len(name) < 2 or len(name) > 24:
        return await update.message.reply_text("❗ Имя команды от 2 до 24 символов.")

    # нельзя вступать в две команды одновременно
    if uid in raid.get("member_team", {}):
        return await update.message.reply_text("❌ Вы уже состоите в команде. /raid_leave — чтобы выйти (в подготовке).")

    # команда уже есть?
    if name in raid.get("teams", {}):
        return await update.message.reply_text("❌ Команда с таким именем уже существует.")

    # создаём команду
    now = time.time()
    raid.setdefault("teams", {})
    raid.setdefault("member_team", {})
    raid["teams"][name] = {
        "owner": uid,
        "members": [uid],
        "invited": {},  # приглашения: uid -> ts
        "created": int(now),
        "total_dmg": 0,
        "members_dmg": {uid: 0}
    }
    raid["member_team"][uid] = name
    save_titan(raid)

    await update.message.reply_text(
        f"✅ Команда <b>{h(name)}</b> создана.\n"
        f"Пригласите игроков: <code>/raid_invite @username</code>\n"
        f"Лимит: {RAID_MAX_TEAM_SIZE} чел.",
        parse_mode="HTML"
    )

async def cmd_raid_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    raid = load_titan()
    if raid.get("state") != "preparing":
        return await update.message.reply_text("⏳ Приглашать можно только в период подготовки.")

    if not context.args:
        return await update.message.reply_text("Использование: /raid_invite @username")

    # узнать, в какой команде лидер
    my_team = raid.get("member_team", {}).get(uid)
    if not my_team:
        return await update.message.reply_text("❌ Вы не в команде.")
    team = raid["teams"].get(my_team)
    if not team or team.get("owner") != uid:
        return await update.message.reply_text("⛔ Приглашать может только лидер команды.")

    # проверка лимита
    if len(team.get("members", [])) >= RAID_MAX_TEAM_SIZE:
        return await update.message.reply_text("📈 Команда уже полная.")

    target_ref = context.args[0]
    tid = _find_user_id_by_ref(target_ref)
    if not tid:
        return await update.message.reply_text("❌ Пользователь не найден. Он должен хотя бы раз использовать /tank.")
    if tid in raid.get("member_team", {}):
        return await update.message.reply_text("❌ Игрок уже состоит в какой‑то команде.")
    if tid in team.get("invited", {}):
        return await update.message.reply_text("ℹ️ Этот игрок уже приглашён.")

    team["invited"][tid] = int(time.time())
    raid["teams"][my_team] = team
    save_titan(raid)

    # уведомить приглашённого
    try:
        await context.bot.send_message(int(tid),
            f"🧭 Вас пригласили в рейд‑команду <b>{h(my_team)}</b>.\n"
            f"Принять: <code>/raid_join {h(my_team)}</code>",
            parse_mode="HTML"
        )
    except Exception:
        pass

    await update.message.reply_text(f"✅ Приглашение отправлено @{(get_user(tid) or {}).get('username','?')}.")


async def cmd_raid_kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    raid = load_titan()
    if raid.get("state") != "preparing":
        return await update.message.reply_text("⏳ Удалять участников можно только в период подготовки.")
    if not context.args:
        return await update.message.reply_text("Использование: /raid_kick @username")

    my_team = raid.get("member_team", {}).get(uid)
    if not my_team:
        return await update.message.reply_text("❌ Вы не в команде.")
    team = raid["teams"].get(my_team)
    if not team or team.get("owner") != uid:
        return await update.message.reply_text("⛔ Только лидер может удалять участников.")

    tid = _find_user_id_by_ref(context.args[0])
    if not tid:
        return await update.message.reply_text("❌ Пользователь не найден.")

    if tid not in team.get("members", []):
        return await update.message.reply_text("❌ Этот пользователь не в вашей команде.")
    if tid == uid:
        return await update.message.reply_text("❌ Нельзя удалить самого себя (передайте лидерство, если нужно).")

    # удалить из команды и карт
    team["members"] = [m for m in team["members"] if m != tid]
    team.get("members_dmg", {}).pop(tid, None)
    raid["teams"][my_team] = team
    if raid.get("member_team", {}).get(tid) == my_team:
        raid["member_team"].pop(tid, None)
    save_titan(raid)

    await update.message.reply_text(f"👢 @{(get_user(tid) or {}).get('username','?')} удалён из команды.")
    try:
        await context.bot.send_message(int(tid), f"👢 Вы удалены из рейд‑команды {h(my_team)}.", parse_mode="HTML")
    except Exception:
        pass

# /raid_join <имя>
async def cmd_raid_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")

    raid = load_titan()
    if raid.get("state") != "preparing":
        return await update.message.reply_text("⏳ Присоединяться можно только в период подготовки.")

    if uid in raid.get("member_team", {}):
        return await update.message.reply_text("❌ Вы уже состоите в команде.")

    if not context.args:
        return await update.message.reply_text("Используйте: /raid_join <имя_команды>")

    name = " ".join(context.args).strip()
    team = raid.get("teams", {}).get(name)
    if not team:
        return await update.message.reply_text("❌ Такой команды нет.")

    # проверка инвайта
    if uid not in team.get("invited", {}):
        return await update.message.reply_text("🚫 Вы не приглашены в эту команду.")

    # проверка лимита
    if len(team.get("members", [])) >= RAID_MAX_TEAM_SIZE:
        return await update.message.reply_text("📈 Команда уже полная.")

    team["members"].append(uid)
    team.setdefault("members_dmg", {})[uid] = 0
    # инвайт погасим
    team["invited"].pop(uid, None)
    raid["teams"][name] = team
    raid.setdefault("member_team", {})[uid] = name
    save_titan(raid)

    await update.message.reply_text(f"✅ Вы вступили в команду <b>{h(name)}</b>.", parse_mode="HTML")


# /raid_leave — только в подготовке
async def cmd_raid_leave(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    raid = load_titan()
    if raid.get("state") != "preparing":
        return await update.message.reply_text("🚫 Нельзя менять команду после пробуждения Титана.")

    tname = raid.get("member_team", {}).get(uid)
    if not tname:
        return await update.message.reply_text("❌ Вы не в команде.")

    team = raid.get("teams", {}).get(tname)
    if not team:
        raid.get("member_team", {}).pop(uid, None)
        save_titan(raid)
        return await update.message.reply_text("ℹ️ Команда уже удалена.")

    team["members"] = [m for m in team["members"] if m != uid]
    team.get("members_dmg", {}).pop(uid, None)
    raid["member_team"].pop(uid, None)
    # если команда опустела — удалим совсем
    if not team["members"]:
        raid["teams"].pop(tname, None)
    else:
        raid["teams"][tname] = team
    save_titan(raid)

    await update.message.reply_text("✅ Вы покинули команду.")


# /raid_list — список команд и их состав
async def cmd_raid_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raid = load_titan()
    teams = raid.get("teams", {})
    if not teams:
        return await update.message.reply_text("📭 Команд пока нет.")

    U = load_user_data()
    lines = ["🧑‍🤝‍🧑 <b>Команды</b>:\n"]
    for name, t in teams.items():
        members = t.get("members", [])
        owner = t.get("owner")
        owner_name = U.get(owner, {}).get("username", "??")
        inv_count = len(t.get("invited", {}))
        lines.append(f"• <b>{h(name)}</b> ({len(members)}/{RAID_MAX_TEAM_SIZE}) — лидер: @{owner_name} • приглашений: {inv_count}")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


# /raid_attack — атака титана (только для участников своей команды)
async def cmd_raid_attack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global tanks
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")

    raid = load_titan()
    if raid.get("state") != "active":
        return await update.message.reply_text("⏳ Рейд сейчас не активен.")

    tname = raid.get("member_team", {}).get(uid)
    if not tname:
        return await update.message.reply_text("❌ Вы не состоите в рейд-команде.")

    # КД атаки
    now = time.time()
    last = raid.get("last_attack", {}).get(uid, 0)
    if now - last < RAID_ATTACK_COOLDOWN:
        wait = int(RAID_ATTACK_COOLDOWN - (now - last))
        return await update.message.reply_text(f"🕒 Подождите ещё: {str(timedelta(seconds=wait))}")

    # Выбор танка игрока
    tanks_list = user.get("collected", [])
    if not tanks_list:
        return await update.message.reply_text("📦 Нет танков для атаки. /tank")

    tank_name = random.choice(tanks_list)
    tank = next((t for t in tanks if t["name"] == tank_name), None)
    if not tank:
        return await update.message.reply_text("⚠️ Танк не найден, попробуйте ещё раз.")
    rarity = tank["rarity"]

    # Базовый урон (с учётом премиума и эффектов)
    base_dmg = compute_boss_damage(rarity, has_premium(user), user)
    boss_mult = get_effect_mult(user, "boss_dmg_mult", 1.0)
    if boss_mult != 1.0:
        base_dmg = int(base_dmg * boss_mult)

    # Рандомное событие рейда
    try:
        event = roll_boss_event()
        base_dmg, event_text, need_save = apply_boss_event(user, base_dmg, rarity, event)
    except Exception:
        event_text, need_save = "", False

    # Множитель размера команды
    team = raid["teams"][tname]
    m = team_mult(len(team["members"]))
    dmg = int(base_dmg * m)

    # Обновляем урон
    raid["hp"] = max(0, raid.get("hp", 0) - dmg)
    team["total_dmg"] = team.get("total_dmg", 0) + dmg
    team["members_dmg"][uid] = team["members_dmg"].get(uid, 0) + dmg
    raid["last_attack"][uid] = now

    # Добавляем атакующего в список атакующих титана (для кровавого месива)
    add_titan_attacker(uid)

    # Чистка эффектов, если нужно
    changed = cleanup_effects(user) or need_save
    if changed:
        save_user(uid, user)

    save_titan(raid)

    bonus_str = ""
    if boss_mult != 1.0:
        bonus_str += f" (x{boss_mult:.2f})"
    if m != 1.0:
        bonus_str += f" [множитель команды: x{m:.2f}]"
    if event_text:
        bonus_str += event_text

    await update.message.reply_text(
        f"💥 Ваша команда <b>{h(tname)}</b> нанесла <b>{dmg}</b> урона{bonus_str}!\n"
        f"💀 HP Титана: <b>{raid['hp']}/{raid['max_hp']}</b>",
        parse_mode="HTML"
    )

    # Проверяем и запускаем режим «Кровавое месиво», если он не активен
    attackers = get_current_titan_attackers()
    if attackers and not BLOOD_MESS.get("active", False):
        chosen = choose_blood_mess_player(attackers)
        tanks = BLOOD_MESS["available_tanks"][chosen]
        tank_names = ", ".join(t["name"] for t in tanks)
        await context.bot.send_message(
            update.effective_chat.id,
            f"⚔️ <b>Кровавое месиво!</b>\n"
            f"Выбран игрок: <b>{chosen}</b>\n"
            f"Доступная техника: {tank_names}\n"
            f"У него 5 000 000 HP.\n"
            f"Другие игроки могут атаковать командой \\attackC.\n"
            f"Выбранный может использовать \\Defend и \\shoot.",
            parse_mode="HTML"
        )

    # Победа по HP титана
    if raid["hp"] <= 0:
        await finalize_titan_raid(context.application)
import json
import os

TITAN_ATTACKERS_FILE = "titan_attackers.json"

def add_titan_attacker(uid: str):
    try:
        if os.path.exists(TITAN_ATTACKERS_FILE):
            with open(TITAN_ATTACKERS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = []
        if uid not in data:
            data.append(uid)
            with open(TITAN_ATTACKERS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
    except Exception as e:
        print(f"[add_titan_attacker ERROR] {e}")
        
def get_current_titan_attackers() -> list:
    try:
        if os.path.exists(TITAN_ATTACKERS_FILE):
            with open(TITAN_ATTACKERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return []
    except Exception as e:
        print(f"[get_current_titan_attackers ERROR] {e}")
        return []
    
def clear_titan_attackers():
    try:
        if os.path.exists(TITAN_ATTACKERS_FILE):
            os.remove(TITAN_ATTACKERS_FILE)
    except Exception as e:
        print(f"[clear_titan_attackers ERROR] {e}")

# /raid_top — топ команд (во время активной фазы или сразу после)
async def cmd_raid_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raid = load_titan()
    teams = raid.get("teams", {})
    if not teams:
        return await update.message.reply_text("📭 Ещё нет команд/урона.")

    ranks = rank_teams_by_damage(teams)
    msg = "🏆 <b>Топ команд (урон)</b>:\n\n"
    for i, (name, dmg) in enumerate(ranks[:10], 1):
        msg += f"{i}. <b>{name}</b> — {dmg}\n"
    await update.message.reply_text(msg, parse_mode="HTML")

async def finalize_titan_raid(app):
    raid = load_titan()
    if raid["state"] != "active":
        return False

    teams = raid.get("teams", {})
    ranks = rank_teams_by_damage(teams)

    texts = ["🏁 <b>Рейд завершён!</b>\n"]
    users = load_user_data()

    # Награды топ-1..3 (делим на участников поровну)
    top_awards = [RAID_TOP1_TEAM_POINTS, RAID_TOP2_TEAM_POINTS, RAID_TOP3_TEAM_POINTS]

    for pos in range(min(3, len(ranks))):
        tname, tdmg = ranks[pos]
        team = teams[tname]
        members = team.get("members", [])
        if not members:
            continue
        per_member = top_awards[pos] // max(1, len(members))
        medal = "🥇" if pos == 0 else ("🥈" if pos == 1 else "🥉")

        for uid in members:
            u = users.get(uid)
            if not u:
                continue
            u["points"] = u.get("points", 0) + per_member
            users[uid] = u

        uname_list = ", ".join(f"@{users.get(uid,{}).get('username','??')}" for uid in members)
        texts.append(f"{medal} <b>{tname}</b> — {tdmg} урона, +{per_member} очков каждому ({len(members)} чел.)")

    # Остальные (кроме топ-3): пропорциональная награда
    top3_names = {n for n, _ in ranks[:3]}
    for tname, tdmg in ranks:
        if tname in top3_names:
            continue
        team = teams[tname]
        members = team.get("members", [])
        if not members or tdmg <= 0:
            continue
        # 1 очко за 100..200 урона (случайно в диапазоне)
        k = random.randint(RAID_PROP_MIN_DMG_PER_POINT, RAID_PROP_MAX_DMG_PER_POINT)
        per_member = max(1, tdmg // k)
        for uid in members:
            u = users.get(uid)
            if not u:
                continue
            u["points"] = u.get("points", 0) + per_member
            users[uid] = u
        texts.append(f"🔸 <b>{tname}</b> — {tdmg} урона, по {per_member} очков каждому")

    # Сохранить пользователей
    save_user_data(users)

    # Сброс состояния и планирование следующей подготовки
    now = time.time()
    raid["state"] = "sleeping"
    raid["hp"] = 0
    raid["teams"] = {}
    raid["member_team"] = {}
    raid["last_attack"] = {}
    raid["next_prep"] = now + random.randint(RAID_INTERVAL_MIN, RAID_INTERVAL_MAX)
    save_titan(raid)

    text = "\n".join(texts)
    # Рассылаем в чаты (можно использовать те же, что для босса)
    try:
        chats = load_boss_chats()
    except Exception:
        chats = {}
    for cid in chats:
        try:
            await app.bot.send_message(int(cid), text, parse_mode="HTML")
        except Exception as e:
            print(f"[RAID NOTIFY ERROR] {e}")

    return True

async def titan_raid_watcher(app):
    print("[RAID] Фоновая задача стартовала.")
    while True:
        try:
            raid = load_titan()
            now = time.time()
            state = raid.get("state", "sleeping")

            if state == "sleeping":
                # Ждём начала подготовки
                if now >= raid.get("next_prep", now + 3600):
                    raid["state"] = "preparing"
                    raid["prep_until"] = now + RAID_PREP_TIME
                    raid["spawn_time"] = raid["prep_until"]
                    raid["end_time"] = raid["spawn_time"] + RAID_ALIVE_TIME
                    raid["hp"] = raid.get("max_hp", RAID_TITAN_HP)
                    save_titan(raid)
                    # оповещение
                    try:
                        for cid in load_boss_chats():
                            await app.bot.send_message(int(cid), "🛡 Объявлена подготовка к рейду Титана! Собирайте команды: /raid_info")
                    except Exception:
                        pass

            elif state == "preparing":
                # Пробуждение
                if now >= raid.get("spawn_time", now + 3600):
                    raid["state"] = "active"
                    raid["hp"] = raid.get("max_hp", RAID_TITAN_HP)
                    save_titan(raid)
                    try:
                        for cid in load_boss_chats():
                            await app.bot.send_message(int(cid), "🔥 Титан пробудился! Команды заблокированы. Атакуйте: /raid_attack")
                    except Exception:
                        pass

            elif state == "active":
                # Конец по времени
                if now >= raid.get("end_time", now):
                    await finalize_titan_raid(app)
                # или конец по HP (уже финализируется в атаке)

        except Exception as e:
            print(f"[RAID WATCHER ERROR] {e}")

        await asyncio.sleep(5)

# === ADMIN: TITAN CONTROL ===
from datetime import timedelta

async def cmd_titan_prep(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Только владелец
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Только владелец может запускать подготовку рейда.")

    # Аргументы: [prep_hours] [alive_hours] [hp]
    try:
        prep_hours = int(context.args[0]) if len(context.args) >= 1 else (RAID_PREP_TIME // 3600)
    except:
        prep_hours = RAID_PREP_TIME // 3600
    try:
        alive_hours = int(context.args[1]) if len(context.args) >= 2 else (RAID_ALIVE_TIME // 3600)
    except:
        alive_hours = RAID_ALIVE_TIME // 3600
    try:
        hp_override = int(context.args[2]) if len(context.args) >= 3 else None
    except:
        hp_override = None

    raid = load_titan()
    now = time.time()

    # Полный сброс перед подготовкой
    raid["state"] = "preparing"
    raid["teams"] = {}
    raid["member_team"] = {}
    raid["last_attack"] = {}

    prep_sec = max(1, prep_hours * 3600)
    alive_sec = max(1, alive_hours * 3600)

    raid["prep_until"] = now + prep_sec
    raid["spawn_time"] = raid["prep_until"]
    raid["end_time"] = raid["spawn_time"] + alive_sec

    if hp_override and hp_override > 0:
        raid["max_hp"] = hp_override
    raid["hp"] = raid.get("max_hp", RAID_TITAN_HP)

    save_titan(raid)

    msg = (f"🛡 Подготовка к рейду началась!\n"
           f"⏳ До пробуждения: {timedelta(seconds=prep_sec)}\n"
           f"🔥 Активная фаза: {alive_hours} ч\n"
           f"💀 HP титана: {raid['hp']}")
    await update.message.reply_text(msg)

    # Оповещение по чатам (можно использовать те же, что для босса)
    try:
        for cid in load_boss_chats():
            await context.bot.send_message(int(cid), "🛡 Объявлена подготовка к рейду Титана! Собирайте команды: /raid_info")
    except Exception as e:
        print(f"[TITAN PREP NOTIFY ERROR] {e}")


async def cmd_titan_respawn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Только владелец
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Только владелец может возродить титана.")

    # Аргументы: [hp] [alive_hours]
    try:
        hp_override = int(context.args[0]) if len(context.args) >= 1 else None
    except:
        hp_override = None
    try:
        alive_hours = int(context.args[1]) if len(context.args) >= 2 else (RAID_ALIVE_TIME // 3600)
    except:
        alive_hours = RAID_ALIVE_TIME // 3600

    raid = load_titan()
    now = time.time()

    if hp_override and hp_override > 0:
        raid["max_hp"] = hp_override

    raid["state"] = "active"
    raid["hp"] = raid.get("max_hp", RAID_TITAN_HP)
    raid["spawn_time"] = now
    alive_sec = max(1, alive_hours * 3600)
    raid["end_time"] = now + alive_sec

    save_titan(raid)

    msg = (f"🔥 Титан возрождён!\n"
           f"💀 HP: {raid['hp']}/{raid['max_hp']}\n"
           f"⏳ До конца рейда: {timedelta(seconds=alive_sec)}\n"
           "⚠️ Состав команд заблокирован.")
    await update.message.reply_text(msg)

    try:
        for cid in load_boss_chats():
            await context.bot.send_message(int(cid), "🔥 Титан возрождён! Команды заблокированы. Атакуйте: /raid_attack")
    except Exception as e:
        print(f"[TITAN RESPAWN NOTIFY ERROR] {e}")


async def cmd_titan_end(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Только владелец
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Только владелец может завершить рейд.")

    raid = load_titan()
    if raid.get("state") != "active":
        return await update.message.reply_text("ℹ️ Рейд сейчас не активен.")

    await finalize_titan_raid(context.application)
    await update.message.reply_text("✅ Рейд завершён и награды выданы.")

# === CLAN CARDS / TERRITORY WAR ===
from html import escape as h

# Клановые карты
CLAN_FACTORY_CD_HOURS = 5                  # КД завода (часы)
CLAN_FACTORY_COST = 20000                  # цена выпуска одной карты (списывается с клан-банка)
CLAN_CARDS_LVL_MAX = 11
CLAN_CARD_LVL_BONUS = 0.08                # +8% урона за уровень
CLAN_DECK_RARITIES = ["common", "rare", "super_rare", "epic", "legendary"]

# Апгрейд карт
CLAN_CARD_UPG_BASE = 20000                 # базовая цена апгрейда с 0→1
CLAN_CARD_UPG_GROW = 1.55                  # множитель цены за уровень

# Территории
CLAN_TERR_FILE = "clan_territories.json"
CLAN_TERRITORY_PRICE = 100000
CLAN_TERRITORY_DEF_MAX = 10
CLAN_TERRITORY_DEF_BASE_COST = 50000
CLAN_TERRITORY_DEF_GROW = 1.6
CLAN_WAR_HP = 15000                        # HP каждой стороны в бою за территорию
CLAN_WAR_DEF_REDUCE_PER_LVL = 0.03         # защита: -3% входящего урона на уровень

def get_user_clan(uid: str) -> Optional[str]:
    u = get_user(uid)
    return (u or {}).get("clan")

def clan_is_leader_or_deputy(uid: str, cname: str) -> bool:
    c = load_clans().get(cname, {})
    return uid in (c.get("created_by"), c.get("deputy"))

def clan_bank_change(cname: str, delta: int) -> bool:
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return False
    if c.get("bank", 0) + delta < 0:
        return False
    c["bank"] = c.get("bank", 0) + delta
    save_clans(clans)
    return True

def clan_upg_cost(next_level: int) -> int:
    # next_level: 1..11
    return int(CLAN_CARD_UPG_BASE * (CLAN_CARD_UPG_GROW ** (next_level - 1)))

def ensure_clan_cards(cname: str):
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return
    cc = c.setdefault("clan_cards", {"inv": [], "next_id": 1, "deck": {}, "factory_last": 0})
    for r in CLAN_DECK_RARITIES:
        cc["deck"].setdefault(r, None)
    save_clans(clans)

def load_terr():
    d = load_file(CLAN_TERR_FILE)
    if not d:
        d = {
            "territories": {
                "1": {"name": "Полигон Альфа", "owner": None, "def_lvl": 0, "buffs": {"boss_dmg_mult": 0.05}},
                "2": {"name": "Цех Стали",     "owner": None, "def_lvl": 0, "buffs": {"factory_cd_mult": -0.10}},
                "3": {"name": "Логист Хаб",    "owner": None, "def_lvl": 0, "buffs": {"bp_xp_mult": 0.10}},
                "4": {"name": "Колесо Удачи",  "owner": None, "def_lvl": 0, "buffs": {"slots_pair_bonus": 0.02}},
                "5": {"name": "Сборочный Цех", "owner": None, "def_lvl": 0, "buffs": {"duel_dmg_mult": 0.05}},
                "6": {"name": "Банк Плюс",     "owner": None, "def_lvl": 0, "buffs": {"bank_rate_add": 0.02}},
                "7": {"name": "Штаб Тактики",  "owner": None, "def_lvl": 0, "buffs": {"raid_team_mult": 0.03}},
                "8": {"name": "Испытательный", "owner": None, "def_lvl": 0, "buffs": {"item_drop_chance": 0.01}},
                "9": {"name": "Порт",          "owner": None, "def_lvl": 0, "buffs": {"boss_event_boost": 0.05}},
                "10":{"name": "Склад Призов",  "owner": None, "def_lvl": 0, "buffs": {"roulette_bonus": 0.05}}
            },
            "updated": time.time()
        }
        save_file(CLAN_TERR_FILE, d)
    return d

# === CLAN BUFFS: агрегатор и форматирование ===
from html import escape as h

def get_user_clan(uid: str):
    u = get_user(uid)
    return (u or {}).get("clan")

def get_clan_bonuses(uid: str) -> dict:
    # ... твои текущие вычисления res ...
    res = {
        "boss_dmg_mult": 0.0,
        "bp_xp_mult": 0.0,
        "duel_dmg_mult": 0.0,
        "bank_rate_add": 0.0,
        "factory_cd_mult": 0.0,
        "slots_pair_bonus": 0.0,
        "raid_team_mult": 0.0,
        "item_drop_chance": 0.0,
        "boss_event_boost": 0.0,
        "roulette_bonus": 0.0,
    }
    # ... твои территории/прочее ...

    try:
        cname = get_user(uid).get("clan")
        if cname:
            lb = get_league_bonuses(cname)
            for k, v in lb.items():
                if k in res:
                    res[k] += float(v)
    except Exception:
        pass
    return res
BUFF_LABELS = {
    "boss_dmg_mult": ("💥 Урон по Боссу", True),
    "bp_xp_mult": ("🎟 XP БП", True),
    "duel_dmg_mult": ("⚔️ Урон в дуэлях", True),
    "bank_rate_add": ("🏦 Ставка банка", True),
    "factory_cd_mult": ("🏭 CD завода", True),   # обычно отриц., значит быстрее
    "slots_pair_bonus": ("🎰 Шансы в слотах", True),
    "raid_team_mult": ("🧑‍🤝‍🧑 Урон команды", True),
    "item_drop_chance": ("🎁 Шанс предмета", True),
    "boss_event_boost": ("🧪 Хорошие эвенты Босса", True),
    "roulette_bonus": ("🎡 Бонус рулетки", True),
}

def format_buffs_for_view(buffs: dict) -> list:
    """Делает человекочитаемые строки баффов (в процентах там, где нужно)."""
    lines = []
    for key, val in buffs.items():
        if not val:
            continue
        label, as_percent = BUFF_LABELS.get(key, (key, False))
        if as_percent:
            # factory_cd_mult: отрицательное — это хорошо (быстрее)
            if key == "factory_cd_mult":
                # покажем как -10% CD завода
                pct = f"{val*100:+.0f}%"
                lines.append(f"{label}: {pct}")
            else:
                lines.append(f"{label}: +{val*100:.0f}%")
        else:
            lines.append(f"{label}: {val}")
    return lines if lines else ["—"]

def save_terr(d): save_file(CLAN_TERR_FILE, d)

async def cmd_territories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        link = f"https://t.me/{context.bot.username}?start=territories"
        return await update.message.reply_text("🔒 Список территорий доступен только в ЛС.\n" f"Откройте здесь: {link}")

    terr = load_terr()["territories"]
    lines = ["🗺 <b>Территории</b> (покупка 100000)\n"]
    for tid in sorted(terr, key=lambda x: int(x)):
        t = terr[tid]
        owner = t.get("owner") or "—"
        buffs = t.get("buffs", {})
        buff_lines = format_buffs_for_view(buffs)
        lines.append(f"{tid}. <b>{h(t['name'])}</b> — владелец: <b>{h(owner)}</b> | защита: lvl {t.get('def_lvl',0)}")
        for bl in buff_lines:
            lines.append(f"   • {bl}")
    lines.append(
        "\nПокупка: <code>/terr_buy &lt;id&gt;</code>\n"
        "Апгрейд защиты: <code>/terr_upg &lt;id&gt;</code>\n"
        "Захват: <code>/terr_attack &lt;id&gt;</code>"
    )
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

async def cmd_terr_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам.")

    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Используйте: /terr_buy <id>")

    tid = context.args[0]
    terr = load_terr()
    t = terr["territories"].get(tid)
    if not t: return await update.message.reply_text("❌ Территория не найдена.")
    if t.get("owner"):
        return await update.message.reply_text("🚫 Территория уже занята.")

    if not clan_bank_change(cname, -CLAN_TERRITORY_PRICE):
        return await update.message.reply_text(f"💳 Недостаточно средств в клан-банке. Нужно {CLAN_TERRITORY_PRICE}.")

    t["owner"] = cname
    t["def_lvl"] = 0
    save_terr(terr)
    await update.message.reply_text(f"✅ Территория <b>{h(t['name'])}</b> куплена кланом <b>{h(cname)}</b>.", parse_mode="HTML")

async def cmd_terr_upg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам.")

    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Используйте: /terr_upg <id>")

    tid = context.args[0]
    terr = load_terr()
    t = terr["territories"].get(tid)
    if not t: return await update.message.reply_text("❌ Территория не найдена.")
    if t.get("owner") != cname:
        return await update.message.reply_text("❌ Это не ваша территория.")

    lvl = t.get("def_lvl", 0)
    if lvl >= CLAN_TERRITORY_DEF_MAX:
        return await update.message.reply_text("🔝 Максимальный уровень защиты.")

    cost = int(CLAN_TERRITORY_DEF_BASE_COST * (CLAN_TERRITORY_DEF_GROW ** lvl))
    if not clan_bank_change(cname, -cost):
        return await update.message.reply_text(f"💳 Недостаточно средств в клан-банке. Нужно {cost}.")

    t["def_lvl"] = lvl + 1
    save_terr(terr)
    await update.message.reply_text(
        f"🛡 Защита <b>{h(t['name'])}</b>: lvl {lvl} → {lvl+1}\n💳 Списано {cost}",
        parse_mode="HTML"
    )

async def cmd_factory_produce(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам.")

    ensure_clan_cards(cname)
    clans = load_clans()
    c = clans[cname]
    cc = c["clan_cards"]

    now = time.time()
    cd = CLAN_FACTORY_CD_HOURS * 3600
    # бонус: отрицательный множитель ускоряет cd
    try:
        cd_mult = 1.0 + get_clan_bonuses(uid).get("factory_cd_mult", 0.0)
    except Exception:
        cd_mult = 1.0
    cd = max(3600, int(cd * max(0.1, cd_mult)))

    if now < cc.get("factory_last", 0) + cd:
        left = int(cc.get("factory_last", 0) + cd - now)
        return await update.message.reply_text(f"⏳ Рано. До выпуска: {str(timedelta(seconds=left))}")

    # списываем стоимость выпуска
    if not clan_bank_change(cname, -CLAN_FACTORY_COST):
        return await update.message.reply_text(f"💳 Недостаточно средств. Нужно {CLAN_FACTORY_COST}.")

    # случайная карта из общего пула tanks
    pick = random.choice(tanks)
    card_id = cc["next_id"]; cc["next_id"] += 1
    cc["inv"].append({"id": card_id, "name": pick["name"], "rarity": pick["rarity"], "lvl": 0})
    cc["factory_last"] = int(now)
    save_clans(clans)

    await update.message.reply_text(
        f"🏭 Карта создана: {RARITY_EMOJIS.get(pick['rarity'],'')} <b>{h(pick['name'])}</b> (id:{card_id})\n"
        f"💳 Списано из клан-банка: {CLAN_FACTORY_COST}",
        parse_mode="HTML"
    )
    
async def cmd_clan_cards(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    ensure_clan_cards(cname)
    cc = load_clans()[cname]["clan_cards"]

    if not cc["inv"]:
        return await update.message.reply_text("🎴 У клана пока нет карточек-танков.")

    lines = [f"🎴 <b>Карточки клана {h(cname)}</b>\n"]
    for card in sorted(cc["inv"], key=lambda x: (x["rarity"], x["name"])):
        lines.append(f"• id:{card['id']} — {RARITY_EMOJIS.get(card['rarity'],'')} {h(card['name'])} — lvl {card['lvl']}")
    lines.append(
    "\nАпгрейд: <code>/card_up &lt;id&gt;</code>\n"
    "Дек: <code>/deck_show</code> (назначает лд/зам)"
    )
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

async def cmd_card_up(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам.")

    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Используйте: /card_up <id>")

    cid = int(context.args[0])
    clans = load_clans()
    c = clans[cname]
    ensure_clan_cards(cname)
    cc = c["clan_cards"]
    card = next((x for x in cc["inv"] if x["id"] == cid), None)
    if not card:
        return await update.message.reply_text("❌ Карта не найдена.")

    lvl = card["lvl"]
    if lvl >= CLAN_CARDS_LVL_MAX:
        return await update.message.reply_text("🔝 Уже максимальный уровень.")

    cost = clan_upg_cost(lvl + 1)
    if not clan_bank_change(cname, -cost):
        return await update.message.reply_text(f"💳 Недостаточно средств: нужно {cost}.")

    card["lvl"] = lvl + 1
    save_clans(clans)

    await update.message.reply_text(
        f"✅ {RARITY_EMOJIS.get(card['rarity'],'')} <b>{h(card['name'])}</b> (id:{cid}) lvl {lvl} → {lvl+1}\n"
        f"💳 Списано {cost}",
        parse_mode="HTML"
    )

async def cmd_deck_show(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    ensure_clan_cards(cname)
    c = load_clans()[cname]
    cc = c["clan_cards"]
    inv_map = {x["id"]: x for x in cc["inv"]}
    lines = [f"🗂 <b>Дек клана {h(cname)}</b>\n"]
    ok = True
    for r in CLAN_DECK_RARITIES:
        cid = cc["deck"].get(r)
        if not cid:
            lines.append(f"• {RARITY_EMOJIS.get(r,'')} {r}: — не задан")
            ok = False
        else:
            card = inv_map.get(cid)
            if not card:
                lines.append(f"• {RARITY_EMOJIS.get(r,'')} {r}: id:{cid} (не найдена)")
                ok = False
            else:
                lines.append(f"• {RARITY_EMOJIS.get(r,'')} {r}: {h(card['name'])} (id:{cid}) lvl {card['lvl']}")
    if not ok and clan_is_leader_or_deputy(uid, cname):
        lines.append(
    "\nНазначение: <code>/deck_set &lt;common|rare|super_rare|epic|legendary&gt; &lt;id&gt;</code>"
    )
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

async def cmd_deck_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам.")

    if len(context.args) != 2 or context.args[0] not in CLAN_DECK_RARITIES or not context.args[1].isdigit():
        return await update.message.reply_text(f"Используйте: /deck_set <{'|'.join(CLAN_DECK_RARITIES)}> <id>")

    rar = context.args[0]; cid = int(context.args[1])
    clans = load_clans()
    c = clans[cname]; ensure_clan_cards(cname)
    cc = c["clan_cards"]
    card = next((x for x in cc["inv"] if x["id"] == cid), None)
    if not card:
        return await update.message.reply_text("❌ Карта не найдена.")
    if card["rarity"] != rar:
        return await update.message.reply_text("❌ Редкость карты не совпадает со слотом.")
    cc["deck"][rar] = cid
    save_clans(clans)
    await update.message.reply_text(f"✅ Слот {rar} → id:{cid}")

# Импорты (если ещё не стоят)
from typing import Optional
from datetime import timedelta
from html import escape as h
import random

# --- helpers ---

def _lvl_mult(lvl: int) -> float:
    return 1.0 + CLAN_CARD_LVL_BONUS * max(0, min(lvl, CLAN_CARDS_LVL_MAX))

def _def_mult(def_lvl: int) -> float:
    # уменьшение входящего урона по защищающемуся клану
    return max(0.1, 1.0 - CLAN_WAR_DEF_REDUCE_PER_LVL * max(0, def_lvl))

def _get_clan_deck(cname: str):
    c = load_clans().get(cname)
    if not c or "clan_cards" not in c:
        return None, "Клан не имеет карт."
    cc = c["clan_cards"]
    invmap = {x["id"]: x for x in cc["inv"]}
    deck = {}
    for r in CLAN_DECK_RARITIES:
        cid = cc["deck"].get(r)
        if not cid or cid not in invmap:
            return None, f"Дек клана {cname} не задан полностью."
        deck[r] = invmap[cid]
    return deck, None

# --- бой как дуэль по деку (исправлена аннотация для Py3.9) ---

async def simulate_deck_battle(att_clan: str, def_clan: str, def_tid: Optional[str] = None):
    def_lvl = 0
    if def_tid:
        terr = load_terr()
        t = terr["territories"].get(def_tid)
        if t and t.get("owner") == def_clan:
            def_lvl = t.get("def_lvl", 0)

    A, err = _get_clan_deck(att_clan)
    if err: return def_clan, 0, 0, "❌ " + err
    B, err = _get_clan_deck(def_clan)
    if err: return att_clan, 0, 0, "❌ " + err

    # клан-бонусы на урон команды
    try:
        bonA = get_clan_bonuses(next(iter(load_clans()[att_clan]["members"])) if load_clans().get(att_clan,{}).get("members") else "")
        teamA = bonA.get("raid_team_mult", 0.0)
    except Exception:
        teamA = 0.0
    try:
        bonB = get_clan_bonuses(next(iter(load_clans()[def_clan]["members"])) if load_clans().get(def_clan,{}).get("members") else "")
        teamB = bonB.get("raid_team_mult", 0.0)
    except Exception:
        teamB = 0.0

    hpA, hpB = CLAN_WAR_HP, CLAN_WAR_HP
    log = []
    atk_user = {"user_id": f"clan:{att_clan}", "username": att_clan}
    def_user = {"user_id": f"clan:{def_clan}", "username": def_clan}
    max_rounds = 20

    for _ in range(max_rounds):
        for r in CLAN_DECK_RARITIES:
            if hpA <= 0 or hpB <= 0: break
            ca = A[r]
            tankA = next((t for t in tanks if t["name"] == ca["name"]), {"name": ca["name"], "rarity": ca["rarity"]})
            dmg, _ = process_attack(atk_user, def_user, tankA)
            dmg = int(dmg * _lvl_mult(ca["lvl"]) * _def_mult(def_lvl))
            dmg = int(dmg * (1.0 + teamA))
            hpB -= dmg
            log.append(f"A:{att_clan} [{r}] {ca['name']} → {dmg}; HP_B={max(0,hpB)}")
            if hpB <= 0: break

            cb = B[r]
            tankB = next((t for t in tanks if t["name"] == cb["name"]), {"name": cb["name"], "rarity": cb["rarity"]})
            dmg2, _ = process_attack(def_user, atk_user, tankB)
            dmg2 = int(dmg2 * _lvl_mult(cb["lvl"]))
            dmg2 = int(dmg2 * (1.0 + teamB))
            hpA -= dmg2
            log.append(f"B:{def_clan} [{r}] {cb['name']} → {dmg2}; HP_A={max(0,hpA)}")
        if hpA <= 0 or hpB <= 0:
            break

    if hpA > hpB: winner = att_clan
    elif hpB > hpA: winner = def_clan
    else: winner = random.choice([att_clan, def_clan])
    return winner, hpA, hpB, "Лог:\n" + "\n".join(log[:20])
# --- захват территории (исправлен незакрытый reply_text) ---

async def cmd_terr_attack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам.")

    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text(
            "Использование: <code>/terr_attack &lt;id&gt;</code>", parse_mode="HTML"
        )

    # Глобальный КД атак для клана (на любые территории)
    ensure_clan_war_struct(cname)
    cd_left = get_clan_attack_cd_left(cname)
    if cd_left > 0:
        return await update.message.reply_text(
            f"⏳ У клана действует КД на атаки.\n"
            f"До следующей попытки: <b>{str(timedelta(seconds=cd_left))}</b>",
            parse_mode="HTML"
        )

    tid = context.args[0]
    terr = load_terr()
    t = terr["territories"].get(tid)
    if not t:
        return await update.message.reply_text("❌ Территория не найдена.")
    owner = t.get("owner")

    # Свободная — покупка (не считается атакой → без установки КД)
    if not owner:
        if not clan_bank_change(cname, -CLAN_TERRITORY_PRICE):
            return await update.message.reply_text(f"💳 Недостаточно средств: нужно {CLAN_TERRITORY_PRICE}.")
        t["owner"] = cname
        t["def_lvl"] = 0
        save_terr(terr)
        return await update.message.reply_text(
            f"✅ Клан {h(cname)} купил территорию <b>{h(t['name'])}</b>.",
            parse_mode="HTML"
        )

    # Своя — ничего не делаем
    if owner == cname:
        return await update.message.reply_text("ℹ️ Это ваша территория.")

    # Уведомление защищающемуся клану (лидер и зам)
    await notify_ld_deputy(
        owner,
        f"🚨 <b>На вашу территорию</b> «{h(t['name'])}» <b>напал клан</b> {h(cname)}!",
        context.bot
    )

    # Если у защищающегося нет дека — отдать без боя (считается атакой → ставим КД)
    deck_def, err = _get_clan_deck(owner)
    if err:
        t["owner"] = cname
        t["def_lvl"] = 0  # все апгрейды ломаются
        save_terr(terr)
        # Ставим КД атакующему клану
        set_clan_attack_cd(cname, GLOBAL_TERR_ATTACK_CD)

        await update.message.reply_text(
            f"⚠️ У клана {h(owner)} нет боевого дека.\n"
            f"✅ Территория <b>{h(t['name'])}</b> переходит к клану <b>{h(cname)}</b>.",
            parse_mode="HTML"
        )
        # уведомляем обе стороны
        await notify_ld_deputy(owner, f"❌ Вы потеряли территорию «{h(t['name'])}».", context.bot)
        await notify_ld_deputy(cname, f"✅ Ваш клан захватил территорию «{h(t['name'])}».", context.bot)
        return

    # Проверка дека атакующего
    deck_att, errA = _get_clan_deck(cname)
    if errA:
        return await update.message.reply_text("❌ У вашего клана не сформирован дек (5 карт по редкостям).")

    # Бой как дуэль по деку
    winner, hpA, hpB, summary = await simulate_deck_battle(cname, owner, def_tid=tid)
    msg = (
        f"⚔️ Бой за территорию: <b>{h(t['name'])}</b>\n"
        f"🟥 Атакующий: <b>{h(cname)}</b> (HP={max(0,hpA)})\n"
        f"🟦 Защитник: <b>{h(owner)}</b> (HP={max(0,hpB)})\n"
        f"🏆 Победитель: <b>{h(winner)}</b>\n\n{summary}"
    )
    await update.message.reply_text(msg, parse_mode="HTML")

    # В любом исходе — ставим КД на все будущие атаки этого клана
    set_clan_attack_cd(cname, GLOBAL_TERR_ATTACK_CD)

    if winner == cname:
        t["owner"] = cname
        t["def_lvl"] = 0  # апгрейды ломаются
        save_terr(terr)
        await update.message.reply_text(
            f"✅ Территория <b>{h(t['name'])}</b> захвачена кланом <b>{h(cname)}</b>. Защита сброшена.",
            parse_mode="HTML"
        )
        await notify_ld_deputy(owner, f"❌ Вы потеряли территорию «{h(t['name'])}».", context.bot)
        await notify_ld_deputy(cname, f"✅ Ваш клан захватил территорию «{h(t['name'])}».", context.bot)
    else:
        save_terr(terr)
        await notify_ld_deputy(owner, f"🛡 Ваша территория «{h(t['name'])}» отбила атаку клана {h(cname)}.", context.bot)

async def cmd_terr_cd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    ensure_clan_war_struct(cname)
    left = get_clan_attack_cd_left(cname)
    if left <= 0:
        return await update.message.reply_text("✅ КД на атаки отсутствует — можно атаковать.")
    await update.message.reply_text(
        f"⏳ До следующей атаки: <b>{str(timedelta(seconds=left))}</b>",
        parse_mode="HTML"
    )
            
CLAN_TRIBUTE_WARN_CAP = 3  # 3 предупреждения — кик

def _period_key(period: str, now: Optional[float] = None) -> str:
    """Возвращает ключ периода: day -> YYYYMMDD, month -> YYYYMM (UTC)."""
    now = now if now is not None else time.time()
    tm = time.gmtime(now)  # UTC time tuple
    return time.strftime("%Y%m", tm) if period == "month" else time.strftime("%Y%m%d", tm)

def ensure_clan_tribute_struct(cname: str):
    """Гарантирует структуру tribute у клана."""
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return
    trib = c.setdefault("tribute_cfg", {
        "period": None,      # "day" | "month" | None (если не настроено)
        "amount": 0,         # требуемая сумма за период
        "period_key": None,  # ключ текущего периода (YYYYMMDD/ YYYYMM)
        "paid": {},          # uid -> оплачено в текущем периоде
        "warns": {}          # uid -> предупреждения
    })
    trib.setdefault("paid", {})
    trib.setdefault("warns", {})
    if trib.get("period") not in (None, "day", "month"):
        trib["period"] = None
    save_clans(clans)

def get_user_clan(uid: str) -> Optional[str]:
    u = get_user(uid)
    return (u or {}).get("clan")

def clan_is_leader_or_deputy(uid: str, cname: str) -> bool:
    c = load_clans().get(cname, {})
    return uid in (c.get("created_by"), c.get("deputy"))

def clan_bank_change(cname: str, delta: int) -> bool:
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return False
    if c.get("bank", 0) + delta < 0:
        return False
    c["bank"] = c.get("bank", 0) + delta
    save_clans(clans)
    return True

# /clan_tribute_set <day|month> <amount>
async def cmd_clan_tribute_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер или заместитель могут настраивать дань.")

    if len(context.args) != 2 or context.args[0] not in ("day", "month") or not context.args[1].isdigit():
        return await update.message.reply_text("Использование: /clan_tribute_set <day|month> <amount>")

    period = context.args[0]
    amount = int(context.args[1])
    if amount <= 0:
        return await update.message.reply_text("❌ Сумма должна быть > 0.")

    clans = load_clans()
    c = clans[cname]
    ensure_clan_tribute_struct(cname)
    trib = c["tribute_cfg"]

    trib["period"] = period
    trib["amount"] = amount
    # при установке — начинаем новый период
    trib["period_key"] = _period_key(period)
    trib["paid"] = {}
    # предупреждения не обнуляем — они исторические
    c["tribute_cfg"] = trib
    save_clans(clans)

    human = "ежедневно" if period == "day" else "ежемесячно"
    await update.message.reply_text(
        f"✅ Настроено: {human} платить по <b>{amount}</b>.\nСтатус будет виден в /clan_info.",
        parse_mode="HTML"
    )

# /tribute [amount]
async def cmd_tribute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")

    clans = load_clans()
    c = clans[cname]
    ensure_clan_tribute_struct(cname)
    trib = c["tribute_cfg"]

    if trib.get("period") is None or trib.get("amount", 0) <= 0:
        return await update.message.reply_text("ℹ️ В вашем клане дань не настроена.")

    # Лидер/зам освобождены
    if uid in (c.get("created_by"), c.get("deputy")):
        return await update.message.reply_text("ℹ️ Лидер и заместитель освобождены от дани.")

    # Смена периода — если нужно
    now_key = _period_key(trib["period"])
    if trib.get("period_key") != now_key:
        trib["period_key"] = now_key
        trib["paid"] = {}
        save_clans(clans)

    # Если без суммы — показать, сколько осталось
    if not context.args:
        paid = trib["paid"].get(uid, 0)
        need = max(0, trib["amount"] - paid)
        human = "сегодня" if trib["period"] == "day" else "в этом месяце"
        return await update.message.reply_text(
            f"💰 Требуется {human}: <b>{trib['amount']}</b>\n"
            f"📥 Оплачено: <b>{paid}</b>\n"
            f"⏳ Осталось доплатить: <b>{need}</b>\n\n"
            f"Чтобы заплатить: /tribute <сумма>",
            parse_mode="HTML"
        )

    if not context.args[0].isdigit():
        return await update.message.reply_text("❌ Сумма должна быть числом.")

    amt = int(context.args[0])
    if amt <= 0:
        return await update.message.reply_text("❌ Сумма должна быть > 0.")

    u = get_user(uid)
    if u.get("points", 0) < amt:
        return await update.message.reply_text("💸 Недостаточно баллов.")

    # списываем у игрока, кладём в банк
    u["points"] -= amt
    save_user(uid, u)
    c["bank"] = c.get("bank", 0) + amt

    # зачёт к требованию (только в пределах amount)
    paid = trib["paid"].get(uid, 0)
    will_count = min(amt, max(0, trib["amount"] - paid))
    trib["paid"][uid] = paid + will_count

    save_clans(clans)

    human = "сегодня" if trib["period"] == "day" else "в этом месяце"
    left = max(0, trib["amount"] - trib["paid"][uid])
    await update.message.reply_text(
        f"✅ Оплата прошла: <b>{amt}</b>\n"
        f"📥 Зачтено {human}: <b>{trib['paid'][uid]}/{trib['amount']}</b>\n"
        f"⏳ Осталось доплатить: <b>{left}</b>",
        parse_mode="HTML"
    )
    
async def tribute_watcher_periodic(app):
    print("[TRIBUTE] watcher started")
    while True:
        try:
            clans = load_clans()
            now = time.time()
            for cname, c in clans.items():
                trib = c.setdefault("tribute_cfg", {
                    "period": None, "amount": 0, "period_key": None, "paid": {}, "warns": {}
                })
                period = trib.get("period")
                amount = int(trib.get("amount", 0))
                if not period or amount <= 0:
                    continue

                current_key = _period_key(period, now)
                pk = trib.get("period_key")
                if pk is None:
                    trib["period_key"] = current_key
                    trib["paid"] = {}
                    continue

                # Смена периода?
                if pk != current_key:
                    # Подводим итоги прошлого периода pk
                    paid = trib.get("paid", {})
                    warns = trib.setdefault("warns", {})
                    members = list(c.get("members", []))

                    for uid in members:
                        if uid in (c.get("created_by"), c.get("deputy")):
                            continue
                        need = amount
                        done = paid.get(uid, 0)
                        if done < need:
                            w = warns.get(uid, 0) + 1
                            warns[uid] = w
                            if w >= CLAN_TRIBUTE_WARN_CAP:
                                # кик
                                c["members"].remove(uid)
                                member = get_user(uid)
                                if member and member.get("clan") == cname:
                                    member["clan"] = None
                                    save_user(uid, member)
                                try:
                                    await app.bot.send_message(int(uid),
                                        f"❌ Вы исключены из клана {cname} за неуплату дани ({w}/{CLAN_TRIBUTE_WARN_CAP}).")
                                except: pass
                            else:
                                try:
                                    await app.bot.send_message(int(uid),
                                        f"⚠️ Неуплата дани за период. Предупреждений: {w}/{CLAN_TRIBUTE_WARN_CAP}.\n"
                                        f"Текущее требование: /clan_info {cname}")
                                except: pass
                        else:
                            # можно обнулять предупреждения добросовестным
                            warns[uid] = 0

                    # старт нового периода
                    trib["period_key"] = current_key
                    trib["paid"] = {}
            save_clans(clans)
        except Exception as e:
            print(f"[TRIBUTE WATCHER ERROR] {e}")

        await asyncio.sleep(300)  # каждые 5 минут

import time
import random
from html import escape as h

# /deck — выдать один раз стартовый дек клану (5 карт по редкостям)
async def cmd_deck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    cname = get_user_clan(uid)
    if not cname:
        return await update.message.reply_text("❌ Вы не в клане.")

    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер или заместитель могут получить стартовый дек.")

    # гарантируем структуру клановых карт
    ensure_clan_cards(cname)
    clans = load_clans()
    c = clans[cname]
    cc = c["clan_cards"]

    # Уже выдавали — просто показать дек
    if cc.get("deck_granted"):
        try:
            return await cmd_deck_show(update, context)
        except Exception:
            return await update.message.reply_text("ℹ️ Стартовый дек уже выдан. Используйте /deck_show для просмотра.")

    created = []
    for rar in CLAN_DECK_RARITIES:  # ["common","rare","super_rare","epic","legendary"]
        pool = [t for t in tanks if t.get("rarity") == rar]
        if not pool:
            continue  # если вдруг нет танков этой редкости
        pick = random.choice(pool)
        card_id = cc["next_id"]
        cc["next_id"] += 1
        card = {"id": card_id, "name": pick["name"], "rarity": rar, "lvl": 0}
        cc["inv"].append(card)
        cc["deck"][rar] = card_id  # сразу ставим в дек
        created.append(card)

    # помечаем, что старт уже выдавался
    cc["deck_granted"] = int(time.time())
    save_clans(clans)

    if not created:
        return await update.message.reply_text("⚠️ Не удалось подобрать карты для старта. Попробуйте позже.")

    # Сообщение об успехе
    lines = ["🎁 <b>Стартовый дек выдан!</b>\n"]
    for card in created:
        lines.append(f"• {RARITY_EMOJIS.get(card['rarity'],'')} {h(card['name'])} — id:{card['id']} lvl 0")
    lines.append("\nПоказать дек: /deck_show\nУлучшение карты: <code>/card_up &lt;id&gt;</code>")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")
# Глобальный КД на атаки (для атакующего клана) — действует на все территории
GLOBAL_TERR_ATTACK_CD = 2 * 24 * 3600  # 2 дня
def ensure_clan_war_struct(cname: str):
    """Гарантирует структуру war у клана (для КД атак)."""
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return
    war = c.setdefault("war", {})
    war.setdefault("attack_cd_until", 0)  # ts до которого клан не может атаковать
    save_clans(clans)

def get_clan_attack_cd_left(cname: str) -> int:
    """Сколько секунд осталось КД у клана на атаки (0 если нет)."""
    c = load_clans().get(cname) or {}
    until = int(c.get("war", {}).get("attack_cd_until", 0))
    now = int(time.time())
    return max(0, until - now)

def set_clan_attack_cd(cname: str, seconds: int):
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return
    ensure_clan_war_struct(cname)
    c["war"]["attack_cd_until"] = int(time.time()) + max(0, int(seconds))
    save_clans(clans)
async def notify_ld_deputy(clan_name: str, text: str, bot):
    """Отправляет ЛС лидеру и заму клана."""
    try:
        clans = load_clans()
        c = clans.get(clan_name, {})
        ids = []
        if c.get("created_by"):
            ids.append(int(c["created_by"]))
        if c.get("deputy"):
            ids.append(int(c["deputy"]))
        for uid in set(ids):
            try:
                await bot.send_message(uid, text, parse_mode="HTML")
            except Exception:
                pass
    except Exception as e:
        print(f"[TERR NOTIFY ERROR] {e}")

# === MAIN MENU (/menu, /mm) — только в ЛС ===
from html import escape as h
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

ARTICLE_URL = "https://telegra.ph/Komandy-bota-pomoshch-igrokam-08-24"
OWNER_CONTACT = "@D1FFLI"  # для покупок и поддержки

def ensure_user_settings(uid: str) -> dict:
    """Убедиться, что у пользователя есть блок настроек; вернуть user."""
    user = get_user(uid)
    if not user:
        return None
    st = user.setdefault("settings", {})
    st.setdefault("show_drop_image", True)  # показывать картинку при /tank
    st.setdefault("hide_profile", False)    # скрывать профиль от других (внедрите в /profile при необходимости)
    save_user(uid, user)
    return user

def menu_kb(uid: str) -> InlineKeyboardMarkup:
    """Клавиатура главного меню."""
    kb = [
        [
            InlineKeyboardButton("👤 Мой профиль", callback_data="menu:profile"),
            InlineKeyboardButton("🛒 Магазин", callback_data="menu:shop"),
        ],
        [
            InlineKeyboardButton("🏰 Клан", callback_data="menu:clan"),
            InlineKeyboardButton("📘 Команды", callback_data="menu:cmds"),
        ],
        [
            InlineKeyboardButton("🎯 Миссии", callback_data="menu:missions"),
            InlineKeyboardButton("🎟 Боевой пропуск", callback_data="menu:pass"),
        ],
        [
            InlineKeyboardButton("🎒 Инвентарь", callback_data="menu:inventory"),
            InlineKeyboardButton("🗂 Танки", callback_data="menu:tanks"),
        ],
        [
            InlineKeyboardButton("💀 Босс", callback_data="menu:boss"),
            InlineKeyboardButton("🎰 Слоты", callback_data="menu:slots"),
            InlineKeyboardButton("🎡 Рулетка", callback_data="menu:roulette"),
        ],
        [
            InlineKeyboardButton("🏷 Аукцион", callback_data="menu:auction"),
            InlineKeyboardButton("🛍 Рынок", callback_data="menu:market"),
        ],
        [
            InlineKeyboardButton("⚙️ Настройки", callback_data="menu:settings"),
            InlineKeyboardButton("🆘 Поддержка", callback_data="menu:support"),
        ],
    ]
    return InlineKeyboardMarkup(kb)

def settings_kb(user: dict) -> InlineKeyboardMarkup:
    st = user.get("settings", {})
    show = st.get("show_drop_image", True)
    hide = st.get("hide_profile", False)
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{'✅' if show else '❌'} Показывать картинку при /tank",
                              callback_data="settings:toggle:showimg")],
        [InlineKeyboardButton(f"{'✅' if hide else '❌'} Скрыть мой профиль от других",
                              callback_data="settings:toggle:hideprof")],
        [InlineKeyboardButton("👨‍🏫 Авторы / техподдержка", callback_data="settings:about")],
        [InlineKeyboardButton("⬅️ В меню", callback_data="menu:back")],
    ])

def shop_prices_text() -> str:
    return (
        "🛒 <b>Цены и покупки</b>\n\n"
        "🎮 <b>Поинты</b>\n"
        "15⭐️ = 2000🎁\n"
        "25⭐️ = 5000🎁\n"
        "50⭐️ = 8000🎁\n"
        "100⭐️ = 12000🎁\n"
        "250⭐️ = 20000🎁\n"
        "500⭐️ = 50000🎁\n"
        "1000⭐️ = 100000🎁\n\n"
        "▪️▪️▪️▪️▪️▪️▪️▪️\n"
        "🎁 <b>НФТ Подарки</b> (об этом — в ЛС)\n\n"
        "✈️ <b>Premium</b>\n"
        "1 день — 15⭐️\n"
        "5 дней — 25⭐️\n"
        "14 дней — 50⭐️\n"
        "Месяц — 100⭐️\n\n"
        "💸 <b>Money</b>\n"
        "1💸 — 500🌟 (💸 — только рубли)\n\n"
        "▪️▪️▪️▪️▪️▪️▪️\n"
        f"Все сделки проходят через ЛС {OWNER_CONTACT}\n"
        "(канал не принимаю, ничего не возмещаю)\n\n"
        "▪️▪️▪️▪️▪️▪️\n"
        "🛍 <b>Подарок или деньги</b> — пишите фразу ниже в ЛС:\n"
        "«Здравствуйте, хотел бы приобрести подарок либо деньги»\n\n"
        "🧾 <b>Реклама через промо</b>\n"
        "100⭐️ — 1 промо (100 использований)\n"
        "150💸 — 1 промо (100 использований)\n\n"
        "Правила:\n"
        "1) Казино 🙅‍♂️\n"
        "2) Скам 🙅‍♂️\n"
        "3) 18+ 🙅‍♂️"
    )

async def send_profile_snapshot(chat_id: int, uid: str, context: ContextTypes.DEFAULT_TYPE):
    u = get_user(uid)
    if not u:
        return await context.bot.send_message(chat_id, "⚠️ Сначала /tank для создания профиля.")
    # защита: чужой скрытый профиль не показываем
    viewer_uid = str(chat_id) if str(chat_id).isdigit() else None
    # надёжнее взять из update, если передаёшь его в функцию — но можно так:
    try:
        # если это ЛС — chat_id == user_id
        viewer_uid = str(chat_id)
    except:
        viewer_uid = None
    if u.get("settings", {}).get("hide_profile", False) and viewer_uid and viewer_uid != str(u.get("user_id")):
        return await context.bot.send_message(chat_id, "🔒 Этот профиль скрыт пользователем.")
    # Учитываем настройку скрытия (для чужих — не показываем подробно)
    is_self = True
    name = u.get("username") or u.get("user_id")
    points = u.get("points", 0)
    rank_idx = u.get("rank_index", 0)
    rank_exp = u.get("rank_exp", 0)
    rank = RANKS[rank_idx]["name"] if 0 <= rank_idx < len(RANKS) else "—"
    collected = len(u.get("collected", []))
    bank = u.get("bank", {}).get("amount", 0)
    clan = u.get("clan") or "—"
    prefix = u.get("prefix") or ""
    pr = f"📛 {h(prefix)}\n" if prefix else ""
    text = (
        f"👤 <b>@{h(name)}</b>\n"
        f"{pr}"
        f"💰 Баллы: <b>{points}</b>\n"
        f"🏦 Банк: <b>{bank}</b>\n"
        f"🛡️ Танков: <b>{collected}/{len(tanks)}</b>\n"
        f"🏅 Лига: <b>{rank}</b> — {rank_exp}/{RANKS[rank_idx]['max_exp'] or '∞'}\n"
        f"🏰 Клан: <b>{h(clan)}</b>\n"
        "\nПолный профиль: /profile"
    )
    await context.bot.send_message(chat_id, text, parse_mode="HTML")

async def send_clan_snapshot(chat_id: int, uid: str, context: ContextTypes.DEFAULT_TYPE):
    u = get_user(uid)
    cname = u.get("clan") if u else None
    if not cname:
        return await context.bot.send_message(chat_id, "❌ Вы не в клане.")
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return await context.bot.send_message(chat_id, "❌ Клан не найден.")
    bank = int(c.get("bank", 0))
    members = len(c.get("members", []))
    desc = (c.get("desc") or "").strip()
    motto = (c.get("motto") or "").strip()
    text = (
        f"🏰 <b>{h(cname)}</b>\n"
        f"👥 Участников: <b>{members}</b>\n"
        f"🏦 Банк: <b>{bank}</b>\n"
        f"📝 Описание: {(h(desc) if desc else '—')}\n"
        f"🎖 Девиз: {(h(motto) if motto else '—')}\n"
        "\nПолная информация: /clan_info"
    )
    await context.bot.send_message(chat_id, text, parse_mode="HTML")

async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # только ЛС
    if update.effective_chat.type != "private":
        link = f"https://t.me/{context.bot.username}?start=menu"
        return await update.message.reply_text(
            "🔒 Меню доступно только в ЛС.\n"
            f"Откройте здесь: {link}"
        )
    uid = str(update.effective_user.id)
    user = ensure_user_settings(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    await update.message.reply_text(
        "📋 <b>Главное меню</b>\nВыберите раздел:",
        parse_mode="HTML",
        reply_markup=menu_kb(uid)
    )

# alias /mm
async def cmd_mm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await cmd_menu(update, context)

async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    chat_id = q.message.chat.id
    uid = str(q.from_user.id)

    # только ЛС
    if q.message.chat.type != "private":
        return await q.answer("Меню работает только в ЛС.", show_alert=True)

    data = q.data
    if data == "menu:back":
        return await q.message.edit_text(
            "📋 <b>Главное меню</b>\nВыберите раздел:",
            parse_mode="HTML",
            reply_markup=menu_kb(uid)
        )

    if data == "menu:profile":
        return await send_profile_snapshot(chat_id, uid, context)

    if data == "menu:shop":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✉️ Написать в ЛС", url=f"https://t.me/{OWNER_CONTACT.lstrip('@')}")],
            [InlineKeyboardButton("⬅️ В меню", callback_data="menu:back")]
        ])
        return await q.message.edit_text(shop_prices_text(), parse_mode="HTML", reply_markup=kb)

    if data == "menu:clan":
        return await send_clan_snapshot(chat_id, uid, context)

    if data == "menu:cmds":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📘 Открыть статью", url=ARTICLE_URL)],
            [InlineKeyboardButton("⬅️ В меню", callback_data="menu:back")]
        ])
        return await q.message.edit_text("📘 Полный список команд:", reply_markup=kb)

    if data == "menu:missions":
        return await context.bot.send_message(chat_id, "🎯 Ваши миссии: /missions")

    if data == "menu:pass":
        return await context.bot.send_message(chat_id, "🎟 Ваш боевой пропуск: /pass")

    if data == "menu:inventory":
        return await context.bot.send_message(chat_id, "🎒 Ваш инвентарь: /inventory")

    if data == "menu:tanks":
        return await context.bot.send_message(chat_id, "🗂 Список танков: /tanks")

    if data == "menu:boss":
        return await context.bot.send_message(chat_id, "💀 Босс: /boss — ударить, /bossinfo — статус")

    if data == "menu:slots":
        return await context.bot.send_message(chat_id, "🎰 Слоты: /casino <ставка>")

    if data == "menu:roulette":
        return await context.bot.send_message(chat_id, "🎡 Рулетка: /roulette <ставка> <цвет|число>")

    if data == "menu:auction":
        return await context.bot.send_message(chat_id, "🏷 Аукцион: /auc — текущий лот, /bid <сумма> — ставка")

    if data == "menu:market":
        return await context.bot.send_message(chat_id, "🛍 Рынок: /sell_offers — лоты, /sell_offer <танк> <цена> — выставить")

    if data == "menu:support":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✉️ Написать автору/поддержке", url=f"https://t.me/{OWNER_CONTACT.lstrip('@')}")],
            [InlineKeyboardButton("⬅️ В меню", callback_data="menu:back")]
        ])
        text = (
            "🆘 Поддержка / Авторы\n"
            f"Связь: {OWNER_CONTACT}\n\n"
            "По вопросам покупок, багов и предложений — пишите."
        )
        return await q.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

    if data == "menu:settings":
        user = ensure_user_settings(uid)
        if not user:
            return await context.bot.send_message(chat_id, "⚠️ Сначала /tank.")
        text = (
            "⚙️ <b>Настройки</b>\n"
            "Включайте/выключайте нужные опции."
        )
        return await q.message.edit_text(text, parse_mode="HTML", reply_markup=settings_kb(user))



# === PLAYERS TANK MARKET ===
from html import escape as h
import time
import random

# === PLAYERS TANK MARKET (safe) ===
TANK_MARKET_FILE = "tank_market.json"
MARKET_LOCK = asyncio.Lock()  # защищает операции рынка

def load_market():
    d = load_file(TANK_MARKET_FILE)
    if not d:
        d = {"next_id": 1, "offers": {}}  # id -> offer
        save_file(TANK_MARKET_FILE, d)
    d.setdefault("next_id", 1)
    d.setdefault("offers", {})
    return d

def save_market(d):
    save_file(TANK_MARKET_FILE, d)

def find_tank_by_name(name: str):
    name_low = name.strip().lower()
    return next((t for t in tanks if t.get("name", "").lower() == name_low), None)

# /sell_offer <название танка> <цена>
# /sell_offer <название танка> <цена>
async def cmd_sell_offer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    seller = get_user(uid)
    if not seller:
        return await update.message.reply_text("⚠️ Сначала используйте /tank.")

    if len(context.args) < 2:
        return await update.message.reply_text(
            f"Использование:\n"
            f"<code>/sell_offer &lt;название танка&gt; &lt;цена&gt;</code>\n"
            f"Допустимая цена: {MARKET_PRICE_MIN}..{MARKET_PRICE_MAX}",
            parse_mode="HTML"
        )

    price_str = context.args[-1]
    if not price_str.isdigit():
        return await update.message.reply_text("❌ Цена должна быть числом.")

    price = int(price_str)

    # ГРАНИЦЫ ЦЕНЫ
    if price < MARKET_PRICE_MIN or price > MARKET_PRICE_MAX:
        return await update.message.reply_text(
            f"❌ Недопустимая цена. Разрешено: {MARKET_PRICE_MIN}..{MARKET_PRICE_MAX}."
        )

    # дальше — как у тебя (проверка танка, can_give_tank, создание лота ...)
    price = int(price_str)
    if price <= 0:
        return await update.message.reply_text("❌ Цена должна быть больше 0.")

    tank_name = " ".join(context.args[:-1]).strip()
    tank = next((t for t in tanks if t.get("name","").lower() == tank_name.lower()), None)
    if not tank:
        return await update.message.reply_text("❌ Танк не найден в пуле.")
    if tank["name"] not in seller.get("collected", []):
        return await update.message.reply_text("❌ У вас нет такого танка в коллекции.")

    # запрет на временный танк
    try:
        if _is_temp_tank(seller, tank["name"]) or tank["name"] == SPEC_TANK_NAME:
            return await update.message.reply_text("❌ Временный танк нельзя продавать.")
    except Exception:
        pass

    # запрет отдавать единственный танк этой редкости
    try:
        if not can_give_tank(seller, tank["name"]):
            return await update.message.reply_text("❌ Это единственный танк этой редкости — продать нельзя.")
    except Exception:
        return await update.message.reply_text("❌ Этот танк нельзя продать (ограничение редкости).")

    async with MARKET_LOCK:
        market = load_market()

        # запрет дубликата лота на этот же танк у этого продавца
        dup = next((o for o in market["offers"].values()
                    if o.get("seller")==uid and o.get("tank_name")==tank["name"]), None)
        if dup:
            return await update.message.reply_text(
                f"🚫 У вас уже есть активный лот на {h(tank['name'])} (#{dup['id']}).\n"
                f"Снимите его: <code>/sell_cancel {dup['id']}</code>", parse_mode="HTML"
            )

        offer_id = market["next_id"]
        market["next_id"] += 1
        market["offers"][str(offer_id)] = {
            "id": offer_id,
            "seller": uid,
            "seller_name": seller.get("username") or seller.get("user_id"),
            "tank_name": tank["name"],
            "rarity": tank.get("rarity", ""),
            "price": price,
            "created": int(time.time())
        }
        save_market(market)

    await update.message.reply_text(
        f"✅ Лот #{offer_id} создан:\n"
        f"🚜 {h(tank['name'])} {RARITY_EMOJIS.get(tank.get('rarity',''),'')} — <b>{price}</b>\n"
        f"Купить: <code>/buy {offer_id}</code>",
        parse_mode="HTML"
    )
    
# /sell_offers [my]
async def cmd_sell_offers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    only_my = (len(context.args) == 1 and context.args[0].lower() in ("my", "мои"))
    text, kb = _market_render_offers(only_my=only_my, sort_mode="cheap", page=1, viewer_id=uid)
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)

# /buy <id>
# /buy <id>
import re

async def cmd_buy_offer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buyer_id = str(update.effective_user.id)
    buyer = get_user(buyer_id)
    if not buyer:
        return await update.message.reply_text("⚠️ Сначала используйте /tank.")

    # Парсим ID из любого формата: "/buy #123", "/buy id:123", "/buy 123,"
    raw = " ".join(context.args) if context.args else ""
    m = re.search(r"\d+", raw)
    if not m:
        return await update.message.reply_text("Использование: <code>/buy &lt;id&gt;</code>", parse_mode="HTML")
    offer_id = m.group(0)  # всегда строка

    async with MARKET_LOCK:
        market = load_market()
        offers = market.get("offers", {})
        # сначала берём по ключу
        o = offers.get(offer_id)
        # если не нашли — ищем по полю 'id' внутри объектов (на случай несоответствия ключа)
        if not o:
            o = next((v for k, v in offers.items() if str(v.get("id")) == offer_id), None)
        if not o:
            return await update.message.reply_text("❌ Лот не найден. Возможно, он уже продан или отменён.")

        if o.get("seller") == buyer_id:
            return await update.message.reply_text("🙃 Нельзя купить собственный лот.")

        # NPC «Мародёры»
        if o.get("seller") == MARAUDERS_SELLER_ID:
            price = int(o.get("price", 0))
            if buyer.get("points", 0) < price:
                return await update.message.reply_text("💸 Недостаточно баллов.")
            # снимаем только текущий лот
            # (удаляем по тому ключу, где нашли — offer_id по ключу или через поиск)
            del_key = offer_id if offer_id in offers else next((k for k, v in offers.items() if v is o), None)
            if del_key:
                market["offers"].pop(del_key, None)
            save_market(market)

            buyer["points"] -= price
            buyer.setdefault("collected", [])
            if o["tank_name"] not in buyer["collected"]:
                buyer["collected"].append(o["tank_name"])
            save_user(buyer_id, buyer)

            try:
                add_global_stat("tank_sold", 1, buyer_id)
            except Exception:
                pass

            return await update.message.reply_text(
                f"✅ Вы купили у {MARAUDERS_SELLER_NAME}: <b>{h(o['tank_name'])}</b> за {price} баллов.",
                parse_mode="HTML"
            )

        # Обычный продавец
        seller = get_user(o.get("seller"))
        if not seller or o["tank_name"] not in seller.get("collected", []):
            # продавец больше не владеет — снимаем лот
            del_key = offer_id if offer_id in offers else next((k for k, v in offers.items() if v is o), None)
            if del_key:
                market["offers"].pop(del_key, None)
                save_market(market)
            return await update.message.reply_text("❌ Продавец больше не владеет этим танком. Лот снят.")

        if o["tank_name"] in buyer.get("collected", []):
            return await update.message.reply_text("ℹ️ У вас уже есть такой танк.")

        price = int(o.get("price", 0))
        if buyer.get("points", 0) < price:
            return await update.message.reply_text("💸 Недостаточно баллов.")

        # запрет отдавать единственный танк редкости
        try:
            if not can_give_tank(seller, o["tank_name"]):
                del_key = offer_id if offer_id in offers else next((k for k, v in offers.items() if v is o), None)
                if del_key:
                    market["offers"].pop(del_key, None)
                    save_market(market)
                return await update.message.reply_text("❌ Продавец не может передать этот танк. Лот снят.")
        except Exception:
            # fallback по редкостям
            from collections import Counter
            rarities = [t["rarity"] for t in tanks if t["name"] in seller.get("collected", [])]
            if Counter(rarities)[o["rarity"]] <= 1:
                del_key = offer_id if offer_id in offers else next((k for k, v in offers.items() if v is o), None)
                if del_key:
                    market["offers"].pop(del_key, None)
                    save_market(market)
                return await update.message.reply_text("❌ Продавец не может передать этот танк. Лот снят.")

        # удаляем все дубликаты этого танка от этого продавца
        to_del = [k for k, v in offers.items()
                  if v.get("seller") == o.get("seller") and v.get("tank_name") == o.get("tank_name")]
        for k in to_del:
            market["offers"].pop(k, None)
        save_market(market)

        # перевод поинтов и передача танка
        buyer["points"] -= price
        seller["points"] = seller.get("points", 0) + price

        buyer.setdefault("collected", [])
        if o["tank_name"] not in buyer["collected"]:
            buyer["collected"].append(o["tank_name"])
        if o["tank_name"] in seller.get("collected", []):
            seller["collected"].remove(o["tank_name"])

        save_user(buyer_id, buyer)
        save_user(seller["user_id"], seller)

    try:
        add_global_stat("tank_sold", 1, buyer_id)
    except Exception:
        pass

    await update.message.reply_text(
        f"✅ Покупка успешна!\n"
        f"🚜 {h(o['tank_name'])} {RARITY_EMOJIS.get(o['rarity'],'')} теперь у вас.\n"
        f"💳 Списано: <b>{price}</b>",
        parse_mode="HTML"
    )

    # уведомление живому продавцу
    try:
        await context.bot.send_message(
            int(seller["user_id"]),
            f"💰 Ваш лот #{o['id']} продан!\n🚜 {h(o['tank_name'])} — +{price} баллов.",
            parse_mode="HTML"
        )
    except Exception:
        pass

MARKET_PAGE_SIZE = 20

def _market_render_offers(only_my: bool, sort_mode: str, page: int, viewer_id: str) -> tuple[str, InlineKeyboardMarkup]:
    """Строит текст и клавиатуру рынка с сортировкой и пагинацией."""
    market = load_market()
    offers = list(market.get("offers", {}).values())

    # фильтр "мои"
    if only_my:
        offers = [o for o in offers if str(o.get("seller")) == str(viewer_id)]

    # сортировка
    if sort_mode == "cheap":
        offers.sort(key=lambda o: (int(o.get("price", 0)), -int(o.get("created", 0))))
    elif sort_mode == "exp":
        offers.sort(key=lambda o: (-int(o.get("price", 0)), -int(o.get("created", 0))))
    else:
        sort_mode = "cheap"

    total = len(offers)
    total_pages = max(1, (total + MARKET_PAGE_SIZE - 1) // MARKET_PAGE_SIZE)
    page = max(1, min(page, total_pages))
    start, end = (page - 1) * MARKET_PAGE_SIZE, (page * MARKET_PAGE_SIZE)
    page_offers = offers[start:end]

    # Заголовок
    title = f"🛒 <b>{'Мои лоты' if only_my else 'Лоты на рынке'}</b>\n"
    title += f"Сортировка: <b>{'Дешевле' if sort_mode=='cheap' else 'Дороже'}</b> • Стр <b>{page}/{total_pages}</b> • Всего: <b>{total}</b>\n\n"

    # Строки
    users = load_user_data()
    lines = [title]
    for o in page_offers:
        oid = o.get("id")
        name = o.get("tank_name", "—")
        price = int(o.get("price", 0))
        rarity = o.get("rarity", "")
        emoji = RARITY_EMOJIS.get(rarity, "")
        if o.get("seller") == MARAUDERS_SELLER_ID:
            seller_disp = MARAUDERS_SELLER_NAME
        else:
            uname = users.get(o.get("seller",""), {}).get("username", "?")
            seller_disp = at_no_mention(uname)
        lines.append(
            f"#{oid} • {h(name)} {emoji} — <b>{price}</b> (продавец: {seller_disp})\n"
            f"Купить: <code>/buy {oid}</code>"
        )

    if not page_offers:
        lines.append("📭 Здесь пока пусто.")

    text = "\n".join(lines)

    # Клавиатура
    mark_cheap = "✅ " if sort_mode == "cheap" else ""
    mark_exp = "✅ " if sort_mode == "exp" else ""
    # при смене сортировки всегда на стр.1
    filt_row = [
        InlineKeyboardButton(f"{mark_cheap}Дешевле ⏬", callback_data=f"market:list:cheap:1:{'my' if only_my else 'all'}"),
        InlineKeyboardButton(f"{mark_exp}Дороже ⏫",  callback_data=f"market:list:exp:1:{'my' if only_my else 'all'}"),
    ]
    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton("◀️", callback_data=f"market:list:{sort_mode}:{page-1}:{'my' if only_my else 'all'}"))
    if page < total_pages:
        nav_row.append(InlineKeyboardButton("▶️", callback_data=f"market:list:{sort_mode}:{page+1}:{'my' if only_my else 'all'}"))

    kb_rows = [filt_row]
    if nav_row:
        kb_rows.append(nav_row)
    kb = InlineKeyboardMarkup(kb_rows)
    return text, kb

# /sell_cancel <id>
async def cmd_sell_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Использование: <code>/sell_cancel &lt;id&gt;</code>", parse_mode="HTML")

    offer_id = context.args[0]
    async with MARKET_LOCK:
        market = load_market()
        o = market.get("offers", {}).get(offer_id)
        if not o:
            return await update.message.reply_text("❌ Лот не найден.")
        if o["seller"] != uid:
            return await update.message.reply_text("⛔ Вы не продавец этого лота.")
        market["offers"].pop(offer_id, None)
        save_market(market)
    await update.message.reply_text(f"✅ Лот #{offer_id} снят с продажи.")

# === CLAN KBZ (клановые боевые задачи) ===
import time
import random
from html import escape as h
from typing import Optional

DAILY_KBZ_XP = 100
WEEKLY_KBZ_XP_MIN = 500
WEEKLY_KBZ_XP_MAX = 700
KBZ_MIN_TASKS_TO_CLAIM = 7  # нужно задач за неделю для /kbz_claim

def kbz_req_xp(level: int) -> int:
    # Требования XP по уровням (1..10): 1000, 2000, ..., 10000
    return level * 1000

# Награды клана по уровням (игрок забирает /kbz_claim; вклад в банк зачисляется один раз при взятии уровня)
KBZ_LEVELS = {
    1:  {"player": {"type": "points", "amount": 1000},       "clan_bank": 3000},
    2:  {"player": {"type": "tank",   "rarity": "epic"},     "clan_bank": 4000},
    3:  {"player": {"type": "item",   "code": "kbz_artifact"},"clan_bank": 5000},
    4:  {"player": {"type": "points", "amount": 2000},       "clan_bank": 6000},
    5:  {"player": {"type": "tank",   "rarity": "legendary"},"clan_bank": 7000},
    6:  {"player": {"type": "points", "amount": 3000},       "clan_bank": 8000},
    7:  {"player": {"type": "item",   "code": "kbz_artifact"},"clan_bank": 9000},
    8:  {"player": {"type": "points", "amount": 4000},       "clan_bank": 10000},
    9:  {"player": {"type": "tank",   "rarity": "epic"},     "clan_bank": 12000},
    10: {"player": {"type": "points", "amount": 5000},       "clan_bank": 15000},
}

# Если ещё нет предмета — один раз добавьте:
# ITEMS["kbz_artifact"] = {"name":"Артефакт КБЗ","rarity":"epic","description":"Уникальный артефакт за КБЗ.","use": None}

# === KBZ (клановые боевые задачи) — фикс без рекурсии, с автогенерацией задач ===
from typing import Optional
import time, asyncio
from html import escape as h

# Ключи периода (UTC)
def kbz_week_key_utc() -> str:
    return time.strftime("%Y-W%W", time.gmtime())

def kbz_day_key_utc() -> str:
    return time.strftime("%Y%m%d", time.gmtime())

# Гарантируем структуру КБЗ у клана (НЕ вызывает генерацию задач!)
def ensure_clan_kbz(cname: str):
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return
    kbz = c.setdefault("kbz", {
        "week_key": kbz_week_key_utc(),
        "day_key": kbz_day_key_utc(),
        "level": 0,
        "xp": 0,
        "awarded_levels": [],
        "claimed_users": [],
        "daily_tasks": [],
        "weekly_tasks": [],
        "members": {}   # uid -> {"done_daily":[], "done_weekly":[], "tasks_done_week":0}
    })
    kbz.setdefault("week_key", kbz_week_key_utc())
    kbz.setdefault("day_key", kbz_day_key_utc())
    kbz.setdefault("level", 0)
    kbz.setdefault("xp", 0)
    kbz.setdefault("awarded_levels", [])
    kbz.setdefault("claimed_users", [])
    kbz.setdefault("daily_tasks", [])
    kbz.setdefault("weekly_tasks", [])
    kbz.setdefault("members", {})
    save_clans(clans)

# Подбор задач из пулов пасса (MISSION_TEMPLATES)
def kbz_pick_tasks(pool: list, k: int) -> list:
    if not pool:
        return []
    k = min(k, len(pool))
    return random.sample(pool, k=k)

def kbz_generate_daily_tasks() -> list:
    try:
        pool = MISSION_TEMPLATES.get("daily", [])
    except Exception:
        pool = []
    return kbz_pick_tasks(pool, 3)

def kbz_generate_weekly_tasks() -> list:
    try:
        pool = MISSION_TEMPLATES.get("weekly", [])
    except Exception:
        pool = []
    return kbz_pick_tasks(pool, 2)

# МЯГКАЯ гарантия задач: переключает день/неделю, генерирует если пусто — БЕЗ вызовов reset-функций
def kbz_ensure_tasks_for_clan(cname: str, force: bool = False):
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return
    ensure_clan_kbz(cname)
    kbz = c["kbz"]

    changed = False
    cur_day = kbz_day_key_utc()
    cur_week = kbz_week_key_utc()

    # смена недели
    if kbz.get("week_key") != cur_week:
        kbz["week_key"] = cur_week
        kbz["level"] = 0
        kbz["xp"] = 0
        kbz["awarded_levels"] = []
        kbz["claimed_users"] = []
        kbz["weekly_tasks"] = kbz_generate_weekly_tasks()
        # перезапишем записи участников
        kbz["members"] = {uid: {"done_daily": [], "done_weekly": [], "tasks_done_week": 0}
                          for uid in c.get("members", [])}
        changed = True

    # смена дня
    if kbz.get("day_key") != cur_day:
        kbz["day_key"] = cur_day
        kbz["daily_tasks"] = kbz_generate_daily_tasks()
        for uid, mp in kbz["members"].items():
            mp["done_daily"] = []
        changed = True

    # если пусто — сгенерируем
    if force or not kbz.get("weekly_tasks"):
        kbz["weekly_tasks"] = kbz_generate_weekly_tasks()
        changed = True
    if force or not kbz.get("daily_tasks"):
        kbz["daily_tasks"] = kbz_generate_daily_tasks()
        changed = True

    if changed:
        save_clans(clans)

# Опциональные "жёсткие" ресеты (можно вызывать админом или в refresh-команде)
def kbz_reset_daily_for_clan(cname: str):
    clans = load_clans()
    c = clans.get(cname);  ensure_clan_kbz(cname)
    kbz = c["kbz"]
    kbz["day_key"] = kbz_day_key_utc()
    kbz["daily_tasks"] = kbz_generate_daily_tasks()
    for uid, mp in kbz["members"].items():
        mp["done_daily"] = []
    save_clans(clans)

def kbz_reset_weekly_for_clan(cname: str):
    clans = load_clans()
    c = clans.get(cname);  ensure_clan_kbz(cname)
    kbz = c["kbz"]
    wk = kbz_week_key_utc()
    kbz["week_key"] = wk
    kbz["level"] = 0
    kbz["xp"] = 0
    kbz["awarded_levels"] = []
    kbz["claimed_users"] = []
    kbz["weekly_tasks"] = kbz_generate_weekly_tasks()
    kbz["members"] = {uid: {"done_daily": [], "done_weekly": [], "tasks_done_week": 0}
                      for uid in c.get("members", [])}
    save_clans(clans)

# Вотчер — раз в 5 минут мягко гарантирует актуальность задач
async def kbz_watcher(app):
    print("[KBZ] watcher started")
    while True:
        try:
            clans = load_clans()
            for cname in list(clans.keys()):
                kbz_ensure_tasks_for_clan(cname)
        except Exception as e:
            print(f"[KBZ WATCHER ERROR] {e}")
        await asyncio.sleep(300)

# /kbz_info [название_клана] — гарантированно показывает задачи (если их не было — создаст сразу)
async def cmd_kbz_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clans = load_clans()
    if context.args:
        cname = " ".join(context.args)
        if cname not in clans:
            return await update.message.reply_text("❌ Клан не найден.")
    else:
        uid = str(update.effective_user.id)
        u = get_user(uid)
        if not u or not u.get("clan"):
            return await update.message.reply_text("❌ Вы не в клане и не указали клан.")
        cname = u["clan"]

    # гарантия задач
    kbz_ensure_tasks_for_clan(cname)
    c = load_clans()[cname]
    kbz = c["kbz"]

    uid = str(update.effective_user.id)
    mp = kbz["members"].get(uid, {"done_daily": [], "done_weekly": [], "tasks_done_week": 0})

    # уровень/прогресс
    lvl = kbz.get("level", 0)
    xp  = kbz.get("xp", 0)
    try:
        req = kbz_req_xp(min(lvl + 1, 10))
    except Exception:
        req = (lvl + 1) * 1000
    prog = f"{xp}/{req}" if lvl < 10 else "MAX"

    need = 7
    try:
        need = KBZ_MIN_TASKS_TO_CLAIM
    except Exception:
        pass
    elig = "✅" if mp.get("tasks_done_week", 0) >= need else "❌"

    lines = [
        f"🛡 <b>КБЗ — {h(cname)}</b>",
        f"📆 Неделя: <b>{kbz.get('week_key','')}</b>",
        f"🏅 Уровень: <b>{lvl}</b>",
        f"📈 Прогресс: <b>{prog}</b>",
        f"👤 Ваши задачи за неделю: <b>{mp.get('tasks_done_week',0)}</b> (нужно ≥{need} для /kbz_claim — {elig})",
        "\n🗓 Ежедневные задачи:",
    ]
    for t in kbz.get("daily_tasks", []):
        mark = "✅" if t["id"] in mp.get("done_daily", []) else "▫️"
        lines.append(f"{mark} {t['desc']}")
    lines.append("\n📅 Еженедельные задачи:")
    for t in kbz.get("weekly_tasks", []):
        mark = "✅" if t["id"] in mp.get("done_weekly", []) else "▫️"
        lines.append(f"{mark} {t['desc']}")

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

# /kbz_claim
async def cmd_kbz_claim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user or not user.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")
    cname = user["clan"]

    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return await update.message.reply_text("❌ Клан не найден.")
    ensure_clan_kbz(cname)
    kbz = c["kbz"]
    wk = kbz.get("week_key", "")

    claim_mark = f"{wk}:{uid}"
    if claim_mark in kbz.get("claimed_users", []):
        return await update.message.reply_text("✅ Вы уже забрали награду за эту неделю.")

    mp = kbz["members"].get(uid, {"tasks_done_week": 0})
    if mp.get("tasks_done_week", 0) < KBZ_MIN_TASKS_TO_CLAIM:
        return await update.message.reply_text(f"❌ Нужно выполнить минимум {KBZ_MIN_TASKS_TO_CLAIM} задач за неделю.")

    lvl = kbz.get("level", 0)
    if lvl <= 0:
        return await update.message.reply_text("❌ Клан не достиг ни одного уровня на этой неделе.")

    reward = KBZ_LEVELS.get(lvl, {}).get("player")
    if not reward:
        return await update.message.reply_text("ℹ️ Награда игроку для текущего уровня не настроена.")

    text = "🎁 Награда выдана."
    if reward["type"] == "points":
        amt = int(reward["amount"])
        user["points"] = user.get("points", 0) + amt
        save_user(uid, user)
        text = f"🎁 Награда КБЗ: +{amt} баллов!"

    elif reward["type"] == "tank":
        rarity = reward.get("rarity", "epic")
        pool = [t for t in tanks if t.get("rarity") == rarity]
        if not pool:
            return await update.message.reply_text("⚠️ Нет танков нужной редкости.")
        pick = random.choice(pool)
        if pick["name"] not in user.get("collected", []):
            user.setdefault("collected", []).append(pick["name"])
        save_user(uid, user)
        text = f"🎁 Награда КБЗ: танк <b>{h(pick['name'])}</b> {RARITY_EMOJIS.get(rarity,'')}"

    elif reward["type"] == "item":
        code = reward.get("code", "kbz_artifact")
        try:
            add_item(uid, code, 1)
            item_name = ITEMS.get(code, {}).get("name", code)
            text = f"🎁 Награда КБЗ: предмет «{h(item_name)}»"
        except Exception:
            text = "🎁 Награда КБЗ выдана."

    kbz.setdefault("claimed_users", []).append(claim_mark)
    save_clans(clans)
    await update.message.reply_text(text, parse_mode="HTML")

from html import escape as h

# === CLAN CUSTOMIZATION ===
CLAN_DESC_MAX = 600   # макс. длина описания
CLAN_MOTTO_MAX = 64   # макс. длина девиза

def _cmd_payload(update) -> str:
    """
    Возвращает текст после команды, сохраняя пробелы/переносы.
    Пример: "/clan_desc Наш клан\nЛучший" -> "Наш клан\nЛучший"
    """
    text = (update.message.text or "").strip()
    parts = text.split(maxsplit=1)
    return parts[1] if len(parts) > 1 else ""

# /clan_desc [текст]
async def cmd_clan_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    if not u or not u.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")

    cname = u["clan"]
    if not clan_is_leader_or_deputy(uid, cname):
        # если без прав — просто покажем текущее описание
        c = load_clans()[cname]
        desc = c.get("desc") or "—"
        return await update.message.reply_text(
            f"📝 <b>Описание клана {h(cname)}</b>:\n{h(desc)}",
            parse_mode="HTML"
        )

    payload = _cmd_payload(update)
    clans = load_clans()
    c = clans[cname]

    if not payload:
        # показать и подсказку
        desc = c.get("desc") or "—"
        return await update.message.reply_text(
            "📝 Текущее описание:\n"
            f"{h(desc)}\n\n"
            f"Установить: <code>/clan_desc Текст описания (до {CLAN_DESC_MAX} символов)</code>\n"
            "Сбросить: <code>/clan_desc_clear</code>",
            parse_mode="HTML"
        )

    text = payload.strip()
    # обрежем и сообщим если превысили
    truncated = False
    if len(text) > CLAN_DESC_MAX:
        text = text[:CLAN_DESC_MAX]
        truncated = True

    c["desc"] = text
    save_clans(clans)

    msg = "✅ Описание обновлено."
    if truncated:
        msg += f" (обрезано до {CLAN_DESC_MAX} символов)"
    await update.message.reply_text(msg)

# /clan_desc_clear
async def cmd_clan_desc_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    if not u or not u.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")
    cname = u["clan"]
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам могут менять описание.")

    clans = load_clans()
    c = clans[cname]
    c["desc"] = ""
    save_clans(clans)
    await update.message.reply_text("🧹 Описание очищено.")

# /clan_motto [текст]
async def cmd_clan_motto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    if not u or not u.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")

    cname = u["clan"]
    if not clan_is_leader_or_deputy(uid, cname):
        # без прав — только показать
        c = load_clans()[cname]
        motto = c.get("motto") or "—"
        return await update.message.reply_text(
            f"🎖 <b>Девиз клана {h(cname)}</b>:\n{h(motto)}",
            parse_mode="HTML"
        )

    payload = _cmd_payload(update)
    clans = load_clans()
    c = clans[cname]

    if not payload:
        motto = c.get("motto") or "—"
        return await update.message.reply_text(
            "🎖 Текущий девиз:\n"
            f"{h(motto)}\n\n"
            f"Установить: <code>/clan_motto Текст девиза (до {CLAN_MOTTO_MAX} символов)</code>\n"
            "Сбросить: <code>/clan_motto_clear</code>",
            parse_mode="HTML"
        )

    text = " ".join(payload.split())  # девиз обычно в одну строку
    truncated = False
    if len(text) > CLAN_MOTTO_MAX:
        text = text[:CLAN_MOTTO_MAX]
        truncated = True

    c["motto"] = text
    save_clans(clans)

    msg = "✅ Девиз обновлён."
    if truncated:
        msg += f" (обрезан до {CLAN_MOTTO_MAX} символов)"
    await update.message.reply_text(msg)

# /clan_motto_clear
async def cmd_clan_motto_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    if not u or not u.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")
    cname = u["clan"]
    if not clan_is_leader_or_deputy(uid, cname):
        return await update.message.reply_text("⛔ Только лидер/зам могут менять девиз.")

    clans = load_clans()
    c = clans[cname]
    c["motto"] = ""
    save_clans(clans)
    await update.message.reply_text("🧹 Девиз очищен.")

async def settings_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = str(q.from_user.id)

    user = ensure_user_settings(uid)
    if not user:
        return await q.message.edit_text("⚠️ Сначала /tank.")

    data = q.data  # settings:toggle:showimg | settings:toggle:hideprof | settings:about
    st = user.setdefault("settings", {})
    st.setdefault("show_drop_image", True)
    st.setdefault("hide_profile", False)

    if data.startswith("settings:toggle:"):
        key = data.split(":", 2)[2]
        if key == "showimg":
            st["show_drop_image"] = not st.get("show_drop_image", True)
        elif key == "hideprof":
            st["hide_profile"] = not st.get("hide_profile", False)

        save_user(uid, user)
        text = "⚙️ <b>Настройки</b>\nВключайте/выключайте нужные опции."
        try:
            await q.message.edit_text(text, parse_mode="HTML", reply_markup=settings_kb(user))
        except Exception:
            await context.bot.send_message(q.message.chat.id, text, parse_mode="HTML", reply_markup=settings_kb(user))

    elif data == "settings:about":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✉️ Написать авторам", url=f"https://t.me/{OWNER_CONTACT.lstrip('@')}")],
            [InlineKeyboardButton("⬅️ Назад", callback_data="menu:settings")],
        ])
        text = ("👨‍🏫 <b>Авторы / Поддержка</b>\n"
                f"Контакт: {OWNER_CONTACT}\n\n"
                "По вопросам покупок, багов и предложений — пишите.")
        try:
            await q.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
        except Exception:
            await context.bot.send_message(q.message.chat.id, text, parse_mode="HTML", reply_markup=kb)

TRIBUTE_DELETE_ALLOW_DEPUTY = True  # разрешить заму отключать дань (True/False)
async def cmd_tribute_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Отключает клановую дань и «прощает» все предупреждения.
    Использование: /tribute_delete
    Доступ: лидер клана (и зам, если TRIBUTE_DELETE_ALLOW_DEPUTY = True).
    """
    uid = str(update.effective_user.id)
    users = load_user_data()
    u = users.get(uid)
    if not u or not u.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")

    cname = u["clan"]
    clans = load_clans()
    c = clans.get(cname)
    if not c:
        return await update.message.reply_text("❌ Клан не найден.")

    is_leader = (c.get("created_by") == uid)
    is_deputy = (c.get("deputy") == uid)

    if not is_leader and not (TRIBUTE_DELETE_ALLOW_DEPUTY and is_deputy):
        return await update.message.reply_text("⛔ Отключить дань может только лидер (или зам, если разрешено).")

    # Гарантируем структуру и обнуляем дань
    ensure_clan_tribute_struct(cname)
    trib = c.setdefault("tribute_cfg", {
        "period": None, "amount": 0, "period_key": None, "paid": {}, "warns": {}
    })

    # Отключаем дань и чистим все следы
    trib["period"] = None
    trib["amount"] = 0
    trib["period_key"] = None
    trib["paid"] = {}
    trib["warns"] = {}

    # Если в клане остался старый формат daily_tribute — тоже уберём
    if "daily_tribute" in c:
        c["daily_tribute"] = {}

    clans[cname] = c
    save_clans(clans)

    await update.message.reply_text("✅ Дань отключена. Все предупреждения прощены.")
    # Можно уведомить участников (по желанию):
    try:
        for mid in c.get("members", []):
            if mid == uid:
                continue
            try:
                await context.bot.send_message(int(mid), "ℹ️ В клане отключена дань. Все предупреждения обнулены.")
            except Exception:
                pass
    except Exception:
        pass

# === EXCHANGE (TRADE) 1↔1 ===
import asyncio, shlex, string, random
from telegram import InlineKeyboardMarkup, InlineKeyboardButton

TRADE_TIMEOUT = 15 * 60  # 15 минут
TRADE_LOCK = asyncio.Lock()
PENDING_TRADES: dict[str, dict] = {}  # trade_id -> trade

def _gen_trade_id(n=6) -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=n))

def _get_user_by_username(username: str):
    users = load_user_data()
    uname = username.lower()
    for u in users.values():
        if u.get("username", "").lower() == uname:
            return u
    return None

def _find_tank(name: str):
    # есть у тебя find_tank_by_name — если он подключён, используй его:
    try:
        return find_tank_by_name(name)
    except Exception:
        n = name.strip().lower()
        return next((t for t in tanks if t.get("name","").lower() == n), None)

async def cmd_trade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    me = get_user(uid)
    if not me:
        return await update.message.reply_text("⚠️ Сначала /tank.")

    # Разбор аргументов: /trade @user "мой танк" "его танк"
    if not context.args:
        return await update.message.reply_text(
            "Использование:\n"
            "<code>/trade @username \"Мой танк\" \"Его танк\"</code>",
            parse_mode="HTML"
        )

    try:
        # raw-текст, чтобы парсить кавычки
        text = update.message.text.split(maxsplit=1)[1]
        parts = shlex.split(text)
    except Exception:
        return await update.message.reply_text("❗ Укажите имена танков в кавычках. Пример:\n"
                                               "<code>/trade @nick \"Tiger I\" \"T-34\"</code>", parse_mode="HTML")

    if len(parts) != 3:
        return await update.message.reply_text("❗ Нужны три аргумента:\n"
                                               "<code>/trade @user \"Мой танк\" \"Его танк\"</code>",
                                               parse_mode="HTML")

    target_raw, my_tank_name, his_tank_name = parts
    if not target_raw.startswith("@"):
        return await update.message.reply_text("❗ Укажи @username получателя.")
    if target_raw[1:].lower() == (me.get("username","") or "").lower():
        return await update.message.reply_text("🙃 Нельзя меняться с самим собой.")

    other = _get_user_by_username(target_raw[1:])
    if not other:
        return await update.message.reply_text("❌ Пользователь не найден. Он должен хотя бы раз написать /tank.")

    # Поиск танков в пуле
    t_mine = _find_tank(my_tank_name)
    t_his  = _find_tank(his_tank_name)
    if not t_mine or not t_his:
        return await update.message.reply_text("❌ Один из танков не найден в пуле. Проверь названия.")

    # Проверки владения
    if t_mine["name"] not in me.get("collected", []):
        return await update.message.reply_text("❌ У тебя нет твоего танка.")
    if t_his["name"] not in other.get("collected", []):
        return await update.message.reply_text("❌ У второго игрока нет указанного танка.")

    # Запрет отдавать единственный танк этой редкости
    if not can_give_tank(me, t_mine["name"]):
        return await update.message.reply_text("🚫 Нельзя отдать: это единственный танк этой редкости у тебя.")
    if not can_give_tank(other, t_his["name"]):
        return await update.message.reply_text("🚫 Нельзя забрать: у второго игрока это единственный танк этой редкости.")

    trade_id = _gen_trade_id()
    PENDING_TRADES[trade_id] = {
        "id": trade_id,
        "from_id": uid,
        "to_id": other["user_id"],
        "from_name": me.get("username") or uid,
        "to_name": other.get("username") or other["user_id"],
        "give": t_mine["name"],      # что отдаёт инициатор
        "want": t_his["name"],       # что ждёт от второго
        "created": time.time(),
        "expires": time.time() + TRADE_TIMEOUT,
        "status": "pending",
        "origin_chat": update.effective_chat.id,
    }

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Принять", callback_data=f"trade_accept:{trade_id}"),
            InlineKeyboardButton("❌ Отклонить", callback_data=f"trade_decline:{trade_id}")
        ]
    ])
    msg_text = (
        f"🔁 Обмен танками #{trade_id}\n\n"
        f"От: @{PENDING_TRADES[trade_id]['from_name']} → @{PENDING_TRADES[trade_id]['to_name']}\n"
        f"Предложение: <b>{t_mine['name']}</b>\n"
        f"В обмен на: <b>{t_his['name']}</b>\n\n"
        f"Действует {TRADE_TIMEOUT // 60} мин."
    )

    # Сообщение инициатору (информируем)
    await update.message.reply_text(
        f"📨 Заявка на обмен отправлена @{other.get('username','?')}.\n"
        f"Ожидаем подтверждение.", reply_markup=None
    )

    # Отправка в ЛС получателю (если нельзя — в текущий чат)
    try:
        await context.bot.send_message(int(other["user_id"]), msg_text, parse_mode="HTML", reply_markup=kb)
    except Exception:
        # fallback — в чат, где вызвали
        await context.bot.send_message(update.effective_chat.id, msg_text, parse_mode="HTML", reply_markup=kb)

async def trade_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data  # trade_accept:ID | trade_decline:ID | trade_cancel:ID
    action, trade_id = data.split(":", 1)
    tr = PENDING_TRADES.get(trade_id)

    if not tr or tr.get("status") != "pending":
        try:
            await q.edit_message_text("⏳ Заявка неактуальна.")
        except Exception:
            pass
        return

    # истёк таймаут?
    if time.time() > tr["expires"]:
        tr["status"] = "expired"
        try:
            await q.edit_message_text("⏳ Время истекло. Заявка закрыта.")
        except Exception:
            pass
        return

    if action == "trade_decline":
        tr["status"] = "declined"
        try:
            await q.edit_message_text(f"❌ Обмен #{trade_id} отклонён.")
        except Exception:
            pass
        # уведомим инициатора
        try:
            await context.bot.send_message(int(tr["from_id"]), f"❌ @{tr['to_name']} отклонил обмен #{trade_id}.")
        except Exception:
            pass
        return

    if action == "trade_accept":
        # принимать может только адресат
        if str(q.from_user.id) != str(tr["to_id"]):
            return await q.answer("Это не вам адресовано.", show_alert=True)

        async with TRADE_LOCK:
            # пересчитываем актуальные данные прямо перед свопом
            a = get_user(tr["from_id"])
            b = get_user(tr["to_id"])
            if not a or not b:
                tr["status"] = "error"
                try: await q.edit_message_text("❌ Ошибка: профиль не найден.")
                except: pass
                return

            give = tr["give"]; want = tr["want"]
            if give not in a.get("collected", []) or want not in b.get("collected", []):
                tr["status"] = "error"
                try: await q.edit_message_text("❌ У одной из сторон больше нет нужного танка.")
                except: pass
                return

            # финальная проверка «единственный танк редкости»
            if not can_give_tank(a, give):
                tr["status"] = "error"
                try: await q.edit_message_text("🚫 Инициатор больше не может отдать свой танк.")
                except: pass
                return
            if not can_give_tank(b, want):
                tr["status"] = "error"
                try: await q.edit_message_text("🚫 Получатель больше не может отдать свой танк.")
                except: pass
                return

            # своп
            a["collected"].remove(give)
            b["collected"].append(give)

            b["collected"].remove(want)
            a["collected"].append(want)

            save_user(a["user_id"], a)
            save_user(b["user_id"], b)
            tr["status"] = "done"

        # UI
        try:
            await q.edit_message_text(
                f"✅ Обмен #{trade_id} завершён!\n"
                f"@{tr['from_name']} ⇄ @{tr['to_name']}\n"
                f"Получили: {tr['to_name']} — {tr['give']}, {tr['from_name']} — {tr['want']}"
            )
        except Exception:
            pass

        # уведомления
        try:
            await context.bot.send_message(int(tr["from_id"]),
                f"✅ Обмен завершён! Вы получили: {tr['want']}, отдали: {tr['give']}.")
        except Exception:
            pass
        try:
            await context.bot.send_message(int(tr["to_id"]),
                f"✅ Обмен завершён! Вы получили: {tr['give']}, отдали: {tr['want']}.")
        except Exception:
            pass

# (опционально) сборщик мусора просроченных заявок
async def trade_gc(app):
    while True:
        try:
            now = time.time()
            for tid, tr in list(PENDING_TRADES.items()):
                if tr.get("status") == "pending" and now > tr.get("expires", 0):
                    tr["status"] = "expired"
                    try:
                        await app.bot.send_message(int(tr["from_id"]),
                            f"⏳ Заявка на обмен #{tid} истекла.")
                    except Exception: pass
                    try:
                        await app.bot.send_message(int(tr["to_id"]),
                            f"⏳ Заявка на обмен #{tid} истекла.")
                    except Exception: pass
                    PENDING_TRADES.pop(tid, None)
        except Exception as e:
            print(f"[TRADE_GC ERROR] {e}")
        await asyncio.sleep(30)

# === MINING FARM ===
import time, math, random
from telegram import InlineKeyboardMarkup, InlineKeyboardButton

# Конфиг уровней/типов
MINER_TIERS = {
    "basic":   {"name": "Базовый",       "cost":  10_000,  "rate":  5,   "break_p": 0.060, "max_level": 5},
    "advanced":{"name": "Продвинутый",   "cost":  25_000,  "rate":  10,   "break_p": 0.050, "max_level": 6},
    "pro":     {"name": "Профессионал",  "cost": 50_000,  "rate":  20,  "break_p": 0.045, "max_level": 7},
    "quantum": {"name": "Квантовый",     "cost": 100_000, "rate": 100, "break_p": 0.040, "max_level": 8},
}
LEVEL_RATE_BONUS = 0.18         # +18% к доходу за уровень (кроме 1)
BREAK_REDUCE_PER_LEVEL = 0.08   # -8% относит. к шансу поломки за уровень (кроме 1)
REPAIR_COST_FACTOR = 0.35       # ремонт = 35% от цены добытчика
UPGRADE_COST_FACTOR = 0.55      # апгрейд = base_cost*0.55*текущий_уровень

def ensure_farm(user: dict) -> dict:
    farm = user.setdefault("mining", {
        "miners": [],          # [{id,tier,level,broken}]
        "next_id": 1,
        "last_ts": time.time(),
        "balance": 0.0
    })
    if "last_ts" not in farm:
        farm["last_ts"] = time.time()
    if "balance" not in farm:
        farm["balance"] = 0.0
    if "next_id" not in farm:
        farm["next_id"] = 1
    if "miners" not in farm:
        farm["miners"] = []
    return farm

def _miner_rate(miner: dict) -> float:
    """Доход в час (points/hour) с учётом уровня."""
    t = MINER_TIERS.get(miner["tier"], {})
    base = float(t.get("rate", 0))
    lvl = max(1, int(miner.get("level", 1)))
    return base * (1.0 + LEVEL_RATE_BONUS * (lvl - 1))

def _miner_break_p_per_hour(miner: dict) -> float:
    t = MINER_TIERS.get(miner["tier"], {})
    base = float(t.get("break_p", 0.05))
    lvl = max(1, int(miner.get("level", 1)))
    # уменьшаем риск поломки с уровнем
    p = base * ((1.0 - BREAK_REDUCE_PER_LEVEL) ** (lvl - 1))
    return max(0.001, min(0.50, p))  # от 0.1% до 50% / час

def _repair_cost(miner: dict) -> int:
    t = MINER_TIERS.get(miner["tier"], {})
    base = int(t.get("cost", 0))
    return max(1, int(base * REPAIR_COST_FACTOR))

def _upgrade_cost(miner: dict) -> int:
    t = MINER_TIERS.get(miner["tier"], {})
    base = int(t.get("cost", 0))
    lvl = max(1, int(miner.get("level", 1)))
    return max(1, int(base * UPGRADE_COST_FACTOR * lvl))

def _tier_label(tkey: str) -> str:
    meta = MINER_TIERS.get(tkey, {})
    return f"{meta.get('name','?')}"

def _simulate_break(now_hours: float, per_hour_p: float) -> bool:
    """Смоделировать: сломался ли за now_hours часов (бернулли по часам + хвост)."""
    if now_hours <= 0 or per_hour_p <= 0:
        return False
    # интегральная вероятность: 1 - (1-p)^t
    p_total = 1.0 - ((1.0 - per_hour_p) ** now_hours)
    return random.random() < p_total

def apply_mining_tick(user: dict) -> tuple[int, list]:
    """Начисляет доход за прошедшее время, помечает поломки. Возврат: (начислено_в_баланс, list сломанных id)."""
    farm = ensure_farm(user)
    now = time.time()
    dt = max(0.0, now - float(farm.get("last_ts", now)))
    if dt < 1.0:
        farm["last_ts"] = now
        return 0, []

    hours = dt / 3600.0
    added = 0.0
    broken_now = []

    # клановые/предметные бонусы к добыче (по желанию)
    bonus_mult = 1.0
    try:
        # пример: territory "raid_team_mult" можно трактовать как +X% к добыче
        bonus_mult *= (1.0 + get_clan_bonuses(user["user_id"]).get("raid_team_mult", 0.0))
    except Exception:
        pass

    for miner in farm["miners"]:
        if miner.get("broken"):
            continue
        rate_h = _miner_rate(miner) * bonus_mult

        # Смоделируем поломку за период и, если случилась, считаем, что сломался в равномерный момент
        p_h = _miner_break_p_per_hour(miner)
        broke = _simulate_break(hours, p_h)

        work_hours = hours
        if broke:
            # случайный момент поломки внутри интервала
            work_hours = random.random() * hours
            miner["broken"] = True
            broken_now.append(miner["id"])

        added += rate_h * work_hours

    farm["balance"] = float(farm.get("balance", 0.0)) + added
    farm["last_ts"] = now
    return int(added), broken_now

def _farm_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("💰 Собрать", callback_data="mining:collect"),
            InlineKeyboardButton("🛠 Починить всё", callback_data="mining:repair_all"),
        ],
        [
            InlineKeyboardButton("🛒 Базовый", callback_data="mining:buy:basic"),
            InlineKeyboardButton("🛒 Продвинутый", callback_data="mining:buy:advanced"),
        ],
        [
            InlineKeyboardButton("🛒 Про", callback_data="mining:buy:pro"),
            InlineKeyboardButton("🛒 Квантовый", callback_data="mining:buy:quantum"),
        ],
    ])

async def cmd_mining(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")

    farm = ensure_farm(user)
    added, broken_list = apply_mining_tick(user)
    save_user(uid, user)

    miners = farm["miners"]
    total_rate = sum(_miner_rate(m) for m in miners if not m.get("broken"))
    broken_cnt = sum(1 for m in miners if m.get("broken"))
    lines = [
        "⛏ <b>Майнинг‑ферма</b>",
        f"💼 Баланс фермы: <b>{int(farm['balance'])}</b>",
        f"⚙️ Активных майнеров: <b>{len(miners)-broken_cnt}</b> / {len(miners)}",
        f"🚀 Доход в час: <b>{int(total_rate)}</b>",
    ]
    if added > 0:
        lines.append(f"➕ Начислено за сессию: <b>{added}</b>")
    if broken_list:
        lines.append(f"❗ Сломалось: {len(broken_list)} шт. Используйте починку.")

    if miners:
        lines.append("\nСостав:")
        for m in sorted(miners, key=lambda x: (x["tier"], x["id"])):
            lab = _tier_label(m["tier"])
            st = "🟥 сломан" if m.get("broken") else "🟩 ok"
            lines.append(f"• #{m['id']} — {lab} (lvl {m['level']}) — {st} — {int(_miner_rate(m))}/ч")
        lines.append("\nПодсказки:")
        lines.append("• <code>/miner_buy &lt;тип&gt;</code> — купить (basic/advanced/pro/quantum)")
        lines.append("• <code>/miner_upgrade &lt;id&gt;</code> — апгрейд майнера")
        lines.append("• <code>/miner_repair &lt;id|all&gt;</code> — ремонт")
        lines.append("• <code>/miner_collect</code> — перевести баланс в баллы")

    await update.message.reply_text("\n".join(lines), parse_mode="HTML", reply_markup=_farm_keyboard())

async def cmd_miner_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    if not context.args:
        return await update.message.reply_text("Использование: /miner_buy <basic|advanced|pro|quantum>")

    tier = context.args[0].lower()
    if tier not in MINER_TIERS:
        return await update.message.reply_text("❌ Неизвестный тип. Доступно: basic, advanced, pro, quantum.")

    farm = ensure_farm(user)
    cost = MINER_TIERS[tier]["cost"]
    if user.get("points", 0) < cost:
        return await update.message.reply_text(f"💸 Нужно {cost} баллов.")

    user["points"] -= cost
    miner = {"id": farm["next_id"], "tier": tier, "level": 1, "broken": False}
    farm["miners"].append(miner)
    farm["next_id"] += 1
    save_user(uid, user)

    await update.message.reply_text(
        f"✅ Куплен майнер: {_tier_label(tier)} (#{miner['id']}). Доход: {int(_miner_rate(miner))}/ч",
        parse_mode="HTML"
    )

async def cmd_miner_collect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    farm = ensure_farm(user)
    added, _ = apply_mining_tick(user)
    amt = int(farm["balance"])
    if amt <= 0:
        save_user(uid, user)
        return await update.message.reply_text("👜 На ферме пусто.")
    user["points"] = user.get("points", 0) + amt
    farm["balance"] = 0
    save_user(uid, user)
    await update.message.reply_text(f"💰 Забрано с фермы: <b>{amt}</b> баллов.", parse_mode="HTML")

async def cmd_miner_repair(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    farm = ensure_farm(user)
    miners = farm["miners"]

    if not context.args:
        return await update.message.reply_text("Использование: /miner_repair <id|all>")

    arg = context.args[0].lower()
    if arg == "all":
        to_fix = [m for m in miners if m.get("broken")]
        total = sum(_repair_cost(m) for m in to_fix)
        if not to_fix:
            return await update.message.reply_text("🟩 Нет сломанных майнеров.")
        if user.get("points", 0) < total:
            return await update.message.reply_text(f"💸 Нужно {total} баллов на ремонт всего.")
        user["points"] -= total
        for m in to_fix:
            m["broken"] = False
        save_user(uid, user)
        return await update.message.reply_text(f"🛠 Починено: {len(to_fix)} шт. Списано: {total}.")

    # repair by id
    if not arg.isdigit():
        return await update.message.reply_text("❗ Введите id или all.")
    mid = int(arg)
    m = next((x for x in miners if x["id"] == mid), None)
    if not m:
        return await update.message.reply_text("❌ Майнер не найден.")
    if not m.get("broken"):
        return await update.message.reply_text("🟩 Этот майнер уже работает.")
    cost = _repair_cost(m)
    if user.get("points", 0) < cost:
        return await update.message.reply_text(f"💸 На ремонт нужно {cost} баллов.")
    user["points"] -= cost
    m["broken"] = False
    save_user(uid, user)
    await update.message.reply_text(f"🛠 Починен майнер #{mid}. Списано: {cost}.")

async def cmd_miner_upgrade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Использование: /miner_upgrade <id>")

    mid = int(context.args[0])
    farm = ensure_farm(user)
    m = next((x for x in farm["miners"] if x["id"] == mid), None)
    if not m:
        return await update.message.reply_text("❌ Майнер не найден.")
    meta = MINER_TIERS.get(m["tier"], {})
    max_lvl = meta.get("max_level", 5)
    if m["level"] >= max_lvl:
        return await update.message.reply_text("🔝 Достигнут максимальный уровень.")
    if m.get("broken"):
        return await update.message.reply_text("🛠 Сначала почините майнер.")

    cost = _upgrade_cost(m)
    if user.get("points", 0) < cost:
        return await update.message.reply_text(f"💸 На апгрейд нужно {cost} баллов.")
    user["points"] -= cost
    before = int(_miner_rate(m))
    m["level"] += 1
    after = int(_miner_rate(m))
    save_user(uid, user)
    await update.message.reply_text(
        f"⬆️ Майнер #{mid} улучшен до lvl {m['level']}.\n"
        f"Доход: {before}/ч → {after}/ч\n"
        f"Списано: {cost}",
        parse_mode="HTML"
    )

# Инлайн‑кнопки (/mining)
async def mining_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = str(q.from_user.id)
    user = get_user(uid)
    if not user:
        return await q.edit_message_text("⚠️ Сначала /tank.")

    data = q.data  # mining:collect | mining:repair_all | mining:buy:tier
    if data == "mining:collect":
        farm = ensure_farm(user)
        added, _ = apply_mining_tick(user)
        amt = int(farm["balance"])
        if amt <= 0:
            save_user(uid, user)
            try:
                await q.edit_message_text("👜 На ферме пусто.")
            except Exception:
                await context.bot.send_message(q.message.chat.id, "👜 На ферме пусто.")
            return
        user["points"] = user.get("points", 0) + amt
        farm["balance"] = 0
        save_user(uid, user)
        txt = f"💰 Забрано с фермы: <b>{amt}</b> баллов."
        try:
            await q.edit_message_text(txt, parse_mode="HTML")
        except Exception:
            await context.bot.send_message(q.message.chat.id, txt, parse_mode="HTML")
        return

    if data == "mining:repair_all":
        farm = ensure_farm(user)
        to_fix = [m for m in farm["miners"] if m.get("broken")]
        if not to_fix:
            return await q.edit_message_text("🟩 Нет сломанных майнеров.")
        total = sum(_repair_cost(m) for m in to_fix)
        if user.get("points", 0) < total:
            return await q.edit_message_text(f"💸 Нужно {total} баллов.")
        user["points"] -= total
        for m in to_fix:
            m["broken"] = False
        save_user(uid, user)
        return await q.edit_message_text(f"🛠 Починено: {len(to_fix)} шт. Списано: {total}.")

    if data.startswith("mining:buy:"):
        tier = data.split(":")[2]
        context.args = [tier]
        # переиспользуем логику команды
        dummy = type("D", (), {"effective_user": q.from_user, "message": q.message})
        await cmd_miner_buy(dummy, context)
        return

# === Boss extras ===
BOSS_EXTRA_ATTACK_CHANCE = 0.4      # 10% шанс на повторную атаку сразу же
BOSS_EXTRA_ATTACK_MAX_CHAIN = 1      # максимум повторов за один вызов (1 = одна доп. атака)

BOSS_STEAL_TANK_CHANCE   = 0.2     # 0.5% шанс украсть танк у атакующего
BOSS_STEAL_POINTS_CHANCE = 0.2     # 0.5% шанс украсть баллы у атакующего
BOSS_STEAL_POINTS_PCT    = 0.1      # сколько баллов крадём ~3% от баланса
BOSS_STEAL_POINTS_MIN    = 5         # минимум кражи
BOSS_STEAL_POINTS_MAX    = 30000     # максимум кражи

def boss_try_steal_from_user(user: dict) -> tuple[list[str], bool]:
    """
    Возвращает (messages[], changed). Может 'украсть' 1 случайный танк и/или немного баллов.
    """
    msgs = []
    changed = False

    # Танки
    try:
        if random.random() < BOSS_STEAL_TANK_CHANCE:
            coll = user.get("collected", [])
            if coll:
                stolen = random.choice(coll)
                coll.remove(stolen)
                msgs.append(f"🧨 Босс похитил ваш танк: <b>{h(stolen)}</b>!")
                changed = True
                boss_loot_add_stolen(stolen, user["user_id"])
    except Exception:
        pass

    # Баллы
    try:
        if random.random() < BOSS_STEAL_POINTS_CHANCE:
            pts = int(user.get("points", 0))
            if pts > 0:
                take = int(max(BOSS_STEAL_POINTS_MIN,
                               min(BOSS_STEAL_POINTS_MAX, pts * BOSS_STEAL_POINTS_PCT)))
                if take > 0:
                    user["points"] = pts - take
                    msgs.append(f"💸 Босс забрал <b>{take}</b> баллов!")
                    changed = True
    except Exception:
        pass

    return msgs, changed

# === CLAN LEAGUE v2 ===
LEAGUE_FILE = "league_war.json"

# Длительность и формат
LEAGUE_BRACKET_SIZE = 4                 # кланов в одной группе
LEAGUE_WAR_DURATION = 2 * 24 * 3600     # 2 суток бой
LEAGUE_WAR_PAUSE    = 2 * 3600          # пауза между войнами (2 часа)
LEAGUE_MIN_CLANS    = 4

# Лимит участников клана по умолчанию (при создании)
CLAN_DEFAULT_MAX_MEMBERS = 30           # можно поставить 25

# Медали за активности (вес 1 = 1 HP клана)
LEAGUE_MEDALS = {
    "tank_open":   1,
    "boss_hit":    1,
    "pass_mission":1,
    "duel_win":    1,
    "raid_hit":    1,   # НОВОЕ: удар команды по Титану
}

# Дневные лимиты по медалям
LEAGUE_DUEL_DAILY_CAP = 5
LEAGUE_RAID_HIT_DAILY_CAP = 5

# ХР лиги по местам (на группу из 4 кланов)
LEAGUE_XP_PLACEMENT_4 = [120, 70, -80, -130]

# Смягчение отрицательных ХР для 3/4 места:
# за каждые N медалей клан уменьшает штраф на REDUCE_XP (но не ниже 0)
LEAGUE_NEG_REDUCE_EVERY_MEDALS = 50
LEAGUE_NEG_REDUCE_XP           = 10

# Награда участникам: баллы за каждую медаль (случайно в диапазоне) × множитель места
LEAGUE_USER_POINTS_PER_MEDAL_MIN = 100
LEAGUE_USER_POINTS_PER_MEDAL_MAX = 200
LEAGUE_PLACE_MULT = [1.4, 1.2, 1.0, 0.7]

# Лиги (пороги ХР)
LEAGUE_TIERS = [
    {"xp": 3000, "name": "💠 Бриллиант",     "bonus": {"boss_dmg_mult": 0.06, "bp_xp_mult": 0.06, "duel_dmg_mult": 0.05, "bank_rate_add": 0.02, "slots_pair_bonus": 0.02}},
    {"xp": 2600, "name": "🥇 Золото |",      "bonus": {"boss_dmg_mult": 0.05, "bp_xp_mult": 0.05, "duel_dmg_mult": 0.04, "bank_rate_add": 0.015, "slots_pair_bonus": 0.015}},
    {"xp": 2200, "name": "🥇 Золото ||",     "bonus": {"boss_dmg_mult": 0.045,"bp_xp_mult": 0.045,"duel_dmg_mult": 0.035,"bank_rate_add": 0.013, "slots_pair_bonus": 0.013}},
    {"xp": 1800, "name": "🥇 Золото |||",    "bonus": {"boss_dmg_mult": 0.04, "bp_xp_mult": 0.04, "duel_dmg_mult": 0.03, "bank_rate_add": 0.01,  "slots_pair_bonus": 0.01}},
    {"xp": 1500, "name": "🥈 Серебро |",     "bonus": {"boss_dmg_mult": 0.03, "bp_xp_mult": 0.03, "duel_dmg_mult": 0.02, "bank_rate_add": 0.008, "slots_pair_bonus": 0.008}},
    {"xp": 1200, "name": "🥈 Серебро ||",    "bonus": {"boss_dmg_mult": 0.025,"bp_xp_mult": 0.025,"duel_dmg_mult": 0.015,"bank_rate_add": 0.006, "slots_pair_bonus": 0.006}},
    {"xp": 1000, "name": "🥈 Серебро |||",   "bonus": {"boss_dmg_mult": 0.02, "bp_xp_mult": 0.02, "duel_dmg_mult": 0.01, "bank_rate_add": 0.005, "slots_pair_bonus": 0.005}},
    {"xp": 700,  "name": "🥉 Бронза |",      "bonus": {"boss_dmg_mult": 0.015,"bp_xp_mult": 0.015,"duel_dmg_mult": 0.01, "bank_rate_add": 0.004, "slots_pair_bonus": 0.004}},
    {"xp": 450,  "name": "🥉 Бронза ||",     "bonus": {"boss_dmg_mult": 0.01, "bp_xp_mult": 0.01, "duel_dmg_mult": 0.008,"bank_rate_add": 0.003, "slots_pair_bonus": 0.003}},
    {"xp": 200,  "name": "🥉 Бронза |||",    "bonus": {"boss_dmg_mult": 0.008,"bp_xp_mult": 0.008,"duel_dmg_mult": 0.005,"bank_rate_add": 0.002, "slots_pair_bonus": 0.002}},
    {"xp": 0,    "name": "— Новички",       "bonus": {"boss_dmg_mult": 0.0,  "bp_xp_mult": 0.0,  "duel_dmg_mult": 0.0,  "bank_rate_add": 0.0,   "slots_pair_bonus": 0.0}},
]

def load_league():
    d = load_file(LEAGUE_FILE)
    if not d:
        d = {"war_id": 0, "start_ts": 0, "end_ts": 0, "groups": [], "duel_day": {}, "raid_day": {}}
        save_file(LEAGUE_FILE, d)
    d.setdefault("groups", [])
    d.setdefault("duel_day", {})
    d.setdefault("raid_day", {})
    return d

def save_league(d): save_file(LEAGUE_FILE, d)

def ensure_clan_league(cname: str):
    clans = load_clans()
    c = clans.get(cname)
    if not c: return
    c.setdefault("league", {"xp": 0})
    save_clans(clans)

def league_tier_for_xp(xp: int) -> dict:
    for t in LEAGUE_TIERS:
        if xp >= t["xp"]:
            return t
    return LEAGUE_TIERS[-1]

def get_clan_league_xp(cname: str) -> int:
    return int(load_clans().get(cname, {}).get("league", {}).get("xp", 0))

def get_league_bonuses(cname: str) -> dict:
    return league_tier_for_xp(get_clan_league_xp(cname)).get("bonus", {}).copy()

def _all_clans_sorted_by_tier():
    C = load_clans()
    pairs = []
    for name, data in C.items():
        ensure_clan_league(name)
        xp = int(data.get("league", {}).get("xp", 0))
        tier_idx = next((i for i, t in enumerate(LEAGUE_TIERS) if xp >= t["xp"]), len(LEAGUE_TIERS)-1)
        pairs.append((name, tier_idx, xp))
    # сортируем: по tier_idx убыв., внутри по xp убыв.
    pairs.sort(key=lambda x: (-x[1], -x[2], x[0].lower()))
    return pairs

def league_build_groups_by_tier() -> list:
    pairs = _all_clans_sorted_by_tier()
    if len(pairs) < LEAGUE_MIN_CLANS:
        return []
    groups = []
    i = 0
    while i < len(pairs):
        bucket_tier = pairs[i][1]
        bucket = []
        # собираем из того же tier; если мало — позволяем соседний tier (±1)
        j = i
        while j < len(pairs) and len(bucket) < LEAGUE_BRACKET_SIZE:
            name, tier_idx, _ = pairs[j]
            if tier_idx in (bucket_tier, bucket_tier-1, bucket_tier+1):
                bucket.append(name)
            j += 1
        if len(bucket) >= LEAGUE_BRACKET_SIZE:
            groups.append(bucket[:LEAGUE_BRACKET_SIZE])
        i = j
    return groups

def league_start_new_war() -> dict:
    g = league_build_groups_by_tier()
    st = load_league()
    if not g:
        # планируем следующую проверку через паузу
        st.update({"groups": [], "start_ts": 0, "end_ts": time.time() + LEAGUE_WAR_PAUSE})
        save_league(st)
        return st
    now = time.time()
    state = {
        "war_id": int(st.get("war_id", 0)) + 1,
        "start_ts": now,
        "end_ts": now + LEAGUE_WAR_DURATION,
        "groups": [
            {"clans": clans, "medals": {c: 0 for c in clans}, "contrib": {c: {} for c in clans}}
            for clans in g
        ],
        "duel_day": {},
        "raid_day": {},
    }
    save_league(state)
    return state

def league_is_active() -> bool:
    st = load_league()
    return bool(st.get("groups")) and time.time() < float(st.get("end_ts", 0))

def _find_group(state: dict, clan: str):
    for grp in state.get("groups", []):
        if clan in grp.get("clans", []):
            return grp
    return None

def _day_key_utc():
    import time
    return time.strftime("%Y%m%d", time.gmtime())

def league_award(uid: str, action: str, amount: int = 1):
    user = get_user(uid)
    if not user: return
    clan = (user or {}).get("clan")
    if not clan: return
    st = load_league()
    if not st.get("groups") or time.time() >= st.get("end_ts", 0):
        return
    grp = _find_group(st, clan)
    if not grp:
        return

    # лимиты
    if action == "duel_win":
        dd = st.setdefault("duel_day", {})
        rec = dd.get(uid, {"day": _day_key_utc(), "count": 0})
        if rec["day"] != _day_key_utc():
            rec = {"day": _day_key_utc(), "count": 0}
        if rec["count"] >= LEAGUE_DUEL_DAILY_CAP:
            save_league(st); return
        rec["count"] += 1; dd[uid] = rec
    if action == "raid_hit":
        rd = st.setdefault("raid_day", {})
        rec = rd.get(uid, {"day": _day_key_utc(), "count": 0})
        if rec["day"] != _day_key_utc():
            rec = {"day": _day_key_utc(), "count": 0}
        if rec["count"] >= LEAGUE_RAID_HIT_DAILY_CAP:
            save_league(st); return
        rec["count"] += 1; rd[uid] = rec

    val = LEAGUE_MEDALS.get(action, 1) * max(1, int(amount))
    grp["medals"][clan] = int(grp["medals"].get(clan, 0)) + val
    contrib = grp["contrib"].setdefault(clan, {})
    contrib[uid] = int(contrib.get(uid, 0)) + val
    save_league(st)

def _reduce_negative_by_medals(base_penalty: int, medals: int) -> int:
    if base_penalty >= 0: return base_penalty
    steps = medals // LEAGUE_NEG_REDUCE_EVERY_MEDALS
    reduced = base_penalty + steps * LEAGUE_NEG_REDUCE_XP
    return min(0, reduced)  # не уходим в плюс

def league_finalize_and_reward(app=None):
    st = load_league()
    if not st.get("groups"): return False

    # начислим ХР лиги по группам
    C = load_clans()
    for grp in st["groups"]:
        clans = grp.get("clans", [])
        medals = grp.get("medals", {})
        ranks = sorted(clans, key=lambda c: medals.get(c, 0), reverse=True)
        N = len(ranks)
        xp_delta = LEAGUE_XP_PLACEMENT_4[:N] if N == 4 else [120, 70, -80, -130][:N]

        for idx, cname in enumerate(ranks):
            ensure_clan_league(cname)
            delta = xp_delta[idx]
            # смягчение для 3/4 места
            if delta < 0:
                delta = _reduce_negative_by_medals(delta, medals.get(cname, 0))
            C[cname]["league"]["xp"] = int(C[cname]["league"].get("xp", 0)) + delta
    save_clans(C)

    # Награды участникам
    users = load_user_data()
    for grp in st["groups"]:
        clans = grp.get("clans", [])
        medals = grp.get("medals", {})
        ranks = sorted(clans, key=lambda c: medals.get(c, 0), reverse=True)
        for pos, cname in enumerate(ranks):
            mult = LEAGUE_PLACE_MULT[pos] if pos < len(LEAGUE_PLACE_MULT) else 1.0
            contrib = grp.get("contrib", {}).get(cname, {})
            for uid, m in contrib.items():
                u = users.get(uid)
                if not u: continue
                per_medal = random.randint(LEAGUE_USER_POINTS_PER_MEDAL_MIN, LEAGUE_USER_POINTS_PER_MEDAL_MAX)
                pts = int(m * per_medal * mult)
                if pts <= 0: continue
                u["points"] = u.get("points", 0) + pts
                users[uid] = u
                if app:
                    try:
                        asyncio.create_task(app.bot.send_message(int(uid),
                            f"🏅 Награда за войну Лиги: +{pts} баллов (ваш вклад: {m} медалей, место: {pos+1})"))
                    except Exception: pass
    save_user_data(users)

    # Итоги по всем группам
    try:
        text = ["🏁 <b>Итоги войн Лиги</b>:"]
        for gi, grp in enumerate(st["groups"], 1):
            clans = grp.get("clans", [])
            medals = grp.get("medals", {})
            ranks = sorted(clans, key=lambda c: medals.get(c, 0), reverse=True)
            text.append(f"\n<b>Группа {gi}</b>")
            for i, cname in enumerate(ranks, 1):
                # найдём начисленное значение (с учётом смягчения)
                base = LEAGUE_XP_PLACEMENT_4[i-1] if i-1 < len(LEAGUE_XP_PLACEMENT_4) else 0
                delta = _reduce_negative_by_medals(base, medals.get(cname, 0))
                sgn = "+" if delta >= 0 else ""
                text.append(f"{i}. <b>{h(cname)}</b> — 🏅{medals.get(cname,0)} (ХР лиги {sgn}{delta})")
        msg = "\n".join(text)
        if app:
            for cid in load_boss_chats():
                try: asyncio.create_task(app.bot.send_message(int(cid), msg, parse_mode="HTML"))
                except Exception: pass
    except Exception as e:
        print(f"[LEAGUE RESULT BROADCAST] {e}")

    # сброс и пауза
    st.update({"groups": [], "start_ts": 0, "end_ts": time.time() + LEAGUE_WAR_PAUSE, "duel_day": {}, "raid_day": {}})
    save_league(st)
    return True

async def league_war_watcher(app):
    print("[LEAGUE] watcher started")
    while True:
        try:
            st = load_league()
            now = time.time()
            if st.get("groups") and now >= st.get("end_ts", 0):
                league_finalize_and_reward(app)
            st = load_league()
            if not st.get("groups") and now >= st.get("end_ts", 0):
                st = league_start_new_war()
                if st.get("groups"):
                    txt = "⚔️ <b>Новая война Лиги!</b>\nИдет деление на группы по уровню лиги.\nДлительность: 48 ч.\nМедали: /tank, удар по Боссу, миссии БП, победы в дуэлях (5/д) и удары по Титану (5/д)."
                    for cid in load_boss_chats():
                        try: await app.bot.send_message(int(cid), txt, parse_mode="HTML")
                        except Exception: pass
        except Exception as e:
            print(f"[LEAGUE WATCHER ERROR] {e}")
        await asyncio.sleep(15)

async def cmd_league(update: Update, context: ContextTypes.DEFAULT_TYPE):
    st = load_league()
    if not st.get("groups"):
        wait = max(0, int(st.get("end_ts", 0) - time.time()))
        txt = "🕒 Война Лиги не идёт."
        if wait > 0: txt += f"\nСледующий набор через: {str(timedelta(seconds=wait))}"
        return await update.message.reply_text(txt)

    uid = str(update.effective_user.id)
    my_clan = (get_user(uid) or {}).get("clan")
    # выберем группу пользователя или первую
    grp = None
    if my_clan:
        grp = _find_group(st, my_clan)
    if not grp:
        grp = st["groups"][0]

    left = max(0, int(st["end_ts"] - time.time()))
    ranks = sorted(grp["clans"], key=lambda c: grp["medals"].get(c, 0), reverse=True)
    lines = [f"⚔️ <b>Война Лиги</b> • Осталось: <b>{str(timedelta(seconds=left))}</b>\n"]
    for i, cname in enumerate(ranks, 1):
        lines.append(f"{i}. <b>{h(cname)}</b> — 🏅 {grp['medals'].get(cname,0)}")
    # Топ вклада для клана пользователя
    if my_clan and my_clan in grp["clans"]:
        contrib = grp.get("contrib", {}).get(my_clan, {})
        if contrib:
            users = load_user_data()
            top = sorted(contrib.items(), key=lambda x: x[1], reverse=True)[:10]
            if top:
                lines.append(f"\n👥 Топ вклада: {h(my_clan)}")
                for i, (u, m) in enumerate(top, 1):
                    uname = users.get(u, {}).get("username", "??")
                    lines.append(f"{i}. {at_no_mention(uname)} — 🏅{m}")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

async def cmd_league_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    C = load_clans()
    pairs = [(name, int(data.get("league", {}).get("xp", 0))) for name, data in C.items()]
    pairs.sort(key=lambda x: x[1], reverse=True)
    txt = "🏆 <b>Топ кланов по Лиге</b>:\n\n"
    for i, (name, xp) in enumerate(pairs[:30], 1):
        t = league_tier_for_xp(xp)["name"]
        txt += f"{i}. <b>{h(name)}</b> — {xp} ХР • {t}\n"
    await update.message.reply_text(txt, parse_mode="HTML")

async def cmd_league_my(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    if not u or not u.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")
    clan = u["clan"]
    st = load_league()
    grp = _find_group(st, clan) if st.get("groups") else None
    my = (grp.get("contrib", {}).get(clan, {}).get(uid, 0) if grp else 0)
    xp = get_clan_league_xp(clan)
    tier = league_tier_for_xp(xp)["name"]
    await update.message.reply_text(
        f"🏅 Ваш вклад: <b>{my}</b>\n"
        f"🏰 Клан: <b>{h(clan)}</b>\n"
        f"📈 ХР лиги: <b>{xp}</b>\n"
        f"🏆 Лига: {tier}",
        parse_mode="HTML"
    )

# Алиасы под твои названия
async def cmd_clan_liga(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clans = load_clans()
    if context.args:
        name = " ".join(context.args)
        if name not in clans:
            return await update.message.reply_text("❌ Клан не найден.")
        cname = name
    else:
        u = get_user(str(update.effective_user.id))
        cname = (u or {}).get("clan")
        if not cname:
            return await update.message.reply_text("❌ Укажите название клана: /clan_liga <название>")
    ensure_clan_league(cname)
    xp = get_clan_league_xp(cname)
    tier = league_tier_for_xp(xp)["name"]
    # прогресс до следующей
    nxt = [t for t in LEAGUE_TIERS if t["xp"] > xp]
    if nxt:
        target = min(nxt, key=lambda t: t["xp"])
        need = target["xp"] - xp
        prog = f"до <b>{target['name']}</b>: <b>+{need}</b>"
    else:
        prog = "максимум"
    await update.message.reply_text(
        f"🏆 Лига клана <b>{h(cname)}</b>: {tier}\n"
        f"📈 ХР: <b>{xp}</b> • {prog}",
        parse_mode="HTML"
    )

async def cmd_top_liga(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await cmd_league_top(update, context)



# === CLAN RENAME CONFIG ===
CLAN_RENAME_COST = 10000                # стоимость в баллах из клан-банка (0 = бесплатно)
CLAN_RENAME_COOLDOWN = 7 * 24 * 3600  # КД на переименование (7 дней). 0 = без КД
CLAN_RENAME_ALLOW_DEPUTY = False    # разрешить ли заму переименовывать
CLAN_NAME_MIN = 2
CLAN_NAME_MAX = 24

def _clan_name_valid(name: str) -> tuple[bool, str]:
    if not name or not isinstance(name, str):
        return False, "Название пустое."
    n = name.strip()
    if len(n) < CLAN_NAME_MIN or len(n) > CLAN_NAME_MAX:
        return False, f"Длина названия должна быть {CLAN_NAME_MIN}..{CLAN_NAME_MAX} символов."
    # запретим только управ. символы/переводы строк
    if any(ch in n for ch in ["\n", "\r", "\t"]):
        return False, "Недопустимые символы в названии."
    return True, ""

def _league_rename_clan(old: str, new: str):
    try:
        st = load_league()
    except Exception:
        return
    changed = False
    # список участников
    if old in st.get("clans", []):
        st["clans"] = [new if c == old else c for c in st["clans"]]
        changed = True
    # словарь медалей
    if "medals" in st and old in st["medals"]:
        st["medals"][new] = st["medals"].pop(old)
        changed = True
    # словарь вкладов
    if "contrib" in st and old in st["contrib"]:
        st["contrib"][new] = st["contrib"].pop(old)
        changed = True
    if changed:
        save_league(st)

def _territories_rename_owner(old: str, new: str):
    try:
        terr = load_terr()
    except Exception:
        return
    changed = False
    for t in terr.get("territories", {}).values():
        if t.get("owner") == old:
            t["owner"] = new
            changed = True
    if changed:
        save_terr(terr)

def rename_clan_everywhere(old: str, new: str) -> tuple[bool, str]:
    """Основная операция переименования."""
    clans = load_clans()
    if old not in clans:
        return False, "Клан не найден."
    if new in clans:
        return False, "Клан с таким названием уже существует."

    data = clans.pop(old)
    clans[new] = data
    save_clans(clans)

    # пользователи
    users = load_user_data()
    for uid, u in users.items():
        if u.get("clan") == old:
            u["clan"] = new
            users[uid] = u
    save_user_data(users)

    # территории
    _territories_rename_owner(old, new)
    # война лиги
    _league_rename_clan(old, new)

    return True, ""

async def cmd_clan_rename(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    users = load_user_data()
    clans = load_clans()
    u = users.get(uid)

    if not u or not u.get("clan"):
        return await update.message.reply_text("❌ Вы не в клане.")

    old = u["clan"]
    c = clans.get(old)
    if not c:
        return await update.message.reply_text("❌ Клан не найден.")

    is_leader = (c.get("created_by") == uid)
    is_deputy = (c.get("deputy") == uid)
    if not is_leader and not (CLAN_RENAME_ALLOW_DEPUTY and is_deputy):
        return await update.message.reply_text("⛔ Переименовать клан может только лидер.")

    if not context.args:
        return await update.message.reply_text(
            f"✏️ Использование: <code>/clan_rename НовоеНазвание</code>\n"
            f"Ограничения: {CLAN_NAME_MIN}..{CLAN_NAME_MAX} символов",
            parse_mode="HTML"
        )

    new = " ".join(context.args).strip()
    ok, msg = _clan_name_valid(new)
    if not ok:
        return await update.message.reply_text(f"❌ {msg}")
    if new == old:
        return await update.message.reply_text("ℹ️ Название не изменилось.")

    # КД
    now = time.time()
    if CLAN_RENAME_COOLDOWN > 0:
        last = int(c.get("renamed_at", 0))
        if now - last < CLAN_RENAME_COOLDOWN:
            left = int(CLAN_RENAME_COOLDOWN - (now - last))
            return await update.message.reply_text(
                f"⏳ Переименование доступно через: <b>{str(timedelta(seconds=left))}</b>",
                parse_mode="HTML"
            )

    # Стоимость
    cost = int(CLAN_RENAME_COST)
    if cost > 0 and c.get("bank", 0) < cost:
        return await update.message.reply_text(f"💳 Недостаточно средств в клан-банке. Нужно {cost}.")

    if new in clans:
        return await update.message.reply_text("🚫 Клан с таким названием уже существует.")

    # Списываем из банка (если нужно)
    if cost > 0:
        c["bank"] = int(c.get("bank", 0)) - cost
        clans[old] = c
        save_clans(clans)

    # Переименовываем во всех местах
    ok2, err2 = rename_clan_everywhere(old, new)
    if not ok2:
        # откат списания, если что-то пошло не так
        if cost > 0:
            clans = load_clans()
            if new in clans and "bank" in clans[new]:
                clans[new]["bank"] += cost
            elif old in clans and "bank" in clans[old]:
                clans[old]["bank"] += cost
            save_clans(clans)
        return await update.message.reply_text(f"❌ Ошибка переименования: {err2}")

    # отметим время переименования
    clans = load_clans()
    if new in clans:
        clans[new]["renamed_at"] = int(now)
        save_clans(clans)

    await update.message.reply_text(
        f"✅ Клан переименован: <b>{h(old)}</b> → <b>{h(new)}</b>",
        parse_mode="HTML"
    )

    # уведомим участников
    try:
        members = clans[new].get("members", [])
        for m in members:
            try:
                await context.bot.send_message(int(m), f"📝 Клан переименован: {old} → {new}")
            except Exception:
                pass
    except Exception:
        pass

from typing import Optional
from html import escape as h 

def at_no_mention(username):
    """
    Возвращает безопасный ник без реального упоминания.
    Между @ и ником вставлен U+2060 (невидимый разделитель).
    """
    if not username:
        return "—"
    return "@\u2060" + h(username)

# === MARAUDERS MARKET (стolen tanks to /sell_offers) ===
BOSS_LOOT_FILE = "boss_loot.json"   # накопитель украденного (если ещё нет)
MARAUDERS_SELLER_ID = "npc_marauders"
MARAUDERS_SELLER_NAME = "Мародёры"

# Цены "мародёров" (рандом в диапазоне по редкости)
MARAUDERS_PRICE_TABLE = {
    "common":         (800, 1500),
    "rare":           (2500, 5000),
    "super_rare":     (5000, 9000),
    "epic":           (9000, 15000),
    "mythical":       (15000, 25000),
    "legendary":      (30000, 50000),
    "Super_Legendary":(60000, 100000),
    "exclusive":      (80000, 150000),
    "forgotten":    (70000, 125000),
}

def load_boss_loot():
    d = load_file(BOSS_LOOT_FILE)
    if not d:
        d = {"stolen": []}  # [{name, from, ts}]
        save_file(BOSS_LOOT_FILE, d)
    d.setdefault("stolen", [])
    return d

def save_boss_loot(d): save_file(BOSS_LOOT_FILE, d)

def boss_loot_add_stolen(tank_name: str, from_uid: str):
    d = load_boss_loot()
    d["stolen"].append({"name": tank_name, "from": str(from_uid), "ts": time.time()})
    save_boss_loot(d)

def marauders_calc_price(tank_name: str) -> int:
    t = next((t for t in tanks if t.get("name") == tank_name), None)
    rar = t.get("rarity", "common") if t else "common"
    mn, mx = MARAUDERS_PRICE_TABLE.get(rar, (5000, 10000))
    return random.randint(mn, mx)

async def marauders_flush_to_market(app=None, announce: bool = True):
    """Переложить все украденные танки в рынок как лоты от 'Мародёров'."""
    loot = load_boss_loot()
    stolen = loot.get("stolen", [])
    if not stolen:
        return 0

    async with MARKET_LOCK:
        market = load_market()
        created = []
        for item in stolen:
            name = item.get("name")
            if not name:
                continue
            offer_id = market["next_id"]
            market["next_id"] += 1
            price = marauders_calc_price(name)
            market["offers"][str(offer_id)] = {
                "id": offer_id,
                "seller": MARAUDERS_SELLER_ID,
                "seller_name": MARAUDERS_SELLER_NAME,
                "tank_name": name,
                "rarity": next((t["rarity"] for t in tanks if t["name"] == name), ""),
                "price": price,
                "created": int(time.time())
            }
            created.append((offer_id, name, price))
        # очищаем копилку
        loot["stolen"] = []
        save_market(market)
        save_boss_loot(loot)

    # Рассылка в чаты босса (мини-анонс)
    if announce and created and app:
        try:
            brief = "\n".join(f"#{oid} • {h(n)} — {p} баллов" for oid, n, p in created[:10])
            msg = (
                "🧟‍♂️ <b>Мародёры вывезли добро на рынок!</b>\n"
                "Скупка похищенных танков открыта: /sell_offers\n\n"
                + brief + ("\n...и ещё." if len(created) > 10 else "")
            )
            for cid in load_boss_chats():
                try:
                    await app.bot.send_message(int(cid), msg, parse_mode="HTML")
                except Exception:
                    pass
        except Exception as e:
            print(f"[MARAUDERS ANNOUNCE ERROR] {e}")
    return len(created)

MAX_TG_CHARS = 4096
CHUNK_SAFE = 3500  # запас под эмодзи/служебное

def split_text_by_limit(text: str, limit: int = CHUNK_SAFE) -> list[str]:
    """Делит текст на части по переносам строк, чтобы не превышать лимит TG."""
    if len(text) <= limit:
        return [text]
    parts, cur = [], []
    cur_len = 0
    for line in text.splitlines():
        ln = len(line) + 1  # +\n
        if cur_len + ln > limit and cur:
            parts.append("\n".join(cur))
            cur = [line]
            cur_len = ln
        else:
            cur.append(line)
            cur_len += ln
    if cur:
        parts.append("\n".join(cur))
    return parts

from telegram.error import BadRequest

from telegram.error import BadRequest

from telegram.error import BadRequest

async def market_offers_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    try:
        await q.answer()
    except BadRequest:
        pass

    # market:list:<sort>:<page>:<my|all>
    try:
        _, _, sort_mode, page_str, scope = q.data.split(":")
        page = int(page_str)
        only_my = (scope == "my")
    except Exception:
        sort_mode, page, only_my = "cheap", 1, False

    uid = str(q.from_user.id)
    text, kb = _market_render_offers(
        only_my=only_my,
        sort_mode=sort_mode,
        page=page,
        viewer_id=uid
    )

    # 1) режем длинный текст на части (первый кусок — с клавиатурой)
    chunks = split_text_by_limit(text)  # у тебя уже есть CHUNK_SAFE=3500
    first = chunks[0] if chunks else "—"

    # 2) пробуем отредактировать сообщение первым куском
    try:
        await q.edit_message_text(first, parse_mode="HTML", reply_markup=kb)
    except BadRequest as e:
        msg = str(e).lower()
        if "message is too long" in msg or "message to edit not found" in msg or "can't be edited" in msg:
            # шлём новый месседж первым куском + клавиатура
            await context.bot.send_message(q.message.chat.id, first, parse_mode="HTML", reply_markup=kb)
        elif "not modified" in msg:
            pass  # игнорируем
        else:
            # если другая ошибка — пробрасываем
            raise

    # 3) оставшиеся куски шлём отдельными сообщениями без клавиатуры
    for extra in chunks[1:]:
        try:
            await context.bot.send_message(q.message.chat.id, extra, parse_mode="HTML")
        except BadRequest:
            # на всякий случай не срываем колбэк, если ещё что-то не так
            pass

    # 4) (опционально) короткий лог-действие — чтобы не засорять чат, можно убрать
# 4) (опционально) лог‑действие
    try:
        u = q.from_user
        who = at_no_mention(u.username) if u.username else h(u.first_name or "Игрок")
        sort_label = "Дешевле ⏬" if sort_mode == "cheap" else "Дороже ⏫"
        scope_label = "Мои лоты" if only_my else "Лоты на рынке"
        info = f"{who}: {scope_label} • {sort_label} • стр {page}"

        # Показать пользователю всплывашкой (toast)
        try:
            await q.answer(info, show_alert=False)
        except BadRequest:
            pass

        # (опционально) писать в чат — включи флаг
        LOG_ACTION_TO_CHAT = True  # True, если нужно слать в чат
        if LOG_ACTION_TO_CHAT:
            await context.bot.send_message(q.message.chat.id, "🛈 " + info, disable_notification=True)

    except Exception as e:
        print("[MARKET ACTION LOG ERROR]", e)

# === SPECIAL MODE (CLAN DEFENDS BOSS) ===
SPEC_MODE_FILE = "spec_mode.json"
SPEC_DURATION = 40 * 60          # 40 минут
SPEC_START_CHANCE = 0.20         # 20% шанс запустить режим при пробуждении Босса
SPEC_DEFENDER_HIT_LIMIT = 3      # сколько перехватов выдерживает защитник
SPEC_POINTS_LOSS_PER_HIT = 1000  # сколько баллов теряет защитник за перехват
SPEC_STRIKE_BLOCK_SECS = 10 * 60 # сколько секунд блокируется цель
SPEC_STRIKE_COOLDOWN = 90        # КД защитника между ударами /spec_strike
SPEC_LEAVE_COST = 10_000         # стоимость выхода из защиты

SPEC_TANK_NAME = "Wf E 100"

# Добавим временный танк в пул, если его нет (упрощённое описание/картинка)
try:
    if not any(t.get("name") == SPEC_TANK_NAME for t in tanks):
        tanks.append({
            "name": SPEC_TANK_NAME,
            "description": "Временный осадный танк клана-защитника. Нельзя продавать/передавать.",
            "rarity": "legendary",
            "image": "https://i.imgur.com/2Qe7gqK.jpeg"  # подставь свою картинку/файл id
        })
except Exception:
    pass

import time, random
from html import escape as h

def load_spec():
    d = load_file(SPEC_MODE_FILE)
    if not d:
        d = {
            "active": False,
            "clan": None,
            "start": 0,
            "end": 0,
            "defenders": {},   # uid -> {"hits":0,"alive":True}
            "blocked": {},     # uid -> block_until_ts
            "strike_cd": {},   # uid -> last_ts of strike
        }
        save_file(SPEC_MODE_FILE, d)
    for k in ("defenders","blocked","strike_cd"):
        d.setdefault(k, {})
    d.setdefault("active", False)
    d.setdefault("clan", None)
    d.setdefault("start", 0); d.setdefault("end", 0)
    return d

def save_spec(d): save_file(SPEC_MODE_FILE, d)

def spec_active():
    s = load_spec()
    return bool(s.get("active")) and time.time() < float(s.get("end", 0))

def spec_clear():
    save_spec({"active": False, "clan": None, "start": 0, "end": 0, "defenders": {}, "blocked": {}, "strike_cd": {}})

def _give_temp_tank(user, name):
    # добавляем временный танк в коллекцию и отмечаем в temp_tanks
    user.setdefault("temp_tanks", [])
    if name not in user.get("collected", []):
        user.setdefault("collected", []).append(name)
    if name not in user["temp_tanks"]:
        user["temp_tanks"].append(name)

def _remove_temp_tanks(user):
    # снимаем все временные танки у пользователя
    temps = list(user.get("temp_tanks", []))
    if not temps:
        return
    coll = user.get("collected", [])
    for tn in temps:
        if tn in coll:
            coll.remove(tn)
    user["temp_tanks"] = []

def _is_temp_tank(user, name):
    return name in user.get("temp_tanks", [])

def _fmt_timedelta(sec):
    from datetime import timedelta
    return str(timedelta(seconds=max(0, int(sec))))

async def spec_try_start(app):
    """Вызывается при пробуждении Босса. С шансом запускает спец-режим и выбирает клан защитника."""
    try:
        if spec_active():
            return False
        if random.random() >= SPEC_START_CHANCE:
            return False

        # клан-кандидат: любой с >=3 участниками (можно сузить критерии)
        C = load_clans()
        candidates = [name for name, c in C.items() if len(c.get("members", [])) >= 3]
        if not candidates:
            return False
        clan = random.choice(candidates)

        now = time.time()
        state = {
            "active": True,
            "clan": clan,
            "start": now,
            "end": now + SPEC_DURATION,
            "defenders": {}, "blocked": {}, "strike_cd": {}
        }
        save_spec(state)

        # Рассылка по чатам босса
        try:
            msg = (f"🛡 <b>Спец-режим!</b>\n"
                   f"Клан <b>{h(clan)}</b> стал на защиту БОССА на {SPEC_DURATION//60} минут.\n"
                   f"Все удары по Боссу будут сначала бить по защитникам.\n"
                   f"Защитники получают временный танк <b>{SPEC_TANK_NAME}</b>.\n"
                   f"Команды: /spec_info — статус.")
            for cid in load_boss_chats():
                try: await app.bot.send_message(int(cid), msg, parse_mode="HTML")
                except Exception: pass
        except Exception: pass

        # ЛС всем участникам клана
        for uid in C[clan].get("members", []):
            try:
                await app.bot.send_message(int(uid),
                    f"🛡 Спец-режим: ваш клан {h(clan)} защищает БОССА {SPEC_DURATION//60} минут!\n"
                    f"Вступить: /spec_join\nВыйти: /spec_leave\nСтатус: /spec_info\n"
                    f"Блокировать игрока: /spec_strike @username", parse_mode="HTML")
            except Exception: pass
        return True
    except Exception as e:
        print(f"[SPEC START ERROR] {e}")
        return False

async def spec_watcher(app):
    """Закрывает режим по таймеру, снимает временные танки."""
    print("[SPEC] watcher started")
    while True:
        try:
            s = load_spec()
            if s.get("active") and time.time() >= s.get("end", 0):
                # завершение
                clan = s.get("clan")
                C = load_clans()
                members = C.get(clan, {}).get("members", []) if clan else []
                for uid in members:
                    u = get_user(str(uid))
                    if not u: continue
                    _remove_temp_tanks(u)
                    save_user(str(uid), u)
                spec_clear()
                # анонс
                try:
                    for cid in load_boss_chats():
                        try: await app.bot.send_message(int(cid), "🧭 Спец-режим завершён.", parse_mode="HTML")
                        except Exception: pass
                except Exception: pass
        except Exception as e:
            print(f"[SPEC WATCHER] {e}")
        await asyncio.sleep(5)

async def cmd_spec_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    s = load_spec()
    if not s.get("active"):
        return await update.message.reply_text("ℹ️ Спец-режим сейчас не активен.")
    left = int(s["end"] - time.time())
    lines = [f"🛡 <b>Спец-режим</b>\nКлан: <b>{h(s['clan'])}</b>\n"
             f"Осталось: <b>{_fmt_timedelta(left)}</b>\n"]
    # Защитники
    if s["defenders"]:
        lines.append("👥 Защитники:")
        U = load_user_data()
        for uid, rec in s["defenders"].items():
            uname = U.get(uid, {}).get("username", "??")
            status = "🟢" if rec.get("alive", True) else "⚫"
            hits = int(rec.get("hits", 0))
            lines.append(f"• {status} @{uname} — перехватов: {hits}/{SPEC_DEFENDER_HIT_LIMIT}")
    else:
        lines.append("👥 Защитники: —")
    # Блокировки
    if s["blocked"]:
        lines.append("\n🚫 Заблокированы:")
        U = load_user_data()
        now = time.time()
        for uid, ts in s["blocked"].items():
            if now < ts:
                uname = U.get(uid, {}).get("username", "??")
                lines.append(f"• @{uname} — {_fmt_timedelta(ts-now)}")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

async def cmd_spec_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid); C = load_clans(); s = load_spec()
    if not s.get("active"):
        return await update.message.reply_text("ℹ️ Спец-режим сейчас не активен.")
    clan = s.get("clan")
    if not user or user.get("clan") != clan:
        return await update.message.reply_text("❌ Только члены клана-защитника могут вступить.")
    # отметить защитника
    s["defenders"].setdefault(uid, {"hits": 0, "alive": True})
    save_spec(s)
    # дать временный танк
    _give_temp_tank(user, SPEC_TANK_NAME)
    save_user(uid, user)
    await update.message.reply_text(f"✅ Вы вступили в защиту. Временный танк: {SPEC_TANK_NAME}")

async def cmd_spec_leave(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid); s = load_spec()
    if not s.get("active"):
        return await update.message.reply_text("ℹ️ Спец-режим не активен.")
    clan = s.get("clan")
    if not user or user.get("clan") != clan:
        return await update.message.reply_text("❌ Только защитники могут выйти.")
    if user.get("points", 0) < SPEC_LEAVE_COST:
        return await update.message.reply_text(f"💸 Нужно {SPEC_LEAVE_COST} баллов для выхода.")
    user["points"] -= SPEC_LEAVE_COST
    # убрать из списка защитников
    s["defenders"].pop(uid, None)
    save_spec(s)
    # снять временный танк
    _remove_temp_tanks(user)
    save_user(uid, user)
    await update.message.reply_text(f"🏳 Вы вышли из защиты (−{SPEC_LEAVE_COST} баллов).")

async def cmd_spec_strike(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid); U = load_user_data(); s = load_spec()
    if not s.get("active"):
        return await update.message.reply_text("ℹ️ Спец-режим не активен.")
    clan = s.get("clan")
    if not user or uid not in s.get("defenders", {}):
        return await update.message.reply_text("❌ Удар доступен только защитникам.")
    if not context.args:
        return await update.message.reply_text("Использование: /spec_strike @username")

    # КД для защитника
    last = s.get("strike_cd", {}).get(uid, 0)
    if time.time() - last < SPEC_STRIKE_COOLDOWN:
        left = SPEC_STRIKE_COOLDOWN - int(time.time() - last)
        return await update.message.reply_text(f"⏳ КД ещё {left} сек.")

    target = context.args[0].lstrip("@").lower()
    tgt_id = None
    for k, v in U.items():
        if v.get("username", "").lower() == target:
            tgt_id = k; break
    if not tgt_id:
        return await update.message.reply_text("❌ Игрок не найден.")
    if U.get(tgt_id, {}).get("clan") == clan:
        return await update.message.reply_text("❌ Нельзя бить союзника.")

    # Блокировка
    until = time.time() + SPEC_STRIKE_BLOCK_SECS
    s["blocked"][tgt_id] = until
    s["strike_cd"][uid] = time.time()
    save_spec(s)

    try:
        await update.message.reply_text(
            f"🚫 @{target} заблокирован от /boss на {_fmt_timedelta(SPEC_STRIKE_BLOCK_SECS)}."
        )
    except Exception:
        pass
    # уведомим цель
    try:
        await context.bot.send_message(int(tgt_id),
            f"🚫 Вы заблокированы защитниками от /boss на {_fmt_timedelta(SPEC_STRIKE_BLOCK_SECS)}.")
    except Exception:
        pass

SPEC_MIN_MEMBERS = 3  # минимальный состав клана для защиты (текущий критерий)

async def spec_force_start(app, clan_name=None):
    """Ручной старт спец-режима. Если clan_name не задан — берем случайный подходящий клан."""
    # Соберём клан
    C = load_clans()
    if clan_name:
        if clan_name not in C:
            return False, f"Клан {clan_name} не найден."
        if len(C[clan_name].get("members", [])) < SPEC_MIN_MEMBERS:
            return False, f"В клане {clan_name} меньше {SPEC_MIN_MEMBERS} участников."
        clan = clan_name
    else:
        candidates = [n for n, c in C.items() if len(c.get("members", [])) >= SPEC_MIN_MEMBERS]
        if not candidates:
            return False, "Нет кланов с достаточным количеством участников."
        clan = random.choice(candidates)

    # Уже активен?
    s = load_spec()
    if s.get("active"):
        return False, "Спец-режим уже активен."

    now = time.time()
    s = {
        "active": True,
        "clan": clan,
        "start": now,
        "end": now + SPEC_DURATION,
        "defenders": {},
        "blocked": {},
        "strike_cd": {},
    }
    save_spec(s)

    # Анонс в чаты босса
    try:
        msg = (f"🛡 <b>Спец-режим!</b>\n"
               f"Клан <b>{h(clan)}</b> стал на защиту БОССА на {SPEC_DURATION//60} минут.\n"
               f"Защитники получают временный танк <b>{SPEC_TANK_NAME}</b>.\n"
               f"Команды: /spec_info, /spec_join, /spec_leave, /spec_strike @user")
        for cid in load_boss_chats():
            try:
                await app.bot.send_message(int(cid), msg, parse_mode="HTML")
            except Exception:
                pass
    except Exception:
        pass

    # ЛС участникам
    for uid in C[clan].get("members", []):
        try:
            await app.bot.send_message(int(uid),
                f"🛡 Спец-режим: ваш клан {h(clan)} защищает БОССА {SPEC_DURATION//60} минут!\n"
                f"Вступить: /spec_join\nВыйти: /spec_leave\nСтатус: /spec_info\n"
                f"Блокировать игрока: /spec_strike @username", parse_mode="HTML")
        except Exception:
            pass

    return True, f"Запущен для клана {clan}"

async def spec_force_end(app):
    """Ручная остановка спец-режима: снимает режим и временные танки."""
    s = load_spec()
    if not s.get("active"):
        return False, "Спец-режим не активен."
    clan = s.get("clan")
    C = load_clans()
    # Снять временные танки с участников
    for uid in C.get(clan, {}).get("members", []):
        u = get_user(uid)
        if not u: continue
        _remove_temp_tanks(u)
        save_user(uid, u)
    spec_clear()
    # Анонс
    try:
        for cid in load_boss_chats():
            try:
                await app.bot.send_message(int(cid), "🧭 Спец-режим завершён (вручную).", parse_mode="HTML")
            except Exception: pass
    except Exception:
        pass
    return True, "Режим завершён"

async def cmd_spec_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Только владелец.")
    clan_name = " ".join(context.args) if context.args else None
    ok, msg = await spec_force_start(context.application, clan_name)
    await update.message.reply_text(("✅ " if ok else "❌ ") + msg, parse_mode="HTML")

async def cmd_spec_end(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Только владелец.")
    ok, msg = await spec_force_end(context.application)
    await update.message.reply_text(("✅ " if ok else "❌ ") + msg, parse_mode="HTML")

def pass_is_claimable(bp: dict, level: int) -> bool:
    return (bp.get("completed") or bp.get("level", 0) >= level) and level not in bp.get("claimed_levels", [])

def _grant_pass_level(uid: str, level: int, data: dict) -> dict:
    """
    Выдаёт награду за level. Возвращает сводку:
      {"claimed": bool, "points": int, "tanks": [..], "prefixes": [..], "text": "..."}
    """
    bp = data["users"][uid]
    user = get_user(uid)
    user.setdefault("collected", [])
    user.setdefault("prefixes", [])
    bp.setdefault("claimed_levels", [])

    if not pass_is_claimable(bp, level):
        return {"claimed": False, "points": 0, "tanks": [], "prefixes": [], "text": ""}

    summ_points = 0
    got_tanks, got_prefixes = [], []
    lines = [f"🎁 Награда за <b>{level}</b>:"]

    # Бесплатная награда
    reward = PASS_REWARDS.get(level)
    if reward:
        if reward["type"] == "points":
            amount = int(reward["amount"])
            user["points"] = int(user.get("points", 0)) + amount
            summ_points += amount
            lines.append(f"• +{amount} баллов")
        elif reward["type"] == "tank":
            rarity = reward["rarity"]
            pool = [t for t in tanks if t.get("rarity") == rarity]
            if pool:
                pick = random.choice(pool)
                if pick["name"] not in user["collected"]:
                    user["collected"].append(pick["name"])
                    got_tanks.append(pick["name"])
                lines.append(f"• 🚜 {pick['name']} ({RARITY_EMOJIS.get(rarity,'')})")
        elif reward["type"] == "prefix":
            p = reward["name"]
            if p not in user["prefixes"]:
                user["prefixes"].append(p)
            user["prefix"] = p
            got_prefixes.append(p)
            lines.append(f"• 📛 Префикс {p}")

    # Премиум-награда
    prem = PREMIUM_PASS_REWARDS.get(level)
    if prem and user.get("passplus"):
        lines.append("👑 Премиум-награда:")
        if prem["type"] == "points":
            amount = int(prem["amount"])
            user["points"] = int(user.get("points", 0)) + amount
            summ_points += amount
            lines.append(f"• +{amount} баллов")
        elif prem["type"] == "tank":
            rarity = prem["rarity"]
            pool = [t for t in tanks if t.get("rarity") == rarity]
            if pool:
                pick = random.choice(pool)
                if pick["name"] not in user["collected"]:
                    user["collected"].append(pick["name"])
                    got_tanks.append(pick["name"])
                lines.append(f"• 🚜 {pick['name']} ({RARITY_EMOJIS.get(rarity,'')})")
        elif prem["type"] == "prefix":
            p = prem["name"]
            if p not in user["prefixes"]:
                user["prefixes"].append(p)
            user["prefix"] = p
            got_prefixes.append(p)
            lines.append(f"• 📛 Префикс {p}")

    # отметим уровень как полученный
    bp["claimed_levels"].append(level)

    save_user(uid, user)
    save_battlepass(data)

    return {
        "claimed": True,
        "points": summ_points,
        "tanks": got_tanks,
        "prefixes": got_prefixes,
        "text": "\n".join(lines)
    }

async def callback_pass_claim_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    uid = str(q.from_user.id)
    data = load_battlepass()
    init_battlepass_for_user(uid)
    bp = data["users"][uid]

    # какие уровни можно забрать
    claimable = [lvl for lvl in range(1, 31) if pass_is_claimable(bp, lvl)]
    if not claimable:
        return await q.answer("Нет доступных наград.", show_alert=True)

    total_points = 0
    tanks, prefixes = [], []
    claimed_count = 0

    for lvl in claimable:
        res = _grant_pass_level(uid, lvl, data)
        if res["claimed"]:
            claimed_count += 1
            total_points += res["points"]
            tanks.extend(res["tanks"])
            prefixes.extend(res["prefixes"])

    # Итоговое сообщение (не длинное)
    tanks_view = ", ".join(tanks[:10]) + (" …" if len(tanks) > 10 else "")
    prefixes_view = ", ".join(prefixes[:10]) + (" …" if len(prefixes) > 10 else "")

    lines = [
        f"✅ Забрано уровней: <b>{claimed_count}</b>",
        f"💰 Баллы: <b>{total_points}</b>"
    ]
    if tanks:
        lines.append(f"🚜 Техника: {h(tanks_view)}")
    if prefixes:
        lines.append(f"📛 Префиксы: {h(prefixes_view)}")
    lines.append("\nОткрыть пропуск: /pass")

    try:
        await q.edit_message_text("\n".join(lines), parse_mode="HTML")
    except Exception:
        await context.bot.send_message(q.message.chat.id, "\n".join(lines), parse_mode="HTML")

# === COMMANDERS ===
COMMANDERS = {
    "tactician": {  # +урон по боссу, +крит в дуэлях
        "name": "Тактик",
        "emoji": "🧠",
        "desc": "Продуманная атака: +10% урона по Боссу и +8% урона в дуэлях.",
        "bonus": {"boss_dmg_mult": 0.10, "duel_dmg_mult": 0.08}
    },
    "engineer": {   # экспедиции безопаснее, банк чуточку лучше
        "name": "Инженер",
        "emoji": "🛠",
        "desc": "Экспедиции: −30% риск потери. Банк: +2% к дневной ставке.",
        "bonus": {"exp_loss_reduce": 0.30, "bank_rate_add": 0.02}
    },
    "lucky": {      # слоты лучше
        "name": "Фартовый",
        "emoji": "🍀",
        "desc": "Слоты: +2.0% к шансу пары и +0.4% к шансу тройки.",
        "bonus": {"slots_pair_bonus": 0.020, "slots_triple_bonus": 0.004}
    },
    "brawler": {    # дуэли
        "name": "Драчун",
        "emoji": "💥",
        "desc": "Дуэли: +12% урона.",
        "bonus": {"duel_dmg_mult": 0.12}
    },
    "banker": {     # банк
        "name": "Казначей",
        "emoji": "🏦",
        "desc": "Банк: +5% к дневной ставке.",
        "bonus": {"bank_rate_add": 0.05}
    },
    "scavenger": {  # /tank очки
        "name": "Старатель",
        "emoji": "🪙",
        "desc": "/tank: +10% очков за дроп.",
        "bonus": {"points_gain_mult": 0.10}
    },
}

def ensure_commander(user: dict):
    user.setdefault("commanders", [])  # список кодов владения
    user.setdefault("commander", None) # выбранный командир (код)

def get_commander(user: dict):
    ensure_commander(user)
    code = user.get("commander")
    return COMMANDERS.get(code) if code in COMMANDERS else None

def get_commander_bonuses(user: dict) -> dict:
    c = get_commander(user)
    return c.get("bonus", {}) if c else {}

def cmdr_mult(user: dict, key: str, base: float = 1.0) -> float:
    """Множитель: base * (1+bonus)."""
    b = get_commander_bonuses(user).get(key, 0.0)
    return base * (1.0 + float(b))

def cmdr_add(user: dict, key: str, base: float = 0.0) -> float:
    """Прибавка: base + bonus."""
    b = get_commander_bonuses(user).get(key, 0.0)
    return base + float(b)

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

async def cmd_commander(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")
    ensure_commander(user)
    owned = user.get("commanders", [])
    cur = user.get("commander")

    lines = ["🧑‍✈️ <b>Командир</b>\n"]
    if not owned:
        lines.append("У вас пока нет командиров. Получить: кейс в /shop.")
    else:
        lines.append(f"Текущий: {get_commander(user)['emoji']} <b>{get_commander(user)['name']}</b>" if cur else "Текущий: —")
        lines.append("\nВаши командиры:")
        for code in owned:
            meta = COMMANDERS.get(code)
            mark = "✅ " if code == cur else ""
            lines.append(f"{mark}{meta['emoji']} <b>{meta['name']}</b> — {meta['desc']}")

    kb = []
    row = []
    for code, meta in COMMANDERS.items():
        if code in owned and code != cur:
            row.append(InlineKeyboardButton(f"Выбрать: {meta['emoji']} {meta['name']}", callback_data=f"cmdr_set:{code}"))
            if len(row) == 1:
                kb.append(row); row = []
    if row: kb.append(row)

    await update.message.reply_text("\n".join(lines), parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb) if kb else None)

async def cmdr_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = str(q.from_user.id)
    user = get_user(uid)
    ensure_commander(user)
    code = q.data.split(":",1)[1]
    if code not in user.get("commanders", []):
        return await q.answer("У вас нет этого командира.", show_alert=True)
    user["commander"] = code
    save_user(uid, user)
    meta = COMMANDERS[code]
    await q.edit_message_text(f"✅ Установлен командир: {meta['emoji']} <b>{meta['name']}</b>", parse_mode="HTML")

import io
import time
import random
import asyncio
import datetime
import pandas as pd
import matplotlib.pyplot as plt
import mplfinance as mpf

from html import escape as h
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

# --- Константы ---
STOCK_FILE = "stock.json"
STOCK_LOCK = asyncio.Lock()

STOCK_SYMBOL = "TANK"
STOCK_START_PRICE = 1000.0
STOCK_MIN_PRICE = 50.0
STOCK_MAX_PRICE = 1_000_000.0

STOCK_UPDATE_INTERVAL = 60  # сек
STOCK_SIGMA = 0.012         # волатильность
STOCK_DRIFT_UP = 0.003      # дрейф вверх
STOCK_DRIFT_DOWN = -0.003   # дрейф вниз

STOCK_FEE = 0.01            # комиссия 1%

# --- Облигации ---
BOND_PRODUCTS = {
    "1d":  {"days": 1,  "rate": 0.05, "name": "1 день · 5%",    "min": 2000,  "max": 500000,  "prem": False},
    "7d":  {"days": 7,  "rate": 0.25, "name": "7 дней · 25%",   "min": 10000, "max": 1000000, "prem": False},
    "30d": {"days": 30, "rate": 1.20, "name": "30 дней · 120%", "min": 20000, "max": 3000000, "prem": False},
    "45d": {"days": 45, "rate": 1.80, "name": "45 дней · 180% (Премиум)", "min": 50000,  "max": 4000000, "prem": True},
    "60d": {"days": 60, "rate": 2.60, "name": "60 дней · 260% (Премиум)", "min": 100000, "max": 6000000, "prem": True},
    "90d": {"days": 90, "rate": 4.20, "name": "90 дней · 420% (Премиум)", "min": 200000, "max": 10000000,"prem": True},
}

BOND_EARLY_PENALTY = 0.20  # штраф при досрочном выкупе

# --- Утилиты для работы с JSON ---
def load_file(path):
    import json, os
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return json.load(f)

def save_file(path, data):
    import json
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# --- Биржа ---
def load_stock():
    d = load_file(STOCK_FILE)
    if not d:
        now = time.time()
        d = {
            "price": STOCK_START_PRICE,
            "trend": "flat",
            "last": now,
            "history": [{"ts": now, "p": STOCK_START_PRICE}]
        }
        save_file(STOCK_FILE, d)
    d.setdefault("trend", "flat")
    d.setdefault("history", [])
    d.setdefault("last", time.time())
    return d

def save_stock(d):
    save_file(STOCK_FILE, d)

def _clamp_price(p: float) -> float:
    return max(STOCK_MIN_PRICE, min(STOCK_MAX_PRICE, p))

def _sparkline(history: list, width: int = 30) -> str:
    if not history:
        return "—"
    pts = [h["p"] for h in history[-width:]]
    lo, hi = min(pts), max(pts)
    if hi == lo:
        return "▁" * len(pts)
    levels = "▁▂▃▄▅▆▇█"
    out = []
    for v in pts:
        idx = int((v - lo) / (hi - lo) * (len(levels)-1))
        out.append(levels[idx])
    return "".join(out)

def _trend_drift(trend: str) -> float:
    if trend == "up": return STOCK_DRIFT_UP
    if trend == "down": return STOCK_DRIFT_DOWN
    return 0.0

MAX_HISTORY_POINTS = 30

async def stock_ticker_job(context: ContextTypes.DEFAULT_TYPE):
    async with STOCK_LOCK:
        s = load_stock()
        if random.random() < 0.02:
            s["trend"] = random.choice(["up", "down", "flat"])
        drift = _trend_drift(s["trend"])
        shock = random.gauss(0, STOCK_SIGMA)
        new_price = _clamp_price(s["price"] * (1.0 + drift + shock))
        s["price"] = round(new_price, 2)
        s["last"] = time.time()
        s["history"].append({"ts": s["last"], "p": s["price"]})
        s["history"] = s["history"][-MAX_HISTORY_POINTS:]
        save_stock(s)

# --- Команды биржи ---
async def cmd_stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    s = load_stock()
    price = s["price"]
    hist = s["history"]
    chart = _sparkline(hist, width=30)
    trend = {"up":"📈", "down":"📉", "flat":"➖"}.get(s["trend"], "➖")

    pos = u.get("stock", {"shares": 0, "avg": 0.0})
    shares = int(pos.get("shares", 0))
    avg = float(pos.get("avg", 0.0))
    value = round(shares * price, 2)
    pl = round((price - avg) * shares, 2) if shares > 0 else 0.0

    text = (
        f"💹 <b>{STOCK_SYMBOL} Индекс</b> {trend}\n"
        f"Цена: <b>{price:.2f}</b>\n"
        f"{chart}\n\n"
        f"📦 Позиция: {shares} шт • средняя <b>{avg:.2f}</b>\n"
        f"💰 Стоимость: <b>{value:.2f}</b> • P/L: <b>{pl:+.2f}</b>\n"
        f"Комиссия на сделки: {int(STOCK_FEE*100)}%\n\n"
        f"Купить: /stock_buy 10\nПродать: /stock_sell 10"
    )
    await update.message.reply_text(text, parse_mode="HTML")

async def cmd_stock_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Используй: /stock_buy <кол-во>")
    qty = int(context.args[0])
    if qty <= 0:
        return await update.message.reply_text("Количество должно быть > 0.")

    async with STOCK_LOCK:
        s = load_stock()
        price = s["price"]
        cost = price * qty
        fee = cost * STOCK_FEE
        total = int(cost + fee)

    if not charge_user_from_available(u, total):
        return await update.message.reply_text(f"Недостаточно средств: нужно {total} баллов.")

    pos = u.get("stock", {"shares": 0, "avg": 0.0})
    old_sh, old_avg = int(pos.get("shares", 0)), float(pos.get("avg", 0.0))
    new_sh = old_sh + qty
    new_avg = price if new_sh == 0 else ((old_avg * old_sh + price * qty) / new_sh)
    u["stock"] = {"shares": new_sh, "avg": round(new_avg, 2)}
    save_user(uid, u)

    await update.message.reply_text(
        f"✅ Куплено: {qty} шт по {price:.2f}\nКомиссия: {int(fee)}\nИтого списано: {total}",
        parse_mode="HTML"
    )

async def cmd_stock_sell(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    u = get_user(uid)
    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text("Используй: /stock_sell <кол-во>")
    qty = int(context.args[0])
    if qty <= 0:
        return await update.message.reply_text("Количество должно быть > 0.")
    pos = u.get("stock", {"shares": 0, "avg": 0.0})
    shares = int(pos.get("shares", 0))
    if shares < qty:
        return await update.message.reply_text("У вас нет такого количества акций.")

    async with STOCK_LOCK:
        s = load_stock()
        price = s["price"]
        gross = price * qty
        fee = gross * STOCK_FEE
        payout = int(gross - fee)

    u["points"] = int(u.get("points", 0)) + payout
    new_sh = shares - qty
    u["stock"]["shares"] = new_sh
    if new_sh == 0:
        u["stock"]["avg"] = 0.0
    save_user(uid, u)

    await update.message.reply_text(
        f"✅ Продано: {qty} шт по {price:.2f}\nКомиссия: {int(fee)}\nВыплата: {payout}",
        parse_mode="HTML"
    )

async def job_queue_starter(app):
    while app.job_queue is None:
        await asyncio.sleep(0.1)
    app.job_queue.run_repeating(stock_ticker_job, interval=60, first=10)

import json
import os
import time
import random
import asyncio
from collections import defaultdict

from telegram import Update
from telegram.ext import ContextTypes, CommandHandler

# --- Файл для хранения состояния ---
BLOOD_MESS_FILE = "blood_mess.json"

def load_blood_mess():
    if not os.path.exists(BLOOD_MESS_FILE):
        return {
            "active": False,
            "chosen_player": None,
            "chosen_hp": 0,
            "players_hp": {},
            "kills": {},
            "defend_uses": {},
            "boosts": {},
            "start_time": 0,
            "duration": 2 * 3600,  # 2 часа
            "available_tanks": {},
        }
    with open(BLOOD_MESS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_blood_mess(data):
    with open(BLOOD_MESS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

BLOOD_MESS = load_blood_mess()

# --- Вспомогательные функции ---

def generate_distorted_tanks():
    return [
        {"name": "⚪️Е-100", "rarity": "common"},
        {"name": "🟡МС-1", "rarity": "legendary"},
        {"name": "🔵Dora", "rarity": "super_rare"},
        {"name": "🟣Т-100ЛТ", "rarity": "epic"},
    ]

def choose_blood_mess_player(attackers):
    global BLOOD_MESS
    chosen = random.choice(attackers)
    BLOOD_MESS["active"] = True
    BLOOD_MESS["chosen_player"] = chosen
    BLOOD_MESS["chosen_hp"] = 5_000_000
    BLOOD_MESS["start_time"] = time.time()
    BLOOD_MESS["players_hp"] = {uid: 1_000_000 for uid in attackers}
    BLOOD_MESS["kills"] = {uid: 0 for uid in attackers}
    BLOOD_MESS["defend_uses"] = {}
    BLOOD_MESS["boosts"] = {}
    BLOOD_MESS["available_tanks"][chosen] = generate_distorted_tanks()
    save_blood_mess(BLOOD_MESS)
    return chosen

def can_use_defend(uid):
    global BLOOD_MESS
    now = time.time()
    last_use, blocks = BLOOD_MESS["defend_uses"].get(uid, (0, 0))
    if now - last_use < 20 * 60:
        return False, 20 * 60 - (now - last_use)
    return True, blocks

def use_defend(uid):
    global BLOOD_MESS
    can_use, left = can_use_defend(uid)
    if not can_use:
        return False, f"КД на защиту ещё {int(left)} секунд."
    BLOOD_MESS["defend_uses"][uid] = (time.time(), 3)
    save_blood_mess(BLOOD_MESS)
    return True, "Защита активирована: 3 блока."

def use_shoot(shooter_uid, target_uid):
    global BLOOD_MESS
    if BLOOD_MESS["players_hp"].get(target_uid, 0) <= 0:
        return False, "Цель уже уничтожена."
    BLOOD_MESS["players_hp"][target_uid] = 0
    BLOOD_MESS["kills"][shooter_uid] = BLOOD_MESS["kills"].get(shooter_uid, 0) + 1
    save_blood_mess(BLOOD_MESS)
    return True, f"Игрок {target_uid} уничтожен."

def attack_chosen(attacker_uid, damage):
    global BLOOD_MESS
    if not BLOOD_MESS["active"]:
        return False, "Режим не активен."
    chosen = BLOOD_MESS["chosen_player"]
    if attacker_uid == chosen:
        return False, "Вы — выбранный, используйте \\shoot и \\Defend."

    blocks = BLOOD_MESS["defend_uses"].get(chosen, (0, 0))[1]
    if blocks > 0:
        BLOOD_MESS["defend_uses"][chosen] = (time.time(), blocks - 1)
        save_blood_mess(BLOOD_MESS)
        return False, "Атака заблокирована защитой."

    boost = BLOOD_MESS["boosts"].get(chosen, 1.0)
    dmg = int(damage * boost)
    BLOOD_MESS["chosen_hp"] -= dmg

    if BLOOD_MESS["chosen_hp"] <= 200_000:
        rewards = calculate_rewards(BLOOD_MESS["kills"].get(chosen, 0))
        BLOOD_MESS["active"] = False
        save_blood_mess(BLOOD_MESS)
        return True, f"Выбранный уничтожен! Награды: {rewards}"

    save_blood_mess(BLOOD_MESS)
    return True, f"Урон нанесён: {dmg}. Осталось HP: {BLOOD_MESS['chosen_hp']}"

def calculate_rewards(kills):
    points = kills * 1000
    tank_reward = None
    if kills >= 10:
        points += 500_000
    if kills >= 15 and random.random() < 0.05:
        tank_reward = "Эксклюзивный танк"
    return {"points": points, "tank": tank_reward}

def check_mode_timeout():
    global BLOOD_MESS
    if not BLOOD_MESS["active"]:
        return
    if time.time() - BLOOD_MESS["start_time"] > BLOOD_MESS["duration"]:
        BLOOD_MESS["active"] = False
        save_blood_mess(BLOOD_MESS)

# --- Команды бота ---

async def cmd_start_blood_mess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BLOOD_MESS
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может запускать режим.")
        return

    # Здесь нужно получить список атакующих по твоей логике
    attackers = get_current_titan_attackers()  # реализуй эту функцию

    if not attackers:
        await update.message.reply_text("Нет игроков для выбора.")
        return

    chosen = choose_blood_mess_player(attackers)
    tanks = BLOOD_MESS["available_tanks"][chosen]
    tank_names = ", ".join(t["name"] for t in tanks)

    await update.message.reply_text(
        f"⚔️ Режим Кровавое месиво активирован!\n"
        f"Выбран игрок: <b>{chosen}</b>\n"
        f"Доступная техника: {tank_names}\n"
        f"У игрока 5 000 000 HP.\n"
        f"Другие игроки могут атаковать командой \\attackC.\n"
        f"Выбранный может использовать \\Defend и \\shoot.",
        parse_mode="HTML"
    )

async def cmd_defend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    global BLOOD_MESS
    if uid != BLOOD_MESS.get("chosen_player"):
        await update.message.reply_text("⛔ Только выбранный игрок может использовать защиту.")
        return
    success, msg = use_defend(uid)
    await update.message.reply_text(msg)

async def cmd_shoot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    global BLOOD_MESS
    if uid != BLOOD_MESS.get("chosen_player"):
        await update.message.reply_text("⛔ Только выбранный игрок может стрелять.")
        return
    if not context.args:
        await update.message.reply_text("Используй: \\shoot <uid>")
        return
    target_uid = context.args[0]
    success, msg = use_shoot(uid, target_uid)
    await update.message.reply_text(msg)

async def cmd_attackC(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    global BLOOD_MESS
    if not BLOOD_MESS.get("active"):
        await update.message.reply_text("Режим не активен.")
        return
    if uid == BLOOD_MESS.get("chosen_player"):
        await update.message.reply_text("Вы — выбранный, используйте \\shoot и \\Defend.")
        return
    damage = 100_000
    success, msg = attack_chosen(uid, damage)
    await update.message.reply_text(msg)

# --- Таймер для авто-завершения ---
async def blood_mess_watcher(app):
    while True:
        check_mode_timeout()
        await asyncio.sleep(30)
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
from html import escape as h

async def cmd_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Используй: /info <название танка>")
        return

    tank_name = " ".join(context.args).strip().lower()
    tank = next((t for t in tanks if t["name"].lower() == tank_name), None)

    if not tank:
        similar = [t["name"] for t in tanks if tank_name in t["name"].lower()]
        if similar:
            msg = "Танк не найден. Возможно, вы имели в виду:\n" + "\n".join(f"• {h(name)}" for name in similar[:10])
        else:
            msg = "Танк не найден."
        await update.message.reply_text(msg)
        return

    rarity = tank.get("rarity", "common")
    damage = RARITY_DMG.get(rarity, "неизвестно")
    description = tank.get("description", "Описание отсутствует.")
    image = tank.get("image")

    caption = (
        f"<b>{h(tank['name'])}</b> {RARITY_EMOJIS.get(rarity, '')}\n"
        f"Примерный урон: <b>{damage}</b>\n\n"
        f"{h(description)}"
    )

    if image:
        try:
            await update.message.reply_photo(photo=image, caption=caption, parse_mode="HTML")
        except Exception:
            # Если фото не загрузилось, отправим текстом
            await update.message.reply_text(caption, parse_mode="HTML")
    else:
        await update.message.reply_text(caption, parse_mode="HTML")

from telegram.ext import CommandHandler

async def cmd_end_blood_mess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец бота может завершать режим.")
        return

    global BLOOD_MESS
    if not BLOOD_MESS.get("active", False):
        await update.message.reply_text("ℹ️ Режим «Кровавое месиво» сейчас не активен.")
        return

    BLOOD_MESS["active"] = False
    save_blood_mess(BLOOD_MESS)
    clear_titan_attackers()  # Очистить список атакующих

    await update.message.reply_text("✅ Режим «Кровавое месиво» досрочно завершён.")

import random
import string
import time
import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

import random
import string
import time
import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

DUELS_FILE = "duels.json"
USER_DATA_FILE = "users.json"
COMMISSION_RATE = 0.05  # 5% комиссия с выигрыша

CARDS = ["A","A","A","A"] + [str(n) for n in range(2,11)]*4 + ["J","Q","K"]*4

def load_user_data():
    try:
        with open(USER_DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_user_data(data):
    with open(USER_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_user(uid):
    uid = str(uid)
    users = load_user_data()
    user = users.get(uid)
    if user is None:
        user = {"user_id": uid, "points": 0, "collected": []}
        users[uid] = user
        save_user_data(users)
    return user

def save_user(uid, user):
    uid = str(uid)
    users = load_user_data()
    users[uid] = user
    save_user_data(users)

def load_duels():
    try:
        with open(DUELS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_duels(data):
    with open(DUELS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def new_deck():
    deck = CARDS.copy()
    random.shuffle(deck)
    random.shuffle(deck)
    return deck

def hand_value(cards):
    total = 0
    aces = 0
    for c in cards:
        if c in ("J","Q","K"):
            total += 10
        elif c == "A":
            total += 11
            aces += 1
        else:
            total += int(c)
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total

def format_hand(cards, hide_second=False):
    if hide_second and len(cards) >= 2:
        return f"[{cards[0]}][?]" + "".join(f"[{c}]" for c in cards[2:])
    return "".join(f"[{c}]" for c in cards)

def generate_duel_id(length=8):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def find_user_duel(uid, duels, states=("active", "pending")):
    for duel_id, duel in duels.items():
        if duel.get("state") in states and uid in (duel.get("challenger"), duel.get("opponent")):
            return duel_id
    return None

async def cmd_bj(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        return await update.message.reply_text("⚠️ Сначала /tank.")

    if len(context.args) < 2:
        return await update.message.reply_text("Используй: /bj @username ставка")

    opponent_ref, bet_str = context.args[0], context.args[1]
    if not bet_str.isdigit():
        return await update.message.reply_text("Ставка должна быть числом.")
    bet = int(bet_str)
    if bet <= 0:
        return await update.message.reply_text("Ставка должна быть больше 0.")

    if not opponent_ref.startswith("@"):
        return await update.message.reply_text("Укажи @username оппонента.")

    # ищем соперника
    opponent_username = opponent_ref[1:].lower()
    users = load_user_data()
    opponent_id = None
    for uid_key, u in users.items():
        if u.get("username", "").lower() == opponent_username:
            opponent_id = uid_key
            break
    if not opponent_id:
        return await update.message.reply_text("Пользователь не найден.")
    if opponent_id == uid:
        return await update.message.reply_text("Нельзя вызвать дуэль с самим собой.")

    # запрет параллельных дуэлей (и pending, и active)
    duels = load_duels()
    if find_user_duel(uid, duels, states=("active","pending")):
        return await update.message.reply_text("У вас уже есть активная/ожидающая дуэль.")
    if find_user_duel(opponent_id, duels, states=("active","pending")):
        return await update.message.reply_text("У оппонента уже есть активная/ожидающая дуэль.")

    # не списываем ставку сейчас — только при «Принять»
    duel_id = generate_duel_id()
    duels[duel_id] = {
        "challenger": uid,
        "opponent": opponent_id,
        "bet": bet,
        "state": "pending",
        "created": time.time(),
        "chat_id": update.effective_chat.id,
        "over": False
    }
    save_duels(duels)

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Принять", callback_data=f"bj_accept:{duel_id}"),
            InlineKeyboardButton("❌ Отклонить", callback_data=f"bj_decline:{duel_id}"),
        ]
    ])

    await update.message.reply_text(
        f"🃏 @{user.get('username','?')} вызвал @{users[opponent_id].get('username','?')} на блэкджек!\n"
        f"Ставка: {bet}. Ожидаем ответа оппонента.",
        parse_mode="HTML"
    )
    # пробуем в ЛС оппоненту, иначе — в общий чат
    try:
        await context.bot.send_message(int(opponent_id),
            f"🃏 Вам вызов на блэкджек от @{user.get('username','?')}\nСтавка: {bet}",
            reply_markup=kb
        )
    except Exception:
        await update.message.reply_text(
            f"🃏 @{users[opponent_id].get('username','?')}, примите вызов:",
            reply_markup=kb
        )

async def bj_challenge_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    try:
        action, duel_id = q.data.split(":", 1)
    except Exception:
        return

    duels = load_duels()
    duel = duels.get(duel_id)
    if not duel or duel.get("state") != "pending":
        try: await q.edit_message_text("⏳ Заявка неактуальна.")
        except: pass
        return

    uid = str(q.from_user.id)
    if uid != duel["opponent"]:
        return await q.answer("Это не ваш вызов.", show_alert=True)

    users = load_user_data()
    challenger = get_user(duel["challenger"])
    opponent = get_user(duel["opponent"])
    bet = int(duel.get("bet", 0))

    if action == "bj_decline":
        duel["state"] = "declined"
        save_duels(duels)
        try: await q.edit_message_text("❌ Дуэль отклонена.")
        except: pass
        # уведомить инициатора
        try:
            await context.bot.send_message(int(duel["challenger"]),
                f"❌ @{opponent.get('username','?')} отклонил блэкджек.")
        except: pass
        return

    # bj_accept
    # финальные проверки на баланс
    if challenger.get("points", 0) < bet:
        duel["state"] = "canceled"
        save_duels(duels)
        try: await q.edit_message_text("❌ У инициатора недостаточно очков для ставки.")
        except: pass
        return
    if opponent.get("points", 0) < bet:
        duel["state"] = "canceled"
        save_duels(duels)
        try: await q.edit_message_text("❌ У вас недостаточно очков для ставки.")
        except: pass
        return

    # списываем ставки и стартуем
    challenger["points"] -= bet
    opponent["points"] -= bet
    save_user(duel["challenger"], challenger)
    save_user(duel["opponent"], opponent)

    # инициализируем колоду и руки
    deck = new_deck()
    duels[duel_id].update({
        "state": "active",
        "deck": deck,
        "hands": {
            duel["challenger"]: [deck.pop(), deck.pop()],
            duel["opponent"]:   [deck.pop(), deck.pop()],
        },
        "turn": duel["challenger"],
        "stand": {duel["challenger"]: False, duel["opponent"]: False},
        "over": False
    })
    save_duels(duels)

    # уведомления и первый стейт
    try: await q.edit_message_text("✅ Дуэль принята! Игра началась.")
    except: pass
    await send_duel_state(duel["challenger"], context)
    await send_duel_state(duel["opponent"], context)
    try:
        await context.bot.send_message(
            duel.get("chat_id"),
            f"🃏 Блэкджек начат! Ход @{challenger.get('username','?')}."
        )
    except Exception:
        pass

async def send_duel_state(uid, context):
    duels = load_duels()
    duel_id = find_user_duel(uid, duels)
    if not duel_id:
        return
    duel = duels[duel_id]
    hand = duel["hands"][uid]
    opponent_id = duel["opponent"] if uid == duel["challenger"] else duel["challenger"]
    opponent_hand = duel["hands"][opponent_id]
    opponent_display = format_hand(opponent_hand, hide_second=True)
    turn = duel["turn"]

    text = (
        f"🖤 Ваша рука: {format_hand(hand)} (сумма: {hand_value(hand)})\n"
        f"🖤 Рука оппонента: {opponent_display}\n"
        f"{'▶️ Ваш ход' if turn == uid else '⏳ Ожидайте хода оппонента'}\n"
        "Команды: нажмите кнопку ниже."
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🃏 Hit", callback_data=f"bj_hit:{uid}"),
            InlineKeyboardButton("✋ Stand", callback_data=f"bj_stand:{uid}")
        ]
    ])

    try:
        await context.bot.send_message(uid, text, reply_markup=keyboard)
    except Exception:
        pass

async def bj_buttons_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    action, uid = data.split(":", 1)
    duels = load_duels()
    duel_id = find_user_duel(uid, duels)
    if not duel_id:
        await query.answer("Игра не активна.", show_alert=True)
        return
    duel = duels[duel_id]
    if duel["over"]:
        await query.answer("Игра уже завершена.", show_alert=True)
        return
    if duel["turn"] != uid:
        await query.answer("Сейчас не ваш ход.", show_alert=True)
        return

    if action == "bj_hit":
        card = duel["deck"].pop()
        duel["hands"][uid].append(card)
        val = hand_value(duel["hands"][uid])
        if val > 21:
            duel["over"] = True
            duel["winner"] = duel["opponent"] if uid == duel["challenger"] else duel["challenger"]
            save_duels(duels)
            await announce_winner(duel, context)
            return
        duel["turn"] = duel["opponent"] if uid == duel["challenger"] else duel["challenger"]
        save_duels(duels)
        await send_duel_state(uid, context)
        await send_duel_state(duel["turn"], context)

    elif action == "bj_stand":
        duel["stand"][uid] = True
        if all(duel["stand"].values()):
            duel["over"] = True
            side = determine_winner(duel["hands"][duel["challenger"]], duel["hands"][duel["opponent"]])
            if side == 1:
                duel["winner"] = duel["challenger"]
            elif side == 2:
                duel["winner"] = duel["opponent"]
            else:
                duel["winner"] = None
            save_duels(duels)
            await announce_winner(duel, context, duel_id=find_user_duel(uid, duels, states=("active",)))
            return
        duel["turn"] = duel["opponent"] if uid == duel["challenger"] else duel["challenger"]
        save_duels(duels)
        await send_duel_state(duel["turn"], context)

def determine_winner(hand1, hand2):
    val1 = hand_value(hand1)
    val2 = hand_value(hand2)
    if val1 > 21 and val2 > 21:
        return None
    if val1 > 21:
        return 2
    if val2 > 21:
        return 1
    if val1 > val2:
        return 1
    if val2 > val1:
        return 2
    return None

async def announce_winner(duel, context):
    users = load_user_data()
    challenger = users.get(duel["challenger"])
    opponent = users.get(duel["opponent"])
    winner_id = duel.get("winner")
    loser_id = duel["opponent"] if winner_id == duel["challenger"] else duel["challenger"]
    bet = duel["bet"]

    winner = users.get(winner_id)
    loser = users.get(loser_id)

    if winner:
        commission = int(bet * COMMISSION_RATE)
        payout = bet * 2 - commission
        winner["points"] = winner.get("points", 0) + payout
        save_user(winner_id, winner)
    else:
        # Ничья — возвращаем ставки
        if challenger:
            challenger["points"] += bet
            save_user(duel["challenger"], challenger)
        if opponent:
            opponent["points"] += bet
            save_user(duel["opponent"], opponent)

    chat_id = duel.get("chat_id")
    if chat_id:
        winner_name = winner.get("username", winner_id) if winner else "Никто"
        loser_name = loser.get("username", loser_id) if loser else "Никто"
        if winner is None:
            text = f"🤝 Дуэль закончилась ничьей. Ставки возвращены."
        else:
            text = (
                f"🏆 Победитель: @{winner_name}\n"
                f"Проигравший: @{loser_name}\n"
                f"Ставка: {bet}\n"
                f"Комиссия боту: {commission}\n"
                f"Выплата победителю: {payout}"
            )
        await context.bot.send_message(chat_id, text)

    # Удаляем дуэль из памяти
    duels = load_duels()
    if duel["challenger"] in duels:
        del duels[duel["challenger"]]
    if duel["opponent"] in duels:
        del duels[duel["opponent"]]
    save_duels(duels)
    pending_duels.pop(duel["challenger"], None)
    pending_duels.pop(duel["opponent"], None)

import random
import time
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler

# Файл для хранения данных о ежедневных вращениях
DAILY_WHEEL_FILE = "daily_wheel.json"

# Призы и их шансы (в процентах)
DAILY_WHEEL_PRIZES = [
    {"type": "points", "amount": 2000, "chance": 50},
    {"type": "points", "amount": 5000, "chance": 20},
    {"type": "tank", "rarity": "epic", "chance": 15},
    {"type": "tank", "rarity": "legendary", "chance": 10},
    {"type": "tank", "rarity": "super_rare", "chance": 4},
    {"type": "points", "amount": 100000, "chance": 1},
]

def load_daily_wheel():
    import json, os
    if not os.path.exists(DAILY_WHEEL_FILE):
        return {}
    with open(DAILY_WHEEL_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_daily_wheel(data):
    import json
    with open(DAILY_WHEEL_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def weighted_choice(prizes):
    pool = []
    for prize in prizes:
        pool.extend([prize] * prize["chance"])
    return random.choice(pool)

async def cmd_daily_wheel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    if not user:
        await update.message.reply_text("⚠️ Сначала /tank.")
        return

    data = load_daily_wheel()
    last_spin = data.get(uid, 0)
    now = time.time()

    # Проверка 24ч кулдауна
    if now - last_spin < 24 * 3600:
        left = int(24 * 3600 - (now - last_spin))
        from datetime import timedelta
        await update.message.reply_text(f"⏳ Колесо фортуны доступно через: {str(timedelta(seconds=left))}")
        return

    prize = weighted_choice(DAILY_WHEEL_PRIZES)

    text = ""
    if prize["type"] == "points":
        amount = prize["amount"]
        user["points"] = user.get("points", 0) + amount
        save_user(uid, user)
        text = f"🎉 Поздравляем! Вы выиграли <b>{amount}</b> поинтов!"
    elif prize["type"] == "tank":
        rarity = prize["rarity"]
        pool = [t for t in tanks if t.get("rarity") == rarity]
        if not pool:
            text = "🎉 Поздравляем! Вы выиграли танк, но его пока нет в базе."
        else:
            tank = random.choice(pool)
            if tank["name"] not in user.get("collected", []):
                user.setdefault("collected", []).append(tank["name"])
                save_user(uid, user)
            text = f"🎉 Поздравляем! Вы выиграли танк <b>{tank['name']}</b> ({RARITY_EMOJIS.get(rarity, '')})!"
    else:
        text = "🎉 Поздравляем! Вы выиграли приз!"

    data[uid] = now
    save_daily_wheel(data)

    await update.message.reply_text(text, parse_mode="HTML")

import json
import os

BANNED_USERS_FILE = "banned_users.json"

def load_banned_users():
    if not os.path.exists(BANNED_USERS_FILE):
        return set()
    with open(BANNED_USERS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        return set(data)

def save_banned_users(banned_set):
    with open(BANNED_USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(banned_set), f, ensure_ascii=False, indent=2)

async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может банить.")
        return
    if not context.args:
        await update.message.reply_text("Используй: /ban <user_id>")
        return
    target_id = context.args[0]
    banned = load_banned_users()
    banned.add(str(target_id))
    save_banned_users(banned)
    await update.message.reply_text(f"✅ Пользователь {target_id} заблокирован.")

async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может разбанивать.")
        return
    if not context.args:
        await update.message.reply_text("Используй: /unban <user_id>")
        return
    target_id = context.args[0]
    banned = load_banned_users()
    if str(target_id) in banned:
        banned.remove(str(target_id))
        save_banned_users(banned)
        await update.message.reply_text(f"✅ Пользователь {target_id} разблокирован.")
    else:
        await update.message.reply_text("❗ Пользователь не в списке забаненных.")

async def cmd_banlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("⛔ Только владелец может просматривать список банов.")
        return
    banned = load_banned_users()
    if not banned:
        await update.message.reply_text("Список забаненных пуст.")
        return
    text = "🚫 <b>Список забаненных пользователей:</b>\n" + "\n".join(banned)
    await update.message.reply_text(text, parse_mode="HTML")
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

# --- Команда /candies ---
async def cmd_candies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    candies = user.get("candies", 0) if user else 0
    await update.message.reply_text(f"🍬 У вас {candies} конфеток.")

# --- Команда /event_shop ---
async def cmd_event_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    candies = user.get("candies", 0) if user else 0

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎁 Купить изюм (100 конфеток)", callback_data="buy_raisins")],
        [InlineKeyboardButton("⚡ Усиление +50% урона (50 изюма)", callback_data="buy_buff")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="menu:back")]
    ])

    await update.message.reply_text(
        f"🍬 Ваш баланс: {candies} конфеток\n"
        "Выберите товар для покупки:",
        reply_markup=keyboard
    )

# --- Обработчик колбэков event_shop ---
async def event_shop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    candies = user.get("candies", 0)

    if query.data == "buy_raisins":
        if candies < 100:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 100
        add_item(uid, "witch_cauldron", 1)  # пример предмета
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Ведьмин котёл!")

    elif query.data == "buy_buff":
        raisins = user.get("raisins", 0)
        if raisins < 50:
            await query.edit_message_text("❌ Недостаточно изюма.")
            return
        user["raisins"] -= 50
        push_effect(user, "boss_dmg_mult", 1.5, 3600)  # +50% урона на 1 час
        save_user(uid, user)
        await query.edit_message_text("✅ Бафф активирован на 1 час!")

    elif query.data == "menu:back":
        await query.edit_message_text("Главное меню", reply_markup=menu_kb(uid))

# --- Команда /halloween_shop ---
async def cmd_halloween_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    user = get_user(uid)
    candies = user.get("candies", 0) if user else 0

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎃 Купить Хэллоуинский кейс (50 конфеток)", callback_data="buy_halloween_case")],
        [InlineKeyboardButton("🧙‍♀️ Ведьмин котёл (30 конфеток)", callback_data="buy_witch_cauldron")],
        [InlineKeyboardButton("🎃 Фонарик Джека (20 конфеток)", callback_data="buy_jack_lantern")],
        [InlineKeyboardButton("👻 Призрачный плащ (40 конфеток)", callback_data="buy_ghostly_cloak")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="menu:back")]
    ])

    await update.message.reply_text(
        f"🍬 Ваш баланс: {candies} конфеток\n"
        "Выберите товар для покупки:",
        reply_markup=keyboard
    )

# --- Обработчик колбэков halloween_shop ---
async def halloween_shop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    user = get_user(uid)
    candies = user.get("candies", 0)

    if query.data == "buy_halloween_case":
        if candies < 50:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 50
        add_item(uid, "halloween_case", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Хэллоуинский кейс!")

    elif query.data == "buy_witch_cauldron":
        if candies < 30:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 30
        add_item(uid, "witch_cauldron", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Ведьмин котёл!")

    elif query.data == "buy_jack_lantern":
        if candies < 20:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 20
        add_item(uid, "jack_lantern", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Фонарик Джека!")

    elif query.data == "buy_ghostly_cloak":
        if candies < 40:
            await query.edit_message_text("❌ Недостаточно конфеток.")
            return
        user["candies"] -= 40
        add_item(uid, "ghostly_cloak", 1)
        save_user(uid, user)
        await query.edit_message_text("✅ Вы купили Призрачный плащ!")

    elif query.data == "menu:back":
        await query.edit_message_text("Главное меню", reply_markup=menu_kb(uid))
# === Глобальный «БАЦ» ===
GLOBAL_HALVE_COOLDOWN = 12 * 60 * 60         # минимальный разрыв между срабатываниями (12ч)
GLOBAL_HALVE_MEAN_INTERVAL = 24 * 60 * 60    # средний интервал между событиями (24ч)
EVENT_STATE_FILE = "events_state.json"

def load_event_state():
    st = load_file(EVENT_STATE_FILE)
    return st if isinstance(st, dict) else {}

def save_event_state(state: dict):
    save_file(EVENT_STATE_FILE, state)

def can_trigger_global_halve(now=None):
    now = now or time.time()
    st = load_event_state()
    last = float(st.get("last_global_halve_ts", 0))
    left = GLOBAL_HALVE_COOLDOWN - (now - last)
    return (left <= 0), max(0, int(left))

def mark_global_halve(affected: int, now=None):
    now = now or time.time()
    st = load_event_state()
    st["last_global_halve_ts"] = now
    st["last_global_halve_count"] = int(affected)
    save_event_state(st)

def halve_all_users_points() -> int:
    users = load_user_data()
    cnt = 0
    if isinstance(users, dict):
        for u in users.values():
            pts = int(u.get("points", 0))
            u["points"] = max(0, pts // 2)
            cnt += 1
    else:
        for u in users:
            pts = int(u.get("points", 0))
            u["points"] = max(0, pts // 2)
            cnt += 1
    save_user_data(users)
    return cnt

# планирование следующего запуска (экспоненциально вокруг mean)
def schedule_next_global_halve(now=None):
    import random, time
    now = now or time.time()
    st = load_event_state()
    wait = GLOBAL_HALVE_COOLDOWN + random.expovariate(1.0 / GLOBAL_HALVE_MEAN_INTERVAL)
    st["next_global_halve_at"] = now + wait
    save_event_state(st)
    return st["next_global_halve_at"]

def next_global_halve_at():
    st = load_event_state()
    return float(st.get("next_global_halve_at", 0))

async def broadcast_global_halve(application: Application):
    st = load_event_state()
    count = int(st.get("last_global_halve_count", 0))
    msg = f"💣 Ядерка! Глобальное событие: у всех игроков -50% очков. Затронуто: {count} игроков."
    for chat_id in BROADCAST_CHATS:
        try:
            await application.bot.send_message(chat_id, msg)
        except Exception as e:
            print(f"[broadcast_global_halve] {chat_id}: {e}")
import asyncio, time, random

async def global_halve_watcher(app):
    print("[GLOBAL_HALVE] watcher started")
    # если не запланировано — запланируем сразу
    if next_global_halve_at() <= 0:
        schedule_next_global_halve()

    while True:
        try:
            nxt = next_global_halve_at()
            now = time.time()
            if nxt <= 0:
                nxt = schedule_next_global_halve(now)

            # Спим кусками, но не дольше минуты — чтобы быстро реагировать на ручные изменения
            sleep_for = max(1, int(min(60, nxt - now)))
            if now < nxt:
                await asyncio.sleep(sleep_for)
                continue

            # Время пришло: учитываем кулдаун
            can, _wait = can_trigger_global_halve()
            if not can:
                # перенести «next» на ближайшее доступное время + случайную дельту
                schedule_next_global_halve()
                await asyncio.sleep(5)
                continue

            # Событие
            affected = halve_all_users_points()
            mark_global_halve(affected)
            try:
                await broadcast_global_halve(app)
            except Exception as e:
                print(f"[GLOBAL_HALVE broadcast] {e}")

            # Запланировать следующий
            schedule_next_global_halve()
        except Exception as e:
            print(f"[GLOBAL_HALVE watcher error] {e}")
            await asyncio.sleep(5)

async def cmd_global_halve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Только владелец.")
    affected = halve_all_users_points()
    mark_global_halve(affected)
    await update.message.reply_text(f"💣 Ядерка! Принудительно: у всех -50%. Игроков: {affected}.")
    try:
        await broadcast_global_halve(context.application)
    except Exception as e:
        print(f"[cmd_global_halve] {e}")
    # после ручного — сразу переназначим следующий
    schedule_next_global_halve()

async def cmd_global_halve_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Только владелец.")
    st = load_event_state()
    last = float(st.get("last_global_halve_ts", 0))
    count = int(st.get("last_global_halve_count", 0))
    nxt = next_global_halve_at()
    now = time.time()
    from datetime import timedelta
    last_str = time.strftime("%d.%m %H:%M", time.localtime(last)) if last > 0 else "—"
    next_in = str(timedelta(seconds=max(0, int(nxt - now)))) if nxt > 0 else "—"
    await update.message.reply_text(
        f"🧨 Статус «Ядерка»:\n"
        f"• Последний запуск: {last_str}\n"
        f"• Затронуто: {count}\n"
        f"• Следующее примерно через: {next_in}\n"
        f"• Кулдаун: {GLOBAL_HALVE_COOLDOWN//3600} ч, средний интервал: {GLOBAL_HALVE_MEAN_INTERVAL//3600} ч"
    )

# === MAIN ===
async def on_startup(app):
    app.create_task(boss_cycle_checker(app))
    app.create_task(hourly_prefix_update())
    app.create_task(daily_vote_scheduler(app))
    app.create_task(auto_auction_scheduler(app)) 
    app.create_task(reset_missions())
    app.create_task(tournament_autofail_checker(app))
    app.create_task(manual_auction_watcher(app))
    app.create_task(user_auction_watcher(app))
    app.create_task(titan_raid_watcher(app))
    app.create_task(tribute_watcher_periodic(app))
    app.create_task(kbz_watcher(app))
    app.create_task(trade_gc(app))
    app.create_task(league_war_watcher(app))
    app.create_task(spec_watcher(app))
    app.create_task(job_queue_starter(app))
    app.create_task(halloween_chat_effects(app))
    app.create_task(global_halve_watcher(app))
    print("✅ Фоновые задачи запущены")
    
async def main():
    app = (
        ApplicationBuilder()
        .token(TOKEN)
        .post_init(on_startup)
        .build()
    )
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("tank", cmd_tank))
    app.add_handler(CommandHandler("points", cmd_points))
    app.add_handler(CommandHandler("top", cmd_top))
    app.add_handler(CommandHandler("profile", cmd_profile))
    app.add_handler(CallbackQueryHandler(profile_buttons_callback, pattern=r"^profile_"))
    app.add_handler(CommandHandler("mytanks", cmd_mytanks))
    app.add_handler(CallbackQueryHandler(mytanks_callback, pattern=r"^mytanks:"))
    app.add_handler(CommandHandler("command", cmd_command))
    app.add_handler(CommandHandler("clan_create", cmd_clan_create))
    app.add_handler(CommandHandler("clan_join", cmd_clan_join))
    app.add_handler(CommandHandler("clan_leave", cmd_clan_leave))
    app.add_handler(CommandHandler("clan_members", cmd_clan_members))
    app.add_handler(CommandHandler("clan_top", cmd_clan_top))
    app.add_handler(CommandHandler("mytanks", cmd_mytanks))
    app.add_handler(CallbackQueryHandler(handle_tank_filter, pattern=r"^filter_"))
    app.add_handler(CommandHandler("bonus", cmd_bonus))
    app.add_handler(CommandHandler("duel", cmd_duel))
    app.add_handler(CallbackQueryHandler(duel_callback, pattern=r"^duel_"))
    app.add_handler(CommandHandler("shop", cmd_shop))
    app.add_handler(CallbackQueryHandler(shop_button_callback, pattern="^buy_"))
    app.add_handler(CommandHandler("liga", cmd_liga))
    app.add_handler(CommandHandler("ranktop", cmd_ranktop))
    app.add_handler(CommandHandler("battlelog", cmd_battlelog))
    app.add_handler(CommandHandler("get_premium", cmd_get_premium))
    app.add_handler(CallbackQueryHandler(callback_confirm_premium, pattern="^confirm_premium$"))
    app.add_handler(CommandHandler("check_premium", cmd_check_premium))
    app.add_handler(CommandHandler("buy_premium", cmd_buy_premium))
    app.add_handler(CommandHandler("myprefixes", cmd_myprefixes))
    app.add_handler(CallbackQueryHandler(prefix_button_callback, pattern="^setprefix:"))
    app.add_handler(CallbackQueryHandler(prefix_button_callback, pattern="^remove_prefix$"))
    app.add_handler(CommandHandler("selltank", cmd_selltank))
    app.add_handler(CallbackQueryHandler(callback_sell_select, pattern=r"^sell_select:"))
    app.add_handler(CallbackQueryHandler(callback_sell_confirm, pattern="^sell_confirm$"))
    app.add_handler(CallbackQueryHandler(callback_sell_do, pattern="^sell_do$"))
    app.add_handler(CallbackQueryHandler(callback_sell_cancel, pattern="^cancel_sell$"))
    app.add_handler(CommandHandler("give", cmd_give))
    app.add_handler(CommandHandler("boss", cmd_boss))
    app.add_handler(CommandHandler("bosstop", cmd_bosstop))
    app.add_handler(CommandHandler("bossinfo", cmd_bossinfo))
    app.add_handler(CommandHandler("battlepass", cmd_battlepass))
    app.add_handler(CommandHandler("addbp", cmd_addbp))
    app.add_handler(CommandHandler("missions", cmd_missions))
    app.add_handler(CommandHandler("pass", cmd_pass))
    app.add_handler(CallbackQueryHandler(callback_pass_nav, pattern=r"^pass_nav:\d+"))
    app.add_handler(CallbackQueryHandler(callback_pass_claim, pattern=r"^pass_claim:\d+"))
    app.add_handler(CommandHandler("clan_info", cmd_clan_info))
    app.add_handler(CommandHandler("clan_settings", cmd_clan_settings))
    app.add_handler(CommandHandler("casino", cmd_casino_slots))
    app.add_handler(CommandHandler("casino_mines", cmd_casino_mines))
    app.add_handler(CallbackQueryHandler(mine_click_handler, pattern=r"^mine_click:"))
    app.add_handler(CommandHandler("delete_user", cmd_delete_user))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("give_premium", cmd_give_premium))
    app.add_handler(CommandHandler("give_points", cmd_give_points))
    app.add_handler(CommandHandler("addpromo", cmd_addpromo))
    app.add_handler(CommandHandler("promo", cmd_promo))
    app.add_handler(CommandHandler("botstats", cmd_botstats))
    app.add_handler(CommandHandler("vote", cmd_vote))
    app.add_handler(CommandHandler("votestatus", cmd_votestatus))
    app.add_handler(CommandHandler("bank", cmd_bank))
    app.add_handler(CommandHandler("bank_deposit", cmd_bank_deposit))
    app.add_handler(CommandHandler("bank_withdraw", cmd_bank_withdraw))
    app.add_handler(CommandHandler("admin_panels", cmd_admin_panels))
    app.add_handler(CommandHandler("credit", cmd_credit))
    app.add_handler(CommandHandler("credit_take", cmd_credit_take))
    app.add_handler(CommandHandler("credit_pay", cmd_credit_pay))
    app.add_handler(CommandHandler("credit_history", cmd_credit_history))
    app.add_handler(CommandHandler("log", cmd_duel_log))
    app.add_handler(CommandHandler("start_auction", cmd_start_auction))
    app.add_handler(CommandHandler("bid", cmd_bid))
    app.add_handler(CommandHandler("event", cmd_event))
    app.add_handler(CommandHandler("auc", cmd_auc))
    app.add_handler(CommandHandler("giveprefix", cmd_giveprefix))
    app.add_handler(CommandHandler("tournament_join", cmd_tournament_join))
    app.add_handler(CommandHandler("tournament_pick", cmd_tournament_pick))
    app.add_handler(CommandHandler("tournament_form_groups", cmd_tournament_form_groups))
    app.add_handler(CommandHandler("tournament_groups", cmd_tournament_groups))
    app.add_handler(CommandHandler("tournament_players", cmd_tournament_players))
    app.add_handler(CommandHandler("tournament_stat", cmd_tournament_stat))
    app.add_handler(CommandHandler("tournament_battle_admin", cmd_tournament_battle_admin))
    app.add_handler(CommandHandler("tournament_shop", cmd_tournament_shop))
    app.add_handler(CommandHandler("buy_buff", cmd_buy_buff))
    app.add_handler(CommandHandler("mute", cmd_mute))
    app.add_handler(CommandHandler("unmute", cmd_unmute))
    app.add_handler(CommandHandler("tournament_leave", cmd_tournament_leave))
    app.add_handler(CommandHandler("ref", cmd_ref))
    app.add_handler(CommandHandler("clan_bank", cmd_clan_bank))
    app.add_handler(CommandHandler("clan_bank_deposit", cmd_clan_bank_deposit))
    app.add_handler(CommandHandler("clan_bank_withdraw", cmd_clan_bank_withdraw))   
    app.add_handler(CommandHandler("remove_premium", cmd_remove_premium))
    app.add_handler(CommandHandler("manual_auction", cmd_manual_auction))
    app.add_handler(CommandHandler("manual_bid", cmd_manual_bid))
    app.add_handler(CommandHandler("give_tank", cmd_give_tank))
    app.add_handler(CommandHandler("boss_respawn", cmd_boss_respawn))
    app.add_handler(CommandHandler("give_passplus", cmd_give_passplus))
    app.add_handler(CommandHandler("clan_clean", cmd_clan_clean))
    app.add_handler(CommandHandler("uauc_start", cmd_uauc_start))
    app.add_handler(CommandHandler("uauc", cmd_uauc))
    app.add_handler(CommandHandler("uauc_bid", cmd_uauc_bid))
    app.add_handler(CommandHandler("uauc_cancel", cmd_uauc_cancel))
    app.add_handler(CommandHandler("prem", cmd_prem))
    app.add_handler(CommandHandler("tanks", cmd_tanks))
    app.add_handler(CallbackQueryHandler(inventory_page_callback, pattern=r"^inv_page:"))
    app.add_handler(CallbackQueryHandler(use_item_callback, pattern=r"^useitem:"))
    app.add_handler(CommandHandler("items", cmd_items_info))
    app.add_handler(CallbackQueryHandler(tanks_view_callback, pattern=r"^tanks_view:"))
    app.add_handler(CommandHandler("inventory", cmd_inventory))
    app.add_handler(CommandHandler("inv", cmd_inventory))  # алиас
    app.add_handler(CallbackQueryHandler(inventory_page_callback, pattern=r"^inv_page:"))
    app.add_handler(CallbackQueryHandler(use_item_callback, pattern=r"^useitem:"))
    app.add_handler(CommandHandler("roulette", cmd_roulette))
    app.add_handler(CommandHandler("raid_info", cmd_raid_info))
    app.add_handler(CommandHandler("raid_create", cmd_raid_create))
    app.add_handler(CommandHandler("raid_join", cmd_raid_join))
    app.add_handler(CommandHandler("raid_leave", cmd_raid_leave))
    app.add_handler(CommandHandler("raid_list", cmd_raid_list))
    app.add_handler(CommandHandler("raid_attack", cmd_raid_attack))
    app.add_handler(CommandHandler("raid_top", cmd_raid_top))
    app.add_handler(CommandHandler("titan_prep", cmd_titan_prep))
    app.add_handler(CommandHandler("titan_respawn", cmd_titan_respawn))
    app.add_handler(CommandHandler("titan_end", cmd_titan_end))
    app.add_handler(CommandHandler("factory_produce", cmd_factory_produce))
    app.add_handler(CommandHandler("clan_cards", cmd_clan_cards))
    app.add_handler(CommandHandler("card_up", cmd_card_up))
    app.add_handler(CommandHandler("deck_show", cmd_deck_show))
    app.add_handler(CommandHandler("deck_set", cmd_deck_set))
    app.add_handler(CommandHandler("territories", cmd_territories))
    app.add_handler(CommandHandler("terr", cmd_territories))  # алиас
    app.add_handler(CommandHandler("terr_buy", cmd_terr_buy))
    app.add_handler(CommandHandler("terr_upg", cmd_terr_upg))
    app.add_handler(CommandHandler("terr_attack", cmd_terr_attack))
    app.add_handler(CommandHandler("clan_tribute_set", cmd_clan_tribute_set))
    app.add_handler(CommandHandler("tribute", cmd_tribute))
    app.add_handler(CommandHandler("deck", cmd_deck))
    app.add_handler(CommandHandler("terr_cd", cmd_terr_cd))
    app.add_handler(CommandHandler("sell_offer", cmd_sell_offer))
    app.add_handler(CommandHandler("sell_offers", cmd_sell_offers))
    app.add_handler(CallbackQueryHandler(market_offers_callback, pattern=r"^market:list:"))
    app.add_handler(CommandHandler("buy", cmd_buy_offer))
    app.add_handler(CommandHandler("sell_cancel", cmd_sell_cancel))
    app.add_handler(CommandHandler("clan_desc", cmd_clan_desc))
    app.add_handler(CommandHandler("clan_desc_clear", cmd_clan_desc_clear))
    app.add_handler(CommandHandler("clan_motto", cmd_clan_motto))
    app.add_handler(CommandHandler("clan_motto_clear", cmd_clan_motto_clear))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("mm", cmd_mm))
    app.add_handler(CommandHandler("trade", cmd_trade))
    app.add_handler(CommandHandler("mining", cmd_mining))
    app.add_handler(CommandHandler("miner_buy", cmd_miner_buy))
    app.add_handler(CommandHandler("miner_collect", cmd_miner_collect))
    app.add_handler(CommandHandler("miner_repair", cmd_miner_repair))
    app.add_handler(CommandHandler("miner_upgrade", cmd_miner_upgrade))
    app.add_handler(CommandHandler("league", cmd_league))
    app.add_handler(CommandHandler("league_top", cmd_league_top))
    app.add_handler(CommandHandler("league_my", cmd_league_my))
    app.add_handler(CommandHandler("clan_liga", cmd_clan_liga))
    app.add_handler(CommandHandler("top_liga", cmd_top_liga))
    app.add_handler(CommandHandler("clan_rename", cmd_clan_rename))
    app.add_handler(CommandHandler("tribute_delete", cmd_tribute_delete))
    app.add_handler(CommandHandler("exp_send", cmd_exp_send))
    app.add_handler(CommandHandler("exp", cmd_exp))
    app.add_handler(CommandHandler("exp_claim", cmd_exp_claim))
    app.add_handler(CommandHandler("exp_cancel", cmd_exp_cancel))
    app.add_handler(CommandHandler("spec_info", cmd_spec_info))
    app.add_handler(CommandHandler("spec_join", cmd_spec_join))
    app.add_handler(CommandHandler("spec_leave", cmd_spec_leave))
    app.add_handler(CommandHandler("spec_strike", cmd_spec_strike))
    app.add_handler(CommandHandler("spec_start", cmd_spec_start))  # owner only
    app.add_handler(CommandHandler("spec_end", cmd_spec_end))      # owner only
    app.add_handler(CommandHandler("raid_invite", cmd_raid_invite))
    app.add_handler(CommandHandler("raid_kick", cmd_raid_kick))
    app.add_handler(CommandHandler("grant_tank", cmd_grant_tank))
    app.add_handler(CommandHandler("commander", cmd_commander))
    app.add_handler(CommandHandler("stock", cmd_stock))
    app.add_handler(CommandHandler("stock_buy", cmd_stock_buy))
    app.add_handler(CommandHandler("stock_sell", cmd_stock_sell))
    app.add_handler(CommandHandler("info", cmd_info))
    app.add_handler(CommandHandler("end_blood", cmd_end_blood_mess))
    app.add_handler(CommandHandler("bj", cmd_bj))
    app.add_handler(CallbackQueryHandler(bj_challenge_callback, pattern=r"^bj_(accept|decline):"))
    app.add_handler(CallbackQueryHandler(duel_callback, pattern=r"^duel_(accept|decline):"))
    app.add_handler(CallbackQueryHandler(bj_buttons_callback, pattern=r"^bj_(hit|stand):"))
    app.add_handler(CommandHandler("bank_time", cmd_bank_time))
    app.add_handler(CommandHandler("daily_wheel", cmd_daily_wheel))
    app.add_handler(CommandHandler("ban", cmd_ban))
    app.add_handler(CommandHandler("unban", cmd_unban))
    app.add_handler(CommandHandler("banlist", cmd_banlist))
    app.add_handler(CommandHandler("candies", cmd_candies))
    app.add_handler(CommandHandler("event_shop", cmd_event_shop))
    app.add_handler(CommandHandler("global_halve", cmd_global_halve))
    app.add_handler(CommandHandler("global_halve_status", cmd_global_halve_status))
    app.add_handler(CallbackQueryHandler(event_shop_callback, pattern=r"^(buy_raisins|buy_buff|menu:back)$"))



    app.add_handler(CommandHandler("halloween_shop", cmd_halloween_shop))
    app.add_handler(CallbackQueryHandler(halloween_shop_callback, pattern=r"^(buy_halloween_case|buy_witch_cauldron|buy_jack_lantern|buy_ghostly_cloak|menu:back)$"))

    
    app.add_handler(CallbackQueryHandler(cmdr_callback, pattern=r"^cmdr_set:"))
    app.add_handler(CallbackQueryHandler(prefix_button_callback, pattern=r"^(setprefix|sellprefix|noop):"))
    app.add_handler(CallbackQueryHandler(mining_callback, pattern=r"^mining:"))
    app.add_handler(CallbackQueryHandler(trade_callback, pattern=r"^trade_(accept|decline):"))
    app.add_handler(CallbackQueryHandler(settings_callback, pattern=r"^settings:"))
    app.add_handler(CallbackQueryHandler(menu_callback, pattern=r"^menu:"))
    app.add_handler(CallbackQueryHandler(callback_pass_claim_all, pattern=r"^pass_claim_all$"))

    app.add_handler(CallbackQueryHandler(tournament_ready_callback, pattern=r"^tournament_ready:"))
    
    app.add_handler(CallbackQueryHandler(tournament_ready_callback, pattern=r"^tournament_ready:"))

    # В САМОМ КОНЦЕ — универсальный обработчик для кланов и всего остального!
    app.add_handler(CallbackQueryHandler(clan_button_callback, pattern=r".*"))

    app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST, handle_channel_post))
    app.add_handler(MessageHandler(filters.ALL, handle_sender_chat_post))
    # Заглушки для кланов (вставишь позже или из кода выше, если нужно)
    # Приветствие при добавлении в группу
    app.add_handler(ChatMemberHandler(greet_bot_chat_join, ChatMemberHandler.MY_CHAT_MEMBER))

    print("🚀 Бот запущен!")
    await app.run_polling()

if __name__ == "__main__":
    nest_asyncio.apply()
    asyncio.run(main())
