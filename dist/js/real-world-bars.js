import {C,svg,text,line} from './figures.js?v=summary-1';

const methods = [
  ['SFT', '#a6ad9b'], ['GRPO', C.red], ['RLT', '#486e91'], ['GTPO', C.green]
];

export function realBars(results) {
  const baseline = 315;
  const y = value => baseline - 2.7 * value;
  let body = '';
  for (let tick = 0; tick <= 100; tick += 20) {
    body += line(40,y(tick),800,y(tick)) + text(31,y(tick)+4,tick,13,C.muted,'end');
  }
  const description = [];
  Object.entries(results).forEach(([task,rates],i)=>{
    const center = 116 + 152*i;
    for (const [j,[name,color]] of methods.entries()) {
      const value = rates[name], x = center + (j-1.5)*34;
      const label = value.toFixed(2).replace(/\.00$/, '');
      body += `<rect class="result-bar" x="${x-14}" y="${y(value)}" width="28" height="${baseline-y(value)}" fill="${color}"/>`;
      body += `<g class="result-value" transform="translate(${x} ${y(value)-8})">${text(0,0,label,11.8,j===0?'#616955':color,'middle')}</g>`;
      description.push(`${task} ${name} ${value}%`);
    }
    const lines = task === 'Battery insertion' ? ['Battery','insertion'] : [task];
    lines.forEach((label,j)=>{ body += text(center,348+j*27,label,16,C.ink,'middle'); });
  });
  const legend = methods.map(([name,color])=>`<span class="legend-item"><span class="legend-swatch" style="--bar-color:${color}"></span>${name}</span>`).join('');
  return `<div class="task-bars">
    <div class="bar-header"><span>Success rate (%) · 60 trials per task</span><div class="bar-legend">${legend}</div></div>
    <div class="bar-plot">
      ${svg(810,392,body,description.join(', '))}
    </div>
  </div>`;
}

export function bindBarMotion(root=document) {
  const reduced=matchMedia('(prefers-reduced-motion: reduce)'),active=new Set();
  function animate(el,keyframes,options={}) {
    const animation=el.animate(keyframes,{duration:1000,easing:'cubic-bezier(.22,.61,.36,1)',fill:'backwards',...options});
    active.add(animation);
    animation.finished.then(()=>active.delete(animation),()=>active.delete(animation));
    if(document.hidden)animation.pause();
  }
  const observer=new IntersectionObserver(entries=>{
    for(const {target,isIntersecting,intersectionRatio} of entries) {
      if(!isIntersecting||intersectionRatio<.25)continue;
      observer.unobserve(target);
      if(reduced.matches||!Element.prototype.animate)continue;
      target.querySelectorAll('.result-bar').forEach((bar,i)=>animate(bar,[{transform:'scaleY(.001)'},{transform:'scaleY(1)'}],{duration:800,delay:i*45}));
      target.querySelectorAll('.result-value').forEach((value,i)=>animate(value,[{opacity:0},{opacity:1}],{duration:300,delay:430+i*45}));
    }
  },{threshold:.25,rootMargin:'-80px 0px 0px'});
  root.querySelectorAll('.task-bars').forEach(card=>{if(!card.closest('dialog'))observer.observe(card);});
  document.addEventListener('visibilitychange',()=>{for(const animation of active)document.hidden?animation.pause():animation.play();});
  reduced.addEventListener('change',()=>{if(reduced.matches){for(const animation of active)animation.cancel();active.clear();}});
}
