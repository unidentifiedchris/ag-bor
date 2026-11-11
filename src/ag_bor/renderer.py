from pathlib import Path
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from playwright.async_api import async_playwright

TEMPLATES = Path(__file__).parent / "templates"
environment = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]), undefined=StrictUndefined)


async def render(composition, destination):
    html = environment.get_template(composition["template"] + ".html").render(**composition)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page(viewport={"width": 1080, "height": composition["height"]}, device_scale_factor=1, java_script_enabled=False)
            await page.route("**/*", lambda route: route.abort())
            await page.set_content(html, wait_until="load")
            await page.locator("img").evaluate_all("images => Promise.all(images.map(i => i.decode()))")
            overflow = await page.locator("[data-fit]").evaluate_all("elements => elements.some(e => e.scrollHeight > e.clientHeight || e.scrollWidth > e.clientWidth)")
            if overflow:
                raise ValueError("El contenido no cabe en la composición")
            await page.screenshot(path=str(destination), type="jpeg", quality=95)
        finally:
            await browser.close()
    return html
