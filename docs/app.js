(() => {
  'use strict';

  const PACKS = [
    {
      credits: 10,
      name: { ru: 'Пробный', en: 'Trial' },
      usd: 2,
      rub: 200,
      xtr: 155,
      savings: null,
      highlight: null,
      tributeUrl: 'https://web.tribute.tg/p/MzN',
      gumroadUrl: 'https://danyasuhon.gumroad.com/l/ai-pbr-10-gens'
    },
    {
      credits: 50,
      name: { ru: 'Мини', en: 'Mini' },
      usd: 5,
      rub: 500,
      xtr: 385,
      savings: null,
      highlight: null,
      tributeUrl: 'https://web.tribute.tg/p/MzP',
      gumroadUrl: 'https://danyasuhon.gumroad.com/l/ai-pbr-50-gens'
    },
    {
      credits: 100,
      name: { ru: 'Старт', en: 'Starter' },
      usd: 10,
      rub: 1000,
      xtr: 770,
      savings: null,
      highlight: null,
      tributeUrl: 'https://web.tribute.tg/p/MzQ',
      gumroadUrl: 'https://danyasuhon.gumroad.com/l/ai-pbr-100-gens'
    },
    {
      credits: 250,
      name: { ru: 'Про', en: 'Pro' },
      usd: 20,
      rub: 1700,
      xtr: 1540,
      savings: { ru: 'Экономия 20%', en: 'Save 20%' },
      highlight: 'popular',
      tributeUrl: 'https://web.tribute.tg/p/MzR',
      gumroadUrl: 'https://danyasuhon.gumroad.com/l/ai-pbr-250-gens'
    },
    {
      credits: 500,
      name: { ru: 'Студия', en: 'Studio' },
      usd: 35,
      rub: 3000,
      xtr: 2695,
      savings: { ru: 'Экономия 30%', en: 'Save 30%' },
      highlight: 'best',
      tributeUrl: 'https://web.tribute.tg/p/MzT',
      gumroadUrl: 'https://danyasuhon.gumroad.com/l/ai-pbr-500-gens'
    }
  ];

  const I18N = {
    ru: {
      'brand.sub': '3D & AI Pipeline Studio',
      'nav.product': 'Продукт',
      'nav.features': 'Возможности',
      'nav.pricing': 'Оплата и тарифы',
      'nav.platforms': 'Платформы',
      'nav.resources': 'Ресурсы',
      'nav.cta': 'Купить кредиты',
      'hero.badge': 'NEUROPLUGIN LAB • PRODUCT #01 • v2.1.5',
      'hero.lead': 'Универсальная Zero-C++ студия AI и процедурных PBR-материалов для <strong>Unreal Engine 5.4–5.8</strong>, <strong>Blender 3.6–5.1+ (Cycles/EEVEE)</strong> и <strong>Autodesk 3ds Max 2022–2026 (Corona)</strong>. Единый кошелёк и Copy ID для всех трёх DCC — без подписок.',
      'hero.ctaBuy': 'Выбрать форму оплаты',
      'hero.ctaFree': 'Скачать Free Edition',
      'hero.chip1': '5 PBR-карт (Albedo · Normal · Roughness · AO · Height)',
      'hero.chip2': '1K / 2K / 4K',
      'hero.chip3': '3 DCC · 1 Wallet',
      'hero.chip4': 'Free Offline + Local ComfyUI',
      'hero.chip5': 'MCP Server + Code Mode (AI Agents)',
      'hero.videoBadge': 'ДЕМО-ОБЗОР • 1 КЛИК ЗАГРУЗКИ',
      'hero.videoNote': 'Видео загружается только по клику (youtube-nocookie)',
      'split.freeBadge': 'FREE FOREVER • $0',
      'split.freeTitle': 'Полная офлайн-студия бесплатно',
      'split.freeDesc': 'Все встроенные инструменты сборки, смешивания, антитайлинга и работы с локальным ComfyUI открыты навсегда без подписки и без обязательных платежей.',
      'split.free1': 'Auto Master Material Builder, 4-Layer Corona-Style Mixer и Anti-Tiling Studio',
      'split.free2': 'Procedural Seams & Tiles, 4-Channel R/G/B/A Mesh Paint и Polygon ID Raycast',
      'split.free3': '1-Click Deferred Decals и 3D WPO/POM Displacement',
      'split.free4': '0-Gen мгновенный синтез металлов (Polished/Brushed) и офлайн-сборщик From Maps',
      'split.free5': 'Бесплатный режим Local ComfyUI на вашей видеокарте (0 кредитов)',
      'split.cloudBadge': 'CLOUD AI • PAY-AS-YOU-GO',
      'split.cloudTitle': 'Облачная AI-генерация без 24 ГБ GPU',
      'split.cloudDesc': 'Не нужно ставить ComfyUI или держать мощную видеокарту — получайте бесшовные 5-картовые PBR-материалы прямо внутри движка за одноразовые ключи.',
      'split.cloud1': 'Кредиты никогда не сгорают — платите только за нужные пакеты',
      'split.cloud2': 'Единый баланс и Copy ID работают сразу в UE5, Blender и 3ds Max',
      'split.cloud3': 'Мгновенная выдача одноразового 12-словного ключа активации',
      'features.kicker': 'ВОЗМОЖНОСТИ СТУДИИ',
      'features.title': 'От идеи до готового PBR-шейдера за один клик',
      'features.subtitle': 'Архитектурный инструментарий без ручной сборки спагетти из нод — подходит для интерьеров, экстерьеров и real-time пайплайнов.',
      'feat.f1Title': 'AI 5-Map PBR Synthesis',
      'feat.f1Desc': 'Генерация бесшовных Albedo, Normal, Roughness, AO и Height в 1K, 2K или 4K с автоматическим лечением артефактов Normal/Height.',
      'feat.f2Title': '4-Layer Mixer & Anti-Tiling',
      'feat.f2Desc': 'Многослойное смешивание в стиле Corona, процедурные маски и встроенный Anti-Tiling Studio для устранения видимого повтора текстур.',
      'feat.f3Title': 'Procedural Seams & 3D WPO',
      'feat.f3Desc': 'Генератор швов, плитки и раскладок плюс реальный 3D Displacement через Subdivision + WPO/POM для выразительного рельефа.',
      'feat.f4Title': 'Polygon ID, Mesh Paint & Decals',
      'feat.f4Desc': 'Raycast-выделение полигонов, назначение слотов по граням, 4-канальный R/G/B/A Vertex Paint и Deferred Decals в один клик.',
      'feat.f5Title': '0-Gen Metals & Offline From Maps',
      'feat.f5Desc': 'Мгновенный физически корректный синтез полированных и шлифованных металлов за 0 кредитов плюс сборка из любых готовых карт.',
      'feat.f6Title': '3 DCC · Единый кошелёк',
      'feat.f6Desc': 'Один аппаратный Copy ID и общий баланс кредитов синхронно работают в Unreal Engine 5.4–5.8, Blender 3.6–5.1+ и 3ds Max 2022–2026.',
      'pricing.kicker': 'ФОРМЫ ОПЛАТЫ И ТАРИФЫ',
      'pricing.title': 'Выберите удобный способ оплаты',
      'pricing.subtitle': 'Все пакеты дают одноразовый 12-словный ключ без срока действия. Переключайте вкладки ниже, чтобы увидеть цены и прямые ссылки оплаты.',
      'pay.tributeTitle': 'Tribute • МИР / СБП',
      'pay.tributeSub': 'Карты РФ & Visa/MC · RUB',
      'pay.gumroadTitle': 'Gumroad • Global',
      'pay.gumroadSub': 'Visa / MC / PayPal / Apple Pay',
      'pay.starsTitle': 'Telegram Stars',
      'pay.starsSub': 'Внутри Telegram · XTR',
      'pricing.noExpire': 'Ключи не сгорают • Без подписок',
      'freeBanner.badge': 'FREE EDITION • $0',
      'freeBanner.title': 'Начните бесплатно — плагин со всеми офлайн-инструментами',
      'freeBanner.desc': 'Скачайте базовую версию бесплатно на любой платформе. Полный набор PBR-инструментов, 0-Gen металлы, офлайн-сборщик карт и локальный ComfyUI работают сразу без покупки кредитов.',
      'freeBanner.gumroad': 'Gumroad ($0+)',
      'freeBanner.fab': 'Fab (Epic Games)',
      'freeBanner.github': 'GitHub Releases',
      'steps.s1Title': 'Выберите пакет',
      'steps.s1Desc': 'Оплатите через Tribute (МИР/СБП), Gumroad или Telegram Stars.',
      'steps.s2Title': 'Получите 12-словный ключ',
      'steps.s2Desc': 'Одноразовый ключ приходит мгновенно и сохраняется в Key Vault внутри Telegram-бота.',
      'steps.s3Title': 'Активируйте в 1 клик',
      'steps.s3Desc': 'Вставьте ключ во вкладке Activation — баланс сразу доступен в UE5, Blender и 3ds Max.',
      'platforms.kicker': 'ПЛАТФОРМЫ',
      'platforms.title': 'Где скачать и приобрести',
      'platforms.subtitle': 'Официальные витрины NeuroPlugin Lab — выбирайте ту экосистему, в которой привыкли работать.',
      'plat.fabDesc': 'Официальная страница продукта на площадке Fab от Epic Games для удобной установки и отслеживания обновлений в экосистеме Unreal Engine.',
      'plat.fabBtn': 'Открыть на Fab',
      'plat.gumroadDesc': 'Free Edition ($0+) и все 5 пакетов генераций ($2–$35). Оплата картами Visa/Mastercard, PayPal, Apple Pay и Google Pay по всему миру.',
      'plat.gumroadBtn': 'Открыть Gumroad',
      'plat.githubDesc': 'Ветки под каждую версию UE 5.4–5.8, модули для Blender 3.6–5.1+, 3ds Max 2022–2026 (Corona) с 1-клик установщиком (.bat) и MCP Server & Code Mode (MCP/) для AI-агентов.',
      'plat.githubBtn': 'Открыть репозиторий',
      'plat.tgDesc': 'Официальный магазин-бот: оплата картами РФ/СБП (Tribute), Telegram Stars и личное хранилище купленных ключей (Key Vault).',
      'plat.keyVault': 'Key Vault (мои ключи) ↗',
      'plat.tgBtn': 'Открыть Telegram-бот',
      'res.docsKicker': 'ДОКУМЕНТАЦИЯ',
      'res.docsTitle': 'Официальные руководства PDF',
      'res.docsDesc': 'Подробные мануалы по установке, настройке, локальному ComfyUI, 4-слойному миксеру и активации ключей.',
      'res.manualRuTitle': 'Руководство AI PBR Studio v2 (RU)',
      'res.manualEnTitle': 'AI PBR Studio v2 Manual (EN)',
      'res.affKicker': 'ПАРТНЁРСКАЯ ПРОГРАММА • 30%',
      'res.affTitle': 'Зарабатывайте 30% с каждой продажи',
      'res.affDesc': 'Рекомендуйте AI PBR Material Studio коллегам, студентам и зрителям вашего канала — получайте 30% с покупок на всех платформах.',
      'res.affTg': 'Telegram Bot (Stars)',
      'res.affTribute': 'Tribute (МИР / СБП)',
      'res.roadKicker': 'ДОРОЖНАЯ КАРТА ЛАБОРАТОРИИ',
      'res.roadTitle': 'Экосистема NeuroPlugin Lab',
      'res.road1Desc': 'UE 5.4–5.8 · Blender 3.6–5.1+ · 3ds Max Corona',
      'res.road2Title': 'Новые инструменты ArchViz & Real-Time',
      'res.road2Desc': 'Следующие AI-пайплайн плагины NeuroPlugin Lab скоро в релизе.',
      'footer.tagline': 'AI-инструменты для 3D, ArchViz и Unreal Engine 5',
      'footer.community': 'Сообщество',
      'footer.products': 'Покупка и код',
      'footer.support': 'Поддержка',
      'footer.manualRu': 'PDF-мануал (RU)',
      'footer.manualEn': 'PDF Manual (EN)'
    },
    en: {
      'brand.sub': '3D & AI Pipeline Studio',
      'nav.product': 'Product',
      'nav.features': 'Features',
      'nav.pricing': 'Payment & Pricing',
      'nav.platforms': 'Platforms',
      'nav.resources': 'Resources',
      'nav.cta': 'Buy Credits',
      'hero.badge': 'NEUROPLUGIN LAB • PRODUCT #01 • v2.1.5',
      'hero.lead': 'Universal Zero-C++ AI & Procedural PBR Material Studio for <strong>Unreal Engine 5.4–5.8</strong>, <strong>Blender 3.6–5.1+ (Cycles/EEVEE)</strong>, and <strong>Autodesk 3ds Max 2022–2026 (Corona)</strong>. One shared Copy ID &amp; Wallet across all 3 DCCs — no subscriptions.',
      'hero.ctaBuy': 'Choose Payment Method',
      'hero.ctaFree': 'Download Free Edition',
      'hero.chip1': '5 PBR Maps (Albedo · Normal · Roughness · AO · Height)',
      'hero.chip2': '1K / 2K / 4K',
      'hero.chip3': '3 DCCs · 1 Wallet',
      'hero.chip4': 'Free Offline + Local ComfyUI',
      'hero.chip5': 'MCP Server + Code Mode (AI Agents)',
      'hero.videoBadge': 'DEMO OVERVIEW • CLICK TO LOAD',
      'hero.videoNote': 'Video loads only on click (youtube-nocookie)',
      'split.freeBadge': 'FREE FOREVER • $0',
      'split.freeTitle': 'Full Offline Studio for Free',
      'split.freeDesc': 'Every built-in authoring, mixing, anti-tiling, and local ComfyUI workflow stays free forever — no subscription and no mandatory purchase.',
      'split.free1': 'Auto Master Material Builder, 4-Layer Corona-Style Mixer & Anti-Tiling Studio',
      'split.free2': 'Procedural Seams & Tiles, 4-Channel R/G/B/A Mesh Paint & Polygon ID Raycast',
      'split.free3': '1-Click Deferred Decals & 3D WPO/POM Displacement',
      'split.free4': '0-Gen Instant Physical Metals (Polished/Brushed) & Offline From Maps Assembler',
      'split.free5': 'Free Local ComfyUI mode running on your own GPU (0 credits)',
      'split.cloudBadge': 'CLOUD AI • PAY-AS-YOU-GO',
      'split.cloudTitle': 'Cloud AI Synthesis Without a 24 GB GPU',
      'split.cloudDesc': 'No ComfyUI setup or heavy workstation required — generate seamless 5-map PBR shaders straight inside your DCC with single-use keys.',
      'split.cloud1': 'Credits never expire — top up only when you need them',
      'split.cloud2': 'Shared wallet & Copy ID synced across UE5, Blender, and 3ds Max',
      'split.cloud3': 'Instant delivery of single-use 12-word activation keys',
      'features.kicker': 'CORE CAPABILITIES',
      'features.title': 'From Idea to Production PBR Shader in One Click',
      'features.subtitle': 'Purpose-built ArchViz & real-time tooling without spaghetti node graphs — ready for interiors, exteriors, and lookdev.',
      'feat.f1Title': 'AI 5-Map PBR Synthesis',
      'feat.f1Desc': 'Generate seamless Albedo, Normal, Roughness, AO, and Height in 1K, 2K, or 4K with automatic Normal/Height dipole artifact healing.',
      'feat.f2Title': '4-Layer Mixer & Anti-Tiling',
      'feat.f2Desc': 'Corona-style multi-layer blending, procedural masks, and Anti-Tiling Studio to eliminate visible repetition across large surfaces.',
      'feat.f3Title': 'Procedural Seams & 3D WPO',
      'feat.f3Desc': 'Procedural tile/seam generator plus true 3D geometric subdivision with WPO/POM displacement for tactile surface relief.',
      'feat.f4Title': 'Polygon ID, Mesh Paint & Decals',
      'feat.f4Desc': 'Raycast Polygon ID face slot assignment, 4-channel R/G/B/A Vertex Mesh Paint, and 1-click Deferred Decals.',
      'feat.f5Title': '0-Gen Metals & Offline From Maps',
      'feat.f5Desc': 'Instant physically based polished & brushed metals for 0 credits plus a fast offline PBR assembler for existing texture maps.',
      'feat.f6Title': '3 DCCs · One Shared Wallet',
      'feat.f6Desc': 'A single hardware Copy ID and credit balance work seamlessly across Unreal Engine 5.4–5.8, Blender 3.6–5.1+, and 3ds Max 2022–2026.',
      'pricing.kicker': 'PAYMENT METHODS & PRICING',
      'pricing.title': 'Pick Your Preferred Payment Method',
      'pricing.subtitle': 'Every pack issues a single-use 12-word key that never expires. Switch tabs below to inspect prices and direct checkout links.',
      'pay.tributeTitle': 'Tribute • MIR / SBP',
      'pay.tributeSub': 'RU Cards & Visa/MC · RUB',
      'pay.gumroadTitle': 'Gumroad • Global',
      'pay.gumroadSub': 'Visa / MC / PayPal / Apple Pay',
      'pay.starsTitle': 'Telegram Stars',
      'pay.starsSub': 'In-Telegram · XTR',
      'pricing.noExpire': 'Keys never expire • No subscriptions',
      'freeBanner.badge': 'FREE EDITION • $0',
      'freeBanner.title': 'Start Free — Full Offline Material Studio Included',
      'freeBanner.desc': 'Download the base edition for free on any platform. All core PBR tools, 0-Gen metals, offline map assembly, and local ComfyUI work right out of the box.',
      'freeBanner.gumroad': 'Gumroad ($0+)',
      'freeBanner.fab': 'Fab (Epic Games)',
      'freeBanner.github': 'GitHub Releases',
      'steps.s1Title': 'Choose a Credit Pack',
      'steps.s1Desc': 'Pay via Gumroad, Tribute (MIR/SBP), or Telegram Stars.',
      'steps.s2Title': 'Get a 12-Word Key',
      'steps.s2Desc': 'Your single-use key arrives instantly and is stored inside the Telegram bot Key Vault.',
      'steps.s3Title': 'Activate in One Click',
      'steps.s3Desc': 'Paste the key in the Activation tab — your balance syncs across UE5, Blender & 3ds Max.',
      'platforms.kicker': 'PLATFORMS',
      'platforms.title': 'Where to Buy & Download',
      'platforms.subtitle': 'Official NeuroPlugin Lab storefronts — pick the platform that fits your workflow.',
      'plat.fabDesc': 'Official Epic Games Fab Marketplace listing for seamless Unreal Engine discovery and version updates.',
      'plat.fabBtn': 'Open on Fab',
      'plat.gumroadDesc': 'Free Edition ($0+) plus all 5 credit packs ($2–$35). Global checkout via Visa/Mastercard, PayPal, Apple Pay & Google Pay.',
      'plat.gumroadBtn': 'Open Gumroad',
      'plat.githubDesc': 'Dedicated branches for UE 5.4–5.8, plus Blender 3.6–5.1+, 3ds Max 2022–2026 (Corona) with 1-click .bat installer, and MCP Server & Code Mode (MCP/) for AI agents.',
      'plat.githubBtn': 'Open Repository',
      'plat.tgDesc': 'Official shop bot: Tribute (MIR/SBP), Telegram Stars, and your persistent Key Vault.',
      'plat.keyVault': 'Key Vault (my keys) ↗',
      'plat.tgBtn': 'Open Telegram Bot',
      'res.docsKicker': 'DOCUMENTATION',
      'res.docsTitle': 'Official PDF Manuals',
      'res.docsDesc': 'Complete guides covering installation, local ComfyUI, the 4-layer mixer, and key activation.',
      'res.manualRuTitle': 'AI PBR Studio v2 Manual (RU)',
      'res.manualEnTitle': 'AI PBR Studio v2 Manual (EN)',
      'res.affKicker': 'AFFILIATE PROGRAM • 30%',
      'res.affTitle': 'Earn 30% on Every Sale',
      'res.affDesc': 'Share AI PBR Material Studio with teams, students, or your audience and earn 30% commission across all platforms.',
      'res.affTg': 'Telegram Bot (Stars)',
      'res.affTribute': 'Tribute (MIR / SBP)',
      'res.roadKicker': 'LAB ROADMAP',
      'res.roadTitle': 'NeuroPlugin Lab Ecosystem',
      'res.road1Desc': 'UE 5.4–5.8 · Blender 3.6–5.1+ · 3ds Max Corona',
      'res.road2Title': 'Next ArchViz & Real-Time Pipeline Tools',
      'res.road2Desc': 'More NeuroPlugin Lab AI workflow plugins are currently in R&D.',
      'footer.tagline': 'AI tools for 3D, ArchViz & Unreal Engine 5',
      'footer.community': 'Community',
      'footer.products': 'Store & Code',
      'footer.support': 'Support',
      'footer.manualRu': 'PDF Manual (RU)',
      'footer.manualEn': 'PDF Manual (EN)'
    }
  };

  const PAYMENT_META = {
    tribute: {
      ru: {
        text: 'Прямая оплата российскими картами МИР, СБП и зарубежными Visa/Mastercard через Tribute. Для автоматического сохранения ключа в Key Vault можно оплатить через Telegram-бот.',
        ctaLabel: 'Оплатить через бот (Key Vault) ↗',
        ctaUrl: 'https://t.me/NeuroPluginLabBot?start=tribute',
        buyBtn: 'Купить в Tribute'
      },
      en: {
        text: 'Direct checkout via Tribute supporting Russian MIR/SBP cards and international Visa/Mastercard (RUB). Use the Telegram bot to auto-save keys into Key Vault.',
        ctaLabel: 'Open Tribute in Bot ↗',
        ctaUrl: 'https://t.me/NeuroPluginLabBot?start=tribute',
        buyBtn: 'Buy via Tribute'
      }
    },
    gumroad: {
      ru: {
        text: 'Международная оплата через Gumroad: Visa, Mastercard, PayPal, Apple Pay и Google Pay (USD). Ключ приходит сразу на почту после покупки.',
        ctaLabel: 'Открыть витрину Gumroad ↗',
        ctaUrl: 'https://danyasuhon.gumroad.com',
        buyBtn: 'Купить на Gumroad'
      },
      en: {
        text: 'Global checkout via Gumroad supporting Visa, Mastercard, PayPal, Apple Pay, and Google Pay (USD). Instant key delivery via email receipt.',
        ctaLabel: 'Open Gumroad Storefront ↗',
        ctaUrl: 'https://danyasuhon.gumroad.com',
        buyBtn: 'Buy on Gumroad'
      }
    },
    stars: {
      ru: {
        text: 'Мгновенная оплата звёздами Telegram (XTR) прямо внутри @NeuroPluginLabBot — 12-словный ключ выдаётся сразу и навсегда хранится в Key Vault.',
        ctaLabel: 'Открыть Stars в боте ↗',
        ctaUrl: 'https://t.me/NeuroPluginLabBot?start=stars',
        buyBtn: 'Оплатить Stars'
      },
      en: {
        text: 'Instant in-Telegram checkout using Telegram Stars (XTR) inside @NeuroPluginLabBot. Your 12-word key is issued immediately and stored in Key Vault.',
        ctaLabel: 'Open Stars in Bot ↗',
        ctaUrl: 'https://t.me/NeuroPluginLabBot?start=stars',
        buyBtn: 'Pay with Stars'
      }
    }
  };

  let currentLang = localStorage.getItem('npl_lang');
  if (currentLang !== 'ru' && currentLang !== 'en') {
    currentLang = 'ru';
  }
  let currentMethod = currentLang === 'ru' ? 'tribute' : 'gumroad';
  let videoLoaded = false;

  const formatNum = (n) => n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');

  function getPackDisplay(pack, method, lang) {
    if (method === 'tribute') {
      const perGen = (pack.rub / pack.credits).toFixed(1).replace(/\.0$/, '');
      return {
        price: `${formatNum(pack.rub)} ₽`,
        unit: lang === 'ru' ? `${perGen} ₽ / 1K Gen` : `${perGen} RUB / 1K Gen`,
        url: pack.tributeUrl
      };
    }
    if (method === 'gumroad') {
      const perGen = (pack.usd / pack.credits).toFixed(2);
      return {
        price: `$${pack.usd}`,
        unit: `$${perGen} / 1K Gen`,
        url: pack.gumroadUrl
      };
    }
    const perGen = (pack.xtr / pack.credits).toFixed(1).replace(/\.0$/, '');
    return {
      price: `${formatNum(pack.xtr)} ⭐`,
      unit: `${perGen} ⭐ / 1K Gen`,
      url: 'https://t.me/NeuroPluginLabBot?start=stars'
    };
  }

  function renderPricing() {
    const meta = PAYMENT_META[currentMethod];
    const loc = meta[currentLang];
    const bannerText = document.getElementById('paymentBannerText');
    const bannerLink = document.getElementById('paymentBannerLink');
    const grid = document.getElementById('pricingGrid');

    bannerText.textContent = loc.text;
    bannerLink.textContent = loc.ctaLabel;
    bannerLink.href = loc.ctaUrl;

    const btnClassBase = currentMethod === 'gumroad' ? 'btn-cyan' : 'btn-primary';

    grid.innerHTML = PACKS.map((pack) => {
      const disp = getPackDisplay(pack, currentMethod, currentLang);
      const isPopular = pack.highlight === 'popular';
      const isBest = pack.highlight === 'best';
      const cardClasses = ['pack-card'];
      let badgeHtml = '';

      if (isPopular) {
        cardClasses.push('is-popular');
        badgeHtml = `<span class="pack-badge pack-badge-cyan mono">${currentLang === 'ru' ? 'ПОПУЛЯРНЫЙ' : 'POPULAR'}</span>`;
      } else if (isBest) {
        cardClasses.push('is-best');
        badgeHtml = `<span class="pack-badge pack-badge-gold mono">${currentLang === 'ru' ? 'ЛУЧШАЯ ЦЕНА' : 'BEST VALUE'}</span>`;
      }

      const savingsHtml = pack.savings
        ? `<span class="pack-savings mono">${pack.savings[currentLang]}</span>`
        : `<span class="pack-savings-spacer" aria-hidden="true"></span>`;

      const k1 = pack.credits;
      const k2 = Math.floor(pack.credits / 2);
      const k4 = Math.floor(pack.credits / 3);
      const matWord = currentLang === 'ru' ? 'мат.' : 'mats';
      const btnCls = isBest ? 'btn-primary' : (isPopular ? btnClassBase : 'btn-secondary');

      return `
        <article class="${cardClasses.join(' ')}">
          ${badgeHtml}
          <h3 class="pack-title">${pack.credits} Gens · ${pack.name[currentLang]}</h3>
          <div class="pack-credits mono">${pack.credits} ${currentLang === 'ru' ? 'кредитов генерации' : 'generation credits'}</div>
          <div class="pack-price">${disp.price}</div>
          <div class="pack-unit mono">${disp.unit}</div>
          ${savingsHtml}
          <div class="pack-equiv mono">
            <div><span>1K PBR</span><span>${k1} ${matWord}</span></div>
            <div><span>2K PBR</span><span>${k2} ${matWord}</span></div>
            <div><span>4K PBR</span><span>${k4} ${matWord}</span></div>
          </div>
          <a href="${disp.url}" target="_blank" rel="noopener noreferrer" class="btn ${btnCls} btn-block">${loc.buyBtn} ↗</a>
        </article>
      `;
    }).join('');
  }

  function applyLanguage(lang, updateDefaultTab = false) {
    currentLang = lang;
    localStorage.setItem('npl_lang', lang);
    document.documentElement.lang = lang;

    document.querySelectorAll('.lang-btn').forEach((btn) => {
      const active = btn.dataset.lang === lang;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });

    const dict = I18N[lang];
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.dataset.i18n;
      if (dict[key] !== undefined) {
        el.innerHTML = dict[key];
      }
    });

    if (!videoLoaded) {
      const thumb = document.getElementById('youtubeThumb');
      if (thumb) {
        thumb.src = lang === 'ru' ? 'assets/yt-thumb-ru.jpg' : 'assets/yt-thumb-en.jpg';
        thumb.alt = lang === 'ru'
          ? 'Демо-обзор AI PBR Material Studio v2'
          : 'AI PBR Material Studio v2 Demo Overview';
      }
    }

    const manualRu = document.getElementById('manualRuBtn');
    const manualEn = document.getElementById('manualEnBtn');
    if (manualRu && manualEn) {
      manualRu.classList.toggle('is-active', lang === 'ru');
      manualEn.classList.toggle('is-active', lang === 'en');
    }

    if (updateDefaultTab) {
      currentMethod = lang === 'ru' ? 'tribute' : 'gumroad';
      syncTabButtons();
    }

    renderPricing();
  }

  function syncTabButtons() {
    document.querySelectorAll('.pay-tab').forEach((tab) => {
      const active = tab.dataset.method === currentMethod;
      tab.classList.toggle('active', active);
      tab.setAttribute('aria-selected', String(active));
    });
  }

  function loadYouTubeEmbed() {
    if (videoLoaded) return;
    videoLoaded = true;
    const frame = document.getElementById('youtubeFrame');
    const card = document.getElementById('youtubeCard');
    if (!frame) return;
    frame.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/modhd0S1wp0?autoplay=1&rel=0" title="AI PBR Material Studio Demo" referrerpolicy="strict-origin-when-cross-origin" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>';
    if (card) {
      card.style.cursor = 'default';
      card.removeAttribute('role');
      card.removeAttribute('tabindex');
    }
  }

  // Wire up events
  document.querySelectorAll('.lang-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = btn.dataset.lang;
      if (next && next !== currentLang) {
        applyLanguage(next, false);
      }
    });
  });

  document.querySelectorAll('.pay-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      currentMethod = tab.dataset.method;
      syncTabButtons();
      renderPricing();
    });
  });

  const ytCard = document.getElementById('youtubeCard');
  if (ytCard) {
    ytCard.addEventListener('click', loadYouTubeEmbed);
    ytCard.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        loadYouTubeEmbed();
      }
    });
  }

  const menuBtn = document.getElementById('mobileMenuBtn');
  const nav = document.getElementById('mainNav');
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', String(open));
    });
    nav.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        nav.classList.remove('open');
        menuBtn.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // Initial render
  applyLanguage(currentLang, true);
})();
