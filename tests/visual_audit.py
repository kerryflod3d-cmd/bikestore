from playwright.sync_api import sync_playwright
from pathlib import Path
import json, os
base=os.getenv("BIKESTORE_URL","http://127.0.0.1:8765")
out=Path("evidence")
results=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
    for width,height,label in [(1440,1080,"desktop"),(390,844,"mobile"),(768,1024,"tablet")]:
        page=b.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
        page.on("pageerror",lambda e: results.append({"error":str(e)}))
        for path,name in [("/","panel"),("/bicicletas/","inventario"),("/bicicletas/nueva/","crear"),("/bicicletas/1/editar/","editar"),("/bicicletas/1/","detalle"),("/bicicletas/1/eliminar/","eliminar"),("/integracion/","api"),("/historial/","historial"),("/diagnostico/","diagnostico"),("/bicicletas/?vista=tarjetas","tarjetas")]:
            res=page.goto(base+path); page.wait_for_load_state("networkidle")
            page.screenshot(path=str(out/f"{label}_{name}.png"),full_page=True)
            metrics=page.evaluate("({width:document.documentElement.scrollWidth, viewport:window.innerWidth, h1:document.querySelector('h1')?.innerText})")
            assert res.status==200,(path,res.status)
            assert metrics["width"]<=metrics["viewport"]+1,(path,label,metrics)
            results.append({"screen":label,"path":path,"status":res.status,**metrics})
        page.close()
    b.close()
assert not any("error" in r for r in results),results
(out/"visual.json").write_text(json.dumps(results,indent=2,ensure_ascii=False))
print(f"{len(results)} pantallas comprobadas sin desbordamiento horizontal global.")
