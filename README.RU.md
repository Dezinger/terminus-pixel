# Terminus Pixel — пиксель-точные векторные шрифты [Terminus](http://terminus-font.sourceforge.net/) для приложений на Chromium

[English README →](README.md)

Chromium-приложения (Electron-IDE, браузеры) **не отрисовывают битмапные шрифты**
(OTB/PCF) — вместо битмапного Terminus получаем невидимые глифы или fallback.
Этот проект превращает битмапные strikes шрифта Terminus в векторные TTF, где
**каждый пиксель битмапа — идеальный квадрат**: без трассировки, глиф совпадает
с битмапом пиксель-в-пиксель, включая псевдографику (таблицы в терминале рисуются
без разрывов и утолщений на стыках).

## Состав

| Файл | Описание |
|---|---|
| `build-terminus-pixel.py` | Генератор: читает EBDT/EBLC strikes из OTB и собирает TTF |
| `TerminusPixel{12,14,16}-{Medium,Bold}.ttf` | Готовые шрифты: 12/14/16 px, настоящий Bold, 1317 глифов, кириллица |
| `fontconfig-terminus-pixel.conf` | Правило fontconfig для чёткого рендера (`antialias=false`, `hinting=false`, `hintstyle=hintnone`) |

## Установка

```sh
cp TerminusPixel*.ttf ~/.local/share/fonts/ && fc-cache -f
# правило из fontconfig-terminus-pixel.conf добавить в ~/.config/fontconfig/fonts.conf
```

**Использование:** размер шрифта должен совпадать с номером семейства —
«Terminus Pixel 12» при 12 px (кратный 24 тоже чёткий). Нужен крупнее —
«Terminus Pixel 14» + 14 px.

Проверено на Ubuntu 22.04 / GNOME / Wayland в терминале Orca IDE (xterm.js на
Skia/FreeType); должно работать в любом Chromium-приложении с fontconfig.

## Сборка из OTB

```sh
python3 build-terminus-pixel.py   # нужен fontTools (pip install fonttools), на Ubuntu — пакет fonts-terminus
```

## Подводные камни (добыты отладкой)

1. **fontTools: lsb в hmtx обязан равняться фактическому xMin контуров.** Если
   передать `lsb=0`, а контур начинается с x=32 юнита — компилятор glyf *сдвинет
   контуры* к lsb. Симптом: все глифы с ненулевым left bearing (вся псевдографика)
   «уехали» по горизонтали.
2. **Автохинтинг FreeType/Skia раздувает смыкающиеся прямоугольники.** Глиф из
   нескольких касающихся rects (горизонтальный штрих + вертикаль) рендерит
   горизонтальные штрихи высотой 2px на стыках. Chromium игнорирует fontconfig
   `hintstyle=hintnone` — настроить нельзя, лечится только геометрией: для
   U+2500–257F контур строится **одной замкнутой границей** пиксельного множества
   (marching squares) — автохинтингу нечего «выравнивать».
3. **Минимальный размер шрифта в приложении:** размеры ниже минимума (в Orca — 10)
   рендерят текст невидимым; у битмапных strikes мелких размеров всё равно нет.

## Лицензия

Шрифты — производные от Terminus Font: **SIL Open Font License 1.1**,
© Dimitar Toshkov Zhekov, **Reserved Font Name «Terminus Font»** — при публичном
распространении переименуйте семейства (например, «Pixel Term 12»); локальное
использование не затронуто. Генератор — public domain, делайте что хотите.

## Origin

Собрано при настройке терминала Orca IDE (stablyai) на Ubuntu 22.04 / GNOME /
Wayland: битмапный Terminus системного gnome-terminal, воспроизведённый
пиксель-в-пиксель внутри Chromium-приложения.
