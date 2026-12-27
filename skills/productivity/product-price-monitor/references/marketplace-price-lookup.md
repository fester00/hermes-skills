# Marketplace price lookup (bot-walled shops: Ozon, WB, Avito-class)

One-off "найди три варианта нормальных цен на X" on a Russian marketplace. Plain fetch dies on these
sites — Ozon: `curl` gets 307 → 403 `Antibot Challenge Page`; a bare `--headless=new` Chrome from a
datacenter / non-RU IP lands on «Похоже, нет соединения». The stealth-browser MCP clears the
challenge.

## Procedure

1. `mcp__stealth_browser__spawn_browser` — `headless=false`, `timezone_id="Europe/Moscow"`,
   viewport 1440×900.
2. Navigate `https://www.ozon.ru/search/?text=<query>&sort=price` (`&sort=rating` for the popular
   lots), `wait_until="domcontentloaded"`, then `sleep 6` and check the title — it must be the site's
   ("iphone - купить на OZON"), not "Antibot Challenge Page". Ozon rewrites the URL into
   `/category/smartfony-…/apple-…/` — that is the brand-filtered search and is fine.
3. Extract cards with one `execute_script` (DOM classes are hashed; anchor on product links):

   ```js
   (() => { const seen = new Map();
     document.querySelectorAll('a[href*="/product/"]').forEach(a => {
       const href = a.getAttribute('href').split('?')[0];
       let c = a;
       for (let i = 0; i < 6 && c; i++) { c = c.parentElement; if (!c) break;
         const t = (c.innerText || '').trim();
         if (t.includes('₽') && t.length > 80) {
           if (!seen.has(href) || seen.get(href).length < t.length) seen.set(href, t.slice(0, 400));
           break; } } });
     const price = s => parseInt((s.match(/([\d\s]+)\s₽/) || ['', '999999999'])[1].replace(/\s/g, '')) || 999999999;
     return Array.from(seen.entries()).map(([h, t]) => ({ href: h, text: t.replace(/\n+/g, ' | ') }))
       .sort((a, b) => price(a.text) - price(b.text)).slice(0, 20); })()
   ```

   The card text carries: price, strikethrough price, −N%, stock, «Бренд проверен», the full name
   with memory and colour, rating/reviews, delivery date.
4. Run the search per model you compare: `sort=price` gives the floor, `sort=rating` the popular
   lots. Canonical product URL is `https://www.ozon.ru/product/<slug>-<id>/` (drop `?at=`).
5. **Open every shortlisted product page** and read the ~900 chars around the first `₽`.

## What decides "a normal price"

- **Cross-border surcharge is not in the grid price.** Foreign-warehouse offers («Со склада продавца
  / партнёра Ozon, Dubai / Sharjah», «Условия доставки из-за рубежа») add a customs payment on the
  page: «79 447 ₽ · С банками 84 595 ₽ · С другими банками ~10 704 ₽ доплата за таможенный платёж».
  Total = price + surcharge (or the «с банками» figure). Quote the total and the breakdown.
- **Spread.** One model runs 30–40% between sellers (iPhone 18 Pro 12/256: 111 594 → 160 115 ₽).
  Pull `sort=price` first, then call the low half from «Бренд проверен»/Ozon sellers «normal».
- **Seller.** Read subscribers / orders / rating off the page: «Дубайский Экспресс · 168 K
  подписчиков · 487 K заказов · 4.9» vs «Zitex · 504 подписчика · 1 отзыв». A 10% cheaper lot from a
  small seller is a risk note, not a deal — say so.
- **Version.** `Global` / `USA` / `Dual eSIM` lots are eSIM-only (no nano-SIM tray); the `SIM+eSIM`
  version costs 5–10 k more. `Ростест (EAC)` is the official-import version.
- **Cheaper-elsewhere hint** on the page: «Есть дешевле или быстрее от 74 482 ₽» — check it before
  recommending. Also read condition, «Гарантия 1 год» and the return window (15 days cross-border).

## Pitfalls

- Searching `"<model> ростест"` drowns in Android clones called i18 Pro Max / i18promax — filter by
  exact brand and model string.
- Totals computed from the search grid alone are wrong (missing the customs surcharge).
- `get_page_content` on a listing exceeds the inline budget and is written to
  `element_clones/page_content_*.json`; parse that file instead of re-fetching the page.
- Finish with `mcp__stealth_browser__close_instance`; any Chrome you launch yourself goes through
  `terminal(background=true)` (a `nohup`/`setsid` wrapper is refused) and must be killed afterwards.
