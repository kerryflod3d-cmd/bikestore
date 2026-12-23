"""Ejecutar exclusivamente en una base de demostración desechable."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os, json, uuid
base=os.getenv("BIKESTORE_URL","http://127.0.0.1:8765")
out=Path("evidence"); results=[]
def passed(name,**details): results.append({"caso":name,"resultado":"OK",**details})
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
    page=browser.new_page(viewport={"width":1440,"height":900})
    requests=[]; errors=[]
    page.on("request",lambda r:requests.append((r.method,r.url)))
    page.on("pageerror",lambda e:errors.append(str(e)))
    unique="QA-"+uuid.uuid4().hex[:8]
    page.goto(base+"/bicicletas/nueva/")
    for name,value in {"marca":"Auditoria","modelo":unique,"color":"Negro","precio":"479990","stock":"6","descripcion":"Prueba temporal"}.items():
        page.locator("#id_"+name).fill(value)
    page.select_option("#id_tipo","mtb");page.select_option("#id_aro","29")
    page.locator("#id_precio").fill("0");page.get_by_role("button",name="Registrar bicicleta").click()
    assert page.locator("#id_precio").evaluate("e=>!e.validity.valid");passed("Validación de navegador")
    page.locator("#id_precio").fill("479990")
    with page.expect_response(lambda r:r.request.method=="POST" and "/api/bicicletas/" in r.url) as response:
        page.get_by_role("button",name="Registrar bicicleta").click()
    r=response.value; assert r.status==201
    page.wait_for_url("**/bicicletas/"); created=page.request.get(base+"/api/bicicletas/?q="+unique).json(); assert created["count"]==1; pk=created["results"][0]["id"]; passed("POST creación real",codigo=201,id=pk)
    page.goto(base+f"/bicicletas/{pk}/")
    assert page.get_by_text(unique,exact=False).count()>0;passed("GET ficha persistida",codigo=200)
    page.goto(base+f"/bicicletas/{pk}/editar/");page.locator("#id_precio").fill("499990")
    with page.expect_response(lambda r:r.request.method=="PUT") as response:
        page.get_by_role("button",name="Guardar cambios").click()
    assert response.value.status==200;page.wait_for_url("**/bicicletas/");passed("PUT actualización completa",codigo=200)
    page.goto(base+f"/bicicletas/{pk}/");page.locator("#quick-stock").fill("2")
    with page.expect_response(lambda r:r.request.method=="PATCH") as response:
        page.get_by_role("button",name="Actualizar stock").click()
    assert response.value.status==200
    page.wait_for_load_state("networkidle"); updated=page.request.get(base+f"/api/bicicletas/{pk}/").json(); assert updated["stock"]==2 and updated["precio"]==499990; passed("PATCH ajuste sin perder precio",codigo=200)
    page.goto(base+"/bicicletas/");page.locator("#buscar").fill(unique);page.get_by_role("button",name="Buscar").click();page.wait_for_load_state("networkidle")
    assert page.locator("tbody tr").count()==1;passed("Búsqueda real")
    page.goto(base+f"/bicicletas/{pk}/eliminar/");page.get_by_role("link",name="Cancelar").click()
    assert page.request.get(base+f"/api/bicicletas/{pk}/").status==200;passed("Cancelar eliminación conserva registro")
    page.goto(base+f"/bicicletas/{pk}/eliminar/")
    with page.expect_response(lambda r:r.request.method=="DELETE") as response:
        page.get_by_role("button",name="Sí, eliminar bicicleta").click()
    assert response.value.status==204;page.wait_for_url("**/bicicletas/");passed("DELETE real",codigo=204)
    assert page.request.get(base+f"/api/bicicletas/{pk}/").status==404;passed("Eliminación persistida",codigo=404)
    page.goto(base+"/historial/"); assert page.get_by_text(unique,exact=False).count()>=3; passed("Historial conserva operaciones")
    with page.expect_download() as dl:
        page.goto(base+"/bicicletas/");page.get_by_role("link",name="Exportar CSV").click()
    assert dl.value.suggested_filename=="bikestore-inventario.csv";passed("Exportación CSV desde interfaz")
    assert not errors,errors;passed("Sin errores JavaScript")
    # Formulario tradicional sin JavaScript
    ctx=browser.new_context(java_script_enabled=False); page=ctx.new_page();page.goto(base+"/bicicletas/nueva/")
    for name,value in {"marca":"Auditoria","modelo":unique+"-fallback","color":"Negro","precio":"479990","stock":"6","descripcion":""}.items():
        page.locator("#id_"+name).fill(value)
    page.select_option("#id_tipo","mtb");page.select_option("#id_aro","29");page.get_by_role("button",name="Registrar bicicleta").click();page.wait_for_url("**/bicicletas/")
    r=page.request.get(base+"/api/bicicletas/?q="+unique+"-fallback").json();assert r["count"]==1
    pk2=r["results"][0]["id"];page.goto(base+f"/bicicletas/{pk2}/eliminar/");page.get_by_role("button",name="Sí, eliminar bicicleta").click();page.wait_for_url("**/bicicletas/")
    assert page.request.get(base+f"/api/bicicletas/{pk2}/").status==404;passed("Respaldo POST sin JavaScript")
    browser.close()
(out/"browser-workflow.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
print(f"{len(results)} casos interactivos aprobados.")
