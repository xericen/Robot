"""Fixed verified batch and simultaneous Start inside the persistent Newton controls."""
import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.getenv("WAREHOUSE_BASE_URL","http://localhost:3000")
OUT=Path(os.getenv("WAREHOUSE_CAPTURE_OUTPUT","/tmp/fixed-newton-panel"));OUT.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,**({"executable_path":os.environ["WAREHOUSE_CHROMIUM"]} if os.getenv("WAREHOUSE_CHROMIUM") else {}),args=["--no-sandbox","--enable-unsafe-swiftshader"])
    c=b.new_context(viewport={"width":1500,"height":1100});c.add_cookies([{"name":"season-wiz-devmode","value":"true","domain":"localhost","path":"/"}])
    page=c.new_page();errors=[];tokens=set()
    page.on("pageerror",lambda e:errors.append(str(e)))
    def collect(r):
        if "live_newton" in r.url:
            try:
                data=r.json().get("data",{})
                if isinstance(data,dict) and data.get("token"):tokens.add(data["token"])
            except:pass
    page.on("response",collect)
    try:
        page.goto(BASE+"/algorithm?section=implementation&public=1")
        expect(page.locator(".unified-batch")).to_have_count(0)
        assert page.locator(".unified-batch button,.unified-batch select,.parallel-launch").count()==0
        panel=page.locator("aside.control-card")
        expect(panel.get_by_role("heading",name="Newton 실행",exact=True)).to_be_visible()
        start=panel.get_by_role("button",name="Start · 3개 알고리즘 함께",exact=True)
        expect(start).to_be_visible();assert page.get_by_role("button",name="Start · 3개 알고리즘 함께",exact=True).count()==1
        page.locator(".simulation-layout").screenshot(path=str(OUT/"before-start.png"))
        start.click()
        expect(page.locator(".parallel-run")).to_have_count(3,timeout=45000)
        expect(panel.get_by_role("button",name="Start · 3개 알고리즘 함께",exact=True)).to_be_enabled(timeout=45000)
        assert {r.get_attribute("data-algorithm") for r in page.locator(".parallel-run").all()}=={"naive","vo","orca"}
        page.wait_for_function("Array.from(document.querySelectorAll('.parallel-run')).length === 3 && Array.from(document.querySelectorAll('.parallel-run')).every(row => Number(row.dataset.frame) > 0)",timeout=60000)
        page.get_by_role("button",name="함께 Pause",exact=True).click()
        expect(page.get_by_role("button",name="함께 Pause",exact=True)).to_be_enabled(timeout=15000)
        expect(panel).to_be_visible()
        expect(panel.get_by_role("button",name="Start · 3개 알고리즘 함께",exact=True)).to_be_visible()
        page.locator(".simulation-layout").screenshot(path=str(OUT/"parallel-running.png"))
        page.get_by_role("button",name="동시 비교 종료",exact=True).click()
        expect(page.locator(".parallel-run")).to_have_count(0,timeout=15000)
        expect(panel.get_by_role("button",name="선택 알고리즘만 Start",exact=True)).to_be_visible()
        page.get_by_role("button",name="알고리즘 비교",exact=True).click()
        expect(page.locator(".unified-dashboard .table-scroll tbody tr")).to_have_count(90,timeout=30000)
        page.locator(".unified-dashboard").screenshot(path=str(OUT/"comparison.png"))
        assert not errors,errors
        result={"passed":True,"fixed_batch":"20261117T133155_2c92afba","no_batch_picker":True,"no_batch_banner":True,"capture_date":"2026-11-28",
                "start_in_newton_panel":True,"actual_algorithms":3,"panel_remains_visible":True,"batch_rows_preserved":90,"errors":errors}
        (OUT/"checks.json").write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
    finally:
        for token in tokens:
            try:c.request.post(BASE+"/wiz/api/page.algorithm.run/live_newton",form={"action":"close","token":token})
            except:pass
        b.close()
