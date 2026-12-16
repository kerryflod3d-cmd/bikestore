/* BikeStore V6. Progressive enhancement; forms and authentication remain server-side. */
(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const categories = new Set(['mtb','urbana','ruta','bmx','electrica','infantil']);
  const script = document.currentScript || document.querySelector('script[src*="experience.js"]');
  const base = new URL('media/', script.src);
  function photo(img,key){
    const safe=categories.has(key)?key:'ruta';
    const target=new URL(`${safe}.webp`,base).href;
    img.onerror=()=>{img.onerror=null;img.src=new URL('product-fallback.svg',base).href;};
    if(img.src!==target)img.src=target;
    else if(img.complete && img.naturalWidth===0)img.onerror();
  }
  document.querySelectorAll('img[data-photo], img[data-category]').forEach(img=>photo(img,img.dataset.photo||img.dataset.category));
  document.body.classList.add('enhanced');
  document.querySelectorAll('.message').forEach(el=>{const b=document.createElement('button');b.type='button';b.className='message-close';b.textContent='×';b.setAttribute('aria-label','Cerrar aviso');b.addEventListener('click',()=>el.remove());el.append(b);});
  document.querySelectorAll('form.record-form').forEach(form=>{form.addEventListener('submit',()=>{if(!form.checkValidity())return;const button=form.querySelector('button[type=submit]');if(button){button.setAttribute('aria-busy','true');button.classList.add('submitting');}});});
  addEventListener('pageshow',()=>document.querySelectorAll('.submitting').forEach(b=>{b.removeAttribute('aria-busy');b.classList.remove('submitting');}));
  document.querySelectorAll('.auth-copy,.auth-form-wrap,.hero-copy,.hero-art,.stat,.page-heading,.insight-card,.insight-feature,.form-preview,.session-info').forEach((el,i)=>{el.classList.add('enter');el.style.setProperty('--delay',`${Math.min(i,5)*65}ms`);});
  const progress=document.querySelector('.reading-progress');
  const updateProgress=()=>{if(progress){const max=document.documentElement.scrollHeight-innerHeight;progress.style.transform=`scaleX(${max>0?Math.min(1,scrollY/max):0})`;}};
  addEventListener('scroll',updateProgress,{passive:true});addEventListener('resize',updateProgress);updateProgress();
  const password=document.querySelector('.auth-field input[type=password]');
  if(password){const button=document.createElement('button');button.type='button';button.className='password-toggle';button.textContent='Mostrar';button.setAttribute('aria-pressed','false');password.parentElement.append(button);button.addEventListener('click',()=>{const show=password.type==='password';password.type=show?'text':'password';button.textContent=show?'Ocultar':'Mostrar';button.setAttribute('aria-pressed',String(show));});}
  const switcher=document.querySelector('.view-switch'),cards=document.querySelector('#catalog-cards'),table=document.querySelector('#catalog-table');
  if(switcher&&cards&&table){const apply=(view)=>{cards.hidden=view!=='cards';table.hidden=view!=='table';switcher.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===view)));};let view='cards';try{const saved=localStorage.getItem('bikestore.catalog.view');if(saved==='table'||saved==='cards')view=saved;}catch{}switcher.hidden=false;apply(view);switcher.addEventListener('click',e=>{const b=e.target.closest('[data-view]');if(!b)return;apply(b.dataset.view);try{localStorage.setItem('bikestore.catalog.view',b.dataset.view);}catch{}});}
  const animateCount=el=>{const value=Number(el.textContent.trim().replace(/\s/g,''));if(!Number.isFinite(value)||value<0||reduced)return;const start=performance.now();const tick=now=>{const f=Math.min(1,(now-start)/700);el.textContent=Math.round(value*(1-Math.pow(1-f,3))).toLocaleString('es-CL');if(f<1)requestAnimationFrame(tick);};requestAnimationFrame(tick);};
  document.querySelectorAll('[data-count]').forEach(animateCount);
  if(!reduced && 'IntersectionObserver' in window){const io=new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add('card-reveal');io.unobserve(entry.target);}}),{threshold:.08});document.querySelectorAll('.product-card').forEach(el=>io.observe(el));}
  const preview=document.querySelector('.form-preview');
  if(preview){const field=n=>document.querySelector(`#id_${n}`);const val=n=>field(n)?.value.trim()||'';const label=n=>{const f=field(n);return f?.selectedOptions?.[0]?.textContent.trim()||val(n);};let last;const render=()=>{preview.querySelector('[data-preview-name]').textContent=[val('marca'),val('modelo')].filter(Boolean).join(' ')||'Tu próximo modelo';preview.querySelector('[data-preview-spec]').textContent=[val('tipo')?label('tipo'):'Tipo',val('aro')?`${val('aro')}″`:'Aro',val('color')||'Color'].join(' · ');const price=Number(val('precio'));preview.querySelector('[data-preview-price]').textContent=val('precio')&&Number.isFinite(price)&&price>0?`$${price.toLocaleString('es-CL')} CLP`:'— CLP';preview.querySelector('[data-preview-stock]').textContent=val('stock')&&Number.isInteger(Number(val('stock')))&&Number(val('stock'))>=0?`${Number(val('stock')).toLocaleString('es-CL')} unidades`:'— unidades';const key=categories.has(val('tipo'))?val('tipo'):'ruta';if(last!==key){last=key;photo(preview.querySelector('[data-preview-photo]'),key);}};document.querySelector('.form-panel form')?.addEventListener('input',render);document.querySelector('.form-panel form')?.addEventListener('change',render);render();}
})();

(() => {
  const field = document.querySelector('#id_descripcion');
  if (!field || field.maxLength < 0) return;
  const counter = document.createElement('small');
  counter.className = 'help';
  field.insertAdjacentElement('afterend', counter);
  const update = () => { counter.textContent = field.value.length + ' / ' + field.maxLength + ' caracteres'; };
  field.addEventListener('input', update);
  update();
})();
