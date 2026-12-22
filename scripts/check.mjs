import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {realBars} from '../dist/js/real-world-bars.js';
import {table,ablationTable} from '../dist/js/tables.js';
import {media} from '../dist/js/content.js';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const json=n=>JSON.parse(fs.readFileSync(path.join(root,'dist/data',n),'utf8'));
const real=json('real-world.json'),tables=json('tables.json'),photos=json('photos.json'),graphics=json('graphics.json');
const realCheck=spawnSync('python3',[path.join(root,'scripts/real_world_data.py'),'--check'],{encoding:'utf8'});
assert.equal(realCheck.status,0,realCheck.stderr);
assert.deepEqual(tables.map(t=>[t.number,t.rows.length]),[[1,16],[4,3],[5,13]]);
for(const t of tables)for(const row of t.rows){assert.equal(row.cells.length,t.headers.length);assert.ok(row.cells.every(s=>!s.includes('\\')),'No unrendered LaTeX commands');}
const [main,alignment,design]=tables;
assert.match(table(main),/LIBERO matched comparisons/);
assert.deepEqual(alignment.rows.map(r=>r.cells.slice(1).map(v=>Number(v.replace(/<[^>]*>/g,'')))),
  [[80.72,73.74,70,96.53],[81.89,74.70,73,95.80],[85.97,78.23,52,100]]);
for(const [index,count] of [5,5,3].entries()){
  const html=ablationTable(design,index);
  assert.equal(html.match(/scope="row"/g).length,count);
  assert.doesNotMatch(html,/button|data-series/);
}
const bars=realBars(real);
const rows=Object.values(real);
assert.deepEqual(Object.keys(real),['Stacking','Battery insertion','Soldering','Screw','Opening']);
assert.deepEqual(rows.map(r=>r.RLT),[100,96.67,91.67,80,96.67]);
assert.deepEqual(rows.map(r=>r.GTPO),[98.33,96.67,93.33,76.67,93.33]);
const methods=['SFT','GRPO','RLT','GTPO'];
assert.deepEqual(methods.map(m=>(rows.reduce((s,r)=>s+r[m],0)/5).toFixed(2)),['51.33','74.00','93.00','91.67']);
const values=rows.flatMap(r=>methods.map(m=>r[m]));
assert.equal(values.length,20);
assert.ok(values.every(v=>Number.isFinite(v)&&v>=0&&v<=100));
const heights=[...bars.matchAll(/<rect class="result-bar"[^>]*height="([^"]+)"/g)].map(m=>Number(m[1]));
assert.equal(heights.length,20);
heights.forEach((h,i)=>assert.ok(Math.abs(h-values[i]*2.7)<1e-6));
assert.ok(!fs.existsSync(path.join(root,'dist/data/real-world-bars.json')));
assert.equal(media.tasks.length,5);
for(const task of media.tasks)for(const file of [task.src,task.poster])assert.ok(fs.statSync(path.join(root,'dist',file)).size>0);
for(const p of Object.values(photos))assert.ok(fs.statSync(path.join(root,'dist',p)).size>0);
for(const n of ['25','26','43'])assert.equal(graphics[n].colors.flat().length,625);
for(const n of ['58','59','62'])assert.equal(graphics[n].bars.length,25);
for(const filename of fs.readdirSync(path.join(root,'dist/js')).filter(s=>s.endsWith('.js'))){const r=spawnSync(process.execPath,['--check',path.join(root,'dist/js',filename)],{encoding:'utf8'});assert.equal(r.status,0,r.stderr);}
const report={status:'pass',tables:tables.map(t=>t.number),tableRows:tables.reduce((n,t)=>n+t.rows.length,0),realWorldBars:heights.length,photoAssets:Object.keys(photos).length,videos:media.tasks.length};
fs.mkdirSync(path.join(root,'qa'),{recursive:true});
fs.writeFileSync(path.join(root,'qa/data-validation.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
