import asyncio
from playwright.async_api import async_playwright
from PIL import Image
from capcha import solve_captcha_2captcha_simple
from funktion import normalize_phone, check_voices

async def vote(user_phone: str, code: str) -> bool:
    """
    OpenBudget sahifasida ovoz berish jarayoni.
    True -> ovoz qabul qilindi; False -> avval berilgan yoki xatolik.
    """
    phone = normalize_phone(user_phone)
    if not phone:
        return False

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto("https://openbudget.uz/boards/initiatives/initiative/52/7874a725-b88e-49d1-9402-141cfce28f30")
        _ = await page.title()

        # Telefon kiritish
        await page.fill("input[placeholder='Телефон рақам']", phone)
        await asyncio.sleep(1)

        # Captcha yechish sikli
        success_captcha = False
        for attempt in range(1, 6):
            try:
                # Captcha screenshot va crop
                await page.screenshot(path="sahifa.png", full_page=True)
                img = Image.open("sahifa.png")
                crop_area = (380, 300, 760, 420)
                img.crop(crop_area).save("captcha.png")

                # Captcha yechish
                result = solve_captcha_2captcha_simple("captcha.png")
                await page.fill("input[placeholder='Натижа']", result)
                await asyncio.sleep(1)

                # Xato xabarlari tekshirish
                err1 = await page.query_selector("text=Captcha натижаси мос келмади")
                err2 = await page.query_selector("text=Request failed")
                if not err1 and not err2:
                    success_captcha = True
                    break
                await page.reload()
                await asyncio.sleep(1)
            except Exception:
                await page.reload()
                await asyncio.sleep(1)

        if not success_captcha:
            await browser.close()
            return False

        # Kod yuborish va kiritish
        await page.wait_for_selector("text=Код юбориш", timeout=60000)
        await page.click("text=Код юбориш")
        await asyncio.sleep(1)
        await page.fill("input[placeholder='Натижа']", code)
        await asyncio.sleep(1)

        # Ovoz berish
        await page.click("text=Овоз бериш")
        await asyncio.sleep(2)

        await page.screenshot(path="natija.png", full_page=True)
        ok = check_voices("natija.png")
        await browser.close()
        return ok
