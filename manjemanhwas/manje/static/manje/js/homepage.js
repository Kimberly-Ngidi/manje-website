(function(){
  // IntersectionObserver to reveal sections
  const reveals = document.querySelectorAll('.reveal');
  if('IntersectionObserver' in window && reveals.length){
    const io = new IntersectionObserver((entries)=>{
      entries.forEach(e=>{
        if(e.isIntersecting){
          e.target.classList.add('in-view');
          // once visible, unobserve for performance
          io.unobserve(e.target);
        }
      });
    },{threshold:0.12});
    reveals.forEach(r=>io.observe(r));
  } else {
    // fallback: show all
    reveals.forEach(r=>r.classList.add('in-view'));
  }

  // Add subtle drag-to-scroll for horizontal rows
  function enableDragScroll(selector){
    const rows = document.querySelectorAll(selector);
    rows.forEach(row=>{
      let isDown=false,startX,scrollLeft;
      row.addEventListener('mousedown', (e)=>{
        isDown=true;row.classList.add('active-drag');startX=e.pageX - row.offsetLeft;scrollLeft=row.scrollLeft;row.style.cursor='grabbing';
      });
      row.addEventListener('mouseleave', ()=>{isDown=false;row.classList.remove('active-drag');row.style.cursor='grab';});
      row.addEventListener('mouseup', ()=>{isDown=false;row.classList.remove('active-drag');row.style.cursor='grab';});
      row.addEventListener('mousemove', (e)=>{
        if(!isDown) return; e.preventDefault(); const x=e.pageX - row.offsetLeft; const walk=(x-startX)*1.2; row.scrollLeft=scrollLeft-walk;
      });
      // touch support
      let touchStartX=0, touchStartScroll=0;
      row.addEventListener('touchstart',(e)=>{touchStartX=e.touches[0].pageX; touchStartScroll=row.scrollLeft});
      row.addEventListener('touchmove',(e)=>{const x=e.touches[0].pageX; row.scrollLeft = touchStartScroll - (x - touchStartX);});
    });
  }
  enableDragScroll('.motion-row');
  enableDragScroll('.picks-row');

  // Lazy load cover images (data-src -> background-image)
  function lazyLoadBackgrounds(){
    const els = document.querySelectorAll('[data-src]');
    if(!els.length) return;
    const load = (el)=>{
      const url = el.getAttribute('data-src');
      if(url){ el.style.backgroundImage = `url('${url}')`; el.removeAttribute('data-src'); }
    };
    if('IntersectionObserver' in window){
      const io2 = new IntersectionObserver((entries)=>{
        entries.forEach(en=>{ if(en.isIntersecting) { load(en.target); io2.unobserve(en.target); } });
      },{rootMargin:'200px'});
      els.forEach(e=>io2.observe(e));
    } else {
      els.forEach(e=>load(e));
    }
  }
  lazyLoadBackgrounds();

})();
