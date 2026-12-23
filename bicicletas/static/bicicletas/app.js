"use strict";
const fmtCLP=new Intl.NumberFormat("es-CL",{style:"currency",currency:"CLP",maximumFractionDigits:0});
const managedFields=["marca","modelo","tipo","aro","color","precio","stock","descripcion"];
const readValues=form=>Object.fromEntries(managedFields.filter(k=>form.elements.namedItem(k)).map(k=>[k,form.elements.namedItem(k).value]));
const setText=(el,v)=>{if(el)el.textContent=v};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const navToggle=document.querySelector(".nav-toggle");
if(navToggle){
  navToggle.hidden=false;
  const shell=document.querySelector(".shell");
  const apply=collapsed=>{shell.classList.toggle("nav-collapsed",collapsed);navToggle.setAttribute("aria-expanded",String(!collapsed));navToggle.setAttribute("aria-label",collapsed?"Expandir navegación":"Plegar navegación");};
  const desktop=window.matchMedia("(min-width: 921px)");
  try{ if(desktop.matches)apply(sessionStorage.getItem("bike-nav")==="1"); }catch(_){}
  navToggle.addEventListener("click",()=>{const collapsed=!shell.classList.contains("nav-collapsed");apply(collapsed);try{sessionStorage.setItem("bike-nav",collapsed?"1":"0")}catch(_){}});
  desktop.addEventListener("change",()=>apply(false));
}
if(window.fetch)document.querySelectorAll("form.quick-stock").forEach(f=>f.hidden=false);
for(const form of document.querySelectorAll("form[data-api]")){
  const record=form.classList.contains("record-form");
  const initial=readValues(form);
  const key="bikestore-draft:"+location.pathname;
  let dirty=false, submitting=false;
  const draft=form.querySelector(".draft-tools"), preview=form.querySelector(".form-preview");
  const priceField=form.elements.namedItem("precio");
  let priceHint=null; if(record&&priceField){priceHint=document.createElement("small");priceHint.className="help price-hint";priceHint.id=priceField.id+"_formatted";priceField.parentElement.append(priceHint);priceField.setAttribute("aria-describedby",((priceField.getAttribute("aria-describedby")||"")+" "+priceHint.id).trim());}
  const restore=draft?.querySelector("[data-restore]"), clear=draft?.querySelector("[data-clear]"), draftStatus=draft?.querySelector("[data-draft-status]");
  const stored=()=>{try{return JSON.parse(sessionStorage.getItem(key)||"null")}catch(_){return null}};
  const discard=()=>{try{sessionStorage.removeItem(key)}catch(_){}};
  const saveDraft=()=>{
    if(!record)return;
    const values=readValues(form);dirty=!same(values,initial);
    if(!dirty){discard();setText(draftStatus,"Sin cambios pendientes.");return;}
    try{sessionStorage.setItem(key,JSON.stringify({values,version:form.elements.namedItem("version")?.value||null,operation:form.elements.namedItem("operation_key")?.value||null}));setText(draftStatus,"Borrador guardado en esta pestaña.");}catch(_){setText(draftStatus,"Borrador no disponible; no cierres esta pantalla.")}
    if(clear)clear.hidden=false;
  };
  const renderPreview=()=>{
    if(!preview)return;
    const price=form.elements.namedItem("precio"),stock=form.elements.namedItem("stock");
    const valid=[price,stock].every(f=>/^\d+$/.test(f?.value||"")&&f?.validity.valid);
    setText(priceHint,price?.validity.valid&&/^\d+$/.test(price.value)?fmtCLP.format(BigInt(price.value)):"");
    setText(preview.querySelector("[data-preview-value]"),valid?fmtCLP.format(BigInt(price.value)*BigInt(stock.value)):"—");
    const complete=managedFields.filter(k=>k!=="descripcion").every(k=>form.elements.namedItem(k)?.validity.valid);
    setText(preview.querySelector("[data-preview-status]"),complete?"Campos completos":"Datos por completar");
  };
  if(record){
    preview.hidden=false;draft.hidden=false;renderPreview();
    const old=stored();
    if(old?.values&&!same(old.values,initial)){
      restore.hidden=false;clear.hidden=false;
      setText(draftStatus,"Hay un borrador de esta pestaña disponible.");
    }else setText(draftStatus,"Los cambios pendientes se conservan en esta pestaña.");
    restore?.addEventListener("click",()=>{
      const old=stored();if(!old?.values)return;
      if(old.version&&old.version!==form.elements.namedItem("version")?.value&&!window.confirm("El borrador pertenece a otra versión. ¿Reaplicar sus campos sobre la versión visible? Revisa antes de guardar."))return;
      for(const [k,v] of Object.entries(old.values)){const input=form.elements.namedItem(k);if(managedFields.includes(k)&&input)input.value=String(v);}
      if(old.operation&&form.elements.namedItem("operation_key"))form.elements.operation_key.value=old.operation;
      restore.hidden=true;renderPreview();saveDraft();
    });
    clear?.addEventListener("click",()=>{discard();restore.hidden=true;clear.hidden=true;setText(draftStatus,"Borrador descartado. Los datos visibles no se modificaron.");});
    form.addEventListener("input",event=>{if(["marca","modelo","tipo","aro","color"].includes(event.target.name)){const c=form.elements.namedItem("confirmar_duplicado");if(c)c.checked=false;}renderPreview();saveDraft()});
    form.addEventListener("change",()=>{renderPreview();saveDraft()});
    window.addEventListener("beforeunload",e=>{if(dirty&&!submitting){e.preventDefault();e.returnValue="";}});
  }
  const fieldNames={marca:"Marca",modelo:"Modelo",tipo:"Categoría",aro:"Aro",color:"Color",precio:"Precio",stock:"Stock",descripcion:"Descripción"};
  function showConflict(actual,fields){
    const box=form.querySelector(".conflict-box");if(!box||!actual)return;
    box.replaceChildren();box.hidden=false;
    const h=document.createElement("h3");h.textContent="La referencia cambió";box.append(h);
    const p=document.createElement("p");p.textContent="Compara la versión actual con tus valores antes de volver a enviar.";box.append(p);
    for(const k of managedFields){
      if(!(k in fields)||String(fields[k])===String(actual[k]))continue;
      const row=document.createElement("div");row.className="diff-row";
      for(const value of [fieldNames[k],"Actual: "+actual[k],"Tu valor: "+fields[k]]){const span=document.createElement("span");span.textContent=value;row.append(span)}box.append(row);
    }
    const accept=document.createElement("button");accept.type="button";accept.className="btn secondary";accept.textContent="Revisé las diferencias; usar versión actual";
    accept.addEventListener("click",()=>{form.elements.version.value=actual.version;box.hidden=true;setText(form.querySelector(".api-alert"),"Versión actualizada. Revisa tus datos y vuelve a guardar.");saveDraft()});box.append(accept);
    box.scrollIntoView({block:"nearest",behavior:"instant"});accept.focus();
  }
  form.addEventListener("submit",async event=>{
    if(!window.fetch){submitting=true;return;}if(!form.reportValidity())return;
    event.preventDefault();if(submitting)return;
    const button=event.submitter||form.querySelector("button[type=submit]");
    const alert=form.querySelector(".api-alert");
    alert.hidden=true;
    form.querySelectorAll(".api-field-error").forEach(el=>el.remove());
    form.querySelectorAll("[aria-invalid=true]").forEach(el=>el.removeAttribute("aria-invalid"));
    const fields=Object.fromEntries(new FormData(form));
    const token=fields.csrfmiddlewaretoken,version=fields.version,operation=fields.operation_key,confirm=fields.confirmar_duplicado;
    const next=fields.next||form.dataset.redirect,method=form.dataset.method;
    for(const k of ["csrfmiddlewaretoken","version","operation_key","confirmar_duplicado","next","continuar"])delete fields[k];
    submitting=true;const buttons=[...form.querySelectorAll("button[type=submit]")];buttons.forEach(b=>b.disabled=true);
    const original=button.textContent;button.textContent="Guardando…";form.setAttribute("aria-busy","true");
    try{
      const response=await fetch(form.dataset.api,{method,credentials:"same-origin",headers:{"X-CSRFToken":token,"Content-Type":"application/json","X-BikeStore-UI":"1",...(version?{"If-Match":`"v${version}"`}:{}),...(operation?{"Idempotency-Key":operation}:{}),...(confirm?{"X-Confirm-Duplicate":"1"}:{})},...(method==="DELETE"?{}:{body:JSON.stringify(fields)})});
      if(response.ok){dirty=false;discard();if(button.name==="continuar"){location.assign(location.pathname+"?"+new URLSearchParams({next}));return;}location.assign(form.dataset.redirect);return;}
      let error={};try{error=await response.json()}catch(_){}
      alert.textContent=error.error||"No se pudo completar la operación. Revisa la conexión.";
      alert.hidden=false;
      if(error.duplicado){const check=form.querySelector(".duplicate-check");if(check){check.hidden=false;check.querySelector("input").focus()}}
      if(response.status===412&&record)showConflict(error.actual,fields);
      for(const [name,messages] of Object.entries(error.campos||{})){
        const input=form.elements.namedItem(name);if(!input?.parentElement)continue;
        input.setAttribute("aria-invalid","true");
        const node=document.createElement("p");node.className="api-field-error";node.id=input.id+"_api";node.textContent=messages.join(" ");input.parentElement.append(node);
        const ids=(input.getAttribute("aria-describedby")||"").split(/\s+/).filter(x=>x&&x!==node.id);input.setAttribute("aria-describedby",[...ids,node.id].join(" "));
      }
      form.querySelector("[aria-invalid=true]")?.focus();
    }catch(_){
      alert.textContent=operation?"No se pudo confirmar el resultado. Puedes reintentar con los mismos datos; la clave evita una segunda creación.":"No se pudo confirmar el resultado. Consulta la referencia antes de reintentar.";
      alert.hidden=false;
    }finally{
      submitting=false;buttons.forEach(b=>b.disabled=false);button.textContent=original;form.removeAttribute("aria-busy");
    }
  });
}
// Live validation includes labels, textual feedback, and reduced-motion CSS fallback.
for(const field of document.querySelectorAll(".record-form .field input,.record-form .field select,.record-form .field textarea")){
  const feedback=document.createElement("small");feedback.className="live-feedback";feedback.hidden=true;feedback.id=field.id+"_live";field.parentElement.append(feedback);
  field.setAttribute("aria-describedby",((field.getAttribute("aria-describedby")||"")+" "+feedback.id).trim());
  const validate=()=>{if(!field.dataset.visited)return;const valid=field.validity.valid;feedback.hidden=valid;feedback.textContent=valid?"":field.validationMessage;field.classList.toggle("invalid-live",!valid);};
  field.addEventListener("blur",()=>{field.dataset.visited="1";validate()});field.addEventListener("input",validate);field.addEventListener("change",validate);
  if(field.tagName==="TEXTAREA"){const count=document.createElement("small");count.className="count-feedback";const update=()=>{count.textContent=field.value.length+" / 1000 caracteres"};field.parentElement.append(count);field.addEventListener("input",update);update();}
}
function wireSelection(){
  const scope=document.querySelector("#inventory-results");if(!scope)return;
  const items=[...scope.querySelectorAll(".reference-select")],all=scope.querySelector("#select-all"),submit=scope.querySelector("#selected-export button");
  function update(){const count=items.filter(i=>i.checked).length;if(submit)submit.disabled=count===0;
    setText(scope.querySelector("#selected-count"),count?count+" seleccionada"+(count===1?"":"s")+" en esta página":"Selecciona referencias de esta página.");
    if(all){all.checked=count===items.length&&count>0;all.indeterminate=count>0&&count<items.length;}
  }
  all?.addEventListener("change",()=>{items.forEach(i=>i.checked=all.checked);update()});items.forEach(i=>i.addEventListener("change",update));update();
}
wireSelection();
const filterForm=document.querySelector("#inventory-filters");
if(filterForm&&window.fetch){
  let timer,controller,sequence=0;
  const search=async()=>{
    if(!filterForm.reportValidity())return;
    const seq=++sequence;controller?.abort();controller=new AbortController();
    const url=new URL(filterForm.action);url.search=new URLSearchParams(new FormData(filterForm));
    const results=document.querySelector("#inventory-results");results.setAttribute("aria-busy","true");
    try{
      const res=await fetch(url,{signal:controller.signal,credentials:"same-origin"});if(!res.ok)throw Error();
      const doc=new DOMParser().parseFromString(await res.text(),"text/html");const next=doc.querySelector("#inventory-results");
      if(!next)throw Error();if(seq!==sequence)return;
      results.replaceWith(next);document.querySelector("#export-all").href=doc.querySelector("#export-all").getAttribute("href");
      document.querySelector(".topbar-action").href=doc.querySelector(".topbar-action").getAttribute("href");
      history.replaceState(null,"",url);wireSelection();
    }catch(e){if(e.name!=="AbortError"&&seq===sequence){results.setAttribute("aria-busy","false");location.assign(url)}}
  };
  filterForm.querySelector("#buscar").addEventListener("input",()=>{clearTimeout(timer);controller?.abort();sequence++;timer=setTimeout(search,350)});
  filterForm.addEventListener("submit",e=>{e.preventDefault();clearTimeout(timer);search()});
}
