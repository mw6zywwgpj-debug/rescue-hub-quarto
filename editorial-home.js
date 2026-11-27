(()=>{
 const site=document.querySelector('.editorial-home');
 if(!site) return;
 const intro=document.getElementById('ed-intro');
 const menu=document.getElementById('ed-menu');
 const menuBtn=document.getElementById('ed-menu-btn');
 const isForceNew = new URLSearchParams(location.search).get('intro') === '1';
 const isForceHome = new URLSearchParams(location.search).get('intro') === '0';
 function showIntro(){intro.hidden=false;document.body.classList.add('ed-intro-open');}
 function hideIntro(){intro.hidden=true;document.body.classList.remove('ed-intro-open');try{localStorage.setItem('liufengmei_intro_seen_v1','1')}catch(e){}}
 if(!isForceHome){try{if(isForceNew || !localStorage.getItem('liufengmei_intro_seen_v1'))showIntro()}catch(e){showIntro()}}
 for(const el of document.querySelectorAll('[data-ed-close-intro]'))el.addEventListener('click',hideIntro);
 document.querySelectorAll('[data-ed-reopen]').forEach(el=>el.addEventListener('click',showIntro));
 function closeMenu(){menu.classList.remove('is-open');menu.hidden=true;menuBtn.setAttribute('aria-expanded','false');document.body.style.overflow='';}
 menuBtn?.addEventListener('click',()=>{menu.hidden=false;menu.classList.add('is-open');menuBtn.setAttribute('aria-expanded','true');document.body.style.overflow='hidden';});
 document.querySelector('[data-ed-close-menu]')?.addEventListener('click',closeMenu);
 menu?.querySelectorAll('a').forEach(a=>a.addEventListener('click',closeMenu));
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(!intro.hidden)hideIntro();if(!menu.hidden)closeMenu();}});
 if('IntersectionObserver' in window){const o=new IntersectionObserver(entries=>{entries.forEach(ent=>{if(ent.isIntersecting){ent.target.classList.add('in-view');o.unobserve(ent.target)}})},{threshold:.12});document.querySelectorAll('.ed-reveal').forEach(el=>o.observe(el));}
 else document.querySelectorAll('.ed-reveal').forEach(el=>el.classList.add('in-view'));
})();
