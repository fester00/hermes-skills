---
name: lan-device-control
description: "Use when discovering or controlling devices on the LAN."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [lan, mdns, chromecast, android-tv, cast, dlna, adb]
    related_skills: [self-hosted-endpoint-verification]
---

## When to Use

Вопрос «можешь добраться до моего телевизора / колонки / приставки» или нужно узнать, что вообще
висит в локальной сети и что из этого управляемо. Дальше — Cast/Android TV, DIAL, ADB, mDNS.
Не про проброс своих сервисов наружу (это `self-hosted-endpoint-verification`) и не про роутер:
его настройки без явной просьбы владельца не трогаем, только читаем ARP/соседей.

# Устройства в LAN: найти и управлять

## 1. Разведка (без nmap/avahi)

Не полагайся на наличие `nmap`/`avahi-browse`/`adb` — их обычно нет. Разведка собирается из трёх
дешёвых источников, каждый в отдельном вызове:

1. `ip -4 addr show` + `ip neigh show` — своя сеть и уже известные соседи (ARP).
2. Скан портов по подсети: `scripts/lan_scan.py` (чистый stdlib, /24 за ~20 с). Опорные порты:
   `8008`/`8009` Chromecast HTTP/Cast v2, `7000` AirPlay, `6466`/`6467` Android TV Remote v2,
   `5555` ADB, `1900` UPnP, `8060` Roku ECP, `36669` Samsung, `80`/`443`/`8080` веб-морды.
3. mDNS через `zeroconf` (он же зависимость `pychromecast`): браузер по `_googlecast._tcp.local` и
   `_androidtvremote2._tcp.local` даёт **настоящий порт из SRV** и TXT-поля (`fn` friendly name,
   `md` модель). Порт Remote v2 не угадывай — у Android TV он бывает `6466`, а не `64667` из примеров.

Идентификация найденного:

- `http://<ip>:8008/setup/eureka_info?params=detail` → `name`, `ip_address`, версия Cast-стека;
- `http://<ip>:8008/ssdp/device-desc.xml` → `<friendlyName>`, `<modelName>`, `<manufacturer>`.

Имя в сети даёт владелец устройства и оно бывает «своё» (не по модели), а похожих устройств в LAN
может быть несколько — ищи по friendlyName, проверяй `manufacturer`/`modelName`, не цепляйся за
первое попавшееся с портом 8008.

## 2. Управление по Cast v2 (привязка не нужна)

`pychromecast` ставь в **отдельное venv проекта**, не в venv Hermes.

```python
casts, browser = pychromecast.get_chromecasts(timeout=8)
cast = next(c for c in casts if c.cast_info.friendly_name == "<имя>")
cast.wait(timeout=10)              # обязательно ДО любого действия
cast.set_volume(0.3); cast.set_volume_muted(False)
cast.start_app("233637DE")         # YouTube; id приложений — Cast app id, не package
cast.quit_app()
cast.play_media(url, "video/mp4")
cast.media_controller.play() / .pause() / .stop()
pychromecast.discovery.stop_discovery(browser)
```

- В `pychromecast` 14.x адрес/имя/модель лежат в `cast.cast_info` (`friendly_name`, `host`, `port`,
  `model_name`, `manufacturer`) — `cast.host` больше нет.
- Без `cast.wait(timeout=10)` до первого действия ловится `NotConnected: Chromecast … is connecting`:
  `get_chromecasts()` возвращает объект, у которого сокет ещё не поднят.
- Громкость, mute, запуск приложений и `play_media` работают **без всякой привязки** — начинай с них.
- После каждого действия перечитывай статус (`cast.status`, `c.media_controller.status`, `c.is_idle`)
  и показывай пользователю факт, а не намерение.

## 3. Пульт (Android TV Remote v2)

Нужна однократная PIN-привязка, поэтому **спроси владельца, у телевизора ли он**, прежде чем её начинать:
запуск пейринга рисует диалог с кодом на экране.

```python
from androidtvremote2 import AndroidTVRemote
r = AndroidTVRemote("hermes-agent", "cert.pem", "key.pem", host, api_port=6466, pair_port=6467)
await r.async_generate_cert_if_missing()
await r.async_start_pairing()          # на экране ТВ 6-значный код
await r.async_finish_pairing(code)     # сертификат оставляем в certs/ проекта
await r.async_connect()
await r.send_key_command("KEYCODE_HOME") / send_text("…") / send_launch_app_command(pkg)
```

До привязки любое подключение отдаёт `InvalidAuth — Need to pair again`; это не поломка сети.

- Код на экране ТВ **шестизначный буквенно-цифровой** (hex, напр. `9C90E2`), а не шестизначный цифровой:
  фильтровать `isdigit()` нельзя — принимай 6 любых alnum и апгрейди до верхнего регистра.
- Сессия пейринга живёт в том же процессе: `async_start_pairing()` без последующего
  `async_finish_pairing(code)` в том же запуске бесполезна — код, введённый после перезапуска скрипта,
  не примется (на ТВ появится новый). Поэтому держи процесс живым (фоновый скрипт, ждущий код в файле
  `pair_code.txt`), а не двумя отдельными запусками.
- В `androidtvremote2` 1.5.x `send_key_command`, `send_text`, `send_launch_app_command` — **синхронные**
  (не корутины): `await` даёт `TypeError: 'NoneType' object can't be awaited`. Async там только
  `async_connect`, `async_start_pairing`, `async_finish_pairing`, `async_get_name_and_mac`.
- Запуск приложений через Remote v2 ненадёжен: `send_launch_app_command(pkg)` уходит как
  `remote_app_link_launch_request` с `market://launch?id=<pkg>`, ТВ отвечает
  `Received an error from the device: …` и остаётся на экране настроек. Не обещай запуск по пакету
  через пульт: по Cast app id (`cast.start_app("233637DE")`) работает, произвольные пакеты — только ADB.
- Поле `app` в статусе обновляется с задержкой в несколько секунд: после `key home` или запуска
  перечитывай статус через 3–6 с, иначе увидишь прошлое приложение и решишь, что действие не сработало.
- Готовый держатель сессии пейринга — `scripts/pair_wait.py` (`--host`, код кладётся в файл
  `--code-file`): запускать в фоне, пока владелец смотрит на экран ТВ.
Ключи: `KEYCODE_DPAD_*`, `KEYCODE_DPAD_CENTER`, `KEYCODE_BACK`, `KEYCODE_HOME`, `KEYCODE_VOLUME_*`,
`KEYCODE_POWER`, `KEYCODE_MEDIA_PLAY_PAUSE`, `KEYCODE_MENU`.

## 4. ADB по Wi-Fi (установка APK, скриншоты, запуск по пакету)

Нужен для того, чего не умеют Cast и пульт: запуск произвольных пакетов, `adb install`, `input text`,
скриншоты. Включает владелец руками на самом ТВ — попроси и подожди, сам этого не ускоришь.

1. `adb` без sudo: скачать `https://dl.google.com/android/repository/platform-tools-latest-linux.zip`,
   распаковать в каталог проекта (`<project>/platform-tools-dl/platform-tools/adb`), PATH не трогать.
2. Режим разработчика на Google TV / Android TV: **Настройки → Система → Об устройстве → «Сборка ОС
   Android TV»** (строка вида `STT2.… release-keys`) — нажать ОК 7 раз; затем **Система → «Для
   разработчиков»** → включить **«Отладка по сети»** (на Android 11+ — вместе с диалогом сопряжения).
3. Список «Для разработчиков» длинный: отладка (USB / по сети) — в **начале**, а внизу, куда обычно
   долистывают, лежат «Размер буфера журнала», «Серт. беспроводн. мониторов», «Конфигурация USB».
   По хвосту списка нельзя делать вывод «такого пункта нет» — сначала пролистать наверх; если владелец
   присылает фото с нижними строками, попроси пролистать в начало, а не предлагай обходные пути.
4. На Android **13+** включение «Отладки по сети» показывает диалог с `IP:порт` и 6-символьным
   кодом сопряжения; код живёт недолго — держи окно открытым. Подключение: `adb pair <ip>:<pair-port> <code>`,
   затем `adb connect <ip>:5555`.
   **На Android 12 и ниже (частый Google TV) пункта «Отладка по сети» нет вообще** — не ищи обходных путей
   и не гоняй владельца по меню. Достаточно включить «Отладка по USB» (первый пункт в начале «Для разработчиков»):
   после этого `adbd` слушает **5555 в сети**, `adb connect <ip>:5555` даёт `unauthorized`,
   на экране ТВ всплывает «Разрешить отладку по USB?» — владелец жмёт «Разрешить», и устройство становится `device`.
   (Проверено на TCL Smart TV Pro, Android 12.) Кабель при этом не нужен, ТВ может быть по Wi-Fi.
   `adb mdns services` при этом пуст — это не признак отсутствия отладки.
5. После `adb connect`: `adb shell pm list packages`, `adb shell monkey -p <pkg> 1` (или
   `am start -n <pkg>/<activity>`), `adb exec-out screencap -p > shot.png`,
   `adb shell input keyevent KEYCODE_HOME`.
6. Защищённый контент (онлайн-кинотеатры, Netflix) через `screencap` идёт чёрным кадром из-за DRM-флага,
   а в самом плеере `screencap` вообще возвращает 0 байт — там ориентируйся по `dumpsys`/логам.
7. Клик по надписи, а не по координатам: `uiautomator dump /sdcard/ui.xml` + `cat` даёт XML с `bounds` и
   `text`, тап — `input tap cx cy` по центру `bounds` (обёртка `tv_ui.py ls|click` в проекте).
   В видеоплеерах дамп пуст (нет текстовых нод) — это норма, не ошибка.
   там ориентируйся по `dumpsys`/состоянию приложения, а не по картинке. Заранее предупреди владельца.

## Запуск конкретного ролика YouTube TV

- Схема `vnd.youtube:<id>` на TCL молча не переключает ролик (остаётся то, что играло). Работает https-URL через ShellActivity:
  `am start -n com.google.android.youtube.tv/com.google.android.apps.youtube.tv.activity.ShellActivity -a android.intent.action.VIEW -d "https://www.youtube.com/watch?v=<id>"`.
- Активность под такой intent найдёшь без угадывания: `cmd package query-activities -a android.intent.action.VIEW -d "https://www.youtube.com/watch?v=<id>"`.
- Что реально играет — видно в `dumpsys media_session | grep -E "PlaybackState|metadata:"` (или в `tv_status.py`: `PLAYING '<title>' <artist>` с позицией). Во время воспроизведения `screencap` чёрный — проверяй по media_session, а не по картинке.
- На экране выбора аккаунта YouTube `uiautomator` пуст — жми по координатам (на 1920×1080 «Войти как гость» ≈ `958 778`).

## Чего нет

- ADB-путь закрыт, пока владелец не включит в «Для разработчиков» хотя бы «Отладка по USB»
  (на Android 12+ этого достаточно, чтобы открылся 5555); до этого порт 5555 отвечает
  connection refused — это не поломка сети.
- Скриншот/видео экрана через Cast-канал не отдаётся; открытый порт AirPlay не означает управляемость.
- Параметры конкретного устройства (IP, uuid, порты, статус привязки) в скилл не пиши — держи их в заметке
  vault (у владельца — `02 - Areas/System Environment/`), а в проекте — короткий README с командами.

## Pitfalls

- Сервисы и пульты запускай как отдельный маленький проект в `/mnt/data/natan-storage/<name>` со своим
  `.venv` и скриптами (`tv_status.py`, `tv_remote.py` рядом с `README.md`) — их потом удобно переиспользовать
  и цитировать одной строкой.
- Процессы, которые должны жить долго, из Hermes поднимай `terminal(background=true)`; `nohup`/`&` в
  foreground-команде блокирует guard.
- Действия на устройстве видны людям (запуск приложения, громкость, диалог пейринга): для теста
  возьми безобидное действие и верни состояние назад (`start_app` → `quit_app`), а не крути громкость наугад.
- Порт и имя службы в mDNS-ответе — источник истины; хардкод номера порта из чужого примера ломает
  подключение молча (connection refused выглядит как «устройство не поддерживает»).
