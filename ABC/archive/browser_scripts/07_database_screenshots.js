// Real Chrome pages; overlays annotate visible controls, never fabricate page content.
const {chromium}=require('C:/Users/think/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path');const root=path.resolve(__dirname,'..'),out=path.join(root,'04_科研图','数据库实操');fs.mkdirSync(out,{recursive:true});
const ledger=[];
async function capture(p,name,targets){
 await p.locator('[data-course-note]').evaluateAll(xs=>xs.forEach(x=>x.remove()));
 await p.screenshot({path:path.join(out,name+'_raw.png')});
 const boxes=[];
 for(const [loc,label] of targets){try{for(let i=0;i<Math.min(await loc.count(),30);i++){const el=loc.nth(i);if(await el.isVisible()){let b=await el.boundingBox();if(b&&b.y<1000&&b.y+b.height>0){boxes.push({...b,label});break;}}}}catch{}}
 await p.evaluate(({boxes})=>{for(const b of boxes){let d=document.createElement('div');d.dataset.courseNote='1';Object.assign(d.style,{position:'fixed',left:Math.max(2,b.x-5)+'px',top:Math.max(2,b.y-4)+'px',width:Math.min(b.width+10,1430-b.x)+'px',height:b.height+8+'px',border:'3px solid #ce2525',zIndex:2147483646,pointerEvents:'none',borderRadius:'3px'});let l=document.createElement('span');l.textContent=b.label;let side=1440-b.x-b.width-15>b.label.length*12;Object.assign(l.style,{position:'absolute',left:side?'calc(100% + 10px)':'2px',top:side?'0px':b.y>45?'-28px':'100%',background:'#fff',color:'#b71919',font:'bold 17px Microsoft YaHei, sans-serif',padding:'1px 5px',whiteSpace:'nowrap'});d.appendChild(l);document.body.appendChild(d);}let f=document.createElement('div');f.dataset.courseNote='1';f.textContent='真实网页截图｜红框和编号为后加操作标注';Object.assign(f.style,{position:'fixed',right:'8px',bottom:'6px',background:'#fff',border:'1px solid #ccc',padding:'6px 12px',font:'15px Microsoft YaHei',color:'#555',zIndex:2147483647});document.body.appendChild(f);},{boxes});
 await p.screenshot({path:path.join(out,name+'_annotated.png')});ledger.push({name,url:p.url(),title:await p.title(),utc:new Date().toISOString(),annotations:boxes});
}
module.exports={capture,out,ledger};
if(require.main===module)(async()=>{const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-gpu']});const p=await b.newPage({viewport:{width:1440,height:1050}});
 async function go(url){await p.goto(url,{waitUntil:'domcontentloaded',timeout:60000});await p.waitForTimeout(3500);}
 await go('https://www.uniprot.org/uniprotkb/P49450/entry');
 await capture(p,'01_UniProt条目核验',[[p.getByText('P49450 · CENPA_HUMAN',{exact:true}),'① 记录稳定编号'],[p.getByText('UniProtKB reviewed (Swiss-Prot)',{exact:true}),'② 人工审核状态'],[p.getByText('Homo sapiens (Human)',{exact:true}),'③ 核对物种'],[p.getByRole('button',{name:'Download',exact:true}),'④ 下载入口']]);
 try{await p.getByRole('button',{name:'Download',exact:true}).click();await p.waitForTimeout(600);console.log('UNIPROT DOWNLOAD', (await p.locator('body').innerText()).slice(-3000));await capture(p,'02_UniProt下载选项',[[p.getByText('FASTA',{exact:true}),'① 选择FASTA序列格式'],[p.getByRole('button',{name:'Download',exact:true}),'② 下载按钮']]);}catch(e){console.log('Uniprot popup',e.message)}
 await go('https://github.com/repeatexplorer/rexdb');
 const protein=p.getByRole('link',{name:'Viridiplantae_v4.0.fasta',exact:true});await protein.first().scrollIntoViewIfNeeded();await p.mouse.wheel(0,-180);await p.waitForTimeout(500);
 await capture(p,'03_REXdb文件对应关系',[[protein,'① 蛋白结构域库'],[p.getByRole('link',{name:'Viridiplantae_v4.0.classification',exact:true}),'② 元件谱系分类表'],[p.getByRole('link',{name:'Viridiplantae_v4.0_ALL_DNA.fasta',exact:true}),'③ 核酸库（注意Git LFS）']]);
 await go('https://github.com/repeatexplorer/rexdb/blob/main/Viridiplantae_v4.0_ALL_DNA.fasta');
 await capture(p,'04_REXdb核酸下载与LFS',[[p.getByText('Stored with Git LFS',{exact:false}),'① 这是LFS托管文件'],[p.getByRole('link',{name:'Raw',exact:true}),'② 下载真实数据而非指针']]);
 await go('https://blast.ncbi.nlm.nih.gov/Blast.cgi?PROGRAM=blastn&PAGE_TYPE=BlastSearch&BLAST_SPEC=blast2seq&LINK_LOC=blasttab');
 console.log('BLAST textareas',await p.locator('textarea').evaluateAll(xs=>xs.map(x=>({name:x.name,id:x.id}))));
 await p.locator('textarea[name="QUERY"]').fill('AB099945.1');await p.locator('textarea[name="SUBJECTS"]').fill('AB088401.1');
 await p.locator('textarea[name="QUERY"]').scrollIntoViewIfNeeded();
 await capture(p,'05_BLAST双序列填写',[[p.locator('textarea[name="QUERY"]'),'① 查询：小麦CS2克隆'],[p.locator('textarea[name="SUBJECTS"]'),'② 对照：pBs301原始克隆']]);
 // Submit a real small two-sequence search as a practical demonstration.
 const buttons=await p.locator('input[type="submit"]').evaluateAll(xs=>xs.map(x=>({id:x.id,value:x.value})));console.log('submit buttons',buttons);
 const submit=p.locator('input[type="submit"]').filter({hasNot:p.locator('[disabled]')});
 const blast=p.locator('input[type="submit"][value="BLAST"]');
 if(await blast.count()){
  await blast.first().click();await p.waitForTimeout(5000);
  await capture(p,'06_BLAST提交真实检索',[[p.getByText('Request ID',{exact:false}),'① 检索任务编号RID']]);
  for(let i=0;i<18;i++){
   await p.waitForTimeout(10000);const body=await p.locator('body').innerText();
   if(body.includes('Sequences producing significant alignments')||body.includes('No significant similarity found')){await capture(p,'07_BLAST真实结果',[[p.getByText('Sequences producing significant alignments',{exact:false}),'① 实际命中列表'],[p.getByText('No significant similarity found',{exact:false}),'① 实际检索结果']]);break;}
  }
 }
 await b.close();fs.writeFileSync(path.join(out,'截图来源与操作记录.json'),JSON.stringify(ledger,null,2));console.log('Captured',ledger.map(x=>x.name));
})().catch(e=>{fs.writeFileSync(path.join(out,'截图来源与操作记录.json'),JSON.stringify(ledger,null,2));console.error(e);process.exit(1)});
