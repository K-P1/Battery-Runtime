# Path: test.py
# Purpose: Browser regression tests for Battery Run
# Last changed: 2026-12-25, verify advanced battery and solar system settings
from playwright.sync_api import sync_playwright
from pathlib import Path
from math import floor
import json
import os
import shutil

p = Path(__file__).parent
html_template = (p / "index.html").read_text(encoding="utf-8")
css = (p / "style.css").read_text(encoding="utf-8")
javascript = (p / "app.js").read_text(encoding="utf-8")
with sync_playwright() as pw:
    executable = os.environ.get("PLAYWRIGHT_CHROMIUM") or shutil.which("chromium")
    if not executable:
        edge = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
        executable = str(edge) if edge.exists() else None
    b = pw.chromium.launch(executable_path=executable, headless=True, args=["--no-sandbox"])
    page = b.new_page(
        viewport={"width": 393, "height": 852},
        is_mobile=True,
        has_touch=True,
        device_scale_factor=1,
    )
    errors = []

    def load_page(page, data):
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.evaluate(
            "data=>Object.defineProperty(window,'localStorage',{value:{data,getItem(k){return this.data[k]||null},setItem(k,v){this.data[k]=v},removeItem(k){delete this.data[k]}}})",
            data,
        )
        html = html_template.replace(
            '<link rel="stylesheet" href="style.css">',
            f"<style>\n{css}\n</style>",
        ).replace(
            '<script src="app.js"></script>',
            f"<script>\n{javascript}\n</script>",
        )
        page.set_content(html)

    def reload():
        global page
        data = page.evaluate("localStorage.data")
        page.close()
        page = b.new_page(
            viewport={"width": 393, "height": 852},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=1,
        )
        load_page(page, data)

    load_page(page, {})

    def txt(id):
        return page.locator("#" + id).inner_text()

    def content(id):
        return page.locator("#" + id).text_content()

    def val(id, v):
        el = page.locator("#" + id)
        if el.get_attribute("type") == "range":
            el.evaluate(
                '(el,v)=>{el.value=v;el.dispatchEvent(new Event("input",{bubbles:true}))}',
                str(v),
            )
        else:
            el.fill(str(v))

    def tab(t):
        page.locator("[data-tab=" + t + "]").click()

    def soc(t):
        page.locator("[data-soc=" + t + "]").click()

    def duration(load, health=100, eff=90, idle=0, soc=100, dod=50):
        cap = 220 * health / 100
        draw = (load / (eff / 100) + idle) / 48
        factor = min(1, ((cap / 20) / draw) ** 0.15)
        m = floor(cap * max(0, soc - (100 - dod)) / 100 * factor / draw * 60 + 0.5)
        return f"{m//60}h {m%60:02d}m" if m >= 60 else f"{m} min"

    assert txt("soc") == "75%"
    assert page.locator("#dod").get_attribute("type") == "range"
    assert page.locator("#eff").get_attribute("type") == "range"
    assert page.locator("#voltage").get_attribute("type") == "number"
    assert page.locator("#manual").get_attribute("type") == "range"
    assert page.locator("#runPanel [data-preset]").count() == 0
    for control in ["amps", "target", "chargeEff", "health", "idle"]:
        assert page.locator(f'[data-preset="{control}"]').count() == 0
    assert page.locator("#target").get_attribute("type") == "range"
    assert page.locator("#target").get_attribute("step") == "25"
    assert page.locator("#chargeEff").get_attribute("min") == "80"
    assert page.locator("#chargeEff").get_attribute("max") == "99"
    assert page.locator("#health").get_attribute("step") == "5"
    assert page.locator("#idle").get_attribute("type") == "range"
    assert page.locator("#idle").get_attribute("max") == "100"
    assert page.locator("#idle").get_attribute("step") == "5"
    assert txt("bankTag") == "48V / 220Ah"
    assert content("bankVoltageStat") == "48.0 V"
    assert content("bankCapacityStat") == "220.0 Ah"
    assert content("bankEnergyStat") == "10.56 kWh"
    assert content("panelPowerStat") == "915 W"
    assert content("panelVmpStat") == "190.0 V"
    assert content("panelImpStat") == "4.8 A"
    page.locator("#systemSettings summary").click()
    page.locator("#batteryConnection").select_option("parallel")
    val("batteryCount", 2)
    val("batteryAh", 100)
    assert txt("bankTag") == "12V / 200Ah"
    assert txt("bankCapacityStat") == "200.0 Ah"
    page.locator("#panelConnection").select_option("parallel")
    assert txt("panelVmpStat") == "38.0 V"
    assert txt("panelImpStat") == "24.0 A"
    page.locator("#batteryConnection").select_option("series")
    val("batteryCount", 4)
    val("batteryAh", 220)
    page.locator("#panelConnection").select_option("series")
    assert txt("bankTag") == "48V / 220Ah"
    assert txt("panelPowerStat") == "915 W"
    val("voltage", 44.16)
    assert txt("soc") == "25%"
    assert page.locator("#voltageHint").count() == 0
    soc("rest")
    assert txt("soc") == "75%"
    val("voltage", 48.41)
    assert txt("soc") == "50%"
    soc("load")
    assert page.locator("#voltage").input_value() == "44.16"
    val("voltage", 50.4)
    assert txt("soc") == "100%"
    assert page.locator("#voltageHint").count() == 0
    soc("rest")
    assert page.locator("#voltage").input_value() == "48.41"
    soc("manual")
    val("manual", 100)
    page.locator("details").nth(1).locator("summary").click()
    assert txt("hero") == duration(500)
    assert txt("rateLabel") == "Medium load"
    assert "1% estimated" in txt("rateDetail")
    for load, label in [
        (100, "Light load"),
        (399, "Light load"),
        (400, "Medium load"),
        (999, "Medium load"),
        (1000, "Heavy load"),
        (2000, "Heavy load"),
    ]:
        val("load", load)
        assert txt("rateLabel") == label
        assert txt("hero") == duration(load), (load, txt("hero"), duration(load))
    assert "19% estimated" in txt("rateDetail"), txt("rateDetail")
    val("health", 80)
    assert txt("hero") == duration(2000, 80)
    val("idle", 50)
    assert txt("hero") == duration(2000, 80, idle=50)
    val("idle", 0)
    val("health", 100)
    val("load", 500)
    val("eff", 99)
    assert txt("hero") == duration(500, eff=99)
    val("eff", 79)
    assert page.locator("#eff").input_value() == "80"
    assert txt("hero") == duration(500, eff=80)
    val("eff", 90)
    val("manual", 50)
    assert txt("hero") == "0 min"
    val("manual", 75)
    val("dod", 100)
    assert txt("hero") == duration(500, soc=75, dod=100)
    val("dod", 50)
    val("load", 0)
    assert txt("hero") == "No load"
    assert txt("rateLabel") == "No discharge"
    val("load", 500)
    soc("rest")
    assert txt("soc") == "50%"
    tab("ac")
    assert page.locator("#chargeV").is_visible()
    assert page.locator("#chargeV").input_value() == "58.4"
    assert txt("chargePower") == "934 W into battery"
    assert txt("hero") == "10h 42m", txt("hero")
    val("amps", 0)
    assert txt("hero") == "No charging"
    val("amps", 22)
    assert txt("hero") == "7h 47m", txt("hero")
    val("chargeV", 55)
    assert txt("chargePower") == "1210 W into battery"
    assert txt("hero") == "7h 47m"
    assert txt("m1") == "22.0 A"
    assert txt("m2") == "110.0 Ah"
    page.screenshot(path=str(p / "ac.png"), full_page=True)
    page.locator("#taper").uncheck()
    assert txt("hero") == "5h 33m"
    page.locator("#taper").check()
    tab("pv")
    assert page.locator("#chargeV").input_value() == "54.4"
    assert txt("m1") == "9.6 A"
    assert txt("chargePower") == "522 W into battery"
    assert "336 W load draw" in txt("powerDetail")
    val("house", 456)
    assert txt("m1") == "6.8 A"
    val("chargeV", 58.4)
    assert txt("m1") == "6.3 A"
    assert txt("chargePower") == "368 W into battery"
    val("chargeV", 54.4)
    val("house", 302)
    val("idle", 50)
    assert txt("chargePower") == "477 W into battery"
    val("idle", 0)
    val("limit", 5)
    assert txt("m1") == "5.0 A"
    val("limit", 22)
    page.locator("#chargeV").fill("")
    assert txt("hero") == "Check inputs"
    val("chargeV", 54.4)
    page.screenshot(path=str(p / "solar.png"), full_page=True)
    val("house", 1000)
    assert txt("hero") == "No charging"
    val("house", 302)
    page.locator("#chargeMethod").select_option("vi")
    assert txt("m1") == "9.5 A"
    tab("ac")
    assert page.locator("#chargeV").input_value() == "55"
    assert page.locator("#chargeMethod").input_value() == "amps"
    tab("pv")
    assert page.locator("#chargeMethod").input_value() == "vi"
    tab("run")
    soc("load")
    val("voltage", 48.24)
    reload()
    assert txt("soc") == "75%"
    soc("rest")
    assert page.locator("#voltage").input_value() == "48.41"
    soc("manual")
    assert page.locator("#manual").input_value() == "75"
    soc("load")
    assert page.locator("#voltage").input_value() == "48.24"
    page.screenshot(path=str(p / "runtime.png"), full_page=True)
    # Existing 1.1 storage migrates the active voltage and ignores obsolete manual exponent.
    page.evaluate(
        '(old)=>localStorage.setItem("battery-run-v1",JSON.stringify(old))',
        {
            "tab": "run",
            "socMode": "rest",
            "values": {
                "voltage": "48.41",
                "load": "800",
                "health": "90",
                "peukert": "1.4",
                "manual": "60",
            },
        },
    )
    reload()
    assert txt("soc") == "50%"
    assert page.locator("#load").input_value() == "800"
    assert page.locator("#health").input_value() == "90"
    soc("load")
    assert page.locator("#voltage").input_value() == "48.24"
    soc("manual")
    assert txt("soc") == "60%"
    assert page.locator("#peukert").count() == 0
    assert txt("hero") == duration(800, 90, soc=60)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    print("PASS controls, advanced system stats, runtime, charging, storage migration, layout and JS errors")
    b.close()
